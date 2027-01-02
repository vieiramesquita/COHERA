# Executive & Scientific Guide: Why **COHERA** (*Contextual Harmonization & Ecological Regularization Architecture*) Outperforms the Multidimensional Median Filter (`5×3×3`)

> **Purpose of this document:** present in clear decision-making language — backed by peer-reviewed literature and a full national audit across **85,152 stratified random samples** (127 grouped **Brazilian Institute of Geography and Statistics (IBGE)** 1:250,000 topographic charts × 6 **Brazilian Agricultural Research Corporation (EMBRAPA)** terrain slope classes; visually interpreted annually for 1985–2024 on Landsat composites via the **Image Processing and Geographic Information System (GIS) Laboratory (LAPIG)** / **Federal University of Goiás (UFG)** **Temporal Visual Inspection (TVI)** platform by 3 independent interpreters plus a senior supervisor-interpreter; Parente et al., 2021; Ferreira Jr., Matos, et al., 2026) — **how** we derived the **Contextual Harmonization & Ecological Regularization Architecture (COHERA)**, **how** its three submodules — **Transition Learning Multidimensional Gap (TLMG**, `cohera.tlmg`), Spatial, Morphological & Temporal Guards (`cohera.guards`), and **Tile Probability Seam (TPS**, `cohera.tps`) — work together, and **why** it outperforms the conventional multidimensional median filter (`5×3×3`) on both Landsat 30 m and Sentinel-2 10 m time series.

---

## Quick Glossary

