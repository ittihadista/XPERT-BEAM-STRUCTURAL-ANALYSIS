import copy
import os
import numpy as np
from PyQt6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFormLayout, QComboBox, QColorDialog, QCheckBox, QLineEdit, QTextEdit,
    QFileDialog, QMessageBox, QGroupBox, QRadioButton, QDoubleSpinBox
)
from PyQt6.QtGui import QPainter, QGuiApplication, QColor, QFont, QIcon, QPixmap, QPen, QPolygon
from PyQt6.QtCore import Qt, QPoint, QByteArray

from engine import APP_NAME, APP_VERSION, APP_TAG, resource_path


def get_professional_icon(icon_type, color="#003366"):
    svgs = {
        "new": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="12" y1="18" x2="12" y2="12"/><line x1="9" y1="15" x2="15" y2="15"/></svg>',
        "open": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>',
        "save": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>',
        "save_as": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/><path d="M15.5 16.5l3-3 2 2-3 3h-2z"/></svg>',
        "span": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="10" x2="21" y2="10" stroke-width="2.5"/><polygon points="5,10 8,10 6.5,14" fill="{color}" opacity="0.4"/><polygon points="16,10 19,10 17.5,14" fill="{color}" opacity="0.4"/><line x1="5" y1="14" x2="8" y2="14"/><line x1="16" y1="14" x2="19" y2="14"/></svg>',
        "cantilever": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="12" x2="20" y2="12"/><rect x="2" y="8" width="3" height="8" fill="{color}" opacity="0.3"/><line x1="2" y1="8" x2="2" y2="16"/><line x1="5" y1="8" x2="5" y2="16"/><line x1="2" y1="10" x2="5" y2="10"/><line x1="2" y1="12" x2="5" y2="12"/><line x1="2" y1="14" x2="5" y2="14"/></svg>',
        "fixed_support": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="8" y1="4" x2="8" y2="20" stroke-width="2.8"/><line x1="8" y1="12" x2="20" y2="12" stroke-width="2.4"/><line x1="4" y1="6" x2="8" y2="4"/><line x1="4" y1="10" x2="8" y2="8"/><line x1="4" y1="14" x2="8" y2="12"/><line x1="4" y1="18" x2="8" y2="16"/><line x1="4" y1="22" x2="8" y2="20"/></svg>',
        "remove_fixed_support": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="8" y1="4" x2="8" y2="20" stroke-width="2.8"/><line x1="8" y1="12" x2="17" y2="12" stroke-width="2.4"/><line x1="4" y1="6" x2="8" y2="4"/><line x1="4" y1="10" x2="8" y2="8"/><line x1="4" y1="14" x2="8" y2="12"/><line x1="4" y1="18" x2="8" y2="16"/><line x1="4" y1="22" x2="8" y2="20"/><line x1="15" y1="15" x2="21" y2="21" stroke="#d32f2f" stroke-width="2.6"/><line x1="21" y1="15" x2="15" y2="21" stroke="#d32f2f" stroke-width="2.6"/></svg>',
        "point_load": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v14"/><path d="M8 14l4 6 4-6"/></svg>',
        "dist_load": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="6" x2="21" y2="6"/><line x1="5" y1="6" x2="5" y2="14"/><path d="M3 14l2-2 2 2"/><line x1="9" y1="6" x2="9" y2="14"/><path d="M7 14l2-2 2 2"/><line x1="13" y1="6" x2="13" y2="14"/><path d="M11 14l2-2 2 2"/><line x1="17" y1="6" x2="17" y2="14"/><path d="M15 14l2-2 2 2"/></svg>',
        "properties": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="4" width="12" height="16" fill="{color}" opacity="0.2"/><rect x="6" y="4" width="12" height="16"/><line x1="3" y1="4" x2="3" y2="20"/><line x1="21" y1="4" x2="21" y2="20"/><line x1="3" y1="4" x2="6" y2="4"/><line x1="3" y1="20" x2="6" y2="20"/><line x1="18" y1="4" x2="21" y2="4"/><line x1="18" y1="20" x2="21" y2="20"/></svg>',
        "clear": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#d9534f" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14H6L5 6"/></svg>',
        "report": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>',
        "print": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>',
        "undo": f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#555555" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7v6h6"/><path d="M21 17a9 9 0 0 0-9-9 9 9 0 0 0-6 2.3L3 13"/></svg>'
    }
    svg_str = svgs.get(icon_type, svgs["span"])
    pixmap = QPixmap()
    pixmap.loadFromData(QByteArray(svg_str.encode('utf-8')), "SVG")
    if pixmap.isNull():
        return QIcon()
    return QIcon(pixmap.scaled(22, 22, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))


