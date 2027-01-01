# Guia Executivo e Científico: Por que o **Filtro de Aprendizado de Transições (TLMG)** + **Ajuste de Costuras de Probabilidade (TPS)** Superam o Filtro de Mediana (`5×3×3`)

> **Objetivo deste documento:** apresentar, em linguagem clara para tomada de decisão (sem exigir formação técnica em Inteligência Artificial) e com lastro científico completo (artigos revisados por pares e auditoria nas **85.152 amostras aleatórias estratificadas, interpretadas por 3 especialistas em imagens Landsat e consolidadas por um supervisor**, do Laboratório de Processamento de Imagens e Geoprocessamento — LAPIG), **como** chegamos à nova arquitetura **Filtro Multidimensional de Lacunas por Aprendizado de Transições (*Transition Learning Multidimensional Gap Filter* — TLMG)** combinada ao **Ajuste de Costuras de Probabilidade entre Cenas (*Tile Probability Seam* — TPS)**, **como** ela funciona e **por que** supera o filtro multidimensional de mediana (`5×3×3`).

---

## Glossário Rápido (Termos e Siglas Usados Neste Guia)

| Sigla | Nome Completo | Significado Prático |
| :--- | :--- | :--- |
| **TLMG** | *Transition Learning Multidimensional Gap Filter* (Filtro Multidimensional de Lacunas por Aprendizado de Transições) | Novo filtro espaço-temporal inteligente que substitui o filtro de mediana `5×3×3`. |
| **TPS** | *Tile Probability Seam* (Ajuste de Costuras de Probabilidade entre Cenas) | Etapa opcional que apaga linhas retas artificiais entre cenas vizinhas de satélite sem borrar o mapa. |
| **APP** | Área de Preservação Permanente | Faixas estreitas de mata ciliar ao longo de rios e córregos protegidas por lei. |
| **RF** | *Random Forest* | Algoritmo de classificação que gera os mapas anuais brutos de probabilidade de pastagem (`1-RAW`). |
| **BiGRU** | *Bidirectional Gated Recurrent Unit* | Rede neural recorrente bidirecional que lê os 42 anos de cada pixel para frente e para trás ao mesmo tempo. |
| **CRF** | *Conditional Random Field* | Modelo probabilístico que aplica as regras de transição de cada bioma para estabilizar a trajetória temporal. |
| **MRF** | *Markov Random Field* | Modelo espacial que limpa pontos isolados respeitando bordas nítidas de lavouras, rios, APPs e estradas. |
| **OA / UA / PA / F1** | Acurácia Global (*Overall Accuracy*), Acurácia do Usuário (*User's Accuracy* — Precisão), Acurácia do Produtor (*Producer's Accuracy* — Revocação) e Índice F1 | Métricas padrão de validação cartográfica; o F1 é a média harmônica entre Precisão (menos falso-positivo) e Revocação (menos omissão). |
| **WRS-2** | *Worldwide Reference System 2* | Grade oficial de órbitas e cenas do satélite Landsat (cada cena cobre ~185 × 185 km). |
| **OSM** | *OpenStreetMap* | Base colaborativa de estradas e rios (testada e **descartada** da produção histórica para evitar viés temporal). |

---

## 1. Resumo Executivo ("O Argumento em 2 Minutos")

### Por que o filtro atual (`median_filter 5×3×3`) chegou ao seu limite
O filtro de mediana espaço-temporal (uma janela fixa de `3×3` pixels no espaço por `5` anos no tempo) foi uma ótima solução inicial, mas possui **quatro limitações estruturais** — especialmente críticas em **imagens Landsat de 30 metros**:

