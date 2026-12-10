# Pembanding eksternal pada workbook P01 (16 Nov 2026)

Lanjutan D27 (`banding_skema_2026-11-14`). Workbook P01 (Berita Resmi PVT, 24 varietas hasil pemuliaan; gold
`gold_P01_P02_pvt.csv`, terverifikasi; 58 ONE_TO_ONE, 160 NO_MATCH) dijalankan di Valentine dan MagnetoZS.

## Cara menjalankan

- Ekspor: `ekspor_p01.py`. Parser sama dengan `ekspor_tabel_banding.py`; dev S01-S03 diambil dari `sumber.json`
  D27 di VPS. Target 60 baris tanpa alias. 218 butir, tidak ada atribut yang gagal dicocokkan.
- Run: `jalankan_p01.py` memanggil `banding_valentine.py` / `banding_magneto.py` apa adanya, dan hanya mengganti
  himpunan uji menjadi `("P01",)`. Venv `.venv-banding` di VPS, magneto-matcher 6620623, valentine 1.1.1.
- Ambang dipilih di dev S01-S03. Ambang dev dan F1 dev **identik** dengan run D27 untuk ke-12 metode, jadi setup
  terbukti sama.
- MagnetoLLM belum dijalankan (gateway Gemini sedang bermasalah).

## Hasil P01 (ambang dev; oracle = ambang terbaik di P01)

| Metode (target label) | P | R | F1 | Recall NULL | F1 oracle |
|---|---|---|---|---|---|
| COMA (skema) | 0.508 | 0.534 | 0.521 | 0.838 | 0.602 |
| COMA (skema + nilai) | 0.571 | 0.552 | 0.561 | 0.863 | 0.652 |
| Cupid | 0.745 | 0.603 | **0.667** | 0.950 | 0.694 |
| Similarity Flooding | 0.000 | 0.000 | 0.000 | 1.000 | 0.750 |
| Jaccard-Levenshtein | 0.462 | 0.103 | 0.169 | 0.981 | 0.179 |
| Distribution-based | gagal teknis (PulpSolverError, sama dengan D27) | | | | |
| MagnetoZS (mpnet) | 0.488 | 0.345 | 0.404 | 0.894 | 0.450 |
| MagnetoZS (bge-m3) | 0.400 | 0.414 | 0.407 | 0.844 | 0.519 |
| MagnetoLLM (bge-m3 + Gemini)* | 0.860 | 0.845 | 0.852 | 0.950 | 0.852 |
| *CABAI-KMS (pembanding)* | *1.000* | *0.862* | *0.926* | *1.000* | - |

Target label+alias: COMA 0.512 / 0.550, Cupid 0.636, Similarity Flooding 0.000 (oracle 0.750), Jaccard 0.169.

\*MagnetoLLM (bge-m3) dijalankan dari PC lewat gateway Octa (`gemini-3.8-flash`), hanya pada P01, dengan ambang dev
D27 0.85 (dev tidak diulang untuk menghemat panggilan; `jalankan_p01_llm_ambang_tetap.py`, `run_magneto_llm_octa.sh`).
218 panggilan, 0 coba ulang, 4.219 detik. CI 95% F1 (bootstrap butir) 0.772-0.916. Menulis 57 atribut, 8 salah;
semuanya butir NO_MATCH yang dipaksakan ke baris mirip (mis. `Umur mulai panen` -> `umur`, `Panjang batang (cm)` ->
`tinggi_tanaman`, `Warna daun bawah` -> `warna_daun`). Run lengkap dev+P01 untuk dua varian (`run.log`) dihentikan
16 Nov 15:17 setelah dev mpnet; hasilnya tidak dipakai. MagnetoLLM (mpnet) tidak dijalankan pada P01.

## Catatan

- **Similarity Flooding F1 0.000** bukan galat. Skornya ternormalisasi terhadap ukuran graf, jadi turun pada
  workbook besar: skor maksimum P01 0.022 (218 atribut), sedangkan ambang dev 0.0287 (S01-S03 berisi 21-30 atribut,
  skor maksimum 0.020-0.060). Pada ambang dev tidak ada atribut yang ditulis. Pada ambang terbaiknya F1 0.750. Ini
  contoh ambang skor yang tidak dapat dipindah antar-workbook.
- Pembanding klasik terbaik di P01 dengan ambang dev: Cupid, F1 0.667. MagnetoZS sekitar 0.40.
- CABAI-KMS tetap unggul di P01 (F1 0.926, 0 salah tulis), dengan selisih lebih kecil daripada di R02-N09 bila
  dibandingkan dengan F1 oracle Similarity Flooding (0.750).
