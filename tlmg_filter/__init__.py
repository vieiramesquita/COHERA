"""TLMG Filter — Transition Learning Multidimensional Gap Filter + TPS (Tile Probability Seam).

A modular spatio-temporal probabilistic post-processing library for multi-year satellite land-cover
classification (Landsat 30 m and Sentinel-2 10 m), combining:
  - Stage 1: Biome-conditioned BiGRU + Self-Attention + Linear-Chain CRF (TLMG-L30 / TLMG-S2)
  - Stage 2: Edge-aware Bilateral Potts-MRF, temporal multiscale Frangi + Black Top-Hat linear guard
             (zero static OSM), Surgical Filament-Only v2 road filter, guarded sieve, and strict
             zero temporal oscillations (010, 101, 11011, 110011, 1100011 = 0).
  - Stage 3 (Optional / Standalone): `tlmg_filter.tps` — Tile Probability Seam harmonization via
             2-Pass Iterative Exact-BC Screened Poisson in pixelwise median log-odds.
"""

__version__ = "1.0.1"

from tlmg_filter.presets import load_preset, list_presets
from tlmg_filter.models import (
    BiomeLinearChainCRF,
    ObservationReliabilityGate,
    Contrast3x3SpatialEncoder,
    DualRing5x5SpatialEncoder,
    TLMG_L30_BiGRU_CRF,
    TLMG_S2_BiGRU_CRF,
)
from tlmg_filter.postproc import (
    enforce_zero_oscillations,
    guarded_sieve_2d,
    surgical_filament_road_filter_v2,
    gpu_mrf_and_valley_candidates,
)
from tlmg_filter import tps

__all__ = [
    "__version__",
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
    "tps",
]
