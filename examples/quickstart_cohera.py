"""Self-contained quickstart demonstrating COHERA (TLMG + Guards + TPS) on synthetic data.

Runs anywhere (CPU or GPU, no external rasters required):
  1. Loads official YAML presets (`landsat30` and `sentinel2_10m`).
  2. Runs a forward pass of `cohera.tlmg.TLMG_S2_BiGRU_CRF` (Stage 1) on synthetic 5x5 patches.
  3. Demonstrates `cohera.guards.surgical_filament_road_filter_v2` removing a synthetic road filament
     while preserving a compact pasture block (Stage 2).
  4. Enforces strict zero temporal oscillations (`010`, `101`, `11011`, `110011`, `1100011 = 0`).
  5. Demonstrates standalone `cohera.tps.solve_two_pass_tps` harmonizing a tile-border seam
     via 2-Pass Exact-BC Screened Poisson in pixelwise median log-odds (Stage 3).
"""
import numpy as np
import torch

from cohera import (
    TLMG_S2_BiGRU_CRF,
    enforce_zero_oscillations,
    list_presets,
    load_preset,
    surgical_filament_road_filter_v2,
    tps,
)


def main():
    print("Available presets:", list_presets())
    cfg_s2 = load_preset("sentinel2_10m")
    print(f"Loaded preset: {cfg_s2['preset_name']} ({cfg_s2['sensor']} @ {cfg_s2['pixel_size_m']} m)")

    # 1. Stage 1: Forward pass of TLMG-S2 (DualRing5x5 + BiGRU + Self-Attention + Biome CRF)
    torch.manual_seed(42)
    model = TLMG_S2_BiGRU_CRF(encoder_type="dual5x5", num_biomes=6, hidden=32).eval()
    raw_5x5 = torch.rand(4, 6, 5, 5)          # (batch=4, T=6 yrs, 5x5 patch)
    valid = torch.ones(4, 6, 5, 5)
    aux = torch.zeros(4, 6, 2)
    aux[:, :, 1] = 0.51                       # regional threshold channel
    biomes = torch.tensor([2, 2, 0, 3])       # e.g., Cerrado, Amazon, Atlantic Forest
    with torch.no_grad():
        emissions, marginals = model(raw_5x5, valid, aux, biomes)
    p_past = marginals[:, :, 1]
    print(f"Stage 1 marginals shape={tuple(p_past.shape)}, range=[{p_past.min():.3f}, {p_past.max():.3f}]")

    # 2. Stage 2a: Surgical Filament-Only v2 Road Filter
    bin_2d = np.zeros((100, 100), dtype=np.uint8)
    bin_2d[10:40, 10:40] = 1                  # real 300x300 m pasture block (preserved)
    bin_2d[25:27, 40:90] = 1                  # 20 m x 500 m road filament (removed)
    raw_tmed3 = np.where(bin_2d == 1, 0.90, 0.05).astype(np.float32)
    raw_tmed3[25:27, 40:90] = 0.60

    clean_bin, removed = surgical_filament_road_filter_v2(bin_2d, raw_tmed3)
    print(
        f"Stage 2a Filament v2: pasture kept={clean_bin[10:40, 10:40].mean()*100:.1f}%, "
        f"road removed={removed[25:27, 44:90].mean()*100:.1f}%"
    )

    # 3. Stage 2b: Strict Zero Temporal Oscillations + 60/40 Raw Boundary Guards
    noisy_series = np.array([
        [0, 1, 0, 0, 0, 0, 0],  # 1-yr pulse (0->1->0) -> 0
        [1, 1, 0, 0, 0, 1, 1],  # 3-yr gap inside consolidated pasture -> kept as Pasture (1)
        [0, 0, 1, 1, 0, 0, 0],  # symmetric 2-yr false pulse (0->0->1->1->0->0) -> 0
        [0, 0, 0, 0, 0, 0, 1],  # uncertain final-year spike (raw=0.55 < 0.60) -> 0
    ], dtype=np.uint8)
    raw_series = np.array([
        [0.10, 0.62, 0.10, 0.10, 0.10, 0.10, 0.10],
        [0.90, 0.90, 0.05, 0.05, 0.05, 0.90, 0.90],
        [0.10, 0.10, 0.65, 0.65, 0.10, 0.10, 0.10],
        [0.10, 0.10, 0.10, 0.10, 0.10, 0.10, 0.55],
    ], dtype=np.float32)
    clean_series = enforce_zero_oscillations(
        noisy_series, axis=-1, raw_prob=raw_series,
        remove_001100=True, gap3_min_raw_prob=None, boundary_hi=0.60, boundary_lo=0.40,
    )
    print("Stage 2b Zero-Oscillations + Boundary Guards:\n", clean_series)

    # 4. Stage 3 / Standalone: TPS (Tile Probability Seam)
    tile_ids = np.zeros((40, 40), dtype=np.int16)
    tile_ids[:, 20:] = 1
    prob_sub = np.full((160, 160), 40, dtype=np.uint8)
    prob_sub[:, 80:] = 70  # artificial +30 pp seam across scene border

    delta, _, _ = tps.solve_two_pass_tps(
        tile_ids=tile_ids,
        prob_sub_u8=prob_sub,
        k_sub=4,
        decay_px=10.0,
        pass1_tau=0.15,
    )
    print(f"Stage 3 TPS seam correction: left border={delta[20, 19]:+.3f}, right border={delta[20, 20]:+.3f} log-odds")


if __name__ == "__main__":
    main()
