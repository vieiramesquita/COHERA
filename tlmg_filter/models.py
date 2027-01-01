"""Neural Spatio-Temporal Transition Models for TLMG Filter (Landsat 30 m & Sentinel-2 10 m).

Architectures:
  - `TLMG_L30_BiGRU_CRF`: 3x3 Center-Contrast Encoder (90 m x 90 m) + Observation-Reliability Gate
    (24-month useful-scene `n_obs` + sensor regime) + 2-Layer BiGRU + 4-Head Self-Attention +
    Residual Raw-Logit Skip + Biome Linear-Chain CRF.
  - `TLMG_S2_BiGRU_CRF`: Dual-Ring 5x5 Center-Contrast Encoder (inner 30 m ring-8 + outer 50 m
    ring-16) + 2-Layer BiGRU + 4-Head Self-Attention + Residual Raw-Logit Skip + Biome CRF.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class BiomeLinearChainCRF(nn.Module):
    """Exact 2-state Linear-Chain CRF with per-biome learnable transition matrices anchored
    to Empirical Bayes / ecological domain priors."""

    def __init__(self, num_biomes=6, init_log_trans=None, learnable=True):
        super().__init__()
        self.num_biomes = num_biomes
        if init_log_trans is not None:
            init_t = torch.tensor(init_log_trans, dtype=torch.float32)
        else:
            init_t = torch.tensor([[[-0.01, -4.5], [-4.0, -0.02]]] * num_biomes, dtype=torch.float32)

        self.register_buffer("prior_trans", init_t.clone())
        self.raw_scale = nn.Parameter(torch.tensor(0.15, dtype=torch.float32))
        if learnable:
            self.delta_trans = nn.Parameter(torch.zeros_like(init_t))
        else:
            self.register_buffer("delta_trans", torch.zeros_like(init_t))
        self.start_pot = nn.Parameter(torch.zeros(num_biomes, 2))

    def effective_trans(self):
        return F.softplus(self.raw_scale) * self.prior_trans + self.delta_trans

    def _get_trans(self, biome_ids):
        return self.effective_trans()[biome_ids]

    def prior_reg_loss(self, biome_weights=None):
        diff = self.delta_trans ** 2
        if biome_weights is not None:
            return (diff * biome_weights.view(-1, 1, 1)).mean()
        return diff.mean()

    def forward_backward(self, emissions, biome_ids):
        N, T, C = emissions.shape
        trans = self._get_trans(biome_ids)
        start = self.start_pot[biome_ids]

        alpha = []
        a_t = start + emissions[:, 0, :]
        alpha.append(a_t)
        for t in range(1, T):
            a_t = torch.logsumexp(a_t.unsqueeze(2) + trans, dim=1) + emissions[:, t, :]
            alpha.append(a_t)
        alpha = torch.stack(alpha, dim=1)
        log_Z = torch.logsumexp(alpha[:, -1, :], dim=1)

        beta = [None] * T
        b_t = torch.zeros(N, C, device=emissions.device, dtype=emissions.dtype)
        beta[-1] = b_t
        for t in range(T - 2, -1, -1):
            scores = trans + (emissions[:, t + 1, :] + b_t).unsqueeze(1)
            b_t = torch.logsumexp(scores, dim=2)
            beta[t] = b_t
        beta = torch.stack(beta, dim=1)

        log_marg = alpha + beta - log_Z.view(N, 1, 1)
        return torch.exp(log_marg), log_Z

    def masked_nll_loss(self, emissions, targets, biome_ids, sample_weights=None):
        N, T, C = emissions.shape
        trans = self._get_trans(biome_ids)
        start = self.start_pot[biome_ids]
        mask_val = torch.full((N, C), -1e9, device=emissions.device, dtype=emissions.dtype)

        def clamp_step(score, y_t):
            is_obs = (y_t >= 0)
            y_safe = y_t.clamp(0, 1)
            obs_mask = F.one_hot(y_safe, num_classes=2).to(score.dtype)
            clamped = torch.where(obs_mask > 0.5, score, mask_val)
            return torch.where(is_obs.unsqueeze(1), clamped, score)

        a_free = start + emissions[:, 0, :]
        a_clamp = clamp_step(start + emissions[:, 0, :], targets[:, 0])
        for t in range(1, T):
            a_free = torch.logsumexp(a_free.unsqueeze(2) + trans, dim=1) + emissions[:, t, :]
            a_clamp = torch.logsumexp(a_clamp.unsqueeze(2) + trans, dim=1) + emissions[:, t, :]
            a_clamp = clamp_step(a_clamp, targets[:, t])

        log_Z_free = torch.logsumexp(a_free, dim=1)
        log_Z_clamp = torch.logsumexp(a_clamp, dim=1)
        nll = (log_Z_free - log_Z_clamp) / (targets >= 0).float().sum(dim=1).clamp(min=1.0)
        if sample_weights is not None:
            return (nll * sample_weights).sum() / sample_weights.sum().clamp(min=1e-6)
        return nll.mean()

    @torch.no_grad()
    def viterbi_decode(self, emissions, biome_ids):
        N, T, _ = emissions.shape
        trans = self._get_trans(biome_ids)
        start = self.start_pot[biome_ids]
        dp = start + emissions[:, 0, :]
        backptrs = []
        for t in range(1, T):
            scores = dp.unsqueeze(2) + trans
            best_scores, best_prev = scores.max(dim=1)
            dp = best_scores + emissions[:, t, :]
            backptrs.append(best_prev)
        best_last = dp.argmax(dim=1)
        path = [best_last]
        for bp in reversed(backptrs):
            best_last = bp.gather(1, best_last.unsqueeze(1)).squeeze(1)
            path.append(best_last)
        path.reverse()
        return torch.stack(path, dim=1)


class ObservationReliabilityGate(nn.Module):
    """Modulates spatial emission features using 24-month useful-scene cloud-free observation
    counts (`n_obs`) and satellite sensor regime indicators."""

    def __init__(self, in_dim=6, feat_dim=24):
        super().__init__()
        self.gate = nn.Sequential(nn.Linear(in_dim, feat_dim), nn.Sigmoid())

    def forward(self, obs_seq, feat_seq):
        return feat_seq * (0.5 + self.gate(obs_seq))


class Contrast3x3SpatialEncoder(nn.Module):
    """3x3 Conv encoder + explicit Center-vs-Ring8 contrast features (Landsat 30 m flagship)."""

    def __init__(self, out_dim=24):
        super().__init__()
        self.c1 = nn.Conv2d(2, 16, kernel_size=3, padding=0)
        self.proj = nn.Sequential(nn.Linear(16 + 6, out_dim), nn.GELU())
        ring = torch.ones((1, 1, 3, 3), dtype=torch.float32)
        ring[0, 0, 1, 1] = 0.0
        self.register_buffer("ring_mask", ring)

    def forward(self, win, valid):
        N, T, _, _ = win.shape
        w3 = win[:, :, 1:4, 1:4] if win.shape[-1] == 5 else win
        v3 = valid[:, :, 1:4, 1:4] if valid.shape[-1] == 5 else valid
        p_c, v_c = w3[:, :, 1, 1], v3[:, :, 1, 1]
        rv = v3 * self.ring_mask
        rv_sum = rv.sum(dim=(-2, -1)).clamp(min=1.0)
        mean_r = (w3 * rv).sum(dim=(-2, -1)) / rv_sum
        max_r = torch.where(rv > 0.5, w3, torch.full_like(w3, -1.0)).amax(dim=(-2, -1)).clamp(min=0.0)
        v3_sum = v3.sum(dim=(-2, -1)).clamp(min=1.0)
        m3 = (w3 * v3).sum(dim=(-2, -1)) / v3_sum
        std3 = torch.sqrt((((w3 - m3.unsqueeze(-1).unsqueeze(-1)) ** 2) * v3).sum(dim=(-2, -1)).clamp(min=1e-6) / v3_sum)
        contrast = torch.stack([p_c, v_c, p_c - mean_r, p_c - max_r, mean_r, std3], dim=-1)
        x = torch.stack([w3, v3], dim=2).reshape(N * T, 2, 3, 3)
        h = self.proj(torch.cat([F.gelu(self.c1(x)).flatten(1), contrast.reshape(N * T, 6)], dim=-1))
        return h.reshape(N, T, -1)


class DualRing5x5SpatialEncoder(nn.Module):
    """Sentinel-2 10 m Dual-Ring Spatial Encoder (5x5 = 50 m x 50 m):
      - Inner 3x3 ring-8 (30 m): preserves sharp 10-20 m roads, creeks, and fence edges.
      - Outer 5x5 ring-16 (50 m): distinguishes isolated shade trees from gallery forests/APPs.
    """

    def __init__(self, out_dim=32):
        super().__init__()
        self.c3 = nn.Conv2d(2, 16, kernel_size=3, padding=0)
        self.c5 = nn.Conv2d(2, 16, kernel_size=5, padding=0)
        self.proj = nn.Sequential(nn.Linear(16 + 16 + 9, out_dim), nn.GELU())

        r8 = torch.zeros((1, 1, 5, 5), dtype=torch.float32)
        r8[0, 0, 1:4, 1:4] = 1.0
        r8[0, 0, 2, 2] = 0.0
        self.register_buffer("ring8_mask", r8)

        r16 = torch.ones((1, 1, 5, 5), dtype=torch.float32)
        r16[0, 0, 1:4, 1:4] = 0.0
        self.register_buffer("ring16_mask", r16)

        m3 = torch.zeros((1, 1, 5, 5), dtype=torch.float32)
        m3[0, 0, 1:4, 1:4] = 1.0
        self.register_buffer("win3_mask", m3)

    def forward(self, win5, valid5):
        N, T, _, _ = win5.shape
        p_c, v_c = win5[:, :, 2, 2], valid5[:, :, 2, 2]
        rv8 = valid5 * self.ring8_mask
        rv8_sum = rv8.sum(dim=(-2, -1)).clamp(min=1.0)
        mean_r8 = (win5 * rv8).sum(dim=(-2, -1)) / rv8_sum
        max_r8 = torch.where(rv8 > 0.5, win5, torch.full_like(win5, -1.0)).amax(dim=(-2, -1)).clamp(min=0.0)

        rv16 = valid5 * self.ring16_mask
        rv16_sum = rv16.sum(dim=(-2, -1)).clamp(min=1.0)
        mean_r16 = (win5 * rv16).sum(dim=(-2, -1)) / rv16_sum

        v3 = valid5 * self.win3_mask
        v3_sum = v3.sum(dim=(-2, -1)).clamp(min=1.0)
        m3 = (win5 * v3).sum(dim=(-2, -1)) / v3_sum
        std3 = torch.sqrt((((win5 - m3.unsqueeze(-1).unsqueeze(-1)) ** 2) * v3).sum(dim=(-2, -1)).clamp(min=1e-6) / v3_sum)

        v5_sum = valid5.sum(dim=(-2, -1)).clamp(min=1.0)
        m5 = (win5 * valid5).sum(dim=(-2, -1)) / v5_sum
        std5 = torch.sqrt((((win5 - m5.unsqueeze(-1).unsqueeze(-1)) ** 2) * valid5).sum(dim=(-2, -1)).clamp(min=1e-6) / v5_sum)

        contrast = torch.stack([p_c, v_c, p_c - mean_r8, p_c - max_r8, mean_r8, std3, p_c - mean_r16, mean_r16, std5], dim=-1)
        x5 = torch.stack([win5, valid5], dim=2).reshape(N * T, 2, 5, 5)
        h3 = F.gelu(self.c3(x5[:, :, 1:4, 1:4])).flatten(1)
        h5 = F.gelu(self.c5(x5)).flatten(1)
        h = self.proj(torch.cat([h3, h5, contrast.reshape(N * T, 9)], dim=-1))
        return h.reshape(N, T, -1)


class TLMG_L30_BiGRU_CRF(nn.Module):
    """Landsat 30 m Production Model (TLMG v3): 3x3 Center-Contrast + Observation Reliability Gate +
    2-Layer BiGRU + 4-Head Self-Attention + Residual Raw-Logit Skip + Biome Linear-Chain CRF."""

    def __init__(self, num_biomes=6, hidden=64, use_nobs=True, init_log_trans=None, dropout=0.15):
        super().__init__()
        self.use_nobs = use_nobs
        self.spatial_enc = Contrast3x3SpatialEncoder(out_dim=24)
        if use_nobs:
            self.rel_gate = ObservationReliabilityGate(in_dim=6, feat_dim=24)
        self.biome_emb = nn.Embedding(num_biomes, 8)
        in_dim = 24 + 2 + 8 + (6 if use_nobs else 0)
        self.in_proj = nn.Sequential(nn.Linear(in_dim, hidden), nn.LayerNorm(hidden), nn.GELU())
        self.bigru = nn.GRU(hidden, hidden, num_layers=2, batch_first=True, bidirectional=True, dropout=dropout)
        self.gru_proj = nn.Sequential(nn.Linear(hidden * 2, hidden), nn.LayerNorm(hidden), nn.GELU())
        self.attn = nn.MultiheadAttention(hidden, num_heads=4, dropout=dropout, batch_first=True)
        self.attn_norm = nn.LayerNorm(hidden)
        self.ffn = nn.Sequential(nn.Linear(hidden, hidden * 2), nn.GELU(), nn.Dropout(dropout), nn.Linear(hidden * 2, hidden))
        self.ffn_norm = nn.LayerNorm(hidden)
        self.head = nn.Linear(hidden, 2)
        self.skip_scale = nn.Parameter(torch.tensor(0.8))
        self.crf = BiomeLinearChainCRF(num_biomes=num_biomes, init_log_trans=init_log_trans, learnable=True)

    def _center_skip(self, win, valid, adj_thr):
        c = win.shape[-1] // 2
        p = win[:, :, c, c].clamp(0.01, 0.99)
        thr = adj_thr.clamp(0.10, 0.90)
        raw_logit = (torch.log(p / (1.0 - p)) - torch.log(thr / (1.0 - thr))) * valid[:, :, c, c]
        return torch.stack([-0.5 * raw_logit, 0.5 * raw_logit], dim=-1)

    def get_emissions(self, win, valid, aux_seq, obs_seq, biome_ids):
        N, T = win.shape[0], win.shape[1]
        sp = self.spatial_enc(win, valid)
        if self.use_nobs:
            sp = self.rel_gate(obs_seq, sp)
        parts = [sp, aux_seq, self.biome_emb(biome_ids).unsqueeze(1).expand(N, T, -1)]
        if self.use_nobs:
            parts.append(obs_seq)
        x = self.in_proj(torch.cat(parts, dim=-1))
        g, _ = self.bigru(x)
        h = x + self.gru_proj(g)
        a, _ = self.attn(h, h, h, need_weights=False)
        h = self.attn_norm(h + a)
        h = self.ffn_norm(h + self.ffn(h))
        return self.skip_scale * self._center_skip(win, valid, aux_seq[:, :, 1]) + self.head(h)

    def forward(self, win, valid, aux_seq, obs_seq, biome_ids):
        em = self.get_emissions(win, valid, aux_seq, obs_seq, biome_ids)
        marg, _ = self.crf.forward_backward(em, biome_ids)
        return em, marg


class TLMG_S2_BiGRU_CRF(nn.Module):
    """Sentinel-2 10 m Production Model (TLMG-S2): Dual-Ring 5x5 Center-Contrast + 2-Layer BiGRU +
    4-Head Self-Attention + Residual Raw-Logit Skip + Biome Linear-Chain CRF."""

    def __init__(self, encoder_type="dual5x5", num_biomes=6, hidden=64, init_log_trans=None, dropout=0.15):
        super().__init__()
        self.encoder_type = encoder_type
        if encoder_type == "dual5x5":
            self.spatial_enc = DualRing5x5SpatialEncoder(out_dim=32)
            sp_dim = 32
        else:
            self.spatial_enc = Contrast3x3SpatialEncoder(out_dim=24)
            sp_dim = 24
        self.biome_emb = nn.Embedding(num_biomes, 8)
        in_dim = sp_dim + 2 + 8
        self.in_proj = nn.Sequential(nn.Linear(in_dim, hidden), nn.LayerNorm(hidden), nn.GELU())
        self.bigru = nn.GRU(hidden, hidden, num_layers=2, batch_first=True, bidirectional=True, dropout=dropout)
        self.gru_proj = nn.Sequential(nn.Linear(hidden * 2, hidden), nn.LayerNorm(hidden), nn.GELU())
        self.attn = nn.MultiheadAttention(hidden, num_heads=4, dropout=dropout, batch_first=True)
        self.attn_norm = nn.LayerNorm(hidden)
        self.ffn = nn.Sequential(nn.Linear(hidden, hidden * 2), nn.GELU(), nn.Dropout(dropout), nn.Linear(hidden * 2, hidden))
        self.ffn_norm = nn.LayerNorm(hidden)
        self.head = nn.Linear(hidden, 2)
        self.skip_scale = nn.Parameter(torch.tensor(0.8))
        self.crf = BiomeLinearChainCRF(num_biomes=num_biomes, init_log_trans=init_log_trans, learnable=True)

    def _center_skip(self, win, valid, adj_thr):
        c = win.shape[-1] // 2
        p = win[:, :, c, c].clamp(0.01, 0.99)
        thr = adj_thr.clamp(0.10, 0.90)
        raw_logit = (torch.log(p / (1.0 - p)) - torch.log(thr / (1.0 - thr))) * valid[:, :, c, c]
        return torch.stack([-0.5 * raw_logit, 0.5 * raw_logit], dim=-1)

    def get_emissions(self, win, valid, aux_seq, biome_ids):
        N, T = win.shape[0], win.shape[1]
        sp = self.spatial_enc(win, valid)
        x = self.in_proj(torch.cat([sp, aux_seq, self.biome_emb(biome_ids).unsqueeze(1).expand(N, T, -1)], dim=-1))
        g, _ = self.bigru(x)
        h = x + self.gru_proj(g)
        a, _ = self.attn(h, h, h, need_weights=False)
        h = self.attn_norm(h + a)
        h = self.ffn_norm(h + self.ffn(h))
        return self.skip_scale * self._center_skip(win, valid, aux_seq[:, :, 1]) + self.head(h)

    def forward(self, win, valid, aux_seq, biome_ids):
        em = self.get_emissions(win, valid, aux_seq, biome_ids)
        marg, _ = self.crf.forward_backward(em, biome_ids)
        return em, marg
