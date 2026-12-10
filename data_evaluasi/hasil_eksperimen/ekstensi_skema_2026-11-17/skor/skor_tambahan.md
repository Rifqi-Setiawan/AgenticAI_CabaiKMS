# Analisis tambahan F2

## Pengalihan: butir ONE_TO_ONE yang benar di mode beku tetapi tidak benar di mode adaptif

| Workbook | Atribut | Kunci gold | Beku | Adaptif | Status akuisisi |
|---|---|---|---|---|---|
| P01 | Bentuk potongan membujur buah | bentuk_buah | bentuk_buah | NULL | FAILED |
| P01 | Orientasi pedunkel bunga | posisi_bunga | posisi_bunga | orientasi_pedunkulus | - |
| P01 | Posisi tangkai bunga | posisi_bunga | posisi_bunga | orientasi_pedunkulus | - |

## Ringkasan metrik beku vs adaptif (template saja)

| Workbook | P beku | R beku | NULL recall beku | P adaptif | R adaptif | NULL recall adaptif |
|---|---|---|---|---|---|---|
| R02 | {"n_target": 18, "n_tanpa_target": 31, "precision": 1.0, "recall": 1.0, "f1": 1.0, "recall_atribut_baru": 1.0} | | | {"n_target": 18, "n_tanpa_target": 31, "precision": 1.0, "recall": 1.0, "f1": 1.0, "recall_atribut_baru": 1.0} | | |
| N07 | {"n_target": 20, "n_tanpa_target": 44, "precision": 1.0, "recall": 1.0, "f1": 1.0, "recall_atribut_baru": 1.0} | | | {"n_target": 20, "n_tanpa_target": 44, "precision": 1.0, "recall": 1.0, "f1": 1.0, "recall_atribut_baru": 1.0} | | |
| N08 | {"n_target": 9, "n_tanpa_target": 11, "precision": 1.0, "recall": 1.0, "f1": 1.0, "recall_atribut_baru": 1.0} | | | {"n_target": 9, "n_tanpa_target": 11, "precision": 1.0, "recall": 1.0, "f1": 1.0, "recall_atribut_baru": 1.0} | | |
| N09 | {"n_target": 24, "n_tanpa_target": 48, "precision": 1.0, "recall": 1.0, "f1": 1.0, "recall_atribut_baru": 1.0} | | | {"n_target": 24, "n_tanpa_target": 48, "precision": 1.0, "recall": 1.0, "f1": 1.0, "recall_atribut_baru": 1.0} | | |
| P01 | {"n_target": 58, "n_tanpa_target": 159, "precision": 1.0, "recall": 0.8620689655172413, "f1": 0.9259259259259259, "recall_atribut_baru": 1.0} | | | {"n_target": 58, "n_tanpa_target": 159, "precision": 0.9795918367346939, "recall": 0.8275862068965517, "f1": 0.897196261682243, "recall_atribut_baru": 0.9937106918238994} | | |

## Baris akuisisi yang menampung butir gold ONE_TO_ONE (calon duplikat baris template)

| Baris akuisisi | Kunci template gold (jumlah butir) |
|---|---|
| `undulasi_tepi_daun` | tepi_daun (2) |
| `orientasi_pedunkulus` | posisi_bunga (2) |
| `bulu_pada_buku_batang` | batang (1) |
| `lepuhan_daun` | tekstur_daun (1) |

## Panggilan LLM per workbook (provider_trace)

| Workbook | Panggilan | Sukses | Median latensi (s) | Total latensi (s) | Pembanding beku |
|---|---|---|---|---|---|
| R02 | 45 | 45 | 7.0 | 349 | 45 |
| N07 | 42 | 42 | 7.7 | 343 | 58 |
| N08 | 16 | 16 | 8.2 | 154 | 20 |
| N09 | 46 | 46 | 19.5 | 1276 | 69 |
| P01 | 193 | 193 | 11.4 | 2389 | 217 |

Peran panggilan: {('text', None): 342}