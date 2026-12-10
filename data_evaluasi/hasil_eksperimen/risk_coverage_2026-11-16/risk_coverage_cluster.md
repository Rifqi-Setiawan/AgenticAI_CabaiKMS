# Risk-coverage dan cluster bootstrap (held-out, dari log; tanpa panggilan LLM baru)

Gold `gold/final/gold_semua_dataset_final.csv`; CABAI-KMS `hasil_eksperimen/hasil_harness/2026-11-07_bge-m3` rep[1, 2, 3]; baseline `hasil_eksperimen/banding_skema_2026-11-14`.
Held-out: 208 butir (71 bertarget, 137 NO_MATCH). Coverage maksimum tanpa salah = 0.341 (semua butir bertarget ditulis benar, semua NULL tidak ditulis).
Butir yang punya prediksi baseline: Magneto 208, SF 208.

## 1. Risk-coverage

Menulis = prediksi tidak kosong dan skor >= tau. Risk = tulisan salah / tulisan. AURC lebih kecil = lebih baik.

| Sistem | AURC | Coverage maks @ risk 0 | Coverage maks @ risk <=2% | Coverage maks @ risk <=5% | Tanpa ambang: coverage / risk / salah |
|---|---|---|---|---|---|
| CABAI-KMS (confidence LLM) | 0.0000 | 0.341 (tau 0.9, recall 1.000) | 0.341 (tau 0.9, recall 1.000) | 0.341 (tau 0.9, recall 1.000) | 0.341 / 0.000 / 0 |
| MagnetoLLM BGE-M3 (skor) | 0.3135 | 0.284 (tau 0.9, recall 0.831) | 0.322 (tau 0.85, recall 0.930) | 0.332 (tau 0.8, recall 0.930) | 1.000 / 0.678 / 141 |
| MagnetoLLM MPNet (skor) | 0.3373 | 0.288 (tau 0.88, recall 0.845) | 0.303 (tau 0.85, recall 0.873) | 0.312 (tau 0.82, recall 0.873) | 0.995 / 0.700 / 145 |
| Similarity Flooding (skor) | 0.4577 | 0.096 (tau 0.0368, recall 0.282) | 0.096 (tau 0.0368, recall 0.282) | 0.149 (tau 0.0355, recall 0.423) | 1.000 / 0.769 / 160 |

### Ambang gate pada CABAI-KMS (rep1)

| tau | ditulis | salah | recall target |
|---|---|---|---|
| 0.0 | 71 | 0 | 1.000 |
| 0.6 | 71 | 0 | 1.000 |
| 0.85 | 71 | 0 | 1.000 |
| 0.9 | 71 | 0 | 1.000 |
| 0.95 | 70 | 0 | 0.986 |

### Per repetisi (tau 0.6)

| rep | ditulis | salah | AURC | F1 |
|---|---|---|---|---|
| 1 | 71 | 0 | 0.0000 | 1.000 |
| 2 | 71 | 0 | 0.0000 | 1.000 |
| 3 | 71 | 0 | 0.0000 | 1.000 |

## 2. Cluster bootstrap per workbook (4 workbook, 10000 resampel; hanya 35 kombinasi workbook berbeda)

| Metode | F1 | CI 95% (cluster) |
|---|---|---|
| S1 exact-name | 0.621 | [0.500, 0.688] |
| S2 retrieval top-1 | 0.420 | [0.316, 0.468] |
| S4 CABAI-KMS | 1.000 | [1.000, 1.000] |
| MagnetoLLM BGE-M3 | 0.957 | [0.815, 1.000] |
| MagnetoLLM MPNet | 0.916 | [0.828, 0.958] |
| Similarity Flooding | 0.661 | [0.439, 0.784] |

| Selisih | Titik | CI 95% (cluster) | Proporsi resampel <= 0 |
|---|---|---|---|
| S4 CABAI-KMS - MagnetoLLM BGE-M3 | +0.043 | [+0.000, +0.185] | 0.061 |
| S4 CABAI-KMS - MagnetoLLM MPNet | +0.084 | [+0.042, +0.172] | 0.000 |
| S4 CABAI-KMS - S1 exact-name | +0.379 | [+0.312, +0.500] | 0.000 |

Pembanding: bootstrap per butir untuk S4 - MagnetoLLM BGE-M3 = [+0.014, +0.082].

## 3. F1 per workbook (held-out)

| Workbook | target/NULL | S1 exact-name | S2 retrieval top-1 | S4 CABAI-KMS | MagnetoLLM BGE-M3 | MagnetoLLM MPNet | Similarity Flooding |
|---|---|---|---|---|---|---|---|
| R02 | 18/32 | 0.615 | 0.418 | 1.000 | 1.000 | 0.971 | 0.516 |
| N07 | 20/45 | 0.710 | 0.429 | 1.000 | 0.974 | 0.919 | 0.824 |
| N08 | 9/12 | 0.364 | 0.207 | 1.000 | 0.667 | 0.714 | 0.200 |
| N09 | 24/48 | 0.629 | 0.479 | 1.000 | 1.000 | 0.933 | 0.750 |
