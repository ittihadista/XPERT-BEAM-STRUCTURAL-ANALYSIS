# Changelog

All notable changes to **Xpert Beam Structural Analysis** will be documented in this file.

The format follows [Semantic Versioning](https://semver.org/).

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
