"""TPS — Tile Probability Seam Harmonization Module (Stage 3 of TLMG Filter, also standalone).

Eliminates radiometric and per-scene/per-chart model seams across orbital tiling grids
(Landsat WRS-2 scenes, IBGE 1:250k charts, Sentinel-2 MGRS tiles) without spatial blurring:
  1. True Pixelwise Median-Logit coarse aggregation (avoids Jensen's inequality flattening).
  2. Step-vs-Slope Natural-Gradient Guard + optional Same-Class Border Guard (|p_A - p_B| < dp_max).
  3. Soft Trigger (ignores well-aligned borders below `trigger_tau` log-odds).
  4. 2-Pass Iterative Exact-BC Screened Poisson PDE (decay length L = 20-22 km).
  5. Temporal smoothing [0.2, 0.6, 0.2] + Monotonic MRF-Safe high-res application.
"""
from tlmg_filter.tps.screened_poisson import (
    safe_logit_u8,
    solve_screened_poisson_pass,
    solve_two_pass_tps,
    smooth_temporal_offsets,
    apply_monotonic_tps_tile,
)

__all__ = [
    "safe_logit_u8",
    "solve_screened_poisson_pass",
    "solve_two_pass_tps",
    "smooth_temporal_offsets",
    "apply_monotonic_tps_tile",
]
