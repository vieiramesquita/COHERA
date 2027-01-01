# Changelog

All notable changes to **COHERA** (*Contextual Harmonization & Ecological Regularization Architecture*) — encompassing **`cohera.tlmg`**, **`cohera.guards`**, and **`cohera.tps`** — are documented here.

## [1.2.0] - 2027-01-01

### Added & Improved
- **Symmetric Oscillation Suppression & Raw-Probability Boundary Guards (`cohera.guards.enforce_zero_oscillations`):**
  - Added symmetric 2-year false-pulse removal (`Non-Pasture × 2 → Pasture × 2 → Non-Pasture × 2`, backed by a `44.3×` noise-to-signal audit across 3.40M validation point-years), keeping 3-year gaps inside consolidated pasture (`Pasture × 2 → Non-Pasture × 3 → Pasture × 2`) as consolidated Pasture by default (with optional probability gating).
  - Added symmetric `50% ± 10 pp` (`≥ 60%` / `≤ 40%`) raw-probability guards for start-year spikes (`Start: Pasture → Non-Pasture × 2`) and final-year entries/exits (`End: Non-Pasture × 2 → Pasture` and `End: Pasture × 2 → Non-Pasture`).
- **English Executive Infographics & Clean Scientific Documentation:**
  - Regenerated all 5 executive infographics in English under **COHERA** branding and added directional trajectory notation across GitHub Pages and the Executive Scientific Guide.
- **Full Re-Audited Production Releases (`COHERA-S2 v3` & `COHERA-L30 v2`):**
  - Updated Sentinel-2 10 m Cerrado (`COHERA-S2 v3`) and Landsat 30 m Brazil (`COHERA-L30 v2`) benchmarks with zero residual oscillations and improved transition accuracy.

## [1.1.0] - 2027-01-01

### Changed
- **Framework Branding & Modular Package Architecture (`COHERA`):**
  - Renamed the umbrella framework, repository, CLI, and Python package to **`cohera`** (*Contextual Harmonization & Ecological Regularization Architecture*) to reflect the full 3-stage spatio-temporal harmonization pipeline.
  - Organized submodules cleanly by stage: **`cohera.tlmg`** (Stage 1), **`cohera.guards`** (Stage 2), and **`cohera.tps`** (Stage 3 / standalone).

## [1.0.1] - 2027-01-01

### Optimized
- **21× Faster Exact-Disk OpenCV Acceleration for `surgical_filament_road_filter_v2`:**
  - Replaced dual SciPy distance transforms with bit-for-bit identical (`0` pixel diff across `17.3M px`) exact Euclidean disk OpenCV morphology and vectorized connected-component statistics (with automatic pure-SciPy fallback).
  - Completed full-scale Sentinel-2 10 m (`2020–2025`, 176 IBGE charts) road/pivot-ring filament filtering (`559.96M` pixels removed).

## [1.0.0] - 2026-12-31

### Added
- Initial release of the 3-stage spatio-temporal post-processing library with `landsat30` and `sentinel2_10m` presets, `TPS` (*Tile Probability Seam*) 2-pass Screened Poisson harmonization, surgical Filament v2 road filter, strict zero-oscillation enforcement, and automated unit tests.
