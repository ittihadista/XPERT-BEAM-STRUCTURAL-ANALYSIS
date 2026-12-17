# Changelog

All notable changes to **Xpert Beam Structural Analysis** will be documented in this file.

The format follows [Semantic Versioning](https://semver.org/).

## [v1.0.3] - 2026-12-17
### About Dialog Facebook Page Name & Installer Rebuild
- **Facebook Page Display Name (`dialogs.py`)**: Updated the clickable Facebook link in `AboutDialog` to `الإتـــــــحاد الهـــــندسي للاستـــــشارات الهنــــدسية` with `Qt.LayoutDirection.RightToLeft` and `setWordWrap(True)`, preserving `https://www.facebook.com/share/1DpiVkrtsH/` and `PointingHandCursor`.
- **Version & Installer (`engine.py`, `setup.iss`)**: Bumped `APP_VERSION` to `"1.0.3"` and rebuilt `dist\XpertBeam\XpertBeam.exe` and `Output\XpertBeam_v1.0.3_Setup.exe`.

## [v1.0.2] - 2026-12-17
### About Dialog Polish, Social/Email UX & GitHub Releases Update Checker
- **About Dialog Layout (`dialogs.py`)**: Refactored `AboutDialog` with a borderless `QScrollArea`, `560px` width, screen-aware height cap (`min(650, avail_h - 50)`), and clean `QFrame` / `QLabel` blocks so Arabic/English text and contact rows never clip on `1280x720` or `1366x768` screens.
- **Clickable Facebook Link (`dialogs.py`)**: Added `Xpert Beam Page` link (`https://www.facebook.com/share/1DpiVkrtsH/`) with `PointingHandCursor`.
- **One-Click Email Copy (`dialogs.py`)**: Kept `Alittihad_EC@outlook.com` in `#003366` with no underline and mouse selection, and added a **Copy** button that copies to clipboard and displays `"Copied ✓"` for 2 seconds.
- **GitHub Releases Update Checker (`updater.py`, `dialogs.py`, `main.py`)**:
  - Added `updater.py` using stdlib (`urllib.request`, `json`, `ssl`) with semantic version comparison, `.exe` asset URL extraction, and background `UpdateCheckThread`.
  - Added `UpdateAvailableDialog` with release notes, **Download Update**, **Skip This Version** (`QSettings`), and **Later**.
  - Added silent startup check (`QTimer.singleShot(1500, ...)`) and manual **Check for Updates...** in both the `About` menu and `AboutDialog`.
- **Packaging & Installer (`XpertBeam.spec`, `setup.iss`)**: Added `updater` and `ssl` to `hiddenimports`, bumped `APP_VERSION` to `"1.0.2"`, and rebuilt `dist\XpertBeam\XpertBeam.exe` and `Output\XpertBeam_v1.0.2_Setup.exe`.

## [v1.0.1] - 2026-12-17
### Application Icon & About Dialog Logo Update
- **Icon & Logo Assets (`app_icon.ico`, `app_logo.png`)**: Generated a cropped, centered multi-size Windows icon (`16, 24, 32, 48, 64, 128, 256`) and `256x256` RGBA logo from `icon_source.png` using LANCZOS resampling.
- **PyInstaller-Safe Asset Loading (`engine.py`, `main.py`, `dialogs.py`)**:
  - Added `resource_path()` in `engine.py` supporting both dev mode and PyInstaller `_MEIPASS` bundles.
  - Wired `app_icon.ico` to `StructuralAppUI` and `QApplication.setWindowIcon()` (with `create_structural_icon()` fallback).
  - Displayed `app_logo.png` (`88x88`, `KeepAspectRatio`, `SmoothTransformation`) in `AboutDialog` above `Xpert Beam Analysis`.
- **Packaging & Installer (`XpertBeam.spec`, `setup.iss`)**: Bundled `app_icon.ico` and `app_logo.png` in `datas`, set `SetupIconFile=app_icon.ico`, bumped `APP_VERSION` and installer version to `1.0.1`, and rebuilt `dist\XpertBeam\XpertBeam.exe` and `Output\XpertBeam_v1.0.1_Setup.exe`.

## [v1.0.0] - 2026-12-17
### Official Stable Release
- **Version Promotion (`engine.py`, `dialogs.py`, `main.py`)**: Promoted `APP_VERSION` to `"1.0.0"` and removed all `(Beta)` and `(Pre-release)` labels from main window titles, dialog titles, `AboutDialog`, and calculation report headers.
- **About Dialog Email Polish (`dialogs.py`)**: Rendered `Alittihad_EC@outlook.com` as clean styled text (`#003366`) without underline so the underscore (`_`) is clearly visible.
- **Packaging & Installer (`XpertBeam.spec`, `setup.iss`, `.gitignore`)**: Updated `XpertBeam.spec` with modular hidden imports and `app_icon.ico`, updated `setup.iss` to build `XpertBeam_v1.0.0_Setup.exe` from `dist\XpertBeam`, and added `build_tmp/` to `.gitignore`.

## [v1.4.1] - 2026-12-17
### Paired D/L Point Loads, UI Clipping Polish & Low-Res Verification
- **Paired Point Loads (`engine.py`, `canvas.py`, `main.py`)**:
  - Assigned a shared `pair_id` when `PointLoadDialog` adds both Dead (`P_D`) and Live (`P_L`) loads at the same `X`.
  - Added `assign_point_load_numbers()` in `engine.py` so paired `D` and `L` loads (or co-located `D`/`L` loads in older `.xpt` files) share the same index number (`P1 [D]` and `P1 [L]`) in both the Project Data Table and Matplotlib diagram.
  - Editing `X` of either paired load in the table automatically synchronizes `x` on its paired counterpart.
- **UI Clipping Fixes (`dialogs.py`, `main.py`)**:
  - Updated `SupportReactionDialog` to `setMinimumWidth(540)` + `adjustSize()` so factor labels and Envelope `Min / Max` values never clip.
  - Formatted Envelope `Live Section Readout` (`lbl_val_f`, `lbl_val_m`) onto 2 compact `9pt` lines (`F (kN)\nmin / max`, `M (kNm)\nmin / max`).
  - Shortened the bottom tip label with `setWordWrap(True)` and added light `QToolTip` styling.
- Bumped `APP_VERSION` in `engine.py` to `1.4.1`.

## [v1.4.0] - 2026-12-17
### Unified Point Load Dialog, Multi-Level Labels & Clickable Support Breakdown
- **Unified Point Load Dialog (`dialogs.py`, `main.py`)**: Replaced the two-step `QInputDialog` flow with `PointLoadDialog`, allowing simultaneous entry of `Dead Load P_D` and `Live Load P_L` at a single `X` position in Service mode (committed in a single Undo step), or `Factored Load P_u` in Factored mode.
- **Two-Level Non-Overlapping Point Load Labels (`canvas.py`)**: Placed Dead/Factored point load labels on Level 1 (`y = 0.71` / `0.98`) and Live (`[L]`) point load labels on Level 2 (`y = 1.08` / `1.34`) with expanded `ylim` headroom so co-located `D` and `L` labels never overlap or clip.
- **Service Dead / Live / Factored Reaction Breakdown (`engine.py`)**: Added `reactions_breakdown` per support (`R_dead`, `R_live_all`, `R_service_total`, `R_factored`, plus `R_live_min`/`R_live_max` and `R_ult_min`/`R_ult_max` in Envelope mode).
- **Clickable Supports Popup (`canvas.py`, `dialogs.py`, `main.py`)**: Connected `button_press_event` on `MplCanvas` to open `SupportReactionDialog` when clicking any support on the beam diagram, displaying the support's Dead, Live, Service Total, and Factored Ultimate reactions.
- Bumped `APP_VERSION` in `engine.py` to `1.4.0`.

## [v1.3.3] - 2026-12-17
### Final Visual Polish, Recent Files Menu & About Dialog Layout
- **Bounded SFD & BMD Baselines (`canvas.py`)**: Replaced `axhline(0)` with bounded line segments (`[0, total_length]`, `lw=1.0`) so baselines never overhang into horizontal padding.
- **Crisp Diagram Linewidth (`canvas.py`)**: Reduced SFD and BMD outer curve and end closing line (`vlines`) thickness from `lw=2.0` to `lw=1.0` across both single-case and Envelope modes.
- **Recent Files Submenu (`main.py`)**: Added **Recent Files** submenu under `File` tracking the last 6 opened/saved `.xpt` files via `QSettings("XpertEngineering", "XpertBeamAnalysis")`, with missing-file cleanup and **Clear Recent Files**.
- **About Dialog Layout (`dialogs.py`)**: Restored the bilingual RTL Arabic/English About dialog with license notice, author credits (`YOUSEF MOHAMMED KESHLAF`), contact details, and dynamic `APP_VERSION`.
- Bumped `APP_VERSION` in `engine.py` to `1.3.3`.

## [v1.3.2] - 2026-12-17
### Envelope Display Mode Toggle
- **Preferences (`dialogs.py`, `main.py`)**: Added **Envelope Display Mode** selector (`Outer Envelope Only (Max Values)` default `'max_only'` vs. `Show All Load Cases + Envelope` `'all_cases'`) in `SettingsDialog`, enabled only when both **Service Loads** and **Enable Envelope Analysis** are active, and persisted in `.xpt` project files.
- **Clean Max Envelope Rendering (`canvas.py`)**:
  - In `'max_only'` mode, plots only the outer governing SFD (`v_pos`/`v_neg`) and BMD (`plot_hog`/`plot_sag`) boundaries (`lw=2.0`) with full-area fill and optional hatch to `y = 0`, omitting individual `case_curves` and non-governing inner lines.
  - In `'all_cases'` mode, retains the multi-color individual pattern curves alongside the outer governing envelope.
- Bumped `APP_VERSION` in `engine.py` to `1.3.2`.

## [v1.3.1] - 2026-12-17
### Envelope Visual Polish & Distributed Load Framing
- **Individual Case Curves (`engine.py`, `canvas.py`)**: Stored `case_curves` in `solve_envelope_beam()` and plotted each load pattern case in a distinct color (`lw=0.9, alpha=0.75, zorder=3`) underneath the crisp governing outer envelope (`lw=2.0, zorder=4`).
- **Full-Area Envelope Hatching (`canvas.py`)**: Filled (`alpha=0.16`) and hatched the entire governing SFD and BMD areas from `y = 0` to the outer positive/negative governing curves, eliminating hollow ribbon gaps.
- **Distributed Load Framing (`canvas.py`)**: Added vertical closing border lines (`lw=1.4`) at both ends (`x1` and `x2`) of every distributed load segment matching the top horizontal border.
- **Boundary SFD Label Fix (`canvas.py`)**: Prevented duplicate shear annotations at `x = 0` and `x = total_length` by skipping `v_left` at the left boundary and `v_right` at the right boundary.
- Bumped `APP_VERSION` in `engine.py` to `1.3.1`.

## [v1.3.0] - 2026-12-17
### Envelope Analysis (Live Load Patterning)
- **Pattern Case Generator & Envelope Solver (`engine.py`)**:
  - Added `solve_envelope_beam()`, `_generate_pattern_cases()`, and `_filter_loads_for_pattern()`, automatically invoked when `Service Loads` mode and `Enable Envelope Analysis` are active (falling back to single-case `solve_continuous_beam` when no Live loads exist).
  - Evaluates deduplicated pattern cases: All Loaded, Dead Only, Odd Spans, Even Spans, Adjacent Spans over every interior support $k$, and Cantilever cases, applying 100% factored Dead loads ($\gamma_D \cdot D$) and clipped factored Live loads ($\gamma_L \cdot L$).
  - Aggregates element-wise `v_shear_max`/`v_shear_min`, `m_moment_max`/`m_moment_min`, and `reactions_max`/`reactions_min`.
- **Envelope Visualization (`canvas.py`)**:
  - Added `[Envelope - N Cases]` title badge, governing maximum support reactions, dual-curve filled SFD/BMD envelopes (`alpha=0.22`), and non-overlapping governing support/span annotations.
- **Live Section Hover Readout (`main.py`, `canvas.py`)**:
  - Displays governing `min / max` shear (`F`) and bending moment (`M`) ranges when hovering over Envelope diagrams.
- **Calculation Report (`engine.py`)**:
  - Added `SECTION 3: ENVELOPE ANALYSIS SUMMARY` with evaluated pattern cases, load factors, governing reactions, governing support negative moments, and governing span positive moments.
- **UI Polish (`dialogs.py`)**: Escaped ampersands (`&&`) in `SettingsDialog` labels (`Load && Analysis Settings`, `Service Loads (Dead && Live)`).
- Bumped `APP_VERSION` in `engine.py` to `1.3.0`.

## [v1.2.0] - 2026-12-17
### Modular Architecture Refactoring
- Split monolithic `main.py` into four focused modules while preserving `main.py` as the entry point and full `.xpt` backward compatibility:
  - `engine.py`: Pure structural analysis engine (`get_factored_loads`, `compute_net_load_profile`, `extract_span_data`, `solve_continuous_beam`, `generate_calculation_report`).
  - `canvas.py`: `MplCanvas` and all Matplotlib rendering helpers.
  - `dialogs.py`: `DisplaySettingsDialog`, `PropertiesDialog`, `AboutDialog`, `DetailedCalculationReportDialog`, `SettingsDialog`, `PrintOptionsDialog`, and SVG/icon helpers.
  - `main.py`: `StructuralAppUI` main window, menus/toolbar, table, file I/O, and app entry point.

### Pinned Support Polish & Remove Fixed Support Action
- **Pinned Support Visual Polish (`canvas.py`)**: Shifted the pinned/roller triangle slightly downward (`tri_top=-0.04`) so its apex meets the bottom edge of the beam cleanly, and softened the fill color to `#5b9bd5`.
- **Remove Fixed Support (`main.py`, `dialogs.py`)**: Added **Remove Fixed Support** to the `Edit` menu and toolbar (next to **Add Fixed Support**) with a red `X` badge SVG icon, smart side selection, and synchronized enable/disable states.

### Service Loads vs. Factored Loads
- **Preferences (`SettingsDialog`)**: Added **Load & Analysis Settings** with **Service Loads (Dead & Live)** vs. **Factored Loads** radio buttons, editable $\gamma_D$ (`1.4`) and $\gamma_L$ (`1.7`) factors, and an **Enable Envelope Analysis (Live Load Patterning)** checkbox (auto-disabled/unchecked in Factored mode).
- **Load Category & Factoring (`main.py`, `engine.py`)**: Added `D`/`L` category selection in Point/Distributed Load dialogs and table editing when in Service mode, automatic factoring in `solve_continuous_beam()`, and `.xpt` persistence.
- Bumped `APP_VERSION` in `engine.py` to `1.2.0`.

## [v1.1.0] - 2026-12-17
### Visual, Theme & Responsive UI Fixes
- **Strictly Vertical Point Load Arrows**: Decoupled point load arrow shafts (`xytext=(x, y_top)` with empty text) from edge-aware `ax.text(...)` labels, and added `2.5%` horizontal `xlim` padding so loads/supports at `x=0` and `x=total_length` are never clipped.
- **Aspect-Ratio-Independent Support Symbols**: Computed `dx_per_dy` from figure dimensions and axes bounds so pinned/roller triangles and fixed-wall symbols remain crisp and proportional regardless of beam length.
- **Forced Light Theme**: Configured `Fusion` style with an explicit light `QPalette` at startup to ignore OS Dark Mode.
- **Responsive UI Layout**: Replaced rigid table/panel widths with `setMinimumWidth`, `QSizePolicy`, `Interactive` header resizing, and dynamic initial splitter proportions (~26% left panel / ~74% canvas) for lower resolutions (1366x768, 1280x720).

### End Fixed Supports
- **Data Model, Undo & Persistence**: Added `end_supports` (`{'left': 'pinned'|'fixed', 'right': 'pinned'|'fixed'}`) to `StructuralAppUI`, `save_history()`, `undo_action()`, `clear_all()`, `file_save()`, and `file_open()` (backward-compatible default `'pinned'`).
- **UI & Conflict Handling**: Added **Add Fixed Support** to `Edit` menu and toolbar (`fixed_support` SVG icon), table rows for active fixed supports (deletable via Delete Selected Item), and mutual confirmation prompts when replacing an existing Cantilever ↔ Fixed Support on the same end.
- **Slope-Deflection Solver & Report**: Enforced $\theta_1 = 0$ / $\theta_{NS+1} = 0$ in `run_vba_analysis_engine()`, updated `Mus` and `m_moment_full` integration for fixed-end moments, added fixed-wall rendering in `MplCanvas.draw_results()`, and documented end support conditions in `show_detailed_calculation_report()`.
- Bumped `APP_VERSION` in `main.py` to `1.1.0`.

## [v1.0.3] - 2026-12-17
### About Dialog Facebook Page Name & Installer Rebuild
- **Facebook Page Display Name (`dialogs.py`)**: Updated the clickable Facebook link in `AboutDialog` to `الإتـــــــحاد الهـــــندسي للاستـــــشارات الهنــــدسية` with `Qt.LayoutDirection.RightToLeft` and `setWordWrap(True)`, preserving `https://www.facebook.com/share/1DpiVkrtsH/` and `PointingHandCursor`.
- **Version & Installer (`engine.py`, `setup.iss`)**: Bumped `APP_VERSION` to `"1.0.3"` and rebuilt `dist\XpertBeam\XpertBeam.exe` and `Output\XpertBeam_v1.0.3_Setup.exe`.

## [v1.0.2] - 2026-12-17
### About Dialog Polish, Social/Email UX & GitHub Releases Update Checker
- **About Dialog Layout (`dialogs.py`)**: Refactored `AboutDialog` with a borderless `QScrollArea`, `560px` width, screen-aware height cap (`min(650, avail_h - 50)`), and clean `QFrame` / `QLabel` blocks so Arabic/English text and contact rows never clip on `1280x720` or `1366x768` screens.
- **Clickable Facebook Link (`dialogs.py`)**: Added `Xpert Beam Page` link (`https://www.facebook.com/share/1DpiVkrtsH/`) with `PointingHandCursor`.
- **One-Click Email Copy (`dialogs.py`)**: Kept `Alittihad_EC@outlook.com` in `#003366` with no underline and mouse selection, and added a **Copy** button that copies to clipboard and displays `"Copied ✓"` for 2 seconds.
- **GitHub Releases Update Checker (`updater.py`, `dialogs.py`, `main.py`)**:
  - Added `updater.py` using stdlib (`urllib.request`, `json`, `ssl`) with semantic version comparison, `.exe` asset URL extraction, and background `UpdateCheckThread`.
  - Added `UpdateAvailableDialog` with release notes, **Download Update**, **Skip This Version** (`QSettings`), and **Later**.
  - Added silent startup check (`QTimer.singleShot(1500, ...)`) and manual **Check for Updates...** in both the `About` menu and `AboutDialog`.
- **Packaging & Installer (`XpertBeam.spec`, `setup.iss`)**: Added `updater` and `ssl` to `hiddenimports`, bumped `APP_VERSION` to `"1.0.2"`, and rebuilt `dist\XpertBeam\XpertBeam.exe` and `Output\XpertBeam_v1.0.2_Setup.exe`.

## [v1.0.1] - 2026-12-17
### Visual & Diagram Styling Upgrade
- **Support Symbols**: Replaced overlapping `^` markers with sky-blue (`#1e88e5`) structural support triangles with black outline (`lw=1.2`) strictly underneath `y = 0`, including horizontal ground line and 4 diagonal ground hatch lines.
- **Point Loads**: Switched downward point loads to thin, crisp red arrows (`#d32f2f`, `lw=1.6`) with matching red labels (`fontsize=9.0`), keeping upward point loads distinct in orange (`#e67e22`).
- **Distributed Loads**: Replaced dense vertical hatch with a clean soft olive-green fill (`#6b8e23`, `alpha=0.25`), crisp top border (`lw=1.4`), and evenly spaced thin downward arrows (`lw=0.9`).
- **Reactions & Span Labels**: Refined typography (`fontsize=8.5`) for span labels (`LC`, `L1`, ..., `RC`) and reactions (`R1`, `R2`, ...), with thin dark-green upward reaction arrows (`#1b5e20`, `lw=1.5`) positioned cleanly below the support hatching.
- **SFD & BMD Baselines & Labels**: Colored SFD and BMD zero-baselines to match their respective curve colors (`lw=1.3`) and standardized value label sizing (`fontsize=8.5`).
- Bumped `APP_VERSION` in `main.py` to `1.0.1`.

## [v1.0.0-beta] - 2026-12-17
### Baseline
- Initial repository setup in `D:\01 - Xpert App's\XPERT BEAM STRUCTURAL ANALYSIS`.
- Imported baseline source code (`main.py`), installer script (`setup.iss`), and PyInstaller specs (`XpertBeam.spec`, `XBAnalysis.spec`, `XBAnalysis_Beta.spec`) from `C:\XpertBeamBuild`.
- Core features in `v1.0.0-beta`:
  - Multi-span continuous beam analysis using the Slope-Deflection Method (`run_vba_analysis_engine`).
  - Left and right cantilever support with point loads and distributed loads.
  - Interactive PyQt6 UI with editable project data table, undo history, and section/display/print settings.
  - Matplotlib SFD & BMD visualization with tension-side BMD plotting, custom hatching, drop lines, zero-shear/max-moment markers, and live cursor `(x, V, M)` readout.
  - Detailed calculation report dialog and print/PDF export.
- Added `.gitignore`, `PROJECT_CONTEXT.md`, `CHANGELOG.md`, and `diffs/` directory for sequential release tracking.
