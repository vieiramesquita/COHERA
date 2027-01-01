"""Core Exact-BC Screened Poisson PDE solver for TPS (Tile Probability Seam) harmonization."""
import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.linalg import spsolve


def safe_logit_u8(p_u8, eps=0.02):
    """Convert uint8 probability (0..100) to clipped float32 log-odds."""
    p = np.clip(p_u8.astype(np.float32) * 0.01, eps, 1.0 - eps)
    return np.log(p / (1.0 - p))


def solve_screened_poisson_pass(
    tile_ids,
    logit_grid,
    valid_mask,
    prob_grid,
    decay_px=22.9,
    along_sigma=2.0,
    max_offset=3.2,
    trigger_tau=0.25,
    slope_weight=0.50,
    min_active_prob=12.0,
    max_sameclass_dp=None,
):
    """Solve one pass of Exact-BC Screened Poisson `(kappa^2 - Laplacian) delta = 0` per tile.

    Parameters
    ----------
    tile_ids : (H, W) int array
        Integer scene/chart ID per coarse cell (< 0 = outside valid grid).
    logit_grid : (H, W) float32 array
        Median log-odds per coarse cell.
    valid_mask : (H, W) bool array
        Valid data cells.
    prob_grid : (H, W) float32 array
        Median probability (0..100) per coarse cell.
    decay_px : float
        Screened Poisson decay length in coarse grid pixels (e.g. 22 km / 0.96 km ~= 22.9).
    along_sigma : float
        Gaussian smoothing sigma along tile border (in coarse cells).
    max_offset : float
        Maximum absolute log-odds correction cap.
    trigger_tau : float
        Soft-threshold trigger in log-odds; seams smaller than `trigger_tau` stay untouched.
    slope_weight : float
        Step-vs-Slope natural ecological gradient subtraction weight (0.50 default).
    min_active_prob : float
        Minimum probability on at least one side of the border to estimate a seam.
    max_sameclass_dp : float or None
        Optional Same-Class Border Guard (e.g. 45.0 pp for Sentinel-2 10 m) that ignores
        sharp land-cover cliffs (e.g. forest vs pasture) aligned with a chart boundary.
    """
    H, W = tile_ids.shape
    bc_val = np.zeros((H, W), dtype=np.float32)
    bc_wt = np.zeros((H, W), dtype=np.float32)

    for dy, dx in [(0, 1), (1, 0)]:
        s1 = tile_ids[:H - dy, :W - dx]
        s2 = tile_ids[dy:, dx:]
        v_pair = valid_mask[:H - dy, :W - dx] & valid_mask[dy:, dx:] & (s1 >= 0) & (s2 >= 0) & (s1 != s2)
        ys, xs = np.nonzero(v_pair)
        for yp, xp in zip(ys, xs):
            a, b = int(s1[yp, xp]), int(s2[yp, xp])
            va_n, vb_n, pa_n, pb_n = [], [], [], []
            va_f, vb_f = [], []
            for k in range(6):
                ya, xa = yp - k * dy, xp - k * dx
                yb, xb = yp + (k + 1) * dy, xp + (k + 1) * dx
                if 0 <= ya < H and 0 <= xa < W and tile_ids[ya, xa] == a and valid_mask[ya, xa]:
                    if k < 3:
                        va_n.append(logit_grid[ya, xa]); pa_n.append(prob_grid[ya, xa])
                    else:
                        va_f.append(logit_grid[ya, xa])
                if 0 <= yb < H and 0 <= xb < W and tile_ids[yb, xb] == b and valid_mask[yb, xb]:
                    if k < 3:
                        vb_n.append(logit_grid[yb, xb]); pb_n.append(prob_grid[yb, xb])
                    else:
                        vb_f.append(logit_grid[yb, xb])
            if len(va_n) < 2 or len(vb_n) < 2:
                continue
            pa_m, pb_m = float(np.median(pa_n)), float(np.median(pb_n))
            if max(pa_m, pb_m) < min_active_prob:
                continue
            if max_sameclass_dp is not None:
                if min(pa_m, pb_m) < 8.0 or abs(pa_m - pb_m) >= max_sameclass_dp:
                    continue

            la_n, lb_n = float(np.median(va_n)), float(np.median(vb_n))
            dl_raw = la_n - lb_n

            g_nat = 0.0
            if len(va_f) >= 2 and len(vb_f) >= 2:
                ga = la_n - float(np.median(va_f))
                gb = float(np.median(vb_f)) - lb_n
                if (ga * dl_raw > 0) and (gb * dl_raw > 0):
                    g_nat = 0.5 * (ga + gb)

            sgn = 1.0 if dl_raw >= 0 else -1.0
            mag = max(0.0, abs(dl_raw) - slope_weight * abs(g_nat))
            mag_trig = max(0.0, mag - trigger_tau)
            dl = sgn * min(mag_trig, 2.0 * max_offset)

            bc_val[yp, xp] += -0.5 * dl
            bc_wt[yp, xp] += 1.0
            bc_val[yp + dy, xp + dx] += +0.5 * dl
            bc_wt[yp + dy, xp + dx] += 1.0

    delta_field = np.zeros((H, W), dtype=np.float32)
    kappa2 = 1.0 / (decay_px * decay_px)
    for sid in np.unique(tile_ids):
        if sid < 0:
            continue
        smask = (tile_ids == sid)
        s_wt = np.where(smask, bc_wt, 0.0)
        if s_wt.sum() < 3.0:
            continue
        ys_a, xs_a = np.nonzero(smask)
        r0, r1 = int(ys_a.min()), int(ys_a.max()) + 1
        c0, c1 = int(xs_a.min()), int(xs_a.max()) + 1
        sm = smask[r0:r1, c0:c1]
        sw = s_wt[r0:r1, c0:c1]
        sv = np.where(sm, bc_val[r0:r1, c0:c1], 0.0)
        num_s = ndimage.gaussian_filter(sv, sigma=along_sigma)
        den_s = ndimage.gaussian_filter(sw, sigma=along_sigma)
        is_bc = (sw > 0) & (den_s > 1e-4)
        bc_smooth = np.where(is_bc, np.clip(num_s / np.maximum(den_s, 1e-6), -max_offset, max_offset), 0.0)
        if float(np.abs(bc_smooth).max()) < 0.04:
            continue

        hs, ws = sm.shape
        py, px = np.nonzero(sm)
        n_pix = len(py)
        idx_map = np.full((hs, ws), -1, dtype=np.int32)
        idx_map[py, px] = np.arange(n_pix, dtype=np.int32)

        bc_flat = is_bc[py, px]
        interior = ~bc_flat
        rows_l, cols_l, vals_l = [], [], []
        deg = np.zeros(n_pix, dtype=np.float64)
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            ny, nx = py + dy, px + dx
            inb = interior & (ny >= 0) & (ny < hs) & (nx >= 0) & (nx < ws)
            ks = np.flatnonzero(inb)
            if len(ks) == 0:
                continue
            kd = idx_map[ny[ks], nx[ks]]
            ok = (kd >= 0)
            rows_l.append(ks[ok]); cols_l.append(kd[ok]); vals_l.append(np.full(int(ok.sum()), -1.0))
            deg[ks[ok]] += 1.0

        diag = np.where(bc_flat, 1.0, deg + kappa2)
        rows_l.append(np.arange(n_pix, dtype=np.int32))
        cols_l.append(np.arange(n_pix, dtype=np.int32))
        vals_l.append(diag)
        rhs = np.where(bc_flat, bc_smooth[py, px].astype(np.float64), 0.0)
        A_s = sparse.csc_matrix((np.concatenate(vals_l), (np.concatenate(rows_l), np.concatenate(cols_l))), shape=(n_pix, n_pix))
        sol = spsolve(A_s, rhs)
        delta_field[py + r0, px + c0] = np.clip(sol, -max_offset, max_offset).astype(np.float32)

    return delta_field