def create_structural_icon():
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor("#003366"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(2, 2, 60, 60, 12, 12)
    painter.setPen(QPen(QColor("#ffffff"), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(10, 32, 54, 32)
    painter.setBrush(QColor("#4da6ff"))
    painter.setPen(QPen(QColor("#ffffff"), 1.5))
    painter.drawPolygon(QPolygon([QPoint(16, 34), QPoint(11, 44), QPoint(21, 44)]))
    painter.drawPolygon(QPolygon([QPoint(48, 34), QPoint(43, 44), QPoint(53, 44)]))
    painter.setPen(QPen(QColor("#ff4d4d"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(32, 12, 32, 28)
    painter.drawLine(27, 22, 32, 28)
    painter.drawLine(37, 22, 32, 28)
    painter.end()
    return QIcon(pixmap)


def center_on_primary_screen(widget):
    try:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        w, h = int(widget.width()), int(widget.height())
        if w <= 0 or h <= 0:
            hint = widget.sizeHint()
            w, h = max(1, int(hint.width())), max(1, int(hint.height()))
        x = geo.x() + (geo.width() - w) // 2
        y = geo.y() + (geo.height() - h) // 2
        widget.move(max(geo.x(), x), max(geo.y(), y))
    except Exception:
        pass


class DisplaySettingsDialog(QDialog):
    def __init__(self, current_settings, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} - Display & Graphics Preferences")
        self.setGeometry(200, 200, 620, 460)
        self.settings = copy.deepcopy(current_settings)
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        def create_style_row(target):
            h_layout = QHBoxLayout()
            btn = QPushButton("Choose Color...")
            color = QColor(self.settings.get(f'{target}_color', "#1f77b4"))
            setattr(self, f'{target}_color_btn', btn)
            setattr(self, f'{target}_color', color)
            self.update_btn_color(btn, color)
            btn.clicked.connect(lambda: self.pick_color(target))
            hatch_cb = QCheckBox("Enable Hatch")
            hatch_cb.setChecked(self.settings.get(f'{target}_hatch_enabled', True))
            setattr(self, f'{target}_hatch_cb', hatch_cb)
            hatch_combo = QComboBox()
            hatch_combo.addItems([
                "Coarse (0.30 m)",
                "Medium (0.15 m)",
                "Fine (0.075 m)",
                "Extra Fine (0.04 m)"
            ])
            hatch_combo.setCurrentText(self.settings.get(f'{target}_hatch_style', "Medium (0.15 m)"))
            setattr(self, f'{target}_hatch_combo', hatch_combo)
            h_layout.addWidget(btn)
            h_layout.addWidget(hatch_cb)
            h_layout.addWidget(hatch_combo)
            return h_layout

        form_layout.addRow(QLabel("Shear Force Diagram (SFD):"), create_style_row('sfd'))
        form_layout.addRow(QLabel("Bending Moment Diagram (BMD):"), create_style_row('bmd'))
        load_layout = QHBoxLayout()
        self.load_color_btn = QPushButton("Choose Color...")
        self.load_color = QColor(self.settings.get('pos_load_color', "#1b5e20"))
        self.update_btn_color(self.load_color_btn, self.load_color)
        self.load_color_btn.clicked.connect(lambda: self.pick_color('load'))
        self.load_hatch_cb = QCheckBox("Enable Fill/Hatch")
        self.load_hatch_cb.setChecked(self.settings.get('pos_load_hatch_enabled', True))
        self.load_hatch_combo = QComboBox()
        self.load_hatch_combo.addItems([
            "None (solid fill)",
            "Vertical ( | )",
            "Horizontal ( - )",
            "Plus ( + )",
            "Cross ( x )",
            "Dots ( . )",
            "Circles ( o )"
        ])
        _pat_to_text = {
            None: "None (solid fill)", '|': "Vertical ( | )", '-': "Horizontal ( - )",
            '+': "Plus ( + )", 'x': "Cross ( x )", '.': "Dots ( . )", 'o': "Circles ( o )"
        }
        self.load_hatch_combo.setCurrentText(_pat_to_text.get(self.settings.get('load_hatch_pattern', '|'), "Vertical ( | )"))
        load_layout.addWidget(self.load_color_btn)
        load_layout.addWidget(self.load_hatch_cb)
        load_layout.addWidget(self.load_hatch_combo)
        form_layout.addRow(QLabel("Loads Style / Hatch:"), load_layout)
        layout.addLayout(form_layout)
        layout.addSpacing(15)
        btn_layout = QHBoxLayout()
        btn_reset = QPushButton("↺ Reset to Defaults")
        btn_reset.setStyleSheet("background-color: #d9534f; color: white; font-weight: bold; padding: 6px;")
        btn_reset.clicked.connect(self.reset_to_defaults)
        btn_save = QPushButton("Apply & Save")
        btn_save.setStyleSheet("background-color: #003366; color: white; font-weight: bold; padding: 6px;")
        btn_save.clicked.connect(self.accept_settings)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_reset)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)
        center_on_primary_screen(self)

    def reset_to_defaults(self):
        self.sfd_color = QColor("#1f77b4"); self.update_btn_color(self.sfd_color_btn, self.sfd_color)
        self.sfd_hatch_cb.setChecked(True); self.sfd_hatch_combo.setCurrentText("Medium (0.15 m)")
        self.bmd_color = QColor("#d62728"); self.update_btn_color(self.bmd_color_btn, self.bmd_color)
        self.bmd_hatch_cb.setChecked(True); self.bmd_hatch_combo.setCurrentText("Medium (0.15 m)")
        self.load_color = QColor("#1b5e20"); self.update_btn_color(self.load_color_btn, self.load_color)
        self.load_hatch_cb.setChecked(True); self.load_hatch_combo.setCurrentText("Vertical ( | )")

    def pick_color(self, target):
        curr = getattr(self, f'{target}_color')
        color = QColorDialog.getColor(curr, self, f"Select {target.upper()} Color")
        if color.isValid():
            setattr(self, f'{target}_color', color)
            self.update_btn_color(getattr(self, f'{target}_color_btn'), color)

    def update_btn_color(self, btn, color):
        lum = 0.299 * color.red() + 0.587 * color.green() + 0.114 * color.blue()
        text_col = "white" if lum < 128 else "black"
        btn.setStyleSheet(f"background-color: {color.name()}; color: {text_col}; font-weight: bold; padding: 5px;")

    def accept_settings(self):
        spacing_map = {
            "Coarse (0.30 m)": 0.30,
            "Medium (0.15 m)": 0.15,
            "Fine (0.075 m)": 0.075,
            "Extra Fine (0.04 m)": 0.04
        }
        self.settings['sfd_color'] = self.sfd_color.name()
        self.settings['sfd_hatch_enabled'] = self.sfd_hatch_cb.isChecked()
        self.settings['sfd_hatch_style'] = self.sfd_hatch_combo.currentText()
        self.settings['sfd_hatch_spacing'] = spacing_map.get(self.sfd_hatch_combo.currentText(), 0.15)
        self.settings['bmd_color'] = self.bmd_color.name()
        self.settings['bmd_hatch_enabled'] = self.bmd_hatch_cb.isChecked()
        self.settings['bmd_hatch_style'] = self.bmd_hatch_combo.currentText()
        self.settings['bmd_hatch_spacing'] = spacing_map.get(self.bmd_hatch_combo.currentText(), 0.15)
        self.settings['pos_load_color'] = self.load_color.name()
        self.settings['pos_load_hatch_enabled'] = self.load_hatch_cb.isChecked()
        _text_to_pat = {
            "None (solid fill)": None, "Vertical ( | )": '|', "Horizontal ( - )": '-',
            "Plus ( + )": '+', "Cross ( x )": 'x', "Dots ( . )": '.', "Circles ( o )": 'o'
        }
        self.settings['load_hatch_pattern'] = _text_to_pat.get(self.load_hatch_combo.currentText(), '|')
        self.accept()

    def get_settings(self):
        return self.settings


class PropertiesDialog(QDialog):
    def __init__(self, current_properties, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} - Section Properties")
        self.setGeometry(250, 250, 480, 420)
        self.properties = copy.deepcopy(current_properties)
        layout = QVBoxLayout(self)

        title = QLabel("Beam Cross-Section & Material Properties")
        title.setStyleSheet("font-weight: bold; font-size: 13px; color: #003366;")
        layout.addWidget(title)
        layout.addSpacing(10)

        form_layout = QFormLayout()
        self.b_input = QLineEdit(str(self.properties.get('B', 0.2)))
        self.h_input = QLineEdit(str(self.properties.get('H', 0.4)))
        self.fc_input = QLineEdit(str(self.properties.get('fc', 20)))
        self.fy_input = QLineEdit(str(self.properties.get('fy', 350)))

        for inp in [self.b_input, self.h_input, self.fc_input, self.fy_input]:
            inp.setStyleSheet("padding: 4px; font-size: 11pt;")

        form_layout.addRow("Section Width B (m):", self.b_input)
        form_layout.addRow("Section Height H (m):", self.h_input)
        form_layout.addRow("Concrete Strength fc' (MPa):", self.fc_input)
        form_layout.addRow("Steel Yield Strength Fy (MPa):", self.fy_input)

        layout.addLayout(form_layout)
        layout.addSpacing(15)

        calc_group = QGroupBox("Auto-Calculated Engineering Parameters:")
        calc_group.setStyleSheet("QGroupBox { font-weight: bold; color: #003366; }")
        calc_layout = QFormLayout(calc_group)

        self.e_label = QLabel()
        self.i_label = QLabel()
        self.a_label = QLabel()
        for lbl in [self.e_label, self.i_label, self.a_label]:
            lbl.setStyleSheet("color: #2e7d32; font-weight: bold; font-size: 10pt;")

        calc_layout.addRow("Elastic Modulus E (MPa) [4700√fc']:", self.e_label)
        calc_layout.addRow("Moment of Inertia I (m⁴) [BH³/12]:", self.i_label)
        calc_layout.addRow("Cross-Section Area A (m²) [BH]:", self.a_label)
        layout.addWidget(calc_group)

        self.b_input.textChanged.connect(self.update_calculated)
        self.h_input.textChanged.connect(self.update_calculated)
        self.fc_input.textChanged.connect(self.update_calculated)
        self.update_calculated()

        layout.addSpacing(15)
        btn_layout = QHBoxLayout()
        btn_ok = QPushButton("Apply & Save")
        btn_ok.setStyleSheet("background-color: #003366; color: white; font-weight: bold; padding: 6px;")
        btn_ok.clicked.connect(self.accept_properties)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_ok)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)
        center_on_primary_screen(self)

    def update_calculated(self):
        try:
            B = abs(float(self.b_input.text()))
            H = abs(float(self.h_input.text()))
            fc = abs(float(self.fc_input.text()))
            if B > 0 and H > 0 and fc > 0:
                E = 4700.0 * np.sqrt(fc)
                I = (B * (H ** 3)) / 12.0
                A = B * H
                self.e_label.setText(f"{E:.2f} MPa")
                self.i_label.setText(f"{I:.6f} m⁴")
                self.a_label.setText(f"{A:.4f} m²")
            else:
                self.e_label.setText("Invalid")
                self.i_label.setText("Invalid")
                self.a_label.setText("Invalid")
        except Exception:
            self.e_label.setText("—")
            self.i_label.setText("—")
            self.a_label.setText("—")

    def accept_properties(self):
        try:
            B = abs(float(self.b_input.text()))
            H = abs(float(self.h_input.text()))
            fc = abs(float(self.fc_input.text()))
            fy = abs(float(self.fy_input.text()))
            if B <= 0 or H <= 0 or fc <= 0 or fy <= 0:
                raise ValueError("All properties must be strictly positive numbers.")
            self.properties['B'] = B
            self.properties['H'] = H
            self.properties['fc'] = fc
            self.properties['fy'] = fy
            self.properties['E'] = 4700.0 * np.sqrt(fc)
            self.properties['I'] = (B * (H ** 3)) / 12.0
            self.properties['A'] = B * H
            self.accept()
        except Exception as e:
            QMessageBox.warning(self, "Invalid Input", f"Please check your property values:\n{str(e)}")

    def get_properties(self):
        return self.properties


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"About {APP_NAME}")
        self.setFixedSize(520, 565)
        layout = QVBoxLayout(self)

        logo_path = resource_path("app_logo.png")
        if os.path.isfile(logo_path):
            logo_pm = QPixmap(logo_path)
            if not logo_pm.isNull():
                logo_lbl = QLabel()
                logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                logo_lbl.setPixmap(
                    logo_pm.scaled(88, 88, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                )
                layout.addWidget(logo_lbl)

        title_lbl = QLabel(APP_NAME)
        title_lbl.setStyleSheet("font-size: 16pt; font-weight: bold; color: #003366;")
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        sub_lbl = QLabel("Continuous Beam Structural Analysis Engine")
        sub_lbl.setStyleSheet("font-size: 10pt; font-weight: bold; color: #555555;")
        sub_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        about_html = (
            "<div dir='rtl' style='font-size: 10pt; color: #222222; line-height: 1.45;'>"
            "<b>عن التطبيق (About):</b><br>"
            "تطبيق هندسي متكامل ومخصص لتحليل الكمرات المستمرة (Continuous Beams) باستخدام طريقة Slope Deflection.<br>"
            "يهدف التطبيق إلى تقديم تجربة تعليمية وهندسية تفاعلية تتيح للمهندس والطالب استعراض خطوات الحل اليدوي وقيم القص والعزوم."
            "</div>"
        )
        about_lbl = QLabel(about_html)
        about_lbl.setWordWrap(True)
        about_lbl.setTextFormat(Qt.TextFormat.RichText)

        meta_html = (
            f"<div style='font-size: 9.5pt; color: #1a1a1a; background-color: #f4f7fa; border: 1px solid #d8e1eb; border-radius: 6px; padding: 8px;'>"
            f"<b>Full Name:</b> {APP_NAME} &nbsp;|&nbsp; <b>Short Name:</b> XB Analysis<br>"
            f"<b>Version:</b> {APP_VERSION}<br>"
            f"<div dir='rtl' style='margin-top: 4px;'><b>الترخيص (License):</b> "
            f"<span style='color: green; font-weight: bold;'>التطبيق مجاني بالكامل 100% للاستخدام الهندسي والتعليمي.</span></div>"
            f"<div dir='rtl' style='margin-top: 4px;'><b>إعداد:</b> المهندس يوسف محمد كشلاف</div>"
            f"<b>Developed by:</b> YOUSEF MOHAMMED KESHLAF"
            f"</div>"
        )
        meta_lbl = QLabel(meta_html)
        meta_lbl.setWordWrap(True)
        meta_lbl.setTextFormat(Qt.TextFormat.RichText)

        contact_html = (
            "<div style='font-size: 9.5pt; color: #003366; background-color: #f8fafc; border: 1px solid #d8e1eb; border-radius: 6px; padding: 8px;'>"
            "<div dir='rtl'><b>بيانات التواصل (Contact Info):</b><br>"
            "للتواصل معنا لإبداء الملاحظات والمقترحات لتطوير التطبيق:</div>"
            "• <b>Address:</b> Tripoli - Libya<br>"
            '• <b>E-Mail:</b> <span style="color: #003366;">Alittihad_EC@outlook.com</span><br>'
            "• <b>Tel:</b> 00218920959914<br>"
            "• <b>WhatsApp:</b> 00218920959914<br>"
            "• <b>Facebook:</b> -"
            "</div>"
        )
        contact_lbl = QLabel(contact_html)
        contact_lbl.setWordWrap(True)
        contact_lbl.setTextFormat(Qt.TextFormat.RichText)
        contact_lbl.setOpenExternalLinks(True)

        layout.addWidget(title_lbl)
        layout.addWidget(sub_lbl)
        layout.addSpacing(6)
        layout.addWidget(about_lbl)
        layout.addSpacing(6)
        layout.addWidget(meta_lbl)
        layout.addSpacing(6)
        layout.addWidget(contact_lbl)
        layout.addStretch()

        btn_close = QPushButton("Close")
        btn_close.setStyleSheet("background-color: #003366; color: white; font-weight: bold; padding: 6px 24px;")
        btn_close.clicked.connect(self.accept)
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(btn_close)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        center_on_primary_screen(self)


class DetailedCalculationReportDialog(QDialog):
    def __init__(self, report_text, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} - Academic Slope-Deflection Calculation Report")
        self.setGeometry(100, 80, 850, 750)
        layout = QVBoxLayout(self)
        title_label = QLabel("📘 Step-by-Step Structural Analysis & Slope-Deflection Method Solution Report:")
        title_label.setStyleSheet("font-weight: bold; font-size: 14px; color: #003366;")
        layout.addWidget(title_label)
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setPlainText(report_text)
        self.text_edit.setStyleSheet("font-family: 'Consolas', 'Courier New', Monospace; font-size: 12px; background-color: #fdfdfd; line-height: 1.5;")
        layout.addWidget(self.text_edit)
        btn_layout = QHBoxLayout()
        btn_copy = QPushButton("📋 Copy Report"); btn_copy.clicked.connect(lambda: self.copy_save('copy'))
        btn_save = QPushButton("💾 Save as Text File..."); btn_save.clicked.connect(lambda: self.copy_save('save'))
        btn_close = QPushButton("Close"); btn_close.setStyleSheet("background-color: #003366; color: white; font-weight: bold; padding: 6px;"); btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(btn_copy); btn_layout.addWidget(btn_save); btn_layout.addStretch(); btn_layout.addWidget(btn_close)
        layout.addLayout(btn_layout)
        center_on_primary_screen(self)

    def copy_save(self, action):
        if action == 'copy':
            QApplication.clipboard().setText(self.text_edit.toPlainText())
            QMessageBox.information(self, "Copied", "Calculation report copied to clipboard successfully.")
        else:
            file_name, _ = QFileDialog.getSaveFileName(self, "Save Calculation Report", "Calculation_Report.txt", "Text Files (*.txt)")
            if file_name:
                try:
                    with open(file_name, 'w', encoding='utf-8') as f:
                        f.write(self.text_edit.toPlainText())
                    QMessageBox.information(self, "Saved", f"Report saved successfully to:\n{file_name}")
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"Failed to save file:\n{str(e)}")


class SettingsDialog(QDialog):
    def __init__(self, current_dir, load_settings=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} - Settings & Preferences")
        self.setGeometry(200, 200, 560, 340)
        if load_settings is None:
            load_settings = {'mode': 'factored', 'gamma_D': 1.4, 'gamma_L': 1.7, 'envelope_enabled': False}

        layout = QVBoxLayout(self)

        dir_group = QGroupBox("Project Files")
        dir_group.setStyleSheet("QGroupBox { font-weight: bold; color: #003366; }")
        dir_form = QFormLayout(dir_group)
        self.dir_input = QLineEdit(current_dir)
        self.dir_input.setReadOnly(True)
        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self.browse_directory)
        dir_layout = QHBoxLayout()
        dir_layout.addWidget(self.dir_input)
        dir_layout.addWidget(btn_browse)
        dir_form.addRow(QLabel("Default Save Directory:"), dir_layout)
        layout.addWidget(dir_group)

        load_group = QGroupBox("Load && Analysis Settings")
        load_group.setStyleSheet("QGroupBox { font-weight: bold; color: #003366; }")
        load_v = QVBoxLayout(load_group)

        mode_row = QHBoxLayout()
        self.rb_service = QRadioButton("Service Loads (Dead && Live)")
        self.rb_factored = QRadioButton("Factored Loads")
        if load_settings.get('mode', 'factored') == 'service':
            self.rb_service.setChecked(True)
        else:
            self.rb_factored.setChecked(True)
        mode_row.addWidget(self.rb_service)
        mode_row.addWidget(self.rb_factored)
        mode_row.addStretch()
        load_v.addLayout(mode_row)

        factors_form = QFormLayout()
        self.spin_gamma_d = QDoubleSpinBox()
        self.spin_gamma_d.setRange(0.1, 10.0)
        self.spin_gamma_d.setDecimals(2)
        self.spin_gamma_d.setSingleStep(0.1)
        self.spin_gamma_d.setValue(float(load_settings.get('gamma_D', 1.4)))

        self.spin_gamma_l = QDoubleSpinBox()
        self.spin_gamma_l.setRange(0.1, 10.0)
        self.spin_gamma_l.setDecimals(2)
        self.spin_gamma_l.setSingleStep(0.1)
        self.spin_gamma_l.setValue(float(load_settings.get('gamma_L', 1.7)))

        factors_form.addRow("Dead Load Factor (γD):", self.spin_gamma_d)
        factors_form.addRow("Live Load Factor (γL):", self.spin_gamma_l)
        load_v.addLayout(factors_form)

        self.chk_envelope = QCheckBox("Enable Envelope Analysis (Live Load Patterning)")
        self.chk_envelope.setChecked(bool(load_settings.get('envelope_enabled', False)))
        load_v.addWidget(self.chk_envelope)

        env_mode_row = QHBoxLayout()
        self.lbl_env_display = QLabel("Envelope Display Mode:")
        self.cmb_env_display = QComboBox()
        self.cmb_env_display.addItem("Outer Envelope Only (Max Values)", "max_only")
        self.cmb_env_display.addItem("Show All Load Cases + Envelope", "all_cases")
        cur_disp = load_settings.get('envelope_display_mode', 'max_only')
        idx_disp = self.cmb_env_display.findData(cur_disp)
        self.cmb_env_display.setCurrentIndex(idx_disp if idx_disp >= 0 else 0)
        env_mode_row.addWidget(self.lbl_env_display)
        env_mode_row.addWidget(self.cmb_env_display, 1)
        load_v.addLayout(env_mode_row)
        layout.addWidget(load_group)

        self.rb_service.toggled.connect(self._sync_load_mode_controls)
        self.rb_factored.toggled.connect(self._sync_load_mode_controls)
        self.chk_envelope.toggled.connect(self._sync_load_mode_controls)
        self._sync_load_mode_controls()

        btn_layout = QHBoxLayout()
        btn_save = QPushButton("Save Settings")
        btn_save.setStyleSheet("background-color: #003366; color: white; font-weight: bold; padding: 6px;")
        btn_save.clicked.connect(self.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)
        center_on_primary_screen(self)

    def _sync_load_mode_controls(self):
        is_service = self.rb_service.isChecked()
        self.spin_gamma_d.setEnabled(is_service)
        self.spin_gamma_l.setEnabled(is_service)
        self.chk_envelope.setEnabled(is_service)
        if not is_service:
            self.chk_envelope.setChecked(False)
            self.chk_envelope.setToolTip("Envelope analysis requires separated Dead & Live service loads.")
        else:
            self.chk_envelope.setToolTip("Analyze patterned live load combinations alongside dead loads.")
        env_active = is_service and self.chk_envelope.isChecked()
        self.lbl_env_display.setEnabled(env_active)
        self.cmb_env_display.setEnabled(env_active)

    def browse_directory(self):
        dir_path = QFileDialog.getExistingDirectory(self, "Select Default Save Directory", self.dir_input.text())
        if dir_path:
            self.dir_input.setText(dir_path)

    def get_selected_directory(self):
        return self.dir_input.text()

    def get_load_settings(self):
        is_service = self.rb_service.isChecked()
        return {
            'mode': 'service' if is_service else 'factored',
            'gamma_D': float(self.spin_gamma_d.value()),
            'gamma_L': float(self.spin_gamma_l.value()),
            'envelope_enabled': bool(self.chk_envelope.isChecked()) if is_service else False,
            'envelope_display_mode': self.cmb_env_display.currentData() or 'max_only',
        }


class PrintOptionsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} - Print Options")
        self.setGeometry(200, 200, 460, 250)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.chk_bw = QCheckBox("Print in Black & White (no color ink)")
        self.chk_bw.setChecked(bool(getattr(parent, '_bw_print', False)))
        form.addRow(self.chk_bw)
        self.cmb_orient = QComboBox()
        self.cmb_orient.addItems([
            "Landscape (wide - recommended for beam plots)",
            "Portrait"
        ])
        if getattr(parent, '_print_orientation', 'landscape') == 'portrait':
            self.cmb_orient.setCurrentIndex(1)
        form.addRow(QLabel("Page orientation:"), self.cmb_orient)
        layout.addLayout(form)
        layout.addSpacing(8)
        note = QLabel("Tip: Landscape fits the full beam + SFD + BMD width on a single page.")
        note.setWordWrap(True)
        note.setStyleSheet("font-size: 10px; color: #555555; font-style: italic;")
        layout.addWidget(note)
        layout.addStretch()
        btn_layout = QHBoxLayout()
        btn_ok = QPushButton("Open Print Preview / Print")
        btn_ok.setStyleSheet("background-color: #003366; color: white; font-weight: bold; padding: 6px;")
        btn_ok.clicked.connect(self.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_ok)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)
        center_on_primary_screen(self)

    def is_black_white(self):
        return self.chk_bw.isChecked()

    def orientation(self):
        return 'portrait' if self.cmb_orient.currentIndex() == 1 else 'landscape'


