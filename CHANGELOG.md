# Changelog

All notable changes to **Xpert Beam Structural Analysis** will be documented in this file.

The format follows [Semantic Versioning](https://semver.org/).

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
