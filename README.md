# COHERA — Contextual Harmonization & Ecological Regularization Architecture

[![Version](https://img.shields.io/badge/version-1.1.0-blue.svg)](CHANGELOG.md)
[![Docs](https://img.shields.io/badge/GitHub%20Pages-Metodologia%20Completa-0f766e.svg)](https://vieiramesquita.github.io/COHERA/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](pyproject.toml)

**COHERA** (*Contextual Harmonization & Ecological Regularization Architecture*) é um framework modular em 3 etapas para pós-processamento espaço-temporal probabilístico e harmonização de séries temporais multianuais de cobertura e uso da terra (**Landsat 30 m** e **Sentinel-2 10 m**), desenvolvido e validado sobre o mapeamento de Pastagens do **MapBiomas** e aplicável a qualquer classe probabilística.

Em substituição ao filtro tradicional de mediana multidimensional (`5×3×3`), o **COHERA** organiza três módulos complementares:
1. **`cohera.tlmg` — Etapa 1 (*Transition Learning Multidimensional Gap*):** codificador espacial com contraste central (`Contrast3x3` em 30 m; `DualRing5x5` em 10 m), portão de confiabilidade por imagens livres de nuvem (`n_obs` útil de 24 meses), `BiGRU + Self-Attention` e `Linear-Chain CRF` condicionado por bioma.
2. **`cohera.guards` — Etapa 2 (Guardas Espaço-Temporais & Morfológicos):** *Potts-MRF* bilateral guiado por bordas, veto central persistente, guarda linear temporal (*Frangi Vesselness* + *Black Top-Hat*), crivo 8-conectado guardado, filtro cirúrgico **Filamento v2** (10 m) e garantia estrita de **zero oscilações temporais** (`010`, `101`, `11011`, `110011`, `1100011 = 0`).
3. **`cohera.tps` — Etapa 3 (Opcional / *Standalone* — *Tile Probability Seam*):** harmonização de costuras entre cenas/cartas orbitais (WRS-2 e cartas IBGE 1:250k) via *Screened Poisson* `2×` em mediana de log-odds com guarda *Step-vs-Slope*, sem borramento espacial.

> 📖 **Metodologia completa, equações, diagramas, provas visuais e 16 referências DOI:** acesse **[vieiramesquita.github.io/COHERA](https://vieiramesquita.github.io/COHERA/)** (ou o [Guia Executivo em Markdown](docs/GUIA_EXECUTIVO_CIENTIFICO_TLMG_TPS.md)).

---

## Principais Resultados Auditados

| Sensor / Escopo | Pipeline | OA (`85k`) | F1 (`85k`) | UA (`85k`) | PA (`85k`) | Trans. `0→1` | Oscilações |
|---|---|---:|---:|---:|---:|---:|---:|
| **Landsat 30 m** · Brasil (1984–2025) | Mediana `5×3×3` | 92,05% | 80,54% | 88,14% | 74,15% | 26,17% | `5.913+` |
| **Landsat 30 m** · Brasil (1984–2025) | **`COHERA-L30`** (`TLMG v3 + TPS v2`) | **92,91%** | **82,88%** (`+2,34`) | **89,24%** | **77,36%** | **41,61%** (`+15,44`) | **`0`** |
| **Sentinel-2 10 m** · Cerrado (2020–2025, OOS-10m) | `tsmedian 5×3×3` | 92,86% | 87,84% | 94,40% | 82,14% | 14,02% (`64k`) | `67` |
| **Sentinel-2 10 m** · Cerrado (2020–2025, OOS-10m) | **`COHERA-S2`** (`v2_noroads`) | **93,16%** | **88,41%** (`+0,57`) | **94,51%** | **83,06%** | **17,74%** (`64k`) | **`0`** |

---

## Instalação e Uso Rápido

```bash
git clone https://github.com/vieiramesquita/COHERA.git
cd COHERA
pip install -e .

cohera presets
cohera presets --show sentinel2_10m
```

```python
from cohera import load_preset, guards, tps

cfg = load_preset("sentinel2_10m")  # ou "landsat30"

# Etapa 2: Filtro cirúrgico anti-estradas (Filamento v2) + Zero oscilações
clean_bin, removed = guards.surgical_filament_road_filter_v2(bin_2d, raw_tmed3_f)
clean_series = guards.enforce_zero_oscillations(binary_stack_tyx, axis=0)

# Etapa 3 (complementar ou standalone): TPS — Tile Probability Seam
delta, d1, d2 = tps.solve_two_pass_tps(
    tile_ids=scene_grid_960m,
    prob_sub_u8=prob_240m_nearest,
    decay_px=20.8,
    max_sameclass_dp=45.0,
)
```

---

## Estrutura do Repositório

```text
COHERA/
├── .github/workflows/ci.yml             # Testes automatizados (CI)
├── cohera/                              # Pacote Python instalável
│   ├── tlmg.py                          # Etapa 1: TLMG_L30_BiGRU_CRF, TLMG_S2_BiGRU_CRF, BiomeLinearChainCRF
│   ├── guards.py                        # Etapa 2: MRF Bilateral GPU, Frangi + Top-Hat, Sieve, Filamento v2, Zero Oscilações
│   ├── presets.py & cli.py              # Presets YAML e CLI `cohera`
│   └── tps/screened_poisson.py          # Etapa 3 / Standalone: TPS (Tile Probability Seam)
├── configs/                             # Presets (cohera_landsat30, cohera_s2_10m) e expert_priors.yaml
├── docs/                                # Site GitHub Pages (index.html) e Guia Executivo
├── examples/                            # Exemplo autocontido (quickstart_cohera.py)
├── tests/                               # Suíte de testes unitários (test_cohera.py)
├── CITATION.cff                         # Citação padrão no GitHub
└── pyproject.toml
```

## Licença

Distribuído sob licença [MIT](LICENSE).
