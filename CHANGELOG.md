# Changelog

All notable changes to **COHERA** (*Contextual Harmonization & Ecological Regularization Architecture*) — encompassing **`cohera.tlmg`**, **`cohera.guards`**, and **`cohera.tps`** — are documented here.

## [1.1.0] - 2027-01-01

### Changed
- **Framework Branding & Modular Package Architecture (`COHERA`):**
  - Renamed the umbrella framework, repository, CLI, and Python package from `tlmg-filter` to **`cohera`** (*Contextual Harmonization & Ecological Regularization Architecture*) to accurately reflect the full 3-stage spatio-temporal harmonization pipeline beyond transition learning alone.
  - Organized submodules cleanly by stage: **`cohera.tlmg`** (Stage 1 neural BiGRU + Self-Attention + Biome CRF models), **`cohera.guards`** (Stage 2 Bilateral Potts-MRF, temporal Frangi + Black Top-Hat, guarded sieve, Surgical Filament-Only v2, and strict zero oscillations), and **`cohera.tps`** (Stage 3 / standalone *Tile Probability Seam* Screened Poisson).
  - Updated presets (`configs/cohera_landsat30.yaml`, `configs/cohera_s2_10m.yaml`), CLI (`cohera`), quickstart (`examples/quickstart_cohera.py`), unit tests (`tests/test_cohera.py`), `CITATION.cff`, and GitHub Pages site (`https://vieiramesquita.github.io/COHERA/`).

## [1.0.1] - 2027-01-01

### Changed & Optimized
- **21× Faster Exact-Disk OpenCV Acceleration for `surgical_filament_road_filter_v2` (`tlmg_filter/postproc.py` & `src/s2_13_apply_filament_v2_production.py`):**
  - Replaced dual SciPy `distance_transform_edt` passes with mathematically bit-for-bit identical (`0` pixel diff across `17.3M px`) exact Euclidean disk `cv2.erode` / `cv2.dilate` + vectorized `cv2.connectedComponentsWithStats` + `bincount` perimeter computation (with automatic pure-SciPy fallback when `cv2` is absent).
  - Unified single-pass 6-year tile processing + mixed-pixel zero-oscillation enforcement in `s2_13_apply_filament_v2_production.py`.
- **Full-Scale Sentinel-2 `v2_noroads` Production Audit (`2020–2025`, 176 IBGE charts, `233,772 × 256,036`):**
  - Removed `559.96M` road/carreador/pivot-ring filament pixels across 6 years (`85.4M–104.3M px/yr`), `0` temporal oscillations (`010/101/11011/110011 = 0`).
  - Full OOS-10m `85k` + `64k` audit: All 176 charts OA **`91.26%`** / F1 **`85.37%`** / UA **`92.40%`** (`+0.41 pp` vs v1); Cerrado `85k` OA **`93.16%`** / UA **`94.51%`** (`+0.42 pp` vs v1, beating `tsmedian` `94.40%`); independent Cerrado `64k` F1 **`86.07%`** / T01 **`17.74%`** / T10 **`25.83%`** / unseen Y2025 F1 **`85.76%`** (beating both `v1` and `tsmedian`).

## [1.0.0] - 2026-12-31

### Added
- **Core Package (`tlmg_filter/`)** with clean modular API, CLI (`tlmg-filter`), and YAML presets:
  - **`landsat30` (`configs/tlmg_landsat30.yaml`):** 30 m / 42-year (1984–2025) national-scale preset (`TLMG_L30_BiGRU_CRF` with `3×3` center-contrast encoder, 24-month useful-scene `n_obs` reliability gate, biome `Linear-Chain CRF`, bilateral Potts-MRF, temporal multiscale *Frangi Vesselness Filter* + *Black Top-Hat* guard with **zero static OSM**, `6 px` / `0.54 ha` sieve, and strict zero oscillations `010`, `101`, `11011`, `110011`, `1100011 = 0`).
  - **`sentinel2_10m` (`configs/tlmg_s2_10m.yaml`):** 10 m / 6-year (2020–2025) high-resolution preset (`TLMG_S2_BiGRU_CRF` with `DualRing5x5` encoder — inner 30 m contrast + outer 50 m context — `raw_tmed3` guide, 10 m Frangi `σ=(0.8, 1.5, 2.8)`, `9×9` grey closing, `50/20 px` (`0.50/0.20 ha`) sieve, zero-RF-leakage OOS-10m training protocol, and strict zero oscillations).
- **Stage 3 & Standalone Submodule `tlmg_filter.tps` (`TPS` — *Tile Probability Seam*):**
  - 2-Pass Iterative Exact-BC Screened Poisson PDE in true pixelwise median log-odds (eliminating Jensen's inequality flattening).
  - Step-vs-Slope Natural-Gradient Guard + optional Same-Class Border Guard (`|p_A - p_B| < 45 pp` for 10 m IBGE charts) + Soft Trigger (`tau = 0.25`) + `[0.2, 0.6, 0.2]` temporal smoothing + Monotonic MRF-Safe high-res application.
- **Surgical Filament-Only v2 Road & Pivot-Ring Filter (`surgical_filament_road_filter_v2`):**
  - Zero-OSM, 100% morphological post-processing filter targeting long (`>= 120 m`), skinny (`<= 34 m`), elongated (`iso >= 5.5`) false-positive farm roads, carreadores, and center-pivot borders at 10 m without chipping pasture corners or small hillside pastures.
- **Documentation & Executive Guide (`docs/GUIA_EXECUTIVO_CIENTIFICO_TLMG_TPS.md`):**
  - Illustrated executive & scientific guide with 5 custom infographics, vertical processing flowchart, and 16 OpenAlex-verified DOI citations.
- **Unit Test Suite (`tests/test_tlmg_and_tps.py`):**
  - Automated checks for L30/S2 forward passes, strict zero-oscillation invariants, filament road removal vs corner preservation, and 2-pass Screened Poisson seam reduction.
