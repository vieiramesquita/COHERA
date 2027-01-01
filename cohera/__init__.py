"""COHERA — Contextual Harmonization & Ecological Regularization Architecture.

A modular 3-stage spatio-temporal probabilistic post-processing and harmonization framework
for multi-year satellite land-cover probability cubes (Landsat 30 m & Sentinel-2 10 m):
  - Stage 1 (`cohera.tlmg`): Biome-conditioned BiGRU + Self-Attention + Linear-Chain CRF
    (Transition Learning Multidimensional Gap models: `TLMG_L30_BiGRU_CRF` and `TLMG_S2_BiGRU_CRF`).
  - Stage 2 (`cohera.guards`): Edge-aware Bilateral Potts-MRF, temporal multiscale Frangi Vesselness
    + Black Top-Hat linear guard, guarded asymmetric sieve, Surgical Filament-Only v2 road filter,
    and strict zero temporal oscillations (`010`, `101`, `11011`, `110011`, `1100011 = 0`).
  - Stage 3 (`cohera.tps`, optional / standalone): Tile Probability Seam (TPS) harmonization via
    2-Pass Iterative Exact-BC Screened Poisson in pixelwise median log-odds.
"""

__version__ = "1.2.0"

from cohera import tlmg, guards, tps
from cohera.presets import load_preset, list_presets
from cohera.tlmg import (
    BiomeLinearChainCRF,
    ObservationReliabilityGate,
    Contrast3x3SpatialEncoder,
    DualRing5x5SpatialEncoder,
    TLMG_L30_BiGRU_CRF,
    TLMG_S2_BiGRU_CRF,
)
from cohera.guards import (
    enforce_zero_oscillations,
    guarded_sieve_2d,
    surgical_filament_road_filter_v2,
    gpu_mrf_and_valley_candidates,
)

__all__ = [
    "__version__",
    "tlmg",
    "guards",
    "tps",
    "load_preset",
    "list_presets",
    "BiomeLinearChainCRF",
    "ObservationReliabilityGate",
    "Contrast3x3SpatialEncoder",
    "DualRing5x5SpatialEncoder",
    "TLMG_L30_BiGRU_CRF",
    "TLMG_S2_BiGRU_CRF",
    "enforce_zero_oscillations",
    "guarded_sieve_2d",
    "surgical_filament_road_filter_v2",
    "gpu_mrf_and_valley_candidates",
]
