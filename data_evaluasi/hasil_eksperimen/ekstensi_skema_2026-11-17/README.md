# Ekstensi skema kanonik (skema dinamis), 17 November 2026

Satu lintasan R02 -> N07 -> N08 -> N09 -> P01 dengan `KMS_DYNAMIC_SCHEMA=true`, dari database evaluasi kosong
`cabai_kms_eval` (DB produksi `cabai_kms` tidak disentuh; jumlah baris ekstensi produksi sama sebelum dan sesudah,
lihat `run_f2e.log`). Kode `c0c866a`, model teks `ag/gemini-3.8-flash-medium`. Asal di VPS:
`/srv/hermes-control/eval/cabai-ui-experiment/hasil_dinamis/urutan_E_2026-11-17/` (`urutan_D` di sampingnya tidak sah).

| Berkas | Isi |
|---|---|
| `run_f2e.sh`, `run_f2e.log` | penjalan dan log (membuat DB eval, migrasi, API eval port 18095, harness berurutan) |
| `RUNLOG_harness.csv` | satu baris per run; N08 asli ditolak sesuai rancangan, varian `atribut_n08var` yang dinilai |
| `rep1/` | keluaran harness per workbook (`mapping.csv`, `canonical.csv`, `hasil_asli.xlsx`, `trace.json`, `meta.json`) |
| `rows_final.json` | 72 baris akuisisi akhir (`r_61` dst.) dengan alias dan asal |
| `skor_f2d.py`, `skor_tambahan.py` | skrip skor (dijalankan dari folder ini) |
| `skor/skor_f2d.md`, `skor/skor_tambahan.md` | akuisisi per kandidat, F1 beku vs adaptif, penggabungan, penggunaan ulang |
| `skor/lembar_penilaian_baris_baru_terisi.csv` | penilaian manual 70 baris oleh peneliti (pemisah `;`) |
| `SHA256SUMS.txt` | checksum berkas asal VPS |

Ringkasan: 133 kandidat -> 72 baris baru, 16 digabung, 33 ditolak (bukan karakter), 12 gagal validasi; 197 atribut
workbook berikutnya dipetakan ke baris akuisisi; 56 dari 70 baris lolos semua cek manual; F1 template P01 0,926 -> 0,897.
Pembahasan: `docs/SKOR METRIKS EVALUASI.md` bagian 6.10. Salinan arsip: `dataset_eksperimen/4_hasil_sistem/M_ekstensi_skema_c0c866a/`.
