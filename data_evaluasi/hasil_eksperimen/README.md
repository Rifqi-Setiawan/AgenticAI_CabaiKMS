# Hasil eksperimen

Keluaran mentah dan skor semua eksperimen. Angka ringkas dan pembahasannya: `docs/SKOR METRIKS EVALUASI.md`.
Cara menjalankan ulang: `docs/PANDUAN_EKSPERIMEN_LENGKAP.md` bagian 5. Checksum: `SHA256SUMS_lokal.txt`.

## Hasil yang dipakai di paper v28

| Folder | Isi | Bagian SKOR METRIKS |
|---|---|---|
| `hasil_retrieval/banding_embedding/`, `banding_embedding_putaran1/` | perbandingan encoder retrieval (D22) | 6.1 |
| `hasil_harness/2026-11-07_bge-m3/` | run atribut R02-N09 dan S01-S03, 3 pengulangan | 6.2-6.4 |
| `hasil_harness/2026-11-07_P01/` | run atribut P01 (sekali jalan) | 6.2 |
| `skor_atribut_e2e_bge-m3/` | skor pemetaan atribut S1/S2/S4 | 6.2-6.3 |
| `akurasi_sel/` | isi spreadsheet per sel | 6.4 |
| `foto_two_stage_2026-11-12/` | visi dua tahap D24, 3 ulangan, ablasi fusi | 6.5-6.9 |
| `foto_ulang_2026-11-07/`, `foto_nama_berpasangan_2026-11-07/` | pembanding mode visi lama `single_call` (D23) | 6.7 |
| `model_visi_2026-11-14/` | perbandingan model visi (D26) | 6.11 |
| `banding_skema_2026-11-14/` | Valentine dan Magneto pada R02-N09 + reproduksi GDC (D27) | 6.12 |
| `banding_p01_2026-11-16/` | Valentine dan Magneto pada P01 | 6.12 |
| `risk_coverage_2026-11-16/` | risk-coverage dan cluster bootstrap | 6.13 |
| `ekstensi_skema_2026-11-17/` | skema dinamis satu lintasan | 6.10 |

## Hasil setelah paper v28

| Folder | Isi | Bagian SKOR METRIKS |
|---|---|---|
| `hasil_harness/2026-12-13_B01/` | run atribut data BRIN B01 (rep2-rep3 sah; rep1 di `_tidak_sah/`) + berkas BRIN mentah (ditolak parser) | 6.14 |
| `hasil_harness/2026-12-13_P01/` | run ulang P01 dengan konfigurasi sama | 6.14 |
| `brin_2026-12-13/` | skor B01 (S1/S2/S4, beban review, isi sel) dan P01 ulang; `skrip/skor_brin.py` | 6.14 |

## Run lama yang masih dibaca skrip

Disimpan karena skrip pembanding/arsip membacanya; angkanya tidak dipakai lagi (sebelum D19/D22).

| Folder | Dibaca oleh |
|---|---|
| `hasil_harness/2026-10-31`, `2026-11-01_bc3c21b`, `2026-11-02_S3` | `analisis_lanjut.py`, `analisis_paper.py`, `kumpulkan_dataset_eksperimen.py` |
| `hasil_harness/2026-11-04_sel_ac4f2e4` | `akurasi_sel.py`, `kumpulkan_dataset_eksperimen.py` |
| `hasil_ui/` | `konversi_ui.py`, `skor_foto_grin.py`, `koreksi_foto_mock.py`, `kumpulkan_dataset_eksperimen.py` |
| `hasil_retrieval/2026-11-02` | `analisis_paper.py` |
| `ulang_foto_mock/` | `koreksi_foto_mock.py`, `kumpulkan_dataset_eksperimen.py` |
| `bagian_foto/`, `workbook_gabungan/` | `skor_bagian_foto_commons.py`, `skor_workbook_gabungan.py` |

Struktur run harness: `hasil_harness/<tanggal>/rep<n>/<jenis>/<ID>/` berisi `mapping.csv`, `vision.csv`, `hasil_asli.xlsx`,
`canonical.csv`, `trace.json`, `meta.json`; `RUNLOG_harness.csv` dan `SHA256SUMS.txt` per tanggal.
