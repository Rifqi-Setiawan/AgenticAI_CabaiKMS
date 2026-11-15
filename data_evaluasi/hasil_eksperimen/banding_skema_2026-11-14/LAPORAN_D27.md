# D27: Pembanding pemetaan atribut eksternal (14-15 Nov 2026)

Pertanyaan: seberapa baik skor pemetaan atribut CABAI-KMS dibanding sistem pemetaan skema lain yang terpublikasi,
pada data yang sama?

## Cara

- **Data kita di sistem mereka.** Atribut 7 workbook (`sumber.json`, semua nilai mentah dari parser sistem) dicocokkan
  ke 60 baris template kanonik (`target.json`: label + contoh nilai; alias template tidak diberikan). Gold =
  `gold/final/gold_semua_dataset_final.csv` (terverifikasi), butir ONE_TO_ONE dan NO_MATCH.
- Uji baru: R02, N07, N08, N09 (71 ONE_TO_ONE, 137 NO_MATCH). Pengembangan: S01-S03 (70, 7).
- Keputusan pembanding: kandidat teratas per atribut; NULL bila skor di bawah ambang. Ambang dipilih di pengembangan
  (F1 maksimum) lalu dipakai apa adanya di uji, seperti CABAI-KMS yang dikembangkan di S01-S03. Metrik =
  `hitung_metrik.attr_metrics` (sama dengan skor CABAI-KMS).
- **Valentine** (Koutras et al., ICDE 2021), paket `valentine==1.1.1`: `skrip/banding_valentine.py`.
- **Magneto** (Liu et al., PVLDB 18, 2025, doi:10.14778/3742728.3742757), repo resmi `VIDA-NYU/magneto-matcher`
  commit 6620623: `skrip/banding_magneto.py`. Varian ZS = embedding + bipartite reranker; varian LLM = konfigurasi
  `MagnetoGPT` di skrip benchmark resmi (bipartite reranker mati, LLM reranker dengan prompt asli). LLM = Gemini 3.8
  Flash (makalah memakai GPT-4o-mini). Satu penyesuaian kompatibilitas: wadah `MatcherResults` diganti dict
  (Magneto ditulis untuk valentine < 1.0). Varian LLM dijalankan dari PC lewat gateway Octa (`gemini-3.8-flash`)
  karena 9router (antigravity) menolak 403 pada 14-15 Nov 2026; CABAI-KMS memakai `ag/gemini-3.8-flash-medium`.

## Hasil (uji baru R02, N07, N08, N09)

| Metode | Precision | Recall | **F1** | Recall NULL |
|---|---|---|---|---|
| **CABAI-KMS S4 (sistem penuh)** | **1,000** | **1,000** | **1,000** | **1,000** |
| Magneto LLM (bge-m3 + Gemini 3.8 Flash) | 0,985 | 0,930 | 0,957 | 0,993 |
| Magneto LLM (mpnet + Gemini 3.8 Flash) | 1,000 | 0,845 | 0,916 | 1,000 |
| Similarity Flooding (Valentine) | 0,864 | 0,535 | 0,661 | 0,971 |
| Cupid (Valentine) | 0,857 | 0,507 | 0,637 | 1,000 |
| COMA skema (Valentine) | 0,550 | 0,620 | 0,583 | 0,788 |
| COMA skema + nilai (Valentine) | 0,465 | 0,648 | 0,541 | 0,701 |
| Magneto ZS (mpnet, tanpa LLM) | 0,446 | 0,521 | 0,481 | 0,723 |
| Magneto ZS (bge-m3, tanpa LLM) | 0,317 | 0,634 | 0,423 | 0,460 |
| Jaccard-Levenshtein (Valentine) | 0,176 | 0,042 | 0,068 | 0,956 |
| Distribution-based (Valentine) | gagal teknis (solver CBC di proses paralel valentine) | | | |
| CABAI-KMS S1 (nama persis saja) | 1,000 | 0,451 | 0,621 | 1,000 |
| CABAI-KMS S2 (retrieval top-1 tanpa LLM) | 0,283 | 0,817 | 0,420 | 0,022 |

Selisih F1 CABAI-KMS terhadap pembanding terkuat (bootstrap berpasangan per butir, 5000 kali):
- vs Magneto LLM (bge-m3 + Gemini): **+0,043 [+0,013; +0,083]**
- vs Magneto LLM (mpnet + Gemini): **+0,084 [+0,037; +0,139]**

Kesalahan Magneto LLM (bge-m3) di uji: 5 atribut ditolak (NULL) padahal ada pasangan (`Tipe tumbuh tanaman`, N08
`Leaf shape`, `Fruit shape`, `Corolla colour`, `Immature fruit colour`; empat di antaranya terpilih baris yang mirip
tetapi salah, mis. `bentuk_ujung_daun`) dan 1 atribut NO_MATCH dipasangkan (`Stem length` -> `tinggi_tanaman`).

Varian alias (`label+alias` di `valentine/ringkasan_valentine.csv`) tidak memperbaiki Valentine di uji (F1 0,519-0,637).

## Cek reproduksi (Magneto di benchmark GDC miliknya)

Data: gold dan target GDC Zenodo (doi:10.5281/zenodo.14963587) + tabel sumber 10 studi dari
`VIDA-NYU/data-harmonization-benchmark` (3207e37). Konfigurasi Tabel 4 makalah (zero-shot, mpnet, repeat, priority
sampling); MRR dengan fungsi `compute_mean_ranking_reciprocal_adjusted` resmi.

| Metode | MRR | Recall@GT |
|---|---|---|
| Makalah: Magneto-zs-bp (Tabel 4) | 0,591 ± 0,094 | 0,344 ± 0,081 |
| Reproduksi: Magneto-zs-bp | 0,707 ± 0,095 | 0,371 ± 0,105 |
| Reproduksi: COMA skema (valentine) | 0,553 ± 0,123 | 0,312 ± 0,104 |

Recall@GT sesuai makalah; MRR lebih tinggi untuk Magneto dan COMA sekaligus (makalah: metode klasik terbaik <= 0,45),
kemungkinan karena versi paket, versi tabel sumber, dan definisi MRR. Setup tidak merugikan Magneto.

## Batasan

- Metode pembanding dirancang untuk pencocokan tabel-ke-tabel dengan banyak nilai; target kita hanya label dan
  sedikit contoh nilai, sehingga metode berbasis nilai dirugikan.
- Alias dan aturan CABAI-KMS disusun di S01-S03; uji baru (R02, N07, N08, N09) tidak dipakai saat pengembangan.
- Arah sebaliknya (data GDC di CABAI-KMS) tidak dijalankan: domain berbeda (klinis kanker) dan butuh template baru.
- Magneto LLM 1 run; CABAI-KMS S4 identik di 3 pengulangan.

## Berkas

`sumber.json`, `target.json`, `valentine/`, `magneto/` (ZS), `magneto_llm_octa/` (LLM), `reproduksi_gdc/`;
skrip `skrip/ekspor_tabel_banding.py`, `banding_valentine.py`, `banding_magneto.py`, `reproduksi_magneto_gdc.py`.