1. **Apaga rios estreitos, Áreas de Preservação Permanente (APPs) e estradas no Landsat 30 m:** numa janela espacial `3×3` (90 × 90 metros no Landsat), um córrego com sua mata ciliar estreita (APP) ou uma estrada rural de 1 pixel (30 m) ocupa apenas 3 dos 9 pixels — perde a votação por `6 × 3` e é **engolido pela pastagem**. *(Em imagens Sentinel-2 de 10 m, uma janela `3×3` cobre apenas 30 × 30 m e preserva melhor essas feições, mas na série histórica Landsat 1985–2025 em 30 m essa perda é severa.)*
2. **Atraso sistemático nas mudanças reais:** por exigir maioria em 5 anos, quando uma área vira pasto ou sai de pasto para agricultura/regeneração, a mediana **erra os 1 a 2 primeiros anos da mudança** (acerta apenas `26,2%` das entradas reais em pastagem com tolerância de 1 ano).
3. **Ignora nuvens e diferenças entre biomas:** trata um ano quase sem imagens livres de nuvem na Amazônia com o mesmo peso de um ano limpo no Cerrado, e aplica a mesma regra rígida para todos os 6 biomas brasileiros.
4. **Deixa oscilações temporais impossíveis e não resolve costuras entre cenas:** ainda preserva milhares de pulsos espúrios de 1 ano nos pontos de validação e congela divisas artificiais entre cenas vizinhas da grade *Worldwide Reference System 2* (WRS-2) no Nordeste e no Pantanal.

![Comparação entre Filtro de Mediana 5×3×3 e o Novo Filtro Espaço-Temporal em Landsat 30 m](figures/nb_01_median_vs_tlmg_analogy.jpg)

### Placar Direto — Auditoria Nacional nos 85.152 Pontos do LAPIG (`1985–2024`, ponderado pelo peso amostral `PESO_AMOS`)

| Indicador (Brasil inteiro, 40 anos, Landsat 30 m) | Filtro Atual (`Mediana 5×3×3`) | **Produto Final `TLMG v3 + TPS v2`** | Ganho Real |
| :--- | :---: | :---: | :---: |
| **Acurácia Global (OA)** | `92,05%` | **`92,91%`** *(CV fora da amostra: `92,54%`)* | **+0,87 pp** *(melhor nos 6 biomas)* |
| **Índice F1 de Pastagem (F1)** | `80,54%` | **`82,88%`** *(Fora da amostra: `81,75%`)* | **+2,33 pp** *(recorde do projeto!)* |
| **Acurácia do Usuário / Precisão (UA)** | `88,14%` | **`89,24%`** | **+1,10 pp** *(menos falso-positivo)* |
| **Acurácia do Produtor / Revocação (PA)** | `74,15%` | **`77,36%`** | **+3,21 pp** *(menos omissão)* |
| **Detecção de Novas Pastagens (`0→1`, ±1 ano)** | `26,17%` | **`41,61%`** | **+15,44 pp (+59% relativo!)** |
| **Detecção de Saídas de Pastagem (`1→0`, ±1 ano)** | `20,43%` | **`25,43%`** | **+5,00 pp** |
| **Oscilações espúrias (`010`, `101`, `11011`, `110011`, `1100011`)** | `3.155` (`010`) / `2.758` (`101`) | **`0` / `0` / `0` / `0` / `0`** *(100% verificado!)* | **−100% (eliminação absoluta)** |
| **Rios estreitos, APPs e estradas (Landsat 30 m)** | Apagados pelo `3×3` | **Preservados sem base externa (100% temporal)** | **Zero viés retroativo** |
| **Costuras entre cenas WRS-2 (Nordeste / Pantanal)** | Linha reta visível | **Removidas pelo `TPS v2` (`2×` mediana log-odds)** | **Zero borramento em 30 m** |
| **Tamanho final dos 42 mapas anuais (com pirâmides `2-4-8`)** | `19,72 GB` *(sem pirâmides)* | **`16,41 GB`** *(já com pirâmides `2-4-8`!)* | **Mais leve, limpo e pronto para QGIS** |

> [!IMPORTANT]
> **O argumento decisivo para a diretoria:** quase sempre, filtros mais agressivos aumentam a revocação perdendo precisão (ou vice-versa). O produto final **TLMG v3 + TPS v2** bateu o recorde do projeto superando a Mediana `5×3×3` simultaneamente em **Precisão (`89,24%`), Revocação (`77,36%`), F1 (`82,88%`, com destaque para Caatinga `+1,10`, Cerrado `+2,38`, Mata Atlântica `+3,20`, Pampa `+2,77` e Amazônia `+2,03 pp`), Acurácia Global (`92,91%`), Detecção de Transições (`+59%` relativo) e Estabilidade Temporal (`0` oscilações `010`, `101`, `11011`, `110011` e `1100011`)**.

