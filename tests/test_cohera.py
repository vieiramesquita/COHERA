"""Unit tests for COHERA (`cohera.tlmg`, `cohera.guards`, `cohera.tps`, and presets)."""
import numpy as np
import torch
from cohera import (
    __version__,
    list_presets,
    load_preset,
    TLMG_L30_BiGRU_CRF,
    TLMG_S2_BiGRU_CRF,
    enforce_zero_oscillations,
    guarded_sieve_2d,
    surgical_filament_road_filter_v2,
    tps,
)


def test_presets():
    assert "landsat30" in list_presets()
    assert "sentinel2_10m" in list_presets()
    c_l30 = load_preset("landsat30")
    c_s2 = load_preset("sentinel2_10m")
    assert c_l30["pixel_size_m"] == 30.0
    assert c_s2["pixel_size_m"] == 10.0
    assert c_s2["postproc"]["filament_v2"]["enabled"] is True


def test_models_forward():
    # Landsat 30 m model
    m_l30 = TLMG_L30_BiGRU_CRF(num_biomes=6, hidden=32, use_nobs=True)
    win3 = torch.rand(4, 10, 3, 3)
    val3 = torch.ones(4, 10, 3, 3)
    aux = torch.zeros(4, 10, 2); aux[:, :, 1] = 0.51
    obs = torch.zeros(4, 10, 6)
    bio = torch.tensor([0, 1, 2, 3])
    em, marg = m_l30(win3, val3, aux, obs, bio)
    assert em.shape == (4, 10, 2)
    assert marg.shape == (4, 10, 2)
    assert torch.allclose(marg.sum(dim=-1), torch.ones(4, 10), atol=1e-4)

    # Sentinel-2 10 m DualRing5x5 model
    m_s2 = TLMG_S2_BiGRU_CRF(encoder_type="dual5x5", num_biomes=6, hidden=32)
    win5 = torch.rand(4, 6, 5, 5)
    val5 = torch.ones(4, 6, 5, 5)
    aux6 = torch.zeros(4, 6, 2); aux6[:, :, 1] = 0.51
    em2, marg2 = m_s2(win5, val5, aux6, bio)
    assert em2.shape == (4, 6, 2)
    assert torch.allclose(marg2.sum(dim=-1), torch.ones(4, 6), atol=1e-4)


