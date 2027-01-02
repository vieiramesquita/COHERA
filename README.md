# COHERA — Contextual Harmonization & Ecological Regularization Architecture

[![Version](https://img.shields.io/badge/version-1.2.0-blue.svg)](CHANGELOG.md)
[![Docs](https://img.shields.io/badge/GitHub%20Pages-Full%20Methodology-0f766e.svg)](https://vieiramesquita.github.io/COHERA/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](pyproject.toml)

The **Contextual Harmonization & Ecological Regularization Architecture (COHERA)** is a modular 3-stage framework for spatio-temporal probabilistic post-processing and seam harmonization of multi-year satellite land-cover probability cubes (**Landsat 30 m** and **Sentinel-2 10 m**). Developed and benchmarked on **MapBiomas** national pasture mapping across Brazil, it is general-purpose and applicable to any probabilistic land-cover class.

> **Full methodology, mathematical formulation, interactive diagrams, close-up visual proofs, and 30 verified Digital Object Identifier (DOI) references, datasets & official Algorithm Theoretical Basis Documents (ATBDs):** visit **[vieiramesquita.github.io/COHERA](https://vieiramesquita.github.io/COHERA/)** (or read the [Executive & Scientific Guide](docs/EXECUTIVE_SCIENTIFIC_GUIDE.md)).

![COHERA 3-Stage Architecture](docs/figures/nb_02_tlmg_tps_3stage_architecture.jpg)

Replacing traditional multidimensional median filters (`5×3×3`), **COHERA** separates temporal transition learning, spatial/morphological integrity, and cross-tile harmonization into three composable submodules:
1. **`cohera.tlmg` — Stage 1 (Transition Learning Multidimensional Gap — TLMG):** learns multi-year transition dynamics and cloud-reliability behavior over an independently generated probability cube (zero spectral bands or geographic coordinates) via an explicit center-contrast spatial encoder (3×3 neighborhood at 30 m; dual-ring 5×5 neighborhood at 10 m) using a [**Multilayer Perceptron (MLP)**](https://doi.org/10.1038/323533a0), clear-observation reliability gate (24-month useful-scene observation counts), [**Bidirectional Gated Recurrent Unit (BiGRU)**](https://doi.org/10.3115/v1/D14-1179) (with a [bidirectional recurrent architecture](https://doi.org/10.1109/78.650093)), [**Multi-Head Self-Attention**](https://doi.org/10.48550/arXiv.1706.03762), and biome-conditioned [**Linear-Chain Conditional Random Field (CRF)**](https://repository.upenn.edu/items/c9aea099-b5c8-4fdd-901c-15b6f889e4a7).
2. **`cohera.guards` — Stage 2 (Spatial, Morphological & Temporal Guards):** edge-aware bilateral [**Potts Markov Random Field (MRF)**](https://doi.org/10.1109/TPAMI.1984.4767596) in log-odds, raw-series persistent center-pixel veto and temporal linear valley guard ([*Frangi Vesselness Filter*](https://doi.org/10.1007/bfb0056195) + [*Black Top-Hat*](https://doi.org/10.1007/978-3-662-05088-0)), followed after optional seam harmonization by veto-aware binarization, guarded 8-connected sieve, surgical **Filament v2** road/pivot-ring filter (10 m), symmetric oscillation suppression (1- and 2-year isolated pulses/dropouts, plus 3-year gaps kept as consolidated pasture), and `60% / 40%` raw-probability boundary-year guards.
3. **`cohera.tps` — Stage 3 (Optional / Standalone — Tile Probability Seam — TPS):** radiometric and model seam harmonization across orbital tiling grids — Landsat **Worldwide Reference System 2 (WRS-2)** scenes and **Brazilian Institute of Geography and Statistics (IBGE)** 1:250,000 charts — via 2-pass exact boundary-condition [*Screened Poisson*](https://doi.org/10.1145/1731047.1731048) ([Poisson image editing](https://doi.org/10.1145/882262.882269)) in pixelwise median log-odds with a *Step-vs-Slope* guard and zero spatial blurring.

**Execution flow:** continuous probabilities (`0–100`) run through `cohera.tlmg` → probabilistic `Potts-MRF` & raw linear veto extraction → optional `cohera.tps` harmonization → final binarization & morphological/temporal closure (`0 / 1`), keeping both output products fully consistent.

---

## Key Audited Results

Metrics below report **Overall Accuracy (OA)**, **F1-Score (F1)**, **User's Accuracy (UA)**, **Producer's Accuracy (PA)**, and **Out-of-Sample (OOS)** Sentinel-2 10 m evaluation across the independent MapBiomas validation sample (`85k`):

| Sensor / Scope | Pipeline | OA (`85k`) | F1 (`85k`) | UA (`85k`) | PA (`85k`) | Entry (`0 → 1`) / Exit (`1 → 0`) | Spurious Oscillations |
|---|---|---:|---:|---:|---:|---:|---:|
| **Landsat 30 m** · Brazil (1984–2025) | Legacy `5×3×3` Median | 92.05% | 80.54% | 88.14% | 74.15% | 26.17% / 20.43% | `5,913+` |
| **Landsat 30 m** · Brazil (1984–2025) | **`COHERA-L30 v2`** | **92.91%** | **82.86%** (`+2.32`) | **89.26%** | **77.32%** | **41.84% / 25.67%** | **`0`** |
| **Sentinel-2 10 m** · Cerrado (2020–2025, OOS-10m) | Legacy `5×3×3` Median | 92.86% | 87.84% | 94.40% | 82.14% | 38.12% / 31.68% | `63` |
| **Sentinel-2 10 m** · Cerrado (2020–2025, OOS-10m) | **`COHERA-S2 v3`** | **93.14%** | **88.36%** (`+0.52`) | **94.54%** | **82.94%** | **37.93% / 32.53%** | **`0`** |

> *Validation basis:* all accuracy metrics above are computed on the **85,152** MapBiomas / **Image Processing and Geographic Information System (GIS) Laboratory (LAPIG)** stratified random reference points (127 grouped IBGE 1:250,000 charts × 6 **Brazilian Agricultural Research Corporation (EMBRAPA)** slope classes; visually interpreted annually for 1985–2024 via the LAPIG / **Federal University of Goiás (UFG)** **Temporal Visual Inspection (TVI)** platform by three independent interpreters plus a senior supervisor; [Parente et al., 2021](https://doi.org/10.21203/rs.3.rs-819697/v1); [Zenodo dataset](https://doi.org/10.5281/zenodo.5136666); Ferreira Jr., Matos, et al., 2026 — MapBiomas Collection 11 Accuracy Assessment Appendix).

---

## Installation & Quick Start

```bash
git clone https://github.com/vieiramesquita/COHERA.git
cd COHERA
pip install -e .

cohera presets
cohera presets --show sentinel2_10m
```

```python
from cohera import load_preset, guards, tps

cfg = load_preset("sentinel2_10m")  # or "landsat30"

# Stage 2: Surgical road/pivot-ring filter (v2) + symmetric zero-oscillation & 60/40 boundary guards
clean_bin, removed = guards.surgical_filament_road_filter_v2(bin_2d, raw_tmed3_f)
clean_series = guards.enforce_zero_oscillations(
    binary_stack_tyx, axis=0, raw_prob=raw_stack_tyx,
    remove_001100=True, boundary_hi=0.60, boundary_lo=0.40,
)

# Stage 3 (integrated or standalone): Tile Probability Seam (TPS)
delta, d1, d2 = tps.solve_two_pass_tps(
    tile_ids=scene_grid_960m,
    prob_sub_u8=prob_240m_nearest,
    decay_px=20.8,
    max_sameclass_dp=45.0,
)
```

---

## Package Overview

- `cohera.tlmg` — Stage 1 neural sequence + biome-conditioned CRF models (`TLMG_L30_BiGRU_CRF`, `TLMG_S2_BiGRU_CRF`).
- `cohera.guards` — Stage 2 bilateral Potts-MRF, temporal Frangi + Black Top-Hat, guarded sieve, Filament v2 road filter, symmetric zero-oscillation rules, and `60% / 40%` boundary-year guards.
- `cohera.tps` — Stage 3 / standalone *Tile Probability Seam* (TPS; 2-pass Screened Poisson in pixelwise median log-odds).
- `cohera.presets` & `cohera` **Command-Line Interface (CLI)** — Built-in `landsat30` and `sentinel2_10m` presets and ecological priors.

## License

Released under the [MIT License](LICENSE).
