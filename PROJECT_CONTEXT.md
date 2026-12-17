# Project Context — Xpert Beam Structural Analysis

## 1. Project Purpose
**Xpert Beam Analysis** (`APP_NAME = "Xpert Beam Analysis"`, `APP_VERSION = "1.0.3"`) is a desktop structural engineering application for **Continuous Beam Structural Analysis** using the **Slope-Deflection Method**. It is built with **Python**, **PyQt6**, **NumPy**, and **Matplotlib**, supporting multi-span continuous beams with optional left/right cantilevers or end fixed supports, Service (Dead/Live) and Factored load modes, Live Load Patterning Envelope Analysis, interactive SFD/BMD visualization, clickable support reaction breakdowns, forced Light Theme (`Fusion`), responsive layout, live cursor readout, detailed calculation reports, built-in GitHub Releases update checking, and print/PDF export.

---

## 2. Current Architecture & File Structure

### Repository Layout
```text
XPERT BEAM STRUCTURAL ANALYSIS/
├── main.py                # Main window (StructuralAppUI), menus/toolbar, table, file I/O, app entry point
├── engine.py              # Pure structural analysis engine (factoring, Slope-Deflection solver, report generator)
├── canvas.py              # MplCanvas and Matplotlib beam/SFD/BMD rendering helpers
├── dialogs.py             # PyQt6 dialogs (About, UpdateAvailable, Settings, Properties, Display, Report, Print, PointLoad, SupportReaction) & SVG icons
├── updater.py             # Stdlib GitHub Releases update checker (semver comparison, .exe asset extraction, UpdateCheckThread)
├── setup.iss              # Inno Setup installer script (outputs Output\XpertBeam_v1.0.3_Setup.exe)
├── XpertBeam.spec         # Active PyInstaller build specification (outputs dist\XpertBeam\XpertBeam.exe)
├── app_icon.ico           # Multi-size Windows application icon (16..256)
├── app_logo.png           # 256x256 RGBA application logo for AboutDialog
├── XBAnalysis.spec        # Obsolete legacy PyInstaller spec (kept for reference)
├── XBAnalysis_Beta.spec   # Obsolete beta PyInstaller spec (kept for reference)
├── PROJECT_CONTEXT.md     # Architecture, conventions, and agent workflow rules
├── CHANGELOG.md           # Sequential release history
├── .gitignore             # Ignores __pycache__, venv, build/dist/Output, binaries
└── diffs/                 # Sequential commit diff archive (vX.Y.Z.diff)
```

### Module Breakdown
1. **`engine.py`**:
   - `APP_NAME`, `APP_VERSION`, `APP_TAG`, `LOAD_PALETTE`.
   - `get_factored_loads()`: Applies $\gamma_D$ / $\gamma_L$ in `'service'` mode or passes through in `'factored'` mode.
   - `compute_net_load_profile()`: Aggregates overlapping distributed loads into a net load profile.
   - `extract_span_data()`: Maps global coordinates (including `c_left` offset) into span-local load arrays `W1`, `P1` and cantilever end actions `CL_m`, `CL_f`, `CR_m`, `CR_f`.
   - `solve_continuous_beam()`, `solve_envelope_beam()`: Slope-Deflection solver (single-case or Live Load Patterning Envelope across All Loaded, Dead Only, Odd/Even Spans, Adjacent Spans, and Cantilever cases), enforcing $\theta_1 = 0$ / $\theta_{NS+1} = 0$ for fixed ends, and integrating `v_full` and `m_full`.
   - `generate_calculation_report()`: Generates step-by-step academic Slope-Deflection report text.
2. **`canvas.py`**:
   - `MplCanvas(FigureCanvas)`: Three stacked Matplotlib subplots (`axes_beam`, `axes_shear`, `axes_moment`).
   - `draw_results()`: Aspect-ratio-independent pinned/roller (`#5b9bd5`) and fixed-wall symbols, strictly vertical point load arrows, clean olive-green distributed loads, SFD/BMD curves, and drop lines.
   - `on_mouse_move()`: Live cursor tracking for `(x, V, M)` readout.