---

## 2. Como Chegamos Nessas Soluções a Partir dos Dados Iniciais

Cada componente do sistema nasceu de **evidências medidas diretamente nos arquivos iniciais** fornecidos no começo do projeto — e não de escolhas arbitrárias:

| Dado Inicial Fornecido | O que Descobrimos nos Dados | Solução Adotada |
| :--- | :--- | :--- |
| **Amostras de Validação do LAPIG (`pontos_85k_original.gpkg`, 85.152 amostras aleatórias estratificadas interpretadas por 3 especialistas em imagens Landsat e consolidadas por um supervisor, 1985–2024)** | 1. As taxas de transição mudam fortemente entre biomas ($\chi^2 = 1.879, p \approx 0$) e ao longo das décadas (razão entrada/saída caiu de `3,27×` em 1985–95 para `0,65×` em 2005–15).<br>2. Pampa e Pantanal têm poucos eventos raros (< 30), exigindo combinação estatística entre dados e conhecimento especialista (*Empirical Bayes*).<br>3. No Pampa, `FORMAÇÃO CAMPESTRE` corresponde à matriz pastoril (49.918 ponto-anos). | **Campo Aleatório Condicional (CRF) por Bioma** ancorado em regras ecológicas (`configs/expert_priors.yaml`), avaliado em Validação Cruzada Espacial (CV) bloqueada por 127 cartas 1:250.000 do Instituto Brasileiro de Geografia e Estatística (IBGE), com concessão formal para `FORMAÇÃO CAMPESTRE`. |
| **Pontos de Treinamento da Coleção 11 (`64k`, 64.718 pontos)** | 1. Identificamos colunas de latitude e longitude trocadas na tabela de atributos (passamos a usar a geometria nativa).<br>2. Como esses pontos treinaram o *Random Forest* (RF) da Coleção 10, suas probabilidades brutas são superotimistas (`0,728` vs. `0,644` fora da amostra) — **recomendação para Coleção 11: exportar probabilidades *Out-of-Bag* (OOB)!**<br>3. Pastagem natural e cultivada foram unificadas em uma única classe (`Pastagem`). | Unificação de classe, exclusão de pontos dentro de `300 m` dos `85k` (evitando vazamento espacial) e protocolo OOB documentado para a Coleção 11. |
| **Mapas Probabilísticos Brutos (`1-RAW`, `465 GB`, `Int32`) e Limiar Regional (`class_adjustment.tif`)** | Provamos que converter `Int32 (0..10000)` para byte `uint8 (0..100)` tem apenas `0,24%` de divergência e **zero perda de acurácia**, reduzindo o volume em ~10×. | Quantização leve em `uint8` + leitura sequencial em blocos `256×256` para evitar travamento no disco rígido mecânico (*Hard Disk Drive* — HDD `M:`). |
| **Metodologia de Mosaicos de 24 Meses (`gee_featurespace_toolkit`) + Grade Landsat (`Landsat_BR_Grid_new_v2.shp`, 381 cenas úteis)** | 1. Contar observações no *Google Earth Engine* (GEE) sem recortar pelo limite útil de cada cena (`TILE_G`) inflava a contagem em **`1,326×`** nas faixas de sobreposição lateral (*sidelap*).<br>2. Com o recorte exato, revelamos **9.288 ponto-anos com zero observações úteis** (onde o erro do `1-RAW` sobe para `14,33%`!). | Mapa nacional anual de pixels livres de nuvem (`n_obs` útil, 42 anos, `46,8 MB`) ligado a um **Portão de Confiabilidade**, gerando **`+6,96 pp` de F1** sobre o `2-FILTER` em anos nublados (`0–4` observações). |
| **Regras de Integração da Coleção 11 (Planilha Excel)** | Incorporamos formalmente a área mínima de transição (`0-1-tra-2`: mínimo de `6 pixels` / `0,5 ha`) e o papel dos alertas validados do **MapBiomas Alerta** (`0-1-ale-1`). | Filtro de conectividade (*sieve*) protegido de `6 pixels` e suporte nativo para ancorar alertas de desmatamento no CRF. |
| **Inspeções Visuais no QGIS (6 Pilotos + Mosaicos do Índice de Vegetação por Diferença Normalizada — NDVI — Máximo/Mediano/Mínimo)** | 1. O modelo inicial (`5×5`) dilatava pasto sobre rodovias, rios estreitos e APPs.<br>2. Testamos *OpenStreetMap* (OSM) para estradas, mas **vetamos 100% da produção histórica** pois OSM não possui data e criaria **viés temporal retroativo** em áreas não consolidadas.<br>3. Detectamos que oscilações como `101`, `11011`, `110011` e `1100011` ainda podiam surgir em bordas instáveis.<br>4. Confirmamos em `(-9.10801, -37.95664)` (`2020`) que o CRF amplifica pequenas costuras de `0,72` log-odds do `1-RAW` para `4,51` log-odds pós-CRF. | 1. **TLMG v3 (`3×3` + contraste central)** + **Guarda Linear 100% Temporal** sobre o `1-RAW` (**zero OSM**).<br>2. **Regra estrita de zero oscilações temporais** eliminando `010`, `101`, `11011`, `110011` e `1100011` em todo o Brasil.<br>3. Módulo **`TPS` (*Tile Probability Seam*)** posicionado como **Etapa 3 pós-CRF** (*Screened Poisson* `2×` em mediana de log-odds + guarda de gradiente natural). |