class PointLoadDialog(QDialog):
    """Unified point load input dialog supporting Service (D + L) and Factored modes."""
    def __init__(self, total_length, is_service=False, parent=None):
        super().__init__(parent)
        self.total_length = float(total_length)
        self.is_service = bool(is_service)
        self.setWindowTitle(f"{APP_NAME} - Add Point Load")
        self.setFixedSize(400, 230 if self.is_service else 190)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.spin_x = QDoubleSpinBox()
        self.spin_x.setRange(0.0, max(self.total_length, 0.01))
        self.spin_x.setDecimals(2)
        self.spin_x.setSingleStep(0.5)
        self.spin_x.setValue(round(self.total_length / 2.0, 2))
        form.addRow(f"Position X (m) [0 to {self.total_length:.2f}]:", self.spin_x)

        if self.is_service:
            self.spin_pd = QDoubleSpinBox()
            self.spin_pd.setRange(-10000.0, 10000.0)
            self.spin_pd.setDecimals(2)
            self.spin_pd.setSingleStep(5.0)
            self.spin_pd.setValue(0.0)
            form.addRow("Dead Load P_D (kN) [neg = upward]:", self.spin_pd)

            self.spin_pl = QDoubleSpinBox()
            self.spin_pl.setRange(-10000.0, 10000.0)
            self.spin_pl.setDecimals(2)
            self.spin_pl.setSingleStep(5.0)
            self.spin_pl.setValue(0.0)
            form.addRow("Live Load P_L (kN) [neg = upward]:", self.spin_pl)
        else:
            self.spin_pu = QDoubleSpinBox()
            self.spin_pu.setRange(-10000.0, 10000.0)
            self.spin_pu.setDecimals(2)
            self.spin_pu.setSingleStep(5.0)
            self.spin_pu.setValue(50.0)
            form.addRow("Factored Load P_u (kN) [neg = upward]:", self.spin_pu)

        layout.addLayout(form)
        layout.addStretch()

        btn_layout = QHBoxLayout()
        btn_ok = QPushButton("Add Point Load")
        btn_ok.setStyleSheet("background-color: #003366; color: white; font-weight: bold; padding: 6px 16px;")
        btn_ok.clicked.connect(self._on_accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_ok)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)
        center_on_primary_screen(self)

    def _on_accept(self):
        if self.is_service:
            if abs(self.spin_pd.value()) < 1e-9 and abs(self.spin_pl.value()) < 1e-9:
                QMessageBox.warning(
                    self, "Zero Load",
                    "At least one of Dead Load (P_D) or Live Load (P_L) must be non-zero."
                )
                return
        self.accept()

    def get_values(self):
        if self.is_service:
            return {
                'x': float(self.spin_x.value()),
                'p_d': float(self.spin_pd.value()),
                'p_l': float(self.spin_pl.value()),
            }
        return {
            'x': float(self.spin_x.value()),
            'p_u': float(self.spin_pu.value()),
        }