def solve_two_pass_tps(
    tile_ids,
    prob_sub_u8,
    k_sub=4,
    decay_px=22.9,
    along_sigma=2.0,
    pass1_max_offset=3.2,
    pass1_tau=0.25,
    pass2_max_offset=1.5,
    pass2_tau=0.35,
    slope_weight=0.50,
    max_sameclass_dp=None,
):
    """Run 2-Pass Iterative Exact-BC Screened Poisson on an un-averaged subsampled probability grid."""
    ch, cw = tile_ids.shape
    p_sub = prob_sub_u8[:ch * k_sub, :cw * k_sub]
    p_blk = p_sub.reshape(ch, k_sub, cw, k_sub).transpose(0, 2, 1, 3).reshape(ch, cw, k_sub * k_sub)
    valid_c = ((p_blk != 255).sum(axis=2) >= (k_sub * k_sub) // 2)
    pr_med = np.median(np.where(p_blk == 255, 0, p_blk), axis=2).astype(np.float32)
    lg_0 = safe_logit_u8(pr_med)

    sc = tile_ids.copy()
    miss = valid_c & (sc < 0)
    if np.any(miss):
        _, idx = ndimage.distance_transform_edt(sc < 0, return_indices=True)
        sc[miss] = sc[idx[0][miss], idx[1][miss]]

    d1 = solve_screened_poisson_pass(
        sc, lg_0, valid_c, pr_med, decay_px=decay_px, along_sigma=along_sigma,
        max_offset=pass1_max_offset, trigger_tau=pass1_tau, slope_weight=slope_weight,
        max_sameclass_dp=max_sameclass_dp,
    )
    lg_1 = lg_0 + d1
    pr_1 = (100.0 / (1.0 + np.exp(-np.clip(lg_1, -12.0, 12.0)))).astype(np.float32)
    d2 = solve_screened_poisson_pass(
        sc, lg_1, valid_c, pr_1, decay_px=decay_px, along_sigma=along_sigma,
        max_offset=pass2_max_offset, trigger_tau=pass2_tau, slope_weight=slope_weight,
        max_sameclass_dp=max_sameclass_dp,
    )
    return np.clip(d1 + d2, -(pass1_max_offset + 0.5), pass1_max_offset + 0.5).astype(np.float32), d1, d2


def smooth_temporal_offsets(deltas_tyx, weights=(0.2, 0.6, 0.2)):
    """Apply symmetric 3-year temporal smoothing to the TPS log-odds offset stack (T, H, W)."""
    T = deltas_tyx.shape[0]
    w_prev, w_curr, w_next = weights
    out = np.empty_like(deltas_tyx)
    for t in range(T):
        out[t] = w_prev * deltas_tyx[max(0, t - 1)] + w_curr * deltas_tyx[t] + w_next * deltas_tyx[min(T - 1, t + 1)]
    return out


def apply_monotonic_tps_tile(bin_2d, prob_u8_2d, delta_2d, thr_up=0.60, thr_down=0.56, min_promote_prob=15):
    """Monotonic MRF-safe high-res TPS update:
      - Positive offset (+delta) can ONLY promote 0 -> 1 (never deletes existing pasture or road vetoes).
      - Negative offset (-delta) can ONLY demote 1 -> 0 (never invents pasture).
    """
    out = bin_2d.copy()
    valid = (prob_u8_2d != 255)
    lg = safe_logit_u8(np.where(valid, prob_u8_2d, 0)) + delta_2d
    thr_up_l = np.log(thr_up / (1.0 - thr_up))
    thr_dn_l = np.log(thr_down / (1.0 - thr_down))

    prom = valid & (out == 0) & (delta_2d > 0.08) & (prob_u8_2d >= min_promote_prob) & (lg >= thr_up_l)
    demo = valid & (out == 1) & (delta_2d < -0.08) & (lg < thr_dn_l)
    out[prom] = 1
    out[demo] = 0
    return out, int(prom.sum()), int(demo.sum())