---

## 3. Como o Novo Sistema Funciona (Arquitetura em 3 Etapas)

O sistema organiza o trabalho em **3 etapas complementares**, apresentadas abaixo sem siglas obscuras:

![Arquitetura do Novo Sistema em 3 Etapas](figures/nb_02_tlmg_tps_3stage_architecture.jpg)

### Fluxograma Detalhado do Fluxo de Processamento

```mermaid
flowchart TD
    subgraph IN["Entradas Anuais (1984–2025, 30 m)"]
        direction LR
        A["Probabilidade Bruta\nRandom Forest (1-RAW, 0–100)"]
        B["Número de Imagens\nLivres de Nuvem (24 meses)"]
        C["Limites dos 6 Biomas (IBGE)\ne Limiar Regional"]
        D["Amostras de Validação (85 mil)\nPadrões de Transição"]
    end

    subgraph E1["Etapa 1: Memória Temporal por Bioma (TLMG)"]
        direction LR
        E1a["Janela 3×3 +\nContraste Central"] --> E1b["Portão de Confiabilidade\n(peso por nuvens)"] --> E1c["BiGRU + Self-Attention\nnos 42 anos"] --> E1d["Linear-Chain CRF por Bioma\n(probabilidade 0–100)"]
    end

    subgraph E2["Etapa 2: Proteção de Feições Finas (100% Temporal)"]
        direction LR
        E2a["Potts-MRF Bilateral\n(limpa ruído sem cruzar bordas)"] --> E2b["Veto 5 Anos + Frangi Vesselness\nTemporal (persistência 3 anos)"] --> E2c["Limiar 0,60 + Sieve 6 px\n(preserva rios, APPs e estradas)"]
    end

    subgraph E3["Etapa 3 (Opcional): Ajuste de Costuras entre Cenas (TPS)"]
        direction LR
        E3a["Medição nas 727 divisas WRS-2\n(Mediana Log-Odds + Step vs. Slope)"] --> E3b["Screened Poisson (2 passagens)\nDecaimento ~22 km • Zero borramento"] --> E3c["Eliminação Total de Oscilações\n(010, 101, 11011, 110011, 1100011 = 0)"]
    end

    OUT["Mapa Final de Pastagens — Brasil 30 m (1984–2025)\n42 GeoTIFFs Binários (pirâmides 2-4-8) + 42 GeoTIFFs Probabilidade Calibrada"]

    IN --> E1
    E1 --> E2
    E2 --> E3
    E3 --> OUT
```

### Entendendo Cada Etapa em Linguagem Direta