class SupportReactionDialog(QDialog):
    """Popup showing Dead / Live / Service Total / Factored reaction breakdown for a support."""
    def __init__(self, support_idx, support_x, support_type, breakdown_entry, load_settings, is_envelope=False, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Support R{support_idx} Reaction Breakdown")
        is_service = bool(load_settings and load_settings.get('mode', 'factored') == 'service')
        self.setMinimumWidth(540)

        layout = QVBoxLayout(self)
        hdr = QLabel(f"Support R{support_idx} (x = {support_x:.2f} m)  —  {support_type}")
        hdr.setStyleSheet("font-size: 12pt; font-weight: bold; color: #003366;")
        layout.addWidget(hdr)

        box = QGroupBox("Reaction Breakdown")
        box.setStyleSheet("QGroupBox { font-weight: bold; color: #003366; }")
        form = QFormLayout(box)

        if is_service:
            gd = float(load_settings.get('gamma_D', 1.4))
            gl = float(load_settings.get('gamma_L', 1.7))
            r_d = float(breakdown_entry.get('R_dead', 0.0))
            r_l = float(breakdown_entry.get('R_live_all', 0.0))
            r_tot = float(breakdown_entry.get('R_service_total', r_d + r_l))
            r_u = float(breakdown_entry.get('R_factored', 0.0))

            lbl_d = QLabel(f"{r_d:.2f} kN")
            lbl_d.setStyleSheet("font-weight: bold; color: #1a1a1a;")
            form.addRow("Service Dead Reaction (R_D):", lbl_d)

            if is_envelope:
                rl_min = float(breakdown_entry.get('R_live_min', r_l))
                rl_max = float(breakdown_entry.get('R_live_max', r_l))
                lbl_l = QLabel(f"{r_l:.2f} kN  (Env Min: {rl_min:.2f} / Max: {rl_max:.2f} kN)")
            else:
                lbl_l = QLabel(f"{r_l:.2f} kN")
            lbl_l.setStyleSheet("font-weight: bold; color: #1a1a1a;")
            form.addRow("Service Live Reaction (R_L):", lbl_l)

            lbl_tot = QLabel(f"{r_tot:.2f} kN")
            lbl_tot.setStyleSheet("font-weight: bold; color: #003366;")
            form.addRow("Total Service Reaction (R_D + R_L):", lbl_tot)

            if is_envelope:
                ru_min = float(breakdown_entry.get('R_ult_min', r_u))
                ru_max = float(breakdown_entry.get('R_ult_max', r_u))
                lbl_u = QLabel(f"{r_u:.2f} kN  (Min: {ru_min:.2f} / Max: {ru_max:.2f} kN)")
            else:
                lbl_u = QLabel(f"{r_u:.2f} kN")
            lbl_u.setStyleSheet("font-weight: bold; color: #1b5e20;")
            form.addRow(f"Factored Ultimate (γD={gd:.2f}, γL={gl:.2f}):", lbl_u)
        else:
            r_u = float(breakdown_entry.get('R_factored', 0.0))
            lbl_u = QLabel(f"{r_u:.2f} kN")
            lbl_u.setStyleSheet("font-weight: bold; color: #1b5e20;")
            form.addRow("Factored Ultimate Reaction (R_u):", lbl_u)
            note = QLabel("Note: Loads were entered directly as Factored loads.")
            note.setStyleSheet("font-size: 9pt; color: #555555; font-style: italic;")
            form.addRow(note)

        layout.addWidget(box)
        layout.addStretch()

        btn_close = QPushButton("Close")
        btn_close.setStyleSheet("background-color: #003366; color: white; font-weight: bold; padding: 6px 22px;")
        btn_close.clicked.connect(self.accept)
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(btn_close)
        btn_row.addStretch()
        layout.addLayout(btn_row)
        self.adjustSize()
        center_on_primary_screen(self)
