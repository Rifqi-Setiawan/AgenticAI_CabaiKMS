# Panel anotator LLM sebagai anotator kedua yang buta

Model panel: cc/claude-haiku-5-5, gh/gpt-4o (bukan Gemini). Prompt dan butir: `prompt_*.txt`, `butir.json`. Dihasilkan oleh `skrip/revisi_panel_skor.py`.

## A. Pemetaan atribut (butir referensi ONE_TO_ONE/NO_MATCH)

| Dataset | Pasangan | n | Sepakat | Kappa |
|---|---|---|---|---|
| P01 | penulis ~ cc/claude-haiku-5-5 | 218 | 202 (0.93) | 0.842 |
| P01 | penulis ~ gh/gpt-4o | 218 | 196 (0.90) | 0.772 |
| P01 | cc/claude-haiku-5-5 ~ gh/gpt-4o | 218 | 196 (0.90) | 0.775 |
| B01 | penulis ~ cc/claude-haiku-5-5 | 67 | 54 (0.81) | 0.744 |
| B01 | penulis ~ gh/gpt-4o | 67 | 50 (0.75) | 0.652 |
| B01 | cc/claude-haiku-5-5 ~ gh/gpt-4o | 67 | 59 (0.88) | 0.838 |

Butir yang kedua model sepakat berbeda dari penulis: 17 (`ketidaksepakatan_untuk_adjudikasi.csv`).

## B. Baris baru ekstensi skema 17 Nov (kriteria C1-C4)

| Kriteria | Model | n | Sepakat | Kappa | Lolos menurut penulis / model |
|---|---|---|---|---|---|
| C1 | cc/claude-haiku-5-5 | 70 | 67 | 0.000 | 70 / 67 |
| C2 | cc/claude-haiku-5-5 | 70 | 66 | 0.569 | 65 / 65 |
| C3 | cc/claude-haiku-5-5 | 70 | 62 | 0.371 | 61 / 65 |
| C4 | cc/claude-haiku-5-5 | 70 | 65 | -0.023 | 66 / 69 |
| lolos | cc/claude-haiku-5-5 | 70 | 58 | 0.318 | 56 / 64 |
| C1 | gh/gpt-4o | 70 | 70 | 1.000 | 70 / 70 |
| C2 | gh/gpt-4o | 70 | 66 | 0.317 | 65 / 69 |
| C3 | gh/gpt-4o | 70 | 61 | 0.142 | 61 / 68 |
| C4 | gh/gpt-4o | 70 | 67 | 0.386 | 66 / 69 |
| lolos | gh/gpt-4o | 70 | 56 | 0.079 | 56 / 68 |

## Adjudikasi (14 Des 2026, penulis, terhadap jangkar IPGRI/UPOV)

17 butir yang kedua model sepakat berbeda dari referensi diputus di `ketidaksepakatan_untuk_adjudikasi.csv`
(kolom `putusan_adjudikasi`, `dasar_adjudikasi`). Semua 17 mempertahankan referensi: 12 didukung deskriptor
terbitan, 1 konvensi (teks bebas gabungan: NULL dan COMPOSITE sama-sama tidak menulis ke satu baris), dan 4 analogi
tanpa deskriptor (panjang tangkai daun dan luas daun per fase). Sepuluh butir B01 adalah pengukuran per fase
(vegetatif/generatif) yang sudah dihitung ulang dalam analisis referensi longgar (F1 B01 0,887).

Catatan B: kedua model meloloskan lebih banyak baris baru (64 dan 68 dari 70) daripada penulis (56), sehingga
angka 56/70 di paper adalah hitungan yang lebih ketat. Kappa rendah (0,32 dan 0,08) karena hampir semua baris diloloskan model.
Jawaban kosong Claude Haiku yang tersisa setelah 5 putaran: 2 butir pemetaan P01 dan 3 baris baru (dihitung tidak menjawab).