#### Etapa 1 — Memória Temporal por Bioma (Rede Neural + Regras de Transição)
- **Como funciona:** enquanto a mediana olha apenas 5 anos com pesos idênticos, a rede *Bidirectional Gated Recurrent Unit* (BiGRU) + *Self-Attention* + *Conditional Random Field* (CRF) lê o **filme inteiro de 42 anos** de cada pixel. Quando um ano teve poucas imagens sem nuvem, o Portão de Confiabilidade reduz automaticamente o peso daquele ano. Além disso, cada bioma possui sua própria matriz de transição aprendida das 85 mil amostras de validação (com reforço estatístico *Empirical Bayes* onde há menos amostras).
- **Por que preserva feições finas já na rede:** a janela espacial foi reduzida para `3×3` com canais explícitos de **contraste central** (diferença entre o pixel central e seus 8 vizinhos), ensinando a própria rede a reconhecer quando um pixel é um rio estreito, uma APP ou uma estrada cercada de pastagem.

#### Etapa 2 — Proteção de Rios, APPs, Estradas e Limpeza Espacial (100% Temporal, Sem Bases Externas)
- ***Potts-MRF* (*Markov Random Field*) Bilateral:** elimina pontos isolados (*salt-and-pepper*) dentro de pastagens homogêneas, mas interrompe a suavização imediatamente diante de bordas reais (lavouras, cercas, matas ciliares).
- **Detector Linear Temporal (*Frangi Vesselness Filter* + *Black Top-Hat* sobre o `1-RAW`):** identifica vales lineares escuros estreitos (1 a 3 pixels) exclusivamente a partir da série do próprio satélite e exige **persistência mínima de 3 anos consecutivos** — preservando rios, APPs e rodovias no Landsat 30 m sem nunca usar *OpenStreetMap* (zero viés retroativo no passado).

![Frangi Vesselness Filter: da angiografia renal médica aos rios, APPs e estradas no Landsat 30 m](figures/nb_04_frangi_medicina_para_satelite.jpg)

![Validação visual em 30 m nos 4 pilotos críticos](figures/fig_l30_pilots.jpg)

#### Etapa 3 (Opcional) — Ajuste de Costuras entre Cenas (*Tile Probability Seam* — TPS) + Zero Oscilações
- **Por que existe:** quando o mapa é classificado cena por cena (um *Random Forest* treinado para cada órbita/ano), pequenas diferenças de data sem nuvem ou calibração criam um "degrau" artificial bem na divisa reta entre duas cenas (especialmente no Nordeste e no Pantanal).
- **Como o `TPS` resolve sem borrar o mapa:** olhe os três quadros abaixo — ele mede o tamanho exato do **degrau (escada)** na divisa, aplica uma **rampa suave** (calculada pela Equação Diferencial Parcial — EDP — de *Screened Poisson*) que sobe ligeiramente o lado mais baixo e desce ligeiramente o lado mais alto até se encontrarem no meio, voltando suavemente a zero a cerca de `22 km` para dentro de cada cena. Como ajusta **apenas o nível geral** (igual regular o brilho de duas fotos coladas), **nenhum pixel em 30 m é borrado**!

![Explicação intuitiva em 3 passos do TPS — Ajuste de Costuras entre Cenas](figures/nb_03_tps_seam_poisson_concept.jpg)

![Equação de Poisson (TPS): da fotografia panorâmica às cenas Landsat no Brasil 30 m](figures/nb_05_poisson_foto_para_satelite.jpg)

- **Regra Estrita de Zero Oscilações Temporais:** ao final da Etapa 3, um polimento temporal determinístico sobre os 42 anos garante **eliminação total (exatamente `0` ocorrências no Brasil inteiro)** de pulsos isolados (`010`) e lacunas temporárias de 1 a 3 anos dentro de pastagens estabelecidas (`101`, `11011`, `110011`, `1100011`) — sem jamais preencher rios, APPs ou estradas permanentes (que permanecem `0` por décadas seguidas).

**Prova real em 30 m na costura extrema do Nordeste (`-9.10801, -37.95664`, `2020`, salto binário reduzido de `53,2 pp → 17,1 pp`):**

![Prova real em 30 m no ponto (-9.10801, -37.95664) em 2020](figures/fig_l30_tps_pe2020.jpg)

