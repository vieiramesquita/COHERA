# COHERA — Contextual Harmonization & Ecological Regularization Architecture

[![Version](https://img.shields.io/badge/version-1.1.0-blue.svg)](CHANGELOG.md)
[![Docs](https://img.shields.io/badge/GitHub%20Pages-Full%20Methodology-0f766e.svg)](https://vieiramesquita.github.io/COHERA/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](pyproject.toml)

**COHERA** (*Contextual Harmonization & Ecological Regularization Architecture*) is a modular 3-stage framework for spatio-temporal probabilistic post-processing and seam harmonization of multi-year satellite land-cover probability cubes (**Landsat 30 m** and **Sentinel-2 10 m**). Developed and benchmarked on **MapBiomas** national pasture mapping across Brazil, it is general-purpose and applicable to any probabilistic land-cover class.

Replacing traditional multidimensional median filters (`5×3×3`), **COHERA** integrates three complementary submodules:
1. **`cohera.tlmg` — Stage 1 (*Transition Learning Multidimensional Gap*):** center-contrast spatial encoder (`Contrast3x3` at 30 m; `DualRing5x5` at 10 m), clear-observation reliability gate (24-month useful-scene `n_obs`), `BiGRU + Self-Attention`, and biome-conditioned `Linear-Chain CRF`.
2. **`cohera.guards` — Stage 2 (Spatial & Morphological Guards):** edge-aware bilateral *Potts-MRF*, persistent center-pixel veto, temporal linear valley guard (*Frangi Vesselness* + *Black Top-Hat*), guarded 8-connected sieve, surgical **Filament v2** road/pivot-ring filter (10 m), and strict **zero temporal oscillations** (`010`, `101`, `11011`, `110011`, `1100011 = 0`).
3. **`cohera.tps` — Stage 3 (Optional / Standalone — *Tile Probability Seam*):** radiometric and model seam harmonization across orbital tiling grids (Landsat WRS-2 scenes and IBGE 1:250k charts) via 2-pass exact-BC *Screened Poisson* in pixelwise median log-odds with a *Step-vs-Slope* guard and zero spatial blurring.

> 📖 **Full methodology, mathematical formulation, interactive diagrams, visual proofs, and 16 verified DOI references:** visit **[vieiramesquita.github.io/COHERA](https://vieiramesquita.github.io/COHERA/)** (or read the [Executive & Scientific Guide](docs/EXECUTIVE_SCIENTIFIC_GUIDE.md)).

---

## Key Audited Results

| Sensor / Scope | Pipeline | OA (`85k`) | F1 (`85k`) | UA (`85k`) | PA (`85k`) | `0→1` Trans. | Oscillations |
|---|---|---:|---:|---:|---:|---:|---:|
| **Landsat 30 m** · Brazil (1984–2025) | `5×3×3` Median | 92.05% | 80.54% | 88.14% | 74.15% | 26.17% | `5,913+` |
| **Landsat 30 m** · Brazil (1984–2025) | **`COHERA-L30`** (`TLMG v3 + TPS v2`) | **92.91%** | **82.88%** (`+2.34`) | **89.24%** | **77.36%** | **41.61%** (`+15.44`) | **`0`** |
| **Sentinel-2 10 m** · Cerrado (2020–2025, OOS-10m) | `tsmedian 5×3×3` | 92.86% | 87.84% | 94.40% | 82.14% | 14.02% (`64k`) | `67` |
| **Sentinel-2 10 m** · Cerrado (2020–2025, OOS-10m) | **`COHERA-S2`** (`v2_noroads`) | **93.16%** | **88.41%** (`+0.57`) | **94.51%** | **83.06%** | **17.74%** (`64k`) | **`0`** |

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

# Stage 2: Surgical road/pivot-ring filament filter (v2) + strict zero oscillations
clean_bin, removed = guards.surgical_filament_road_filter_v2(bin_2d, raw_tmed3_f)
clean_series = guards.enforce_zero_oscillations(binary_stack_tyx, axis=0)

# Stage 3 (integrated or standalone): TPS — Tile Probability Seam
delta, d1, d2 = tps.solve_two_pass_tps(
    tile_ids=scene_grid_960m,
    prob_sub_u8=prob_240m_nearest,
    decay_px=20.8,
    max_sameclass_dp=45.0,
)
```

---

## Repository Structure

```text
COHERA/
├── .github/workflows/ci.yml             # Automated CI (Python 3.10 & 3.12)
├── cohera/                              # Installable Python package
│   ├── tlmg.py                          # Stage 1: TLMG_L30_BiGRU_CRF, TLMG_S2_BiGRU_CRF, BiomeLinearChainCRF
│   ├── guards.py                        # Stage 2: Bilateral Potts-MRF, Frangi + Top-Hat, Sieve, Filament v2, Zero-Osc
│   ├── presets.py & cli.py              # YAML preset loader and `cohera` CLI
│   └── tps/screened_poisson.py          # Stage 3 / Standalone: TPS (Tile Probability Seam)
├── configs/                             # Presets (cohera_landsat30, cohera_s2_10m) & expert_priors.yaml
├── docs/                                # GitHub Pages site (index.html) & Executive Scientific Guide
├── examples/                            # Self-contained quickstart (quickstart_cohera.py)
├── tests/                               # Automated unit test suite (test_cohera.py)
├── CITATION.cff                         # GitHub citation metadata
└── pyproject.toml
```

## License

Released under the [MIT License](LICENSE).