3. **`dialogs.py`**:
   - `get_professional_icon()`, `create_structural_icon()`, `center_on_primary_screen()`.
   - `PointLoadDialog` (unified Service D+L / Factored point load input), `SupportReactionDialog` (clickable support Dead/Live/Service/Factored breakdown).
   - `SettingsDialog`: Default save directory + Load & Analysis Settings (`Service` vs `Factored`, $\gamma_D$, $\gamma_L$, and Envelope Analysis toggle).
4. **`main.py`**:
   - `StructuralAppUI(QMainWindow)`: Editable data table (`self.table`) synced with `self.spans`, `self.loads`, `self.cantilevers`, `self.end_supports`, and `self.load_settings`.
   - Mutual Cantilever ↔ Fixed Support replacement prompts, Add/Remove Fixed Support toolbar synchronization, undo history, `.xpt` persistence, and Print/PDF export.

---

## 3. Strict Engineering Sign Conventions

Any agent modifying the solver, load extraction, report generator, or diagram plotter **MUST** preserve these exact conventions:

1. **Coordinate System**:
   - Global `x = 0.0` starts at the tip of the left cantilever (`c_left`), or at Support 1 if `c_left == 0`.
   - `total_len = c_left + sum(spans) + c_right`.
   - Support positions: `support_x = [c_left, c_left + L1, ...]`.
2. **Applied Loads**:
   - Downward gravity loads (point `P` in `kN`, distributed `w` in `kN/m`) are **positive** input values (`load['val'] > 0`).
3. **Support Reactions (`RA`)**:
   - Upward reactions are **positive** (`RA[i] > 0`).
4. **Shear Force (`V(x)`, SFD)**:
   - Standard left-to-right beam convention: upward forces to the left of a cut produce **positive** shear (`+RA`), and downward loads subtract (`-P`, `-w * dx`).
   - SFD is plotted with `+V` upward and `-V` downward.
5. **Bending Moment (`M(x)`, BMD)**:
   - Internal **sagging** (tension on bottom fiber) is **positive** (`M > 0`).
   - Internal **hogging** (tension on top fiber, typical over interior supports) is **negative** (`M < 0`).
   - **BMD Plotting Convention (Tension-Side / Inverted)**: `MplCanvas.draw_results()` plots `plot_m = [-m for m in m_moment_full]`, so **positive (sagging) moments are drawn downward** and **negative (hogging) moments are drawn upward**, while numeric labels display the true signed `m_moment_full` value.
6. **Slope-Deflection Joint Equilibrium**:
   - Joint stiffness diagonal `D[i] = 4*(K[i-1] + K[i])`, off-diagonal `E[i] = 2*K[i]`.
   - Member end moments:
     - `ML[i] = (4*theta_i + 2*theta_{i+1})*K[i] + FL[i]`
     - `MR[i] = (2*theta_i + 4*theta_{i+1})*K[i] - FR[i]`
   - Cantilever / fixed-end moments at exterior supports:
     - Left: `Mus[1] = -ML[1]` if `left_fixed` else `-CL_m`
     - Right: `Mus[NS+1] = MR[NS]` if `right_fixed` else `-CR_m`

---

## 4. Mandatory Versioning & Workflow Rules for All AI Agents

Every future feature, bug fix, or refactor **MUST** follow sequential Semantic Versioning (`v1.0.1`, `v1.0.2`, `v1.1.0`, etc.) and this exact 4-step release workflow:

1. **Update Documentation**:
   - Update `CHANGELOG.md` with a new section for `vX.Y.Z` summarizing all changes.
   - Update `PROJECT_CONTEXT.md` if architecture, file structure, or conventions changed.
   - Update `APP_VERSION` in `main.py` to match `X.Y.Z` (when releasing a new version).
2. **Commit with Standard Message**:
   - Stage and commit all changes with a clear message:
     `git commit -m "vX.Y.Z: <short description>"`
3. **Export Commit Diff**:
   - Export the commit diff to `diffs/vX.Y.Z.diff`:
     `git show HEAD > diffs/vX.Y.Z.diff`
   - Keep `diffs/` tracked/synced in the repository (amend or follow-up commit if needed, or export before tagging).
4. **Tag & Push to GitHub**:
   - Tag the release if applicable (`git tag vX.Y.Z`) and push commits + tags to `origin`.
   - For public releases, also publish a **GitHub Release** for `vX.Y.Z` with the compiled `.exe` installer (`Output\XpertBeam_vX.Y.Z_Setup.exe`) attached so the built-in update checker (`updater.py`) can detect and download it.