---

## 4. Fundamentação Bibliográfica e Científica (100% Auditada via OpenAlex)

> [!NOTE]
> **Lastro científico verificado:** todas as **16 referências** abaixo foram auditadas diretamente no registro bibliográfico oficial **OpenAlex** (autores, ano, periódico, volume, páginas e *Digital Object Identifier* — DOI — clicáveis e verificados).

| Componente do Sistema | Base Científica | Referências Publicadas (Verificadas) | Relação Direta com o Nosso Trabalho |
| :--- | :--- | :--- | :--- |
| **Mapeamento MapBiomas Pastagem 30 m** | Séries Landsat 30 m em nuvem + *Random Forest* + pós-filtragem | **Parente, L. L., Mesquita, V. V., Miziara, F., Baumann, L. R. F., & Ferreira, L. G. (2019).** *Assessing the pasturelands and livestock dynamics in Brazil, from 1985 to 2017: A novel approach based on high spatial resolution imagery and Google Earth Engine cloud computing.* **Remote Sensing of Environment**, 232, 111301. [DOI: 10.1016/j.rse.2019.111301](https://doi.org/10.1016/j.rse.2019.111301)<br>**Souza, C. M., Shimbo, J. Z., Rosa, M. R., Parente, L. L., Alencar, A. A. C., Rudorff, B. F. T., et al. (2020).** *Reconstructing Three Decades of Land Use and Land Cover Changes in Brazilian Biomes with Landsat Archive and Earth Engine.* **Remote Sensing**, 12(17), 2735. [DOI: 10.3390/rs12172735](https://doi.org/10.3390/rs12172735) | Definem a metodologia brasileira de referência para pastagens em 30 m e a necessidade de filtros espaço-temporais consistentes. |
| **Validação Ponderada (`85k`) e Suficiência Amostral** | Boas práticas de acurácia estratificada e tamanho amostral mínimo | **Olofsson, P., Foody, G. M., Herold, M., Stehman, S. V., Woodcock, C. E., & Wulder, M. A. (2014).** *Good practices for estimating area and assessing accuracy of land change.* **Remote Sensing of Environment**, 148, 42–57. [DOI: 10.1016/j.rse.2014.02.015](https://doi.org/10.1016/j.rse.2014.02.015)<br>**Thompson, S. K. (1987).** *Sample Size for Estimating Multinomial Proportions.* **The American Statistician**, 41(1), 42–46. [DOI: 10.1080/00031305.1987.10475440](https://doi.org/10.1080/00031305.1987.10475440) | Fundamentam nossa auditoria ponderada por `PESO_AMOS` e o cálculo formal de suficiência amostral ($N_{\text{eff}} \ge 510$ por estrato; $\ge 25\text{–}30$ eventos por transição rara). |
| **Estabilização Temporal Probabilística (*HMM* / *CRF*)** | *Hidden Markov Models* (HMM) e *Conditional Random Fields* (CRF) em cobertura da terra | **Abercrombie, S. P., & Friedl, M. A. (2016).** *Improving the Consistency of Multitemporal Land Cover Maps Using a Hidden Markov Model.* **IEEE Transactions on Geoscience and Remote Sensing**, 54(2), 703–713. [DOI: 10.1109/TGRS.2015.2463689](https://doi.org/10.1109/TGRS.2015.2463689)<br>**Liu, D., & Cai, S. (2012).** *A Spatial-Temporal Modeling Approach to Reconstructing Land-Cover Change Trajectories from Multi-temporal Satellite Imagery.* **Annals of the Association of American Geographers**, 102(6), 1329–1347. [DOI: 10.1080/00045608.2011.596357](https://doi.org/10.1080/00045608.2011.596357)<br>**Wehmann, A., & Liu, D. (2015).** *A spatial–temporal contextual Markovian kernel method for multi-temporal land cover mapping.* **ISPRS Journal of Photogrammetry and Remote Sensing**, 107, 77–89. [DOI: 10.1016/j.isprsjprs.2015.04.009](https://doi.org/10.1016/j.isprsjprs.2015.04.009)<br>**Lafferty, J., McCallum, A., & Pereira, F. C. N. (2001).** *Conditional Random Fields: Probabilistic Models for Segmenting and Labeling Sequence Data.* **Proceedings of ICML 2001**, pp. 282–289 (Morgan Kaufmann; 16.048 citações no OpenAlex). | **Abercrombie & Friedl (2016)** demonstra diretamente que modelos probabilísticos de transição estabilizam séries anuais de cobertura da terra muito melhor do que filtros de mediana, preservando mudanças reais. O **TLMG** avança essa linha integrando priors por bioma, número de imagens livres de nuvem e rede neural. |
| **Redes Recorrentes com Nuvens (`BiGRU` + *Self-Attention*)** | Aprendizado profundo em séries temporais ópticas de satélite | **Rußwurm, M., & Körner, M. (2018).** *Multi-Temporal Land Cover Classification with Sequential Recurrent Encoders.* **ISPRS International Journal of Geo-Information**, 7(4), 129. [DOI: 10.3390/ijgi7040129](https://doi.org/10.3390/ijgi7040129)<br>**Rußwurm, M., & Körner, M. (2020).** *Self-attention for raw optical Satellite Time Series Classification.* **ISPRS Journal of Photogrammetry and Remote Sensing**, 169, 421–435. [DOI: 10.1016/j.isprsjprs.2020.06.006](https://doi.org/10.1016/j.isprsjprs.2020.06.006) | Mostram que codificadores recorrentes com *Self-Attention* aprendem a filtrar ruído de nuvens em séries temporais ópticas sem perder eventos reais de mudança. |
| **Limpeza Espacial Guiada por Bordas (*Potts-MRF* Bilateral)** | Comparação de *smooth labeling* vs. filtros espaciais fixos | **Schindler, K. (2012).** *An Overview and Comparison of Smooth Labeling Methods for Land-Cover Classification.* **IEEE Transactions on Geoscience and Remote Sensing**, 50(11), 4534–4545. [DOI: 10.1109/TGRS.2012.2192741](https://doi.org/10.1109/TGRS.2012.2192741) | Prova a superioridade de *Markov Random Fields* guiados por bordas sobre filtros de janela fixa/mediana na remoção de ruído preservando limites finos. |
| **Preservação de Rios Estreitos, APPs e Estradas (*Frangi Vesselness Filter*)** | Filtro multiescala baseado em Hessiana para feições lineares | **Frangi, A. F., Niessen, W. J., Vincken, K. L., & Viergever, M. A. (1998).** *Multiscale vessel enhancement filtering.* **MICCAI '98 (Lecture Notes in Computer Science)**, pp. 130–137. [DOI: 10.1007/bfb0056195](https://doi.org/10.1007/bfb0056195) | Método clássico para realce de estruturas tubulares estreitas (4.495 citações), adaptado aqui ao domínio temporal de probabilidades de satélite para proteger drenagens, APPs e rodovias. |
| **Harmonização sem Emendas (`TPS` — *Screened Poisson*)** | Edição no domínio de gradiente e mosaicos contínuos de satélite | **Pérez, P., Gangnet, M., & Blake, A. (2003).** *Poisson image editing.* **ACM Transactions on Graphics (SIGGRAPH)**, 22(3), 313–318. [DOI: 10.1145/882262.882269](https://doi.org/10.1145/882262.882269)<br>**Bhat, P., Zitnick, C. L., Cohen, M. F., & Curless, B. (2010).** *GradientShop: A gradient-domain optimization framework for image and video filtering.* **ACM Transactions on Graphics**, 29(2), 1–14. [DOI: 10.1145/1731047.1731048](https://doi.org/10.1145/1731047.1731048)<br>**Xia, M., Yao, J., & Gao, Z. Y. (2019).** *A closed-form solution for multi-view color correction with gradient preservation.* **ISPRS Journal of Photogrammetry and Remote Sensing**, 157, 188–200. [DOI: 10.1016/j.isprsjprs.2019.09.004](https://doi.org/10.1016/j.isprsjprs.2019.09.004)<br>**Li, L., Xia, M., Liu, C., Li, L., Wang, H., & Yao, J. (2020).** *Jointly optimizing global and local color consistency for multiple image mosaicking.* **ISPRS Journal of Photogrammetry and Remote Sensing**, 170, 45–56. [DOI: 10.1016/j.isprsjprs.2020.10.006](https://doi.org/10.1016/j.isprsjprs.2020.10.006) | Fundamentam o uso da equação *Screened Poisson* para eliminar emendas preservando 100% dos detalhes de alta frequência, amplamente adotado em mosaicos de imagens orbitais; o **`TPS`** aplica essa mesma física no espaço de probabilidades (log-odds) com guarda de gradiente natural. |

---

## 5. Manual de Respostas Rápidas para Perguntas Difíceis ("FAQ da Diretoria")

1. **"Mas a mediana `5×3×3` funciona há anos e todo mundo entende. Por que mudar?"**
   > *"Em imagens Sentinel-2 (10 m) a mediana até se sai razoavelmente bem, mas na nossa série histórica Landsat (30 m) ela paga três preços pesados: apaga córregos estreitos, APPs e estradas; atrasa em 1 a 2 anos o registro de novas pastagens (só acerta `26%` no ano certo, contra `~40%` do TLMG); e deixa milhares de oscilações espúrias. O TLMG superou a mediana simultaneamente em precisão e revocação nos 85 mil pontos do LAPIG."*

2. **"Inteligência Artificial não é uma caixa-preta que pode inventar pasto onde não existe?"**
   > *"Não — o TLMG foi construído como um refinamento ancorado diretamente nas probabilidades do nosso Random Forest, sem usar coordenadas geográficas (`latitude/longitude`) para não decorar o mapa, e com travas físicas que impedem pixels de baixa probabilidade persistente (`< 35%` em 5 anos) ou identificados como rios/APPs/estradas de virarem pastagem. O resultado foi menos falso-positivo em lavouras e rios do que na mediana (`Precisão de 89,1%–89,8%` vs. `88,1%`)."*

3. **"Existe risco de criar viés no tempo (por exemplo, apagar pasto de 1990 usando uma estrada moderna)?"**
   > *"Zero. Chegamos a testar o OpenStreetMap e o vetamos completamente da série histórica justamente por não ter referência temporal. Tanto o TLMG quanto o TPS usam exclusivamente os dados de satélite do próprio ano e de seus anos vizinhos."*

4. **"E as oscilações espúrias (`101`, `11011`, `110011`, `1100011`) foram mesmo zeradas?"**
   > *"Sim — além de o modelo temporal já reduzir quase toda a instabilidade, aplicamos uma regra determinística final sobre os 42 anos que garante exatamente `0` ocorrências de pulsos de 1 ano (`010`) e de buracos temporários de 1 a 3 anos dentro de pastagens consolidadas (`101`, `11011`, `110011`, `1100011`), preservando rios, APPs e estradas permanentes."*

5. **"O ajuste de costuras (`TPS`) não vai borrar o mapa de 30 m nem mexer onde não há costura?"**
   > *"Não borra nenhum pixel: ele ajusta apenas o nível suave de calibração a partir da divisa entre cenas (como nivelar o brilho de duas fotos coladas). Onde as cenas vizinhas já concordam ou onde há transição ecológica natural gradual, o filtro detecta automaticamente e não altera o mapa."*

6. **"Isso não fica lento ou caro demais para rodar o Brasil inteiro todo ano?"**
   > *"Já rodamos o Brasil inteiro (42 anos, 1984–2025, `145.446 × 144.761` pixels) na nossa própria máquina local: 11h30 na placa de vídeo para o TLMG completo, gerando arquivos finais até menores (`10,3 GB` sem pirâmides / `16,5 GB` com pirâmides `2-4-8`) do que o filtro de mediana atual (`19,7 GB`)."*

7. **"Como isso conversa com as Regras de Integração da Coleção 11 e o MapBiomas Alerta?"**
   > *"O filtro já embute a área mínima de transição (`6 pixels` / `0,5 ha`) e salva os 42 anos de probabilidades calibradas (`0–100`), permitindo acoplar diretamente os alertas validados do MapBiomas Alerta e ajustes regionais da Coleção 11 sem precisar reprocessar a rede neural."*
