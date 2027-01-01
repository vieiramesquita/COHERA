# TLMG Filter + TPS

[![Version](https://img.shields.io/badge/version-1.0.1-blue.svg)](CHANGELOG.md)
[![Docs](https://img.shields.io/badge/GitHub%20Pages-Metodologia%20Completa-0f766e.svg)](https://vieiramesquita.github.io/TLMG_filter/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](pyproject.toml)

**TLMG Filter** (*Transition Learning Multidimensional Gap Filter*) é um framework modular de pós-processamento espaço-temporal probabilístico para séries temporais multianuais de cobertura e uso da terra (**Landsat 30 m** e **Sentinel-2 10 m**), desenvolvido e validado sobre o mapeamento de Pastagens do **MapBiomas**.

Ele substitui o filtro tradicional de mediana multidimensional (`5×3×3`) por um pipeline em **3 etapas**:
1. **Etapa 1 — Memória Temporal por Bioma (`TLMG`):** codificador espacial com contraste central (`Contrast3x3` em 30 m; `DualRing5x5` em 10 m), portão de confiabilidade por imagens livres de nuvem (`n_obs` útil de 24 meses), `BiGRU + Self-Attention` e `Linear-Chain CRF` condicionado por bioma.
2. **Etapa 2 — Guardas Espaço-Temporais:** *Potts-MRF* bilateral, veto central persistente, guarda linear temporal (*Frangi Vesselness* + *Black Top-Hat*), crivo 8-conectado guardado, filtro cirúrgico **Filamento v2** (10 m) e garantia estrita de **zero oscilações temporais** (`010`, `101`, `11011`, `110011`, `1100011 = 0`).
3. **Etapa 3 (Opcional / *Standalone*) — `TPS` (*Tile Probability Seam*):** harmonização de costuras entre cenas/cartas orbitais (WRS-2 e cartas IBGE 1:250k) via *Screened Poisson* `2×` em mediana de log-odds com guarda *Step-vs-Slope*, sem borramento espacial.

> 📖 **Metodologia detalhada, equações, diagramas, provas visuais e 16 referências DOI:** acesse a página completa em **[vieiramesquita.github.io/TLMG_filter](https://vieiramesquita.github.io/TLMG_filter/)** (ou o [Guia Executivo em Markdown](docs/GUIA_EXECUTIVO_CIENTIFICO_TLMG_TPS.md)).

---

## Principais Resultados Auditados

| Sensor / Escopo | Pipeline | OA (`85k`) | F1 (`85k`) | UA (`85k`) | PA (`85k`) | Trans. `0→1` | Oscilações |
|---|---|---:|---:|---:|---:|---:|---:|
| **Landsat 30 m** · Brasil (1984–2025) | Mediana `5×3×3` | 92,05% | 80,54% | 88,14% | 74,15% | 26,17% | `5.913+` |
| **Landsat 30 m** · Brasil (1984–2025) | **`TLMG v3 + TPS v2`** | **92,91%** | **82,88%** (`+2,34`) | **89,24%** | **77,36%** | **41,61%** (`+15,44`) | **`0`** |
| **Sentinel-2 10 m** · Cerrado (2020–2025, OOS-10m) | `tsmedian 5×3×3` | 92,86% | 87,84% | 94,40% | 82,14% | 14,02% (`64k`) | `67` |
| **Sentinel-2 10 m** · Cerrado (2020–2025, OOS-10m) | **`TLMG-S2 + TPS v2_noroads`** | **93,16%** | **88,41%** (`+0,57`) | **94,51%** | **83,06%** | **17,74%** (`64k`) | **`0`** |

---

## Instalação e Uso Rápido

```bash
git clone https://github.com/vieiramesquita/TLMG_filter.git
cd TLMG_filter
pip install -e .

tlmg-filter presets
tlmg-filter presets --show sentinel2_10m
```

```python
from tlmg_filter import (
    load_preset,
    enforce_zero_oscillations,
    surgical_filament_road_filter_v2,
    tps,
)

cfg = load_preset("sentinel2_10m")  # ou "landsat30"

clean_bin, removed = surgical_filament_road_filter_v2(bin_2d, raw_tmed3_f)
clean_series = enforce_zero_oscillations(binary_stack_tyx, axis=0)

# Uso complementar ou standalone do TPS (Tile Probability Seam)
delta, d1, d2 = tps.solve_two_pass_tps(
    tile_ids=scene_grid_960m,
    prob_sub_u8=prob_240m_nearest,
    decay_px=20.8,
    max_sameclass_dp=45.0,
)
```

---

## Estrutura do Repositório

```
TLMG_filter/
├── .github/workflows/ci.yml             # Testes automatizados (CI)
├── tlmg_filter/                         # Pacote Python instalável
│   ├── models.py                        # TLMG_L30_BiGRU_CRF, TLMG_S2_BiGRU_CRF, BiomeLinearChainCRF
│   ├── postproc.py                      # MRF Bilateral GPU, Frangi + Top-Hat, Sieve, Filamento v2, Zero Oscilações
│   ├── presets.py & cli.py              # Presets YAML e CLI `tlmg-filter`
│   └── tps/screened_poisson.py          # Submódulo oficial & standalone TPS (Tile Probability Seam)
├── configs/                             # Presets (landsat30, sentinel2_10m) e priors ecológicos
├── docs/                                # Site GitHub Pages (index.html) e Guia Executivo
├── examples/                            # Exemplo autocontido (quickstart_tlmg_and_tps.py)
├── tests/                               # Suíte de testes unitários
├── CITATION.cff                         # Citação padrão no GitHub
└── pyproject.toml
```

## Licença

Distribuído sob licença [MIT](LICENSE).
