import sys
import json
import os
import copy
import re
import traceback
import io
import uuid
import numpy as np
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QToolBar, QSplitter, QTableWidget, QTableWidgetItem, QLabel,
    QInputDialog, QMessageBox, QDialog, QFileDialog, QPushButton,
    QSizePolicy, QHeaderView, QGroupBox, QScrollArea
)
from PyQt6.QtGui import (
    QAction, QKeySequence, QPainter, QGuiApplication, QColor,
    QFont, QIcon, QPixmap, QPageSize, QPageLayout, QPalette
)
from PyQt6.QtCore import Qt, QStandardPaths, QSize, QSettings, QTimer
from PyQt6.QtPrintSupport import QPrinter, QPrintPreviewDialog

import matplotlib
matplotlib.use('QtAgg')

from engine import (
    APP_NAME, APP_VERSION, APP_TAG, LOAD_PALETTE,
    assign_point_load_numbers, resource_path,
    solve_continuous_beam, generate_calculation_report
)
from canvas import MplCanvas
from dialogs import (
    get_professional_icon, create_structural_icon,
    DisplaySettingsDialog, PropertiesDialog, AboutDialog,
    DetailedCalculationReportDialog, SettingsDialog, PrintOptionsDialog,
    PointLoadDialog, SupportReactionDialog, UpdateAvailableDialog
)
from updater import UpdateCheckThread


class StructuralAppUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        icon_file = resource_path("app_icon.ico")
        loaded_icon = QIcon(icon_file) if os.path.isfile(icon_file) else QIcon()
        self._app_icon = loaded_icon if not loaded_icon.isNull() else create_structural_icon()
        self.setWindowIcon(self._app_icon)
        QApplication.setWindowIcon(self._app_icon)

        screen_geometry = QGuiApplication.primaryScreen().availableGeometry() if QGuiApplication.primaryScreen() else None
        if screen_geometry:
            self.setGeometry(screen_geometry)
        else:
            self.setGeometry(50, 50, 1250, 800)

        self.spans, self.loads = [], []
        self.cantilevers = {'left': 0.0, 'right': 0.0}
        self.end_supports = {'left': 'pinned', 'right': 'pinned'}
        self.load_settings = {
            'mode': 'factored',
            'gamma_D': 1.4,
            'gamma_L': 1.7,
            'envelope_enabled': False,
            'envelope_display_mode': 'max_only'
        }
        self.analysis_results = {
            'solved': False, 'reactions': {},
            'x_shear_full': [], 'v_shear_full': [],
            'x_moment_full': [], 'm_moment_full': [], 'Mus': []
        }
        self.current_file_path = None
        self._qsettings = QSettings("KeshlafSoft", "XBAnalysis")
        self._recent_qsettings = QSettings("XpertEngineering", "XpertBeamAnalysis")
        _raw_recent = self._recent_qsettings.value("recent_files", [], type=list)
        self.recent_files = [str(p) for p in (_raw_recent or []) if p][:6]
        _saved_dir = self._qsettings.value("default_save_dir", "", type=str)
        if _saved_dir and os.path.isdir(_saved_dir):
            self.default_save_dir = _saved_dir
        else:
            self.default_save_dir = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        self._bw_print = self._qsettings.value("print_bw", False, type=bool)
        self._print_orientation = self._qsettings.value("print_orient", "landscape", type=str)
        self.row_mapping, self.history = [], []

        self.section_properties = {
            'B': 0.2, 'H': 0.4, 'fc': 20, 'fy': 350,
            'E': 4700 * np.sqrt(20), 'I': 0.2 * (0.4 ** 3) / 12.0, 'A': 0.2 * 0.4
        }

        self.create_menus_and_toolbar()

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(main_splitter)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_widget.setMinimumWidth(260)
        left_widget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        left_layout.addWidget(QLabel("Project Data Table (Editable):"))
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Type", "Position / Length", "Value"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 115)
        self.table.setColumnWidth(1, 120)
        self.table.setMinimumWidth(240)
        self.table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.table.itemChanged.connect(self.on_table_item_changed)

        btn_delete = QPushButton("🗑️ Delete Selected Item")
        btn_delete.setStyleSheet("background-color: #f8f9fa; border: 1px solid #cccccc; border-radius: 4px; padding: 6px; font-weight: bold; color: #333333; font-size: 11px;")
        btn_delete.clicked.connect(self.delete_selected_item)

        self.loads_group = QGroupBox("Distributed Loads Legend:")
        self.loads_group.setStyleSheet("QGroupBox { font-weight: bold; color: #003366; }")
        _lg_outer = QVBoxLayout(self.loads_group)
        _lg_outer.setContentsMargins(6, 6, 6, 6)
        self.lbl_loads_summary = QLabel("—")
        self.lbl_loads_summary.setWordWrap(True)
        self.lbl_loads_summary.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.lbl_loads_summary.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_loads_summary.setStyleSheet(
            "background-color: #f8f9fa; border: 1px solid #cccccc; border-radius: 4px;"
            "padding: 6px; font-size: 10pt; color: #002244;"
        )
        _lg_scroll = QScrollArea()
        _lg_scroll.setWidgetResizable(True)
        _lg_scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        _lg_scroll.setWidget(self.lbl_loads_summary)
        _lg_outer.addWidget(_lg_scroll)

        table_splitter = QSplitter(Qt.Orientation.Vertical)
        table_splitter.addWidget(self.table)
        table_splitter.addWidget(self.loads_group)
        table_splitter.setStretchFactor(0, 3)
        table_splitter.setStretchFactor(1, 1)
        table_splitter.setSizes([430, 130])
        table_splitter.setCollapsible(0, False)
        table_splitter.setCollapsible(1, True)

        left_layout.addWidget(table_splitter, 1)
        left_layout.addWidget(btn_delete)

        group_box = QGroupBox("Live Section Readout (Mouse Position):")
        group_box.setStyleSheet("QGroupBox { font-weight: bold; color: #003366; }")
        box_layout = QHBoxLayout(group_box)
        self.lbl_val_x = QLabel("X: - m")
        self.lbl_val_f = QLabel("F: - kN")
        self.lbl_val_m = QLabel("M: - kNm")
        for lbl in [self.lbl_val_x, self.lbl_val_f, self.lbl_val_m]:
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("background-color: #f8f9fa; border: 1px solid #cccccc; border-radius: 4px; padding: 5px; font-weight: bold; font-size: 10pt; color: #002244;")
            box_layout.addWidget(lbl)
        left_layout.addWidget(group_box)
        tip_lbl = QLabel("Tip: Click any support for reactions; double-click table to edit.")
        tip_lbl.setWordWrap(True)
        left_layout.addWidget(tip_lbl)

        main_splitter.addWidget(left_widget)
        self.canvas = MplCanvas(self, width=9, height=7, dpi=120)
        self.canvas.setMinimumWidth(420)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.canvas.hover_callback = self.update_live_readout
        self.canvas.support_click_callback = self.on_support_clicked
        main_splitter.addWidget(self.canvas)
        main_splitter.setStretchFactor(0, 0)
        main_splitter.setStretchFactor(1, 1)
        avail_w = screen_geometry.width() if screen_geometry else 1280
        left_w = max(270, min(int(avail_w * 0.26), 420))
        main_splitter.setSizes([left_w, max(avail_w - left_w, 500)])

        self.update_cantilever_button_state()
        self.update_fixed_support_button_state()
        self.update_ui()
        self.showMaximized()
        self._update_thread = None
        QTimer.singleShot(1500, lambda: self.start_update_check(silent=True))

    def persist_save_dir(self):
        try:
            self._qsettings.setValue("default_save_dir", self.default_save_dir)
            self._qsettings.sync()
        except Exception:
            pass

    def persist_print_prefs(self):
        try:
            self._qsettings.setValue("print_bw", bool(self._bw_print))
            self._qsettings.setValue("print_orient", self._print_orientation)
            self._qsettings.sync()
        except Exception:
            pass

    def update_title(self):
        if self.current_file_path:
            name = os.path.basename(self.current_file_path)
            self.setWindowTitle(f"{APP_NAME} - {name}")
        else:
            self.setWindowTitle(f"{APP_NAME} - New Project")

    def update_live_readout(self, x, f, m):
        std_style = "background-color: #f8f9fa; border: 1px solid #cccccc; border-radius: 4px; padding: 5px; font-weight: bold; font-size: 10pt; color: #002244;"
        env_style = "background-color: #f8f9fa; border: 1px solid #cccccc; border-radius: 4px; padding: 4px; font-weight: bold; font-size: 9pt; color: #002244;"
        if x is None:
            for lbl in (self.lbl_val_x, self.lbl_val_f, self.lbl_val_m):
                lbl.setStyleSheet(std_style)
            self.lbl_val_x.setText("X: - m")
            self.lbl_val_f.setText("F: - kN")
            self.lbl_val_m.setText("M: - kNm")
        elif isinstance(f, tuple) and isinstance(m, tuple):
            self.lbl_val_x.setStyleSheet(std_style)
            self.lbl_val_f.setStyleSheet(env_style)
            self.lbl_val_m.setStyleSheet(env_style)
            self.lbl_val_x.setText(f"X: {x:.2f} m")
            self.lbl_val_f.setText(f"F (kN)\n{f[0]:.1f} / {f[1]:.1f}")
            self.lbl_val_m.setText(f"M (kNm)\n{m[0]:.1f} / {m[1]:.1f}")
        else:
            for lbl in (self.lbl_val_x, self.lbl_val_f, self.lbl_val_m):
                lbl.setStyleSheet(std_style)
            self.lbl_val_x.setText(f"X: {x:.2f} m")
            self.lbl_val_f.setText(f"F: {f:.2f} kN")
            self.lbl_val_m.setText(f"M: {m:.2f} kNm")

    def save_history(self):
        self.history.append({
            'spans': copy.deepcopy(self.spans),
            'cantilevers': copy.deepcopy(self.cantilevers),
            'end_supports': copy.deepcopy(self.end_supports),
            'loads': copy.deepcopy(self.loads),
            'load_settings': copy.deepcopy(self.load_settings),
        })
        if len(self.history) > 30:
            self.history.pop(0)

    def undo_action(self):
        if not self.history:
            QMessageBox.information(self, "Undo", "No previous actions to undo.")
            return
        last_state = self.history.pop()
        self.spans = last_state['spans']
        self.cantilevers = last_state['cantilevers']
        self.end_supports = last_state.get('end_supports', {'left': 'pinned', 'right': 'pinned'})
        self.loads = last_state['loads']
        self.load_settings = last_state.get('load_settings', self.load_settings)
        self.run_vba_analysis_engine()
        self.update_cantilever_button_state()
        self.update_fixed_support_button_state()
        self.update_ui()

    def create_menus_and_toolbar(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        for text, shortcut, func in [
            ("New", "Ctrl+N", self.file_new),
            ("Open...", "Ctrl+O", self.file_open),
        ]:
            action = QAction(text, self)
            if shortcut:
                action.setShortcut(QKeySequence(shortcut))
            action.triggered.connect(func)
            file_menu.addAction(action)

        self.recent_files_menu = file_menu.addMenu("Recent Files")
        self.update_recent_files_menu()

        for text, shortcut, func in [
            ("Save", "Ctrl+S", self.file_save),
            ("Save As...", "", self.file_save_as),
            ("Print / Export PDF...", "Ctrl+P", self.file_print),
            ("Exit", "", self.close),
        ]:
            action = QAction(text, self)
            if shortcut:
                action.setShortcut(QKeySequence(shortcut))
            action.triggered.connect(func)
            file_menu.addAction(action)

        edit_menu = menubar.addMenu("&Edit")
        undo_act = QAction("Undo", self)
        undo_act.setShortcut(QKeySequence("Ctrl+Z"))
        undo_act.triggered.connect(self.undo_action)
        edit_menu.addAction(undo_act)
        edit_menu.addSeparator()
        edit_menu.addAction(QAction("Add Span", self, triggered=self.add_span_dialog))
        edit_menu.addAction(QAction("Add Cantilever", self, triggered=self.add_cantilever_dialog))
        edit_menu.addAction(QAction("Add Fixed Support", self, triggered=self.add_fixed_support_dialog))
        edit_menu.addAction(QAction("Remove Fixed Support", self, triggered=self.remove_fixed_support_dialog))
        edit_menu.addSeparator()
        edit_menu.addAction(QAction("Section Properties...", self, triggered=self.open_properties_dialog))
        edit_menu.addSeparator()
        edit_menu.addAction(QAction("Add Point Load", self, triggered=self.add_point_load_dialog))
        edit_menu.addAction(QAction("Add Distributed Load", self, triggered=self.add_dist_load_dialog))

        options_menu = menubar.addMenu("&Options")
        options_menu.addAction(QAction("Display & Graphics Settings...", self, triggered=self.open_display_settings_dialog))
        options_menu.addSeparator()
        options_menu.addAction(QAction("Preferences...", self, triggered=self.open_settings_dialog))
        about_menu = menubar.addMenu("&About")
        about_menu.addAction(QAction("Check for Updates...", self, triggered=self.check_for_updates_manual))
        about_menu.addSeparator()
        about_menu.addAction(QAction(f"About {APP_NAME}...", self, triggered=self.open_about_dialog))

        toolbar = QToolBar("Main Toolbar")
        self.addToolBar(toolbar)
        toolbar.setIconSize(QSize(24, 24))
        font = QFont("Segoe UI", 10, QFont.Weight.Normal)

        def add_tool_action(icon_name, text, color, func):
            action = QAction(get_professional_icon(icon_name, color), f" {text}", self)
            action.setFont(font)
            action.setToolTip(text)
            action.setStatusTip(text)
            action.triggered.connect(func)
            toolbar.addAction(action)
            return action

        add_tool_action("new", "New", "#003366", self.file_new)
        add_tool_action("open", "Open", "#003366", self.file_open)
        add_tool_action("save", "Save", "#003366", self.file_save)
        add_tool_action("save_as", "Save As", "#003366", self.file_save_as)
        toolbar.addSeparator()
        self.btn_add_span = add_tool_action("span", "Add Span", "#003366", self.add_span_dialog)
        self.btn_add_cantilever = add_tool_action("cantilever", "Add Cantilever", "#003366", self.add_cantilever_dialog)
        self.btn_add_fixed = add_tool_action("fixed_support", "Add Fixed Support", "#003366", self.add_fixed_support_dialog)
        self.btn_remove_fixed = add_tool_action("remove_fixed_support", "Remove Fixed Support", "#003366", self.remove_fixed_support_dialog)
        toolbar.addSeparator()
        add_tool_action("properties", "Properties", "#003366", self.open_properties_dialog)
        toolbar.addSeparator()
        add_tool_action("point_load", "Point Load", "#d62728", self.add_point_load_dialog)
        add_tool_action("dist_load", "Distributed Load", "#1f77b4", self.add_dist_load_dialog)
        toolbar.addSeparator()
        add_tool_action("undo", "Undo", "#555555", self.undo_action)
        add_tool_action("clear", "Clear All", "#d9534f", self.clear_all)
        toolbar.addSeparator()
        add_tool_action("report", "Calculation Report", "#003366", self.show_detailed_calculation_report)
        add_tool_action("print", "Print / PDF", "#003366", self.file_print)

    def open_properties_dialog(self):
        dialog = PropertiesDialog(self.section_properties, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.section_properties = dialog.get_properties()
            self.run_vba_analysis_engine()
            self.update_ui()

    def open_display_settings_dialog(self):
        dialog = DisplaySettingsDialog(self.canvas.display_settings, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.canvas.display_settings = dialog.get_settings()
            self.canvas.draw_results(self.spans, self.loads, self.cantilevers, self.analysis_results, self.end_supports, self.load_settings)

    def open_settings_dialog(self):
        dialog = SettingsDialog(self.default_save_dir, self.load_settings, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.default_save_dir = dialog.get_selected_directory()
            self.persist_save_dir()
            self.load_settings = dialog.get_load_settings()
            self.run_vba_analysis_engine()
            self.update_ui()
            QMessageBox.information(
                self, "Settings Saved",
                f"Preferences updated.\nDefault save directory: {self.default_save_dir}\n"
                f"Load mode: {self.load_settings['mode'].capitalize()}"
            )

    def open_about_dialog(self):
        AboutDialog(self).exec()

    def check_for_updates_manual(self):
        self.start_update_check(silent=False)

    def start_update_check(self, silent=True):
        if self._update_thread is not None and self._update_thread.isRunning():
            return
        self._update_thread = UpdateCheckThread(APP_VERSION, self)
        self._update_thread.finished_check.connect(
            lambda status, info, s=silent: self._on_update_check_finished(status, info, s)
        )
        self._update_thread.start()

    def _on_update_check_finished(self, status, info, silent):
        if status == 'update_available':
            tag = str(info.get('tag', ''))
            skipped = str(self._recent_qsettings.value("skipped_version", "", type=str) or "")
            if silent and tag and tag == skipped:
                return
            dlg = UpdateAvailableDialog(APP_VERSION, info, self)
            dlg.exec()
            if dlg.skipped and tag:
                self._recent_qsettings.setValue("skipped_version", tag)
                self._recent_qsettings.sync()
        elif not silent:
            if status == 'up_to_date':
                QMessageBox.information(
                    self, "Up to Date",
                    f"You are running the latest version of {APP_NAME} (v{APP_VERSION})."
                )
            elif status == 'no_release':
                QMessageBox.information(
                    self, "No Releases Published",
                    "No public releases have been published on GitHub yet."
                )
            else:
                QMessageBox.warning(
                    self, "Update Check Failed",
                    f"Could not check for updates:\n{info.get('message', 'Network error')}"
                )

    def file_new(self):
        if QMessageBox.question(self, "New Project", "Create a new project? Unsaved changes will be cleared.", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.save_history()
            self.clear_all()
            self.current_file_path = None
            self.update_title()

    def update_cantilever_button_state(self):
        if not hasattr(self, 'btn_add_cantilever') or self.btn_add_cantilever is None:
            return
        is_full = self.cantilevers['left'] > 0 and self.cantilevers['right'] > 0
        self.btn_add_cantilever.setEnabled(not is_full)
        self.btn_add_cantilever.setToolTip("Both left and right cantilevers are already added." if is_full else "Add Cantilever")

    def update_fixed_support_button_state(self):
        left_fixed = self.end_supports.get('left', 'pinned') == 'fixed'
        right_fixed = self.end_supports.get('right', 'pinned') == 'fixed'
        if hasattr(self, 'btn_add_fixed') and self.btn_add_fixed is not None:
            both_fixed = left_fixed and right_fixed
            self.btn_add_fixed.setEnabled(not both_fixed)
            self.btn_add_fixed.setToolTip("Both left and right ends are already fixed." if both_fixed else "Add Fixed Support")
        if hasattr(self, 'btn_remove_fixed') and self.btn_remove_fixed is not None:
            any_fixed = left_fixed or right_fixed
            self.btn_remove_fixed.setEnabled(any_fixed)
            self.btn_remove_fixed.setToolTip("Remove Fixed Support" if any_fixed else "No fixed supports to remove.")

    def add_fixed_support_dialog(self):
        if not self.spans:
            QMessageBox.warning(self, "Warning", "Please add at least one main span before adding fixed supports.")
            return
        sides = []
        if self.end_supports.get('left', 'pinned') != 'fixed':
            sides.append("Left")
        if self.end_supports.get('right', 'pinned') != 'fixed':
            sides.append("Right")
        if not sides:
            QMessageBox.warning(self, "Warning", "Both end supports are already fixed.")
            return
        side, ok1 = QInputDialog.getItem(self, "Add Fixed Support", "Select end:", sides, 0, False)
        if ok1 and side:
            key = 'left' if side == "Left" else 'right'
            if self.cantilevers[key] > 0:
                reply = QMessageBox.question(
                    self, "Replace Cantilever?",
                    f"The {side} end currently has a cantilever ({self.cantilevers[key]} m).\n\n"
                    f"Adding a Fixed Support will remove the {side} cantilever. Continue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return
                self.save_history()
                self.cantilevers[key] = 0.0
                self.validate_loads_bounds()
            else:
                self.save_history()
            self.end_supports[key] = 'fixed'
            self.update_cantilever_button_state()
            self.update_fixed_support_button_state()
            self.run_vba_analysis_engine()
            self.update_ui()

    def remove_fixed_support_dialog(self):
        sides = []
        if self.end_supports.get('left', 'pinned') == 'fixed':
            sides.append("Left")
        if self.end_supports.get('right', 'pinned') == 'fixed':
            sides.append("Right")
        if not sides:
            QMessageBox.information(self, "Remove Fixed Support", "There are no fixed supports to remove.")
            return
        if len(sides) == 1:
            side = sides[0]
        else:
            side, ok = QInputDialog.getItem(self, "Remove Fixed Support", "Select fixed support to remove:", sides, 0, False)
            if not ok or not side:
                return
        key = 'left' if side == "Left" else 'right'
        self.save_history()
        self.end_supports[key] = 'pinned'
        self.update_fixed_support_button_state()
        self.run_vba_analysis_engine()
        self.update_ui()

    def add_cantilever_dialog(self):
        if not self.spans:
            QMessageBox.warning(self, "Warning", "Please add at least one main span before adding cantilevers.")
            return
        sides = []
        if self.cantilevers['left'] == 0:
            sides.append("Left")
        if self.cantilevers['right'] == 0:
            sides.append("Right")
        if not sides:
            QMessageBox.warning(self, "Warning", "Both cantilevers are already defined.")
            return
        side, ok1 = QInputDialog.getItem(self, "Add Cantilever", "Select side:", sides, 0, False)
        if ok1 and side:
            key = 'left' if side == "Left" else 'right'
            if self.end_supports.get(key, 'pinned') == 'fixed':
                reply = QMessageBox.question(
                    self, "Replace Fixed Support?",
                    f"The {side} end currently has a Fixed Support.\n\n"
                    f"Adding a Cantilever will replace the {side} Fixed Support with a pinned support. Continue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return
            length, ok2 = QInputDialog.getDouble(self, "Add Cantilever", f"Enter {side} cantilever length (m): [Must be > 0]", 2.0, 0.01, 20.0, 2)
            if ok2 and length > 0:
                self.save_history()
                if self.end_supports.get(key, 'pinned') == 'fixed':
                    self.end_supports[key] = 'pinned'
                self.cantilevers[key] = abs(length)
                self.update_cantilever_button_state()
                self.update_fixed_support_button_state()
                self.run_vba_analysis_engine()
                self.update_ui()
            elif ok2:
                QMessageBox.warning(self, "Invalid Length", "Cantilever length must be greater than zero.")

    def delete_selected_item(self):
        curr_row = self.table.currentRow()
        if curr_row < 0 or curr_row >= len(self.row_mapping):
            QMessageBox.warning(self, "Warning", "Please select an item row from the table to delete.")
            return
        item_info = self.row_mapping[curr_row]
        if item_info['type'] == 'read_only_total':
            QMessageBox.information(self, "Info", "Total Beam Length row is calculated automatically and cannot be deleted.")
            return
        self.save_history()
        if item_info['type'] == 'left_cantilever':
            self.cantilevers['left'] = 0.0
        elif item_info['type'] == 'right_cantilever':
            self.cantilevers['right'] = 0.0
        elif item_info['type'] == 'left_fixed':
            self.end_supports['left'] = 'pinned'
        elif item_info['type'] == 'right_fixed':
            self.end_supports['right'] = 'pinned'
        elif item_info['type'] == 'span' and len(self.spans) > item_info['index']:
            self.spans.pop(item_info['index'])
        elif item_info['type'] == 'load' and len(self.loads) > item_info['index']:
            self.loads.pop(item_info['index'])
        self.validate_loads_bounds()
        self.update_cantilever_button_state()
        self.update_fixed_support_button_state()
        self.run_vba_analysis_engine()
        self.update_ui()

    def validate_loads_bounds(self):
        total_len = float(self.cantilevers['left']) + sum(self.spans) + float(self.cantilevers['right'])
        if total_len <= 0:
            self.loads.clear()
            return
        valid_loads = []
        for load in self.loads:
            if load['type'] == 'point':
                load['x'] = abs(float(load['x']))
                if load['x'] > total_len:
                    load['x'] = total_len
                valid_loads.append(load)
            elif load['type'] == 'dist':
                load['x1'] = abs(float(load['x1']))
                load['x2'] = abs(float(load['x2']))
                if load['x1'] > total_len:
                    load['x1'] = total_len
                if load['x2'] > total_len:
                    load['x2'] = total_len
                if load['x2'] < load['x1']:
                    load['x1'], load['x2'] = load['x2'], load['x1']
                if load['x2'] > load['x1']:
                    valid_loads.append(load)
        self.loads = valid_loads

    def on_table_item_changed(self, item):
        row, col = item.row(), item.column()
        if row < 0 or row >= len(self.row_mapping) or self.row_mapping[row]['type'] == 'read_only_total':
            return
        text_val = item.text().strip()
        try:
            info = self.row_mapping[row]
            if info['type'] == 'load' and col == 0:
                load_ref = self.loads[info['index']]
                upper = text_val.upper()
                if '[L]' in upper or upper in ('L', 'LIVE'):
                    load_ref['category'] = 'L'
                elif '[D]' in upper or upper in ('D', 'DEAD'):
                    load_ref['category'] = 'D'
                else:
                    raise ValueError("Use D (Dead) or L (Live) for load category")
                self.run_vba_analysis_engine()
                self.update_ui()
                return

            match = re.search(r'[-+]?\d*\.?\d+', text_val)
            if not match:
                raise ValueError("No numeric value found")
            raw = float(match.group())
            mag = abs(raw)
            if info['type'] in ['left_cantilever', 'right_cantilever', 'span'] and mag <= 0:
                raise ValueError("Length must be positive")
            if info['type'] == 'left_cantilever' and col == 1:
                self.cantilevers['left'] = mag
            elif info['type'] == 'right_cantilever' and col == 1:
                self.cantilevers['right'] = mag
            elif info['type'] == 'span' and col == 1:
                self.spans[info['index']] = mag
            elif info['type'] == 'load':
                load_ref = self.loads[info['index']]
                if load_ref['type'] == 'point':
                    if col == 1:
                        load_ref['x'] = mag
                        pid = load_ref.get('pair_id')
                        if pid is not None:
                            for other in self.loads:
                                if other is not load_ref and other.get('type') == 'point' and other.get('pair_id') == pid:
                                    other['x'] = mag
                    elif col == 2:
                        load_ref['val'] = raw
                elif load_ref['type'] == 'dist':
                    if col == 1:
                        parts = re.findall(r'[-+]?\d*\.?\d+', text_val)
                        if len(parts) >= 2:
                            new_x1, new_x2 = abs(float(parts[0])), abs(float(parts[1]))
                            if new_x2 < new_x1:
                                new_x1, new_x2 = new_x2, new_x1
                            if new_x2 <= new_x1:
                                raise ValueError("End must be greater than start")
                            load_ref['x1'], load_ref['x2'] = new_x1, new_x2
                        else:
                            raise ValueError("Need two numbers: start, end")
                    elif col == 2:
                        load_ref['val'] = raw
            self.validate_loads_bounds()
            self.run_vba_analysis_engine()
            self.update_ui()
        except Exception as e:
            QMessageBox.warning(self, "Invalid Input", f"Could not parse '{text_val}':\n{str(e)}\n\nPlease enter a valid number.")
            self.update_ui()

    def _persist_recent_files(self):
        try:
            self._recent_qsettings.setValue("recent_files", list(self.recent_files))
            self._recent_qsettings.sync()
        except Exception:
            pass

    def add_to_recent_files(self, file_path):
        norm = os.path.normpath(file_path)
        self.recent_files = [p for p in self.recent_files if os.path.normpath(p).lower() != norm.lower()]
        self.recent_files.insert(0, norm)
        self.recent_files = self.recent_files[:6]
        self._persist_recent_files()
        self.update_recent_files_menu()

    def clear_recent_files(self):
        self.recent_files.clear()
        self._persist_recent_files()
        self.update_recent_files_menu()

    def update_recent_files_menu(self):
        if not hasattr(self, 'recent_files_menu') or self.recent_files_menu is None:
            return
        self.recent_files_menu.clear()
        if not self.recent_files:
            empty_act = QAction("(No Recent Files)", self)
            empty_act.setEnabled(False)
            self.recent_files_menu.addAction(empty_act)
        else:
            for idx, fpath in enumerate(self.recent_files, 1):
                label = f"{idx}. {os.path.basename(fpath)}  ({fpath})"
                act = QAction(label, self)
                act.triggered.connect(lambda _chk=False, p=fpath: self.open_recent_file(p))
                self.recent_files_menu.addAction(act)
        self.recent_files_menu.addSeparator()
        clr_act = QAction("Clear Recent Files", self)
        clr_act.setEnabled(bool(self.recent_files))
        clr_act.triggered.connect(self.clear_recent_files)
        self.recent_files_menu.addAction(clr_act)

    def open_recent_file(self, file_path):
        if not os.path.isfile(file_path):
            QMessageBox.warning(
                self, "File Not Found",
                f"The file no longer exists on disk and will be removed from Recent Files:\n{file_path}"
            )
            norm = os.path.normpath(file_path).lower()
            self.recent_files = [p for p in self.recent_files if os.path.normpath(p).lower() != norm]
            self._persist_recent_files()
            self.update_recent_files_menu()
            return
        self._load_project_file(file_path)

    def _load_project_file(self, file_name):
        try:
            with open(file_name, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.save_history()
                self.spans = data.get('spans', [])
                self.cantilevers = data.get('cantilevers', {'left': 0.0, 'right': 0.0})
                loaded_es = data.get('end_supports', {'left': 'pinned', 'right': 'pinned'})
                self.end_supports = {
                    'left': loaded_es.get('left', 'pinned') if self.cantilevers.get('left', 0.0) == 0 else 'pinned',
                    'right': loaded_es.get('right', 'pinned') if self.cantilevers.get('right', 0.0) == 0 else 'pinned'
                }
                self.loads = data.get('loads', [])
                loaded_ls = data.get('load_settings', {})
                self.load_settings = {
                    'mode': loaded_ls.get('mode', 'factored'),
                    'gamma_D': float(loaded_ls.get('gamma_D', 1.4)),
                    'gamma_L': float(loaded_ls.get('gamma_L', 1.7)),
                    'envelope_enabled': bool(loaded_ls.get('envelope_enabled', False)) if loaded_ls.get('mode', 'factored') == 'service' else False,
                    'envelope_display_mode': loaded_ls.get('envelope_display_mode', 'max_only'),
                }
                if 'section_properties' in data:
                    sp = data['section_properties']
                    sp.setdefault('E', 4700 * np.sqrt(sp.get('fc', 20)))
                    sp.setdefault('I', sp.get('B', 0.2) * (sp.get('H', 0.4) ** 3) / 12.0)
                    sp.setdefault('A', sp.get('B', 0.2) * sp.get('H', 0.4))
                    self.section_properties = sp
                self.current_file_path = file_name
                self.default_save_dir = os.path.dirname(file_name)
                self.persist_save_dir()
                self.add_to_recent_files(file_name)
                self.update_cantilever_button_state()
                self.update_fixed_support_button_state()
                self.run_vba_analysis_engine()
                self.update_ui()
                self.update_title()
                QMessageBox.information(self, "Success", f"Project loaded successfully from {file_name}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load file:\n{str(e)}")

    def file_open(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Open Project", self.default_save_dir, "Xpert Files (*.xpt);;All Files (*)")
        if file_name:
            self._load_project_file(file_name)

    def file_save(self):
        if not self.current_file_path:
            self.file_save_as()
        else:
            self.save_to_file(self.current_file_path)

    def file_save_as(self):
        file_name, _ = QFileDialog.getSaveFileName(self, "Save Project As", os.path.join(self.default_save_dir, "project.xpt"), "Xpert Files (*.xpt);;All Files (*)")
        if file_name:
            if not file_name.endswith('.xpt'):
                file_name += '.xpt'
            self.current_file_path = file_name
            self.default_save_dir = os.path.dirname(file_name)
            self.persist_save_dir()
            self.save_to_file(file_name)

    def save_to_file(self, file_name):
        try:
            data = {
                'spans': self.spans,
                'cantilevers': self.cantilevers,
                'end_supports': self.end_supports,
                'loads': self.loads,
                'load_settings': self.load_settings,
                'section_properties': self.section_properties
            }
            with open(file_name, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)
            self.add_to_recent_files(file_name)
            self.update_title()
            QMessageBox.information(self, "Success", f"Project saved successfully to:\n{file_name}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save file:\n{str(e)}")

    def file_print(self):
        opts = PrintOptionsDialog(self)
        if opts.exec() != QDialog.DialogCode.Accepted:
            return
        self._bw_print = opts.is_black_white()
        self._print_orientation = opts.orientation()
        self.persist_print_prefs()

        try:
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        except Exception:
            printer = QPrinter()
        try:
            printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        except Exception:
            pass
        try:
            printer.setPageOrientation(
                QPageLayout.Orientation.Landscape if self._print_orientation == 'landscape'
                else QPageLayout.Orientation.Portrait
            )
        except Exception:
            pass
        try:
            printer.setColorMode(QPrinter.ColorMode.GrayScale if self._bw_print else QPrinter.ColorMode.Color)
        except Exception:
            pass

        preview_dialog = QPrintPreviewDialog(printer, self)
        preview_dialog.setWindowTitle("Xpert Beam Analysis - Print Preview & Options")
        preview_dialog.resize(1100, 780)
        preview_dialog.paintRequested.connect(self.render_print_page)
        preview_dialog.exec()

    def render_print_page(self, printer):
        try:
            fig = self.canvas.figure
            buf = io.BytesIO()
            fig.savefig(buf, format='png', dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
            buf.seek(0)
            img_bytes = buf.read()
            if not img_bytes:
                return
            if getattr(self, '_bw_print', False):
                try:
                    from PIL import Image, ImageOps
                    _tmp = io.BytesIO(img_bytes)
                    _im = Image.open(_tmp).convert('L')
                    _im = ImageOps.autocontrast(_im, cutoff=2)
                    _out = io.BytesIO()
                    _im.save(_out, format='PNG')
                    img_bytes = _out.getvalue()
                except Exception:
                    pass
            pixmap = QPixmap()
            if not pixmap.loadFromData(img_bytes):
                return
            if pixmap.isNull() or pixmap.width() <= 0 or pixmap.height() <= 0:
                return
            painter = QPainter(printer)
            if not painter.isActive():
                return
            page_rect = painter.viewport()
            px, py = int(page_rect.x()), int(page_rect.y())
            pw, ph = int(page_rect.width()), int(page_rect.height())
            if pw <= 0 or ph <= 0:
                painter.end()
                return
            header_height = max(1, int(ph * 0.06))
            painter.setFont(QFont("Arial", 12, QFont.Weight.Bold))
            painter.setPen(QColor("#003366"))
            painter.drawText(
                px, py, pw, header_height,
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
                f"{APP_NAME} - Structural Analysis Report"
            )
            img_x, img_y = px, py + header_height
            img_w, img_h = pw, ph - header_height
            if img_w <= 0 or img_h <= 0:
                painter.end()
                return
            target = QSize(img_w, img_h)
            size = pixmap.size()
            size.scale(target, Qt.AspectRatioMode.KeepAspectRatio)
            sw = max(1, int(size.width()))
            sh = max(1, int(size.height()))
            off_x = img_x + (img_w - sw) // 2
            painter.setViewport(int(off_x), int(img_y), sw, sh)
            painter.setWindow(pixmap.rect())
            painter.drawPixmap(0, 0, pixmap)
            painter.end()
        except Exception as e:
            try:
                QMessageBox.critical(self, "Print Error", f"Printing could not be completed:\n{str(e)}")
            except Exception:
                pass

    def show_detailed_calculation_report(self):
        if not self.analysis_results.get('solved', False):
            QMessageBox.warning(self, "Analysis Required", "Please add spans and loads first to solve the beam.")
            return
        report_text = generate_calculation_report(
            self.spans, self.loads, self.cantilevers,
            self.end_supports, self.section_properties,
            self.analysis_results, self.load_settings
        )
        DetailedCalculationReportDialog(report_text, self).exec()

    def add_span_dialog(self):
        length, ok = QInputDialog.getDouble(self, "Add Span", "Enter span length (m): [Must be > 0]", 5.0, 0.1, 50.0, 2)
        if ok and length > 0:
            self.save_history()
            self.spans.append(abs(length))
            self.run_vba_analysis_engine()
            self.update_ui()
        elif ok:
            QMessageBox.warning(self, "Invalid Length", "Span length must be greater than zero.")

    def _ask_load_category(self):
        if self.load_settings.get('mode', 'factored') != 'service':
            return 'D'
        choice, ok = QInputDialog.getItem(
            self, "Load Category", "Select service load category:",
            ["Dead (D)", "Live (L)"], 0, False
        )
        if not ok or not choice:
            return None
        return 'L' if choice.startswith("Live") else 'D'

    def on_support_clicked(self, support_idx, x_pos):
        if not self.analysis_results.get('solved', False):
            return
        NS = len(self.spans)
        c_left = float(self.cantilevers.get('left', 0.0))
        c_right = float(self.cantilevers.get('right', 0.0))
        if support_idx == 1 and self.end_supports.get('left', 'pinned') == 'fixed' and c_left == 0:
            sup_type = "Fixed Support"
        elif support_idx == NS + 1 and self.end_supports.get('right', 'pinned') == 'fixed' and c_right == 0:
            sup_type = "Fixed Support"
        else:
            sup_type = "Pinned / Roller Support"
        breakdown = self.analysis_results.get('reactions_breakdown', {}).get(support_idx, {})
        is_env = bool(self.analysis_results.get('is_envelope', False))
        SupportReactionDialog(
            support_idx, x_pos, sup_type, breakdown,
            self.load_settings, is_envelope=is_env, parent=self
        ).exec()

    def add_point_load_dialog(self):
        if not self.spans:
            QMessageBox.warning(self, "Warning", "Please add at least one span before adding loads.")
            return
        total_len = self.cantilevers['left'] + sum(self.spans) + self.cantilevers['right']
        is_service = (self.load_settings.get('mode', 'factored') == 'service')
        dlg = PointLoadDialog(total_len, is_service=is_service, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            vals = dlg.get_values()
            x = abs(vals['x'])
            self.save_history()
            if is_service:
                has_d = abs(vals['p_d']) > 1e-9
                has_l = abs(vals['p_l']) > 1e-9
                pid = str(uuid.uuid4())[:8] if (has_d and has_l) else None
                if has_d:
                    item_d = {'type': 'point', 'x': x, 'val': vals['p_d'], 'category': 'D'}
                    if pid is not None:
                        item_d['pair_id'] = pid
                    self.loads.append(item_d)
                if has_l:
                    item_l = {'type': 'point', 'x': x, 'val': vals['p_l'], 'category': 'L'}
                    if pid is not None:
                        item_l['pair_id'] = pid
                    self.loads.append(item_l)
            else:
                self.loads.append({'type': 'point', 'x': x, 'val': vals['p_u']})
            self.run_vba_analysis_engine()
            self.update_ui()

    def add_dist_load_dialog(self):
        if not self.spans:
            QMessageBox.warning(self, "Warning", "Please add at least one span before adding loads.")
            return
        total_len = self.cantilevers['left'] + sum(self.spans) + self.cantilevers['right']
        cat = self._ask_load_category()
        if cat is None:
            return
        x1, ok1 = QInputDialog.getDouble(self, "Distributed Load", "Start position (m):", 0, 0, total_len, 2)
        if ok1:
            x2, ok2 = QInputDialog.getDouble(self, "Distributed Load", "End position (m):", total_len, x1, total_len, 2)
            if ok2:
                if x2 <= x1:
                    QMessageBox.warning(self, "Invalid Range", "End position must be greater than start position.")
                    return
                val, ok3 = QInputDialog.getDouble(self, "Distributed Load", "Load intensity (kN/m) [Use negative for upward]:", 20.0, -5000.0, 5000.0, 2)
                if ok3:
                    self.save_history()
                    load_item = {'type': 'dist', 'x1': abs(x1), 'x2': abs(x2), 'val': val}
                    if self.load_settings.get('mode') == 'service':
                        load_item['category'] = cat
                    self.loads.append(load_item)
                    self.run_vba_analysis_engine()
                    self.update_ui()

    def clear_all(self):
        self.save_history()
        self.spans.clear()
        self.cantilevers = {'left': 0.0, 'right': 0.0}
        self.end_supports = {'left': 'pinned', 'right': 'pinned'}
        self.loads.clear()
        self.analysis_results = {
            'solved': False, 'reactions': {},
            'x_shear_full': [], 'v_shear_full': [],
            'x_moment_full': [], 'm_moment_full': [], 'Mus': []
        }
        self.update_cantilever_button_state()
        self.update_fixed_support_button_state()
        self.update_ui()

    def run_vba_analysis_engine(self):
        try:
            self.analysis_results = solve_continuous_beam(
                self.spans, self.loads, self.cantilevers,
                self.end_supports, self.load_settings
            )
        except Exception as e:
            error_details = traceback.format_exc()
            print(f"Analysis Engine Error:\n{error_details}")
            QMessageBox.critical(self, "Analysis Error", f"Failed to analyze the beam structure.\n\nError Details:\n{str(e)}\n\nPlease check your input values.")
            self.analysis_results = {
                'solved': False, 'reactions': {},
                'x_shear_full': [], 'v_shear_full': [],
                'x_moment_full': [], 'm_moment_full': [], 'Mus': []
            }

    def update_ui(self):
        if self.table.state() == QTableWidget.State.EditingState:
            self.table.clearFocus()
        current_row = self.table.currentRow()
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        self.row_mapping.clear()
        total_beam_length = float(self.cantilevers['left']) + sum(self.spans) + float(self.cantilevers['right'])
        soft_light_blue = QColor("#eef6ff")
        is_service = (self.load_settings.get('mode', 'factored') == 'service')

        def add_row(type_str, col0, col1, col2, index=None, editable_cols=()):
            row = self.table.rowCount()
            self.table.insertRow(row)
            items = [QTableWidgetItem(col0), QTableWidgetItem(col1), QTableWidgetItem(col2)]
            for c_idx, itm in enumerate(items):
                if c_idx not in editable_cols:
                    itm.setFlags(itm.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row, c_idx, itm)
            mapping = {'type': type_str}
            if index is not None:
                mapping['index'] = index
            self.row_mapping.append(mapping)
            return row

        add_row('read_only_total', "Total Beam Length", f"{total_beam_length:.2f} m", "(Cumulative Total)", editable_cols=())
        for col in range(3):
            self.table.item(self.table.rowCount() - 1, col).setBackground(soft_light_blue)

        if self.cantilevers['left'] > 0:
            add_row('left_cantilever', "Left Cantilever", f"{self.cantilevers['left']} m", "-", editable_cols=(1,))
        elif self.end_supports.get('left', 'pinned') == 'fixed':
            add_row('left_fixed', "Left Fixed Support", "x = 0.00 m", "Fixed (θ=0)", editable_cols=())
        for i, L_val in enumerate(self.spans):
            add_row('span', f"Span {i+1}", f"{L_val} m", "-", i, editable_cols=(1,))
        if self.cantilevers['right'] > 0:
            add_row('right_cantilever', "Right Cantilever", f"{self.cantilevers['right']} m", "-", editable_cols=(1,))
        elif self.end_supports.get('right', 'pinned') == 'fixed':
            add_row('right_fixed', "Right Fixed Support", f"x = {total_beam_length:.2f} m", "Fixed (θ=0)", editable_cols=())

        _pt_numbers = assign_point_load_numbers(self.loads)
        load_edit_cols = (0, 1, 2) if is_service else (1, 2)
        for i, load in enumerate(self.loads):
            cat_suffix = f" [{load.get('category', 'D')}]" if is_service else ""
            if load['type'] == 'point':
                _pt_n = _pt_numbers.get(i, i + 1)
                r = add_row('load', f"P{_pt_n}{cat_suffix}", f"X = {load['x']} m", f"{load['val']} kN", i, editable_cols=load_edit_cols)
                self.table.item(r, 1).setToolTip("Edit position (m)")
                if is_service:
                    self.table.item(r, 0).setToolTip("Edit category: D (Dead) or L (Live)")
            elif load['type'] == 'dist':
                r = add_row('load', f"Distributed Load{cat_suffix}", f"From {load['x1']} to {load['x2']} m", f"{load['val']} kN/m", i, editable_cols=load_edit_cols)
                self.table.item(r, 1).setToolTip("Edit as: start, end  (e.g., 2.5, 7.0)")
                if is_service:
                    self.table.item(r, 0).setToolTip("Edit category: D (Dead) or L (Live)")

        self.table.blockSignals(False)
        if 0 <= current_row < self.table.rowCount():
            self.table.selectRow(current_row)

        _dists = [l for l in self.loads if l['type'] == 'dist']
        _parts = ["<b>Distributed Loads:</b>"]
        if _dists:
            for k, l in enumerate(_dists):
                _col = LOAD_PALETTE[k % len(LOAD_PALETTE)]
                _wv = float(l['val'])
                _cat = f" [{l.get('category', 'D')}]" if is_service else ""
                _parts.append(f'&nbsp;&nbsp;<span style="background-color:{_col};">&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;</span>&nbsp; w{k+1}{_cat} = {_wv:.2f} kN/m')
        else:
            _parts.append("&nbsp;&nbsp;—   (no distributed loads)")
        self.lbl_loads_summary.setText("<br>".join(_parts))

        self.canvas.draw_results(self.spans, self.loads, self.cantilevers, self.analysis_results, self.end_supports, self.load_settings)


if __name__ == "__main__":
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    light_palette = QPalette()
    light_palette.setColor(QPalette.ColorRole.Window, QColor("#f5f6f8"))
    light_palette.setColor(QPalette.ColorRole.WindowText, QColor("#1a1a1a"))
    light_palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
    light_palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#f0f3f7"))
    light_palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#ffffff"))
    light_palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#1a1a1a"))
    light_palette.setColor(QPalette.ColorRole.Text, QColor("#1a1a1a"))
    light_palette.setColor(QPalette.ColorRole.Button, QColor("#eef1f5"))
    light_palette.setColor(QPalette.ColorRole.ButtonText, QColor("#1a1a1a"))
    light_palette.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
    light_palette.setColor(QPalette.ColorRole.Highlight, QColor("#003366"))
    light_palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    app.setPalette(light_palette)
    app.setStyleSheet("QToolTip { color: #1a1a1a; background-color: #ffffff; border: 1px solid #cccccc; }")
    app.setFont(QFont("Segoe UI", 10))
    window = StructuralAppUI()
    window.show()
    sys.exit(app.exec())
