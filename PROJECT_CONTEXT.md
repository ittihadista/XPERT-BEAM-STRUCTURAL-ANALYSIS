# Project Context — Xpert Beam Structural Analysis

## 1. Project Purpose
**Xpert Beam Analysis** (`APP_NAME = "Xpert Beam Analysis"`, `APP_VERSION = "1.1.0"`) is a desktop structural engineering application for **Continuous Beam Structural Analysis** using the **Slope-Deflection Method**. It is built with **Python**, **PyQt6**, **NumPy**, and **Matplotlib**, supporting multi-span continuous beams with optional left/right cantilevers or end fixed supports, point loads, and distributed loads, interactive SFD/BMD visualization, forced Light Theme (`Fusion`), responsive layout, live cursor readout, detailed calculation reports, and print/PDF export.

---

## 2. Current Architecture & File Structure

### Repository Layout
```text
XPERT BEAM STRUCTURAL ANALYSIS/
├── main.py                # Monolithic application (UI, Slope-Deflection solver, Matplotlib canvas, dialogs, printing)
├── setup.iss              # Inno Setup installer script
├── XpertBeam.spec         # PyInstaller build specification
├── XBAnalysis.spec        # PyInstaller build specification (alt)
├── XBAnalysis_Beta.spec   # PyInstaller build specification (beta)
├── PROJECT_CONTEXT.md     # Architecture, conventions, and agent workflow rules
├── CHANGELOG.md           # Sequential release history
├── .gitignore             # Ignores __pycache__, venv, build/dist/Output, binaries
└── diffs/                 # Sequential commit diff archive (vX.Y.Z.diff)
```

### `main.py` Component Breakdown
1. **Icons & Utilities (`L32–141`)**:
   - `get_professional_icon()`, `create_structural_icon()`: Inline SVG-to-QIcon helpers.
   - `compute_net_load_profile()`: Aggregates overlapping distributed loads into a net load profile for beam diagram rendering.
   - `center_on_primary_screen()`: Dialog centering helper.
2. **Dialogs (`L142–529`)**:
   - `DisplaySettingsDialog`: SFD/BMD colors and hatch settings.
   - `PropertiesDialog`: Section/material inputs (`B`, `H`, `fc`, `fy`, `E`, `I`, `A`).
   - `AboutDialog`: Application metadata and version display.
   - `DetailedCalculationReportDialog`: Text report viewer with copy/save actions.
   - `SettingsDialog`: Persistent default save directory (`QSettings("KeshlafSoft", "XBAnalysis")`).
   - `PrintOptionsDialog`: B&W vs. Color and Landscape/Portrait print preferences.
3. **Visualization Canvas (`MplCanvas`, `L530–873`)**:
   - Three stacked Matplotlib subplots: Beam Schematic (`axes_beam`), Shear Force Diagram (`axes_shear`), and Bending Moment Diagram (`axes_moment`).
   - `draw_results()`: Renders supports, cantilevers, loads, reaction arrows, drop lines, zero-shear/max-moment markers, SFD, BMD, and custom hatching (`draw_custom_hatch()`).
   - `on_mouse_move()`: Live cursor tracking for `(x, V, M)` readout.
4. **Main Window & Solver (`StructuralAppUI`, `L874–1743`)**:
   - Editable data table (`self.table`) synced with `self.spans`, `self.loads`, `self.cantilevers`, and `self.end_supports` (`'pinned'` or `'fixed'`, mutually exclusive with cantilevers on the same end).
   - `extract_span_data()`: Maps global coordinates (including `c_left` offset) into span-local load arrays `W1`, `P1` and cantilever end actions `CL_m`, `CL_f`, `CR_m`, `CR_f`.
   - `run_vba_analysis_engine()`: Slope-Deflection solver:
     - Computes relative stiffnesses `K2[i] = II2[i] / L[i]` (currently uniform `II2[i] = 1.0`).
     - Computes Fixed-End Moments (`FL[i]`, `FR[i]`) for distributed and point loads.
     - Assembles tridiagonal joint-equilibrium matrix (`D`, `E`, `F`), enforcing $\theta_1 = 0$ / $\theta_{NS+1} = 0$ for fixed ends, and solves for joint rotations `R_rot` via Thomas algorithm.
     - Evaluates member end moments (`ML`, `MR`), support moments (`Mus`), and support reactions (`RA`).
     - Samples `v_full` and `m_full` across `x_full` (500 to 25,000 points) by integrating fixed-end moments (if `left_fixed`), reactions, and applied loads from left to right.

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