| Full Name (Acronym) | Practical Meaning |
| :--- | :--- |
| **Contextual Harmonization & Ecological Regularization Architecture (COHERA)** | Complete 3-stage spatio-temporal post-processing and seam harmonization framework. |
| **Transition Learning Multidimensional Gap (TLMG, `cohera.tlmg`)** | Stage 1 neural sequence + biome [Conditional Random Field (CRF)](https://repository.upenn.edu/items/c9aea099-b5c8-4fdd-901c-15b6f889e4a7) module that learns real ecological transitions and cloud reliability. |
| **Spatial, Morphological & Temporal Guards (`cohera.guards`)** | Stage 2 edge-aware cleaning, linear valley protection ([*Frangi Vesselness Filter*](https://doi.org/10.1007/bfb0056195) + [*Black Top-Hat*](https://doi.org/10.1007/978-3-662-05088-0)), Filament v2 road filter, symmetric oscillation suppression, and `60% / 40%` boundary guards. |
| **Tile Probability Seam (TPS, `cohera.tps`)** | Stage 3 (optional / standalone) [*Screened Poisson*](https://doi.org/10.1145/1731047.1731048) ([Poisson image editing](https://doi.org/10.1145/882262.882269)) Partial Differential Equation (PDE) module that removes straight-line seams across orbital scenes/charts without blurring. |
| **Permanent Preservation Area (APP — *Área de Preservação Permanente*)** | Narrow riparian forest corridors along rivers and creeks protected by Brazilian law. |
| **[Random Forest (RF)](https://doi.org/10.1023/A:1010933404324)** | Per-year/per-scene classifier generating raw annual probability maps ([Breiman, 2001](https://doi.org/10.1023/A:1010933404324)). |
| **[Bidirectional Gated Recurrent Unit (BiGRU)](https://doi.org/10.3115/v1/D14-1179)** | Bidirectional recurrent neural network ([Cho et al., 2014](https://doi.org/10.3115/v1/D14-1179); [Schuster & Paliwal, 1997](https://doi.org/10.1109/78.650093)) reading the entire multi-year trajectory forward and backward simultaneously. |
| **[Conditional Random Field (CRF)](https://repository.upenn.edu/items/c9aea099-b5c8-4fdd-901c-15b6f889e4a7) / [Markov Random Field (MRF)](https://doi.org/10.1109/TPAMI.1984.4767596)** | Probabilistic graphical models stabilizing temporal trajectories by biome (CRF; [Lafferty et al., 2001](https://repository.upenn.edu/items/c9aea099-b5c8-4fdd-901c-15b6f889e4a7)) and cleaning spatial speckle along true edges (MRF; [Geman & Geman, 1984](https://doi.org/10.1109/TPAMI.1984.4767596)). |
| **Overall Accuracy (OA), User's Accuracy (UA), Producer's Accuracy (PA), and F1-Score (F1)** | Standard cartographic validation metrics; F1 is the harmonic mean of Precision (UA) and Recall (PA). |
| **Out-of-Sample (OOS), Out-of-Bag (OOB), and Cross-Validation (CV)** | Strict evaluation protocols ensuring accuracy metrics are measured without spatial or pixel memorization leakage. |
| **Worldwide Reference System 2 (WRS-2)** | Official Landsat orbital path/row scene grid (~185 × 185 km per scene). |
| **Graphics Processing Unit (GPU) & Geographic Information System (GIS)** | Parallel hardware used for spatial filtering (GPU) and mapping software consuming the final GeoTIFF pyramids (GIS). |

---

## 1. Executive Summary ("The 2-Minute Case")

### Why the Legacy Median Filter (`5×3×3`) Hit Its Structural Ceiling

The conventional spatio-temporal median filter (`3×3` pixels in space × `5` years in time) suffers from **four structural limitations** — especially acute on **Landsat 30 m** imagery:

1. **Erases narrow streams, riparian APPs, and rural roads at 30 m:** within a `3×3` spatial window (`90 × 90 m`), a narrow stream with its riparian forest or a 30 m road occupies only 3 of 9 pixels — losing the `6 vs. 3` vote and being absorbed into pasture. *(At Sentinel-2 10 m, `3×3` covers only 30 m and preserves wider corridors better, yet narrow farm tracks and center-pivot rings still enter raw RF classifications.)*
2. **Systematic 1-to-2-year lag on real land-cover changes:** requiring a 3-of-5 majority causes the median to miss the first 1–2 years of pasture expansion (`Non-Pasture → Pasture`) or abandonment (`Pasture → Non-Pasture`), capturing only `26.17%` of true entries (±1 yr).
3. **Blind to cloud cover and biome ecology:** assigns identical weight to a cloud-obscured Amazon year and a clear Cerrado year while applying one fixed rule across all six Brazilian biomes.
4. **Leaves thousands of spurious oscillations and orbital scene seams:** preserves `3,155` isolated 1-year pulses (`Non-Pasture → Pasture → Non-Pasture`) and `2,758` 1-year dropouts (`Pasture → Non-Pasture → Pasture`) in the validation set and freezes abrupt steps along WRS-2 scene and IBGE 1:250k chart boundaries.

![Comparison between the 5x3x3 Median Filter and COHERA at Landsat 30 m](figures/nb_01_median_vs_tlmg_analogy.jpg)

### National Scorecard — Landsat 30 m Brazil (`1985–2024`, 85,152 LAPIG Samples Weighted by Design Weights)

| Indicator (Full Brazil, 42 yrs, Landsat 30 m) | Legacy `5×3×3` Median | **Final `COHERA-L30 v2`** | Net Gain |
| :--- | :---: | :---: | :---: |
| **Overall Accuracy (OA)** | `92.05%` | **`92.91%`** *(Out-of-Sample spatial Cross-Validation, OOS CV: `92.54%`)* | **+0.86 percentage points (pp)** *(wins all 6 biomes)* |
| **Pasture F1-Score (F1)** | `80.54%` | **`82.86%`** *(OOS spatial CV: `81.75%`)* | **+2.32 pp** |
| **User's Accuracy / Precision (UA)** | `88.14%` | **`89.26%`** | **+1.12 pp** *(fewer false positives)* |
| **Producer's Accuracy / Recall (PA)** | `74.15%` | **`77.32%`** | **+3.17 pp** *(fewer omissions)* |
| **New Pasture Detection (`Non-Pasture → Pasture`, ±1 yr)** | `26.17%` | **`41.84%`** | **+15.67 pp (+60% relative)** |
| **Pasture Exit Detection (`Pasture → Non-Pasture`, ±1 yr)** | `20.43%` | **`25.67%`** | **+5.24 pp** |
| **Spurious 1-, 2-, and 3-Year Oscillations** | `5,913+` | **`0`** | **−100% (exact elimination)** |
| **Narrow streams, APPs & roads (30 m)** | Erased by `3×3` | **Preserved temporally from satellite signal** | **No retroactive bias** |
| **WRS-2 scene seams (Northeast / Pantanal)** | Sharp artificial line | **Removed by `cohera.tps` (2-pass median log-odds)** | **Zero 30 m blurring** |
| **42 annual binary maps (with 2-4-8 overviews)** | `19.72 GB` *(no pyramids)* | **`16.42 GB`** *(with 2-4-8 pyramids)* | **Lighter & GIS-ready** |

### Sentinel-2 10 m Scorecard — Cerrado & 176 IBGE Charts (`2020–2024`, Unbiased OOS-10m `85k` Validation)

| Scope / Pipeline (`233,772 × 256,036`, 10 m) | OA (`85k`) | F1 (`85k`) | UA (`85k`) | PA (`85k`) | Entry (`0 → 1`) / Exit (`1 → 0`) | Oscillations |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **176 charts** — Legacy `5×3×3` Median | `90.56%` | `84.24%` | `91.23%` | `78.24%` | `29.34% / 25.99%` | `135` |
| **176 charts** — **`COHERA-S2 v3`** | **`91.23%`** | **`85.30%`** | **`92.46%`** | **`79.17%`** | **`29.45% / 24.54%`** | **`0`** |
| **Cerrado** — Legacy `5×3×3` Median | `92.86%` | `87.84%` | `94.40%` | `82.14%` | `38.12% / 31.68%` | `63` |
| **Cerrado** — **`COHERA-S2 v3`** | **`93.14%`** | **`88.36%`** | **`94.54%`** | **`82.94%`** | **`37.93% / 32.53%`** | **`0`** |

---

## 2. How Each Solution Emerged from the Data

| Input Source | Empirical Finding | COHERA Design Decision |
| :--- | :--- | :--- |
| **MapBiomas / LAPIG Validation Samples (`85k`, 85,152 stratified random points across 127 grouped IBGE 1:250k charts × 6 EMBRAPA slope classes, TVI-interpreted by 3 independent specialists + senior supervisor, Accuracy Col. 3, 1985–2024; Parente et al., 2021; Ferreira Jr., Matos, et al., 2026)** | Transition dynamics vary sharply across biomes ($\chi^2 = 1,879, p \approx 0$) and decades (`3.27× → 0.65×`). Rare transitions in Pampa/Pantanal have &lt; 30 events; in Pampa, native grassland (*Formação Campestre*) represents the pastoral matrix (49,918 point-years). | **Biome-Conditioned Linear-Chain CRF** anchored via *Empirical Bayes* ecological priors, evaluated with 127-grouped-chart spatial blocking, design-weighted estimators (Stehman, 2014; Stehman & Foody, 2019), and formal native-grassland validation rules. |
| **Training Samples (`64k`)** | Used strictly for classifier training (never for accuracy reporting). Upstream RF probabilities over training points are in-sample optimistic (`0.728` vs. `0.644` OOS), motivating **Out-of-Bag (OOB)** probability export in future collections. | Unified Pasture class (cultivated + natural pasture), reserved strictly for training; all accuracy benchmarks rely exclusively on the independent `85k` validation sample. |
| **Raw Annual Probability Maps (30 m, 42 yrs)** | Quantizing `Int32 (0..10000)` to `uint8 (0..100)` yields `0.24%` mean difference and zero F1 loss while cutting storage ~10×. | Lightweight `uint8` probability representation + sequential block Input/Output (I/O). |
| **24-Month Clear-Observation Composites (381 Landsat WRS-2 useful footprints)** | Counting observations without clipping to each scene's useful footprint inflated counts by `1.326×` in sidelap zones; exact clipping exposed 9,288 zero-observation point-years (`14.33%` raw RF error). | National 42-year useful clear-observation stack wired into the **Observation Reliability Gate** (`+6.96 pp` F1 in cloudy years). |
| **Sentinel-2 10 m Cerrado Probability Maps (176 IBGE charts, 2020–2025)** | Value `0` inside the 176 charts is genuine `0%` probability (`0.000%` true pasture rate); upstream RF memorized exact 10 m sample pixels (`95.56%` at 0 m vs. `86.70%` at 10 m); subtle real chart seams (`6–14 pp`) and farm-track/pivot-ring filaments occur at 10 m. | Unbiased **OOS-10m shifted patch protocol**, Dual-Ring 5×5 spatial encoder, `cohera.tps` Same-Class Border Guard (`|p_A - p_B| < 45 pp`), and **Surgical Filament v2** (`559.96M` road/pivot pixels removed). |

---

## 3. How COHERA Works (3-Stage Architecture & Execution Order)

![COHERA 3-Stage Architecture](figures/nb_02_tlmg_tps_3stage_architecture.jpg)

> **Probability-to-Binary Execution Order & Transition-Learning Scope:** Stage 1 (`cohera.tlmg`) does **not** classify satellite imagery or generate a map from scratch (it uses zero spectral bands and zero geographic coordinates); it solely learns **multi-year land-cover transition dynamics and cloud-reliability behavior** over an independently produced Random Forest probability cube. Continuous probabilities (`0–100`) flow through **Step 1 (`cohera.tlmg`) → Step 2A (Potts-MRF in log-odds + raw linear veto masks) → Step 3 (`cohera.tps` Screened Poisson harmonization)**, and hard binarization (`0 / 1`) occurs only at **Step 2B** (veto-aware `0.60` threshold → Guarded Sieve → Surgical Filament v2 at 10 m → Symmetric Zero-Oscillations + `60% / 40%` Boundary Guards). Running TPS *after* Stage 1/MRF and *before* final binarization prevents the nonlinear `BiGRU + CRF` from re-amplifying residual tile steps (Pernambuco 2020 proof: pre-TLMG left a `38.4 pp` binary jump vs. `17.1 pp` with post-TLMG 2-pass TPS), measures border jumps on a cleaner probability surface, and keeps raw linear vetoes untouched. Spatial cross-validation blocked across all 127 grouped IBGE charts confirms that gains generalize across unseen regions, while the conservative `0.60` threshold (chosen via visual auditing rather than F1 maximization, since `0.50` gave higher spatial-CV F1) prevents bleeding into croplands, roads, and riparian corridors.

### Stage 1 — `cohera.tlmg`: Biome-Conditioned Temporal Memory
- Reads the entire multi-year trajectory (`42` years at 30 m; `6` years at 10 m) using a **2-layer [BiGRU](https://doi.org/10.3115/v1/D14-1179) + [Multi-Head Self-Attention](https://doi.org/10.48550/arXiv.1706.03762) + Biome [Linear-Chain CRF](https://repository.upenn.edu/items/c9aea099-b5c8-4fdd-901c-15b6f889e4a7)**.
- Uses explicit center-contrast spatial encoders (Center-Contrast 3×3 at 30 m; Dual-Ring 5×5 at 10 m) via a [**Multilayer Perceptron (MLP)**](https://doi.org/10.1038/323533a0) without raw longitude/latitude inputs, plus the clear-observation Reliability Gate on Landsat 30 m.

### Stage 2 — `cohera.guards`: Spatial, Morphological & Temporal Guards
- **Bilateral Potts-MRF (GPU):** cleans isolated speckle inside homogeneous pastures while stopping immediately at sharp edges in the temporal probability guide.
- **Temporal Linear Valley Guard (*Frangi Vesselness Filter* + *Black Top-Hat*):** detects narrow dark linear valleys (1–3 pixels) directly from the satellite probability series with multi-year persistence (3 yrs at 30 m; 2 yrs at 10 m), preserving streams, APPs, and highways without relying on external static vector datasets such as OpenStreetMap (avoiding retroactive temporal bias in historical series).
- **Guarded 8-Connected Sieve & Surgical Filament v2 (10 m):** enforces minimum transition area (`6 px ≈ 0.54 ha` at 30 m; `50/20 px` at 10 m) without filling vetoed pixels, and at 10 m strips long (`≥ 120 m`), skinny (`≤ 34 m`), elongated (`iso ≥ 5.5`) road/carreador/pivot-ring filaments using exact-disk **Open Source Computer Vision Library (OpenCV)** morphology (21× faster, bit-for-bit identical).
- **Symmetric Zero-Oscillation Rules & `60% / 40%` Boundary-Year Guards:** eliminates 1-year spikes (`Non-Pasture → Pasture → Non-Pasture`, `208.6×` noise/signal), 1-year dropouts (`Pasture → Non-Pasture → Pasture`, `167.4×`), 2-year dropouts (`Pasture × 2 → Non-Pasture × 2 → Pasture × 2`, `43.8×`), symmetric 2-year false pulses (`Non-Pasture × 2 → Pasture × 2 → Non-Pasture × 2`, `44.3×`), and 3-year gaps inside consolidated pasture (`Pasture × 2 → Non-Pasture × 3 → Pasture × 2`, kept as consolidated Pasture), while applying `≥ 60% / ≤ 40%` raw-probability confirmation at the first and last years of the series.

![Frangi Vesselness Filter analogy from medical angiography to satellite imagery](figures/nb_04_frangi_medicina_para_satelite.jpg)

![Close-up Landsat 30 m visual validation across Atlantic Forest, Cerrado, and Amazon](figures/fig_l30_pilots.jpg)

### Stage 3 (Optional / Standalone) — `cohera.tps`: Tile Probability Seam
- **Screened Poisson `2×` in Pixelwise Median Log-Odds:** measures artificial border jumps across orbital scenes/charts (avoiding Jensen's inequality flattening from spatial probability averaging), filters natural ecotones via the *Step-vs-Slope* guard (and Same-Class Border Guard at 10 m), and solves a sparse Screened Poisson PDE ($L \approx 20\text{–}22\text{ km}$) that blends away border steps with **zero high-resolution blurring**.

![3-step intuitive diagram of TPS Screened Poisson seam harmonization](figures/nb_03_tps_seam_poisson_concept.jpg)

![Poisson equation analogy from panoramic photography to Landsat scenes](figures/nb_05_poisson_foto_para_satelite.jpg)

![Real 30 m proof at the extreme Pernambuco WRS-2 seam (-9.10801, -37.95664, 2020)](figures/fig_l30_tps_pe2020.jpg)

---

## 4. Scientific References (30 Peer-Reviewed Articles, Datasets & Official Algorithm Theoretical Basis Documents — ATBDs)

1. **Parente, L., Mattos, A. P., Baumann, L., Lopes, V., Silva, E. B., Nogueira, S., Mesquita, V. V., & Ferreira, L. G. (2021).** *Shaping the Brazilian landscape: a process driven by land occupation, large-scale deforestation, and rapid agricultural expansion.* **Research Square**. [DOI: 10.21203/rs.3.rs-819697/v1](https://doi.org/10.21203/rs.3.rs-819697/v1) · Public 85,152-sample dataset: [Zenodo 10.5281/zenodo.5136666](https://doi.org/10.5281/zenodo.5136666)
2. **Ferreira Jr., L. G., Matos, A. P., Assunção, A. P., Falcão, A. R., Mesquita, V. V., Parente, L., Andrade, T., & Bauman, L. (2026).** *MapBiomas — Accuracy Assessment Appendix, Collection 11* (Version 1, August 2026). LAPIG / UFG & MapBiomas Network. [MapBiomas Validation Strategies](https://brasil.mapbiomas.org/en/iniciativas-e-produtos/metodologia-mapbiomas/analise-de-acuracia/)
3. **MapBiomas Network (2026).** *MapBiomas 10-meters Algorithm Theoretical Basis Document (ATBD) — Collection 4* (Version 1.1, August 2026). [MapBiomas 10 m Land Cover](https://brasil.mapbiomas.org/en/iniciativas-e-produtos/cobertura-e-uso-da-terra/cobertura-10m/cobertura/)
4. **Cochran, W. G. (1977).** *Sampling Techniques* (3rd ed.). New York: John Wiley & Sons.
5. **Stehman, S. V. (2014).** *Estimating area and map accuracy for stratified random sampling when the strata are different from the map classes.* **International Journal of Remote Sensing**, 35(13), 4923–4939. [DOI: 10.1080/01431161.2014.930207](https://doi.org/10.1080/01431161.2014.930207)
6. **Stehman, S. V., & Foody, G. M. (2019).** *Key issues in rigorous accuracy assessment of land cover products.* **Remote Sensing of Environment**, 231, 111199. [DOI: 10.1016/j.rse.2019.05.018](https://doi.org/10.1016/j.rse.2019.05.018)
7. **Pontius Jr., R. G., & Millones, M. (2011).** *Death to Kappa: birth of quantity disagreement and allocation disagreement for accuracy assessment.* **International Journal of Remote Sensing**, 32(15), 4407–4429. [DOI: 10.1080/01431161.2011.552923](https://doi.org/10.1080/01431161.2011.552923)
8. **Parente, L. L., Mesquita, V. V., Miziara, F., Baumann, L. R. F., & Ferreira, L. G. (2019).** *Assessing the pasturelands and livestock dynamics in Brazil, from 1985 to 2017.* **Remote Sensing of Environment**, 232, 111301. [DOI: 10.1016/j.rse.2019.111301](https://doi.org/10.1016/j.rse.2019.111301)
9. **Souza, C. M., Shimbo, J. Z., Rosa, M. R., Parente, L. L., Alencar, A. A. C., Rudorff, B. F. T., et al. (2020).** *Reconstructing Three Decades of Land Use and Land Cover Changes in Brazilian Biomes with Landsat Archive and Earth Engine.* **Remote Sensing**, 12(17), 2735. [DOI: 10.3390/rs12172735](https://doi.org/10.3390/rs12172735)
10. **Olofsson, P., Foody, G. M., Herold, M., Stehman, S. V., Woodcock, C. E., & Wulder, M. A. (2014).** *Good practices for estimating area and assessing accuracy of land change.* **Remote Sensing of Environment**, 148, 42–57. [DOI: 10.1016/j.rse.2014.02.015](https://doi.org/10.1016/j.rse.2014.02.015)
11. **Thompson, S. K. (1987).** *Sample Size for Estimating Multinomial Proportions.* **The American Statistician**, 41(1), 42–46. [DOI: 10.1080/00031305.1987.10475440](https://doi.org/10.1080/00031305.1987.10475440)
12. **Abercrombie, S. P., & Friedl, M. A. (2016).** *Improving the Consistency of Multitemporal Land Cover Maps Using a Hidden Markov Model.* **IEEE TGRS**, 54(2), 703–713. [DOI: 10.1109/TGRS.2015.2463689](https://doi.org/10.1109/TGRS.2015.2463689)
13. **Liu, D., & Cai, S. (2012).** *A Spatial-Temporal Modeling Approach to Reconstructing Land-Cover Change Trajectories from Multi-temporal Satellite Imagery.* **Annals of the AAG**, 102(6), 1329–1347. [DOI: 10.1080/00045608.2011.596357](https://doi.org/10.1080/00045608.2011.596357)
14. **Wehmann, A., & Liu, D. (2015).** *A spatial–temporal contextual Markovian kernel method for multi-temporal land cover mapping.* **ISPRS JPRS**, 107, 77–89. [DOI: 10.1016/j.isprsjprs.2015.04.009](https://doi.org/10.1016/j.isprsjprs.2015.04.009)
15. **Breiman, L. (2001).** *Random Forests.* **Machine Learning**, 45(1), 5–32. [DOI: 10.1023/A:1010933404324](https://doi.org/10.1023/A:1010933404324)
16. **Rumelhart, D. E., Hinton, G. E., & Williams, R. J. (1986).** *Learning representations by back-propagating errors.* **Nature**, 323(6088), 533–536. [DOI: 10.1038/323533a0](https://doi.org/10.1038/323533a0)
17. **Schuster, M., & Paliwal, K. K. (1997).** *Bidirectional recurrent neural networks.* **IEEE Transactions on Signal Processing**, 45(11), 2673–2681. [DOI: 10.1109/78.650093](https://doi.org/10.1109/78.650093)
18. **Cho, K., van Merriënboer, B., Gulcehre, C., Bahdanau, D., Bougares, F., Schwenk, H., & Bengio, Y. (2014).** *Learning Phrase Representations using RNN Encoder–Decoder for Statistical Machine Translation.* **EMNLP 2014**, pp. 1724–1734. [DOI: 10.3115/v1/D14-1179](https://doi.org/10.3115/v1/D14-1179)
19. **Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I. (2017).** *Attention Is All You Need.* **NeurIPS**, 30, 5998–6008. [DOI: 10.48550/arXiv.1706.03762](https://doi.org/10.48550/arXiv.1706.03762)
20. **Lafferty, J., McCallum, A., & Pereira, F. C. N. (2001).** *Conditional Random Fields: Probabilistic Models for Segmenting and Labeling Sequence Data.* **ICML 2001**, pp. 282–289 (Morgan Kaufmann). [Penn ScholarlyCommons](https://repository.upenn.edu/items/c9aea099-b5c8-4fdd-901c-15b6f889e4a7)
21. **Geman, S., & Geman, D. (1984).** *Stochastic Relaxation, Gibbs Distributions, and the Bayesian Restoration of Images.* **IEEE TPAMI**, PAMI-6(6), 721–741. [DOI: 10.1109/TPAMI.1984.4767596](https://doi.org/10.1109/TPAMI.1984.4767596)
22. **Soille, P. (2004).** *Morphological Image Analysis: Principles and Applications* (2nd ed.). Berlin/Heidelberg: Springer. [DOI: 10.1007/978-3-662-05088-0](https://doi.org/10.1007/978-3-662-05088-0)
23. **Rußwurm, M., & Körner, M. (2018).** *Multi-Temporal Land Cover Classification with Sequential Recurrent Encoders.* **ISPRS IJGI**, 7(4), 129. [DOI: 10.3390/ijgi7040129](https://doi.org/10.3390/ijgi7040129)
24. **Rußwurm, M., & Körner, M. (2020).** *Self-attention for raw optical Satellite Time Series Classification.* **ISPRS JPRS**, 169, 421–435. [DOI: 10.1016/j.isprsjprs.2020.06.006](https://doi.org/10.1016/j.isprsjprs.2020.06.006)
25. **Schindler, K. (2012).** *An Overview and Comparison of Smooth Labeling Methods for Land-Cover Classification.* **IEEE TGRS**, 50(11), 4534–4545. [DOI: 10.1109/TGRS.2012.2192741](https://doi.org/10.1109/TGRS.2012.2192741)
26. **Frangi, A. F., Niessen, W. J., Vincken, K. L., & Viergever, M. A. (1998).** *Multiscale vessel enhancement filtering.* **MICCAI '98 (LNCS)**, pp. 130–137. [DOI: 10.1007/bfb0056195](https://doi.org/10.1007/bfb0056195)
27. **Pérez, P., Gangnet, M., & Blake, A. (2003).** *Poisson image editing.* **ACM TOG (SIGGRAPH)**, 22(3), 313–318. [DOI: 10.1145/882262.882269](https://doi.org/10.1145/882262.882269)
28. **Bhat, P., Zitnick, C. L., Cohen, M., & Curless, B. (2010).** *GradientShop: A gradient-domain optimization framework for image and video filtering.* **ACM TOG**, 29(2), Article 10, 1–14. [DOI: 10.1145/1731047.1731048](https://doi.org/10.1145/1731047.1731048)
29. **Xia, M., Yao, J., & Gao, Z. (2019).** *A closed-form solution for multi-view color correction with gradient preservation.* **ISPRS JPRS**, 157, 188–200. [DOI: 10.1016/j.isprsjprs.2019.09.004](https://doi.org/10.1016/j.isprsjprs.2019.09.004)
30. **Li, L., Xia, M., Liu, C., Li, L., Wang, H., & Yao, J. (2020).** *Jointly optimizing global and local color consistency for multiple image mosaicking.* **ISPRS JPRS**, 170, 45–56. [DOI: 10.1016/j.isprsjprs.2020.10.006](https://doi.org/10.1016/j.isprsjprs.2020.10.006)