def test_zero_oscillations():
    seqs = np.array([
        [0, 1, 0, 0, 0, 0, 0],  # 010 -> 000
        [1, 0, 1, 1, 1, 1, 1],  # 101 -> 111
        [1, 1, 0, 1, 1, 0, 0],  # 11011 -> 11111
        [1, 1, 0, 0, 1, 1, 0],  # 110011 -> 111111
        [1, 1, 0, 0, 0, 1, 1],  # 1100011 -> 1111111 (when raw_prob is None or gap >= 0.15)
        [0, 0, 1, 1, 0, 0, 0],  # 001100 -> 0000000 (symmetric 2-yr false pulse!)
        [0, 0, 0, 1, 1, 1, 1],  # real 0->1 transition (must stay untouched!)
    ], dtype=np.uint8)
    fixed = enforce_zero_oscillations(seqs, axis=-1)
    assert fixed[0].sum() == 0
    assert fixed[1].sum() == 7
    assert (fixed[2, :5] == 1).all()
    assert (fixed[3, :6] == 1).all()
    assert (fixed[4] == 1).all()
    assert fixed[5].sum() == 0
    assert np.array_equal(fixed[6], seqs[6])

    # Test probability-gated 1100011 (real ILP < 0.15 preserved) and 60/40 boundary guards!
    seqs_b = np.array([
        [1, 1, 0, 0, 0, 1, 1],  # real 3-yr ILP gap (raw=0.05 < 0.15 -> preserved!)
        [1, 0, 0, 0, 0, 0, 0],  # ^100 uncertain (raw[0]=0.52 < 0.60 -> 0)
        [1, 0, 0, 0, 0, 0, 0],  # ^100 confident (raw[0]=0.82 >= 0.60 -> kept!)
        [0, 0, 0, 0, 0, 0, 1],  # 001$ uncertain (raw[-1]=0.55 < 0.60 -> 0)
        [0, 0, 0, 0, 0, 0, 1],  # 001$ confident (raw[-1]=0.78 >= 0.60 -> kept!)
        [1, 1, 1, 1, 1, 1, 0],  # 110$ uncertain (raw[-1]=0.48 > 0.40 -> 1)
        [1, 1, 1, 1, 1, 1, 0],  # 110$ confident (raw[-1]=0.22 <= 0.40 -> kept!)
    ], dtype=np.uint8)
    raw_b = np.array([
        [0.90, 0.90, 0.05, 0.05, 0.05, 0.90, 0.90],
        [0.52, 0.10, 0.10, 0.10, 0.10, 0.10, 0.10],
        [0.82, 0.10, 0.10, 0.10, 0.10, 0.10, 0.10],
        [0.10, 0.10, 0.10, 0.10, 0.10, 0.10, 0.55],
        [0.10, 0.10, 0.10, 0.10, 0.10, 0.10, 0.78],
        [0.90, 0.90, 0.90, 0.90, 0.90, 0.90, 0.48],
        [0.90, 0.90, 0.90, 0.90, 0.90, 0.90, 0.22],
    ], dtype=np.float32)
    fb = enforce_zero_oscillations(seqs_b, axis=-1, raw_prob=raw_b, gap3_min_raw_prob=0.15, boundary_hi=0.60, boundary_lo=0.40)
    assert np.array_equal(fb[0], seqs_b[0])   # real ILP preserved!
    assert fb[1, 0] == 0                      # uncertain ^100 removed
    assert fb[2, 0] == 1                      # confident ^100 kept
    assert fb[3, -1] == 0                     # uncertain 001$ removed
    assert fb[4, -1] == 1                     # confident 001$ kept
    assert fb[5, -1] == 1                     # uncertain 110$ restored
    assert fb[6, -1] == 0                     # confident 110$ kept


def test_surgical_filament_v2():
    # Create synthetic 100x100 scene with:
    #   (a) a wide 30x30 pasture block (must stay 100% intact!)
    #   (b) a skinny 2x50 px road filament shooting out with raw_prob=0.60 (must be removed!)
    b = np.zeros((100, 100), dtype=np.uint8)
    b[10:40, 10:40] = 1
    b[25:27, 40:90] = 1  # 500 m long, 20 m wide road!
    raw = np.where(b == 1, 0.90, 0.05).astype(np.float32)
    raw[25:27, 40:90] = 0.60

    out, rm = surgical_filament_road_filter_v2(b, raw)
    # Wide pasture block stays 100% intact
    assert out[10:40, 10:40].mean() == 1.0
    # Long skinny road filament removed
    assert rm[25:27, 44:90].mean() > 0.90


def test_tps_screened_poisson_reduces_seam():
    # Synthetic 2-scene coarse grid (40 x 40) with a sharp artificial seam at x = 20
    # Left scene (id=0): prob = 40%, Right scene (id=1): prob = 70%
    H, W = 40, 40
    k_sub = 4
    tile_ids = np.zeros((H, W), dtype=np.int16)
    tile_ids[:, 20:] = 1
    p_sub = np.full((H * k_sub, W * k_sub), 40, dtype=np.uint8)
    p_sub[:, 20 * k_sub:] = 70

    d_tot, d1, d2 = tps.solve_two_pass_tps(
        tile_ids, p_sub, k_sub=k_sub, decay_px=10.0, along_sigma=1.5,
        pass1_max_offset=2.5, pass1_tau=0.15, pass2_max_offset=1.0, pass2_tau=0.20,
    )
    # Left side near seam should get positive lift (+), right side near seam should get negative pull (-)
    assert float(d_tot[20, 19]) > 0.30
    assert float(d_tot[20, 20]) < -0.30
    # Far interior should decay gently toward 0
    assert abs(float(d_tot[20, 0])) < abs(float(d_tot[20, 19]))


if __name__ == "__main__":
    test_presets()
    test_models_forward()
    test_zero_oscillations()
    test_surgical_filament_v2()
    test_tps_screened_poisson_reduces_seam()
    print(f"ALL TESTS PASSED for cohera v{__version__}!")
