# Replay offline cek satuan D31 pada run yang ada

Dihasilkan oleh `skrip/revisi_replay_cek_satuan.py`. Hanya mapping AUTO_ACCEPT yang diperiksa (yang lain tidak ditulis). Gold: benar = mapping sesuai gold; salah = mapping tidak sesuai gold (termasuk NO_MATCH yang ditulis).

| Dataset | Run | Rep | AUTO_ACCEPT | Tertandai | Rincian kode |
|---|---|---|---|---|---|
| B01 | 2026-12-13_B01 | rep2 | 43 | 12 | UNIT_DIFFERENT 10, UNIT_LABEL_CONFLICT 2 |
| B01 | 2026-12-13_B01 | rep3 | 45 | 14 | UNIT_DIFFERENT 12, UNIT_LABEL_CONFLICT 2 |
| B01 | 2026-12-14_B01 | rep1 | 44 | 13 | UNIT_DIFFERENT 11, UNIT_LABEL_CONFLICT 2 |
| N07 | 2026-11-07_bge-m3 | rep1 | 21 | 0 | - |
| N07 | 2026-11-07_bge-m3 | rep2 | 21 | 0 | - |
| N07 | 2026-11-07_bge-m3 | rep3 | 21 | 0 | - |
| N08 | 2026-11-07_bge-m3 | rep1 | 10 | 0 | - |
| N08 | 2026-11-07_bge-m3 | rep2 | 10 | 0 | - |
| N08 | 2026-11-07_bge-m3 | rep3 | 10 | 0 | - |
| N09 | 2026-11-07_bge-m3 | rep1 | 28 | 0 | - |
| N09 | 2026-11-07_bge-m3 | rep2 | 27 | 0 | - |
| N09 | 2026-11-07_bge-m3 | rep3 | 27 | 0 | - |
| P01 | 2026-11-07_P01 | rep1 | 54 | 0 | - |
| P01 | 2026-12-13_P01 | rep1 | 70 | 0 | - |
| P01 | 2026-12-14_P01 | rep1 | 68 | 0 | - |
| R02 | 2026-11-07_bge-m3 | rep1 | 19 | 0 | - |
| R02 | 2026-11-07_bge-m3 | rep2 | 19 | 0 | - |
| R02 | 2026-11-07_bge-m3 | rep3 | 19 | 0 | - |

## Mapping tertandai (unik per dataset dan atribut)

| Dataset | Atribut | Baris | Kode | Gold | Contoh nilai |
|---|---|---|---|---|---|
| B01 | luas daun (cm) - fase generatif | luas_daun | UNIT_LABEL_CONFLICT | mapping_benar | 17.02 | 13.23 | 58.98 |
| B01 | luas daun (cm) - fase vegetatif | luas_daun | UNIT_LABEL_CONFLICT | mapping_salah | 14.56 | 11.61 | 50.27 |
| B01 | Panjang tangkai bunga (mm) | panjang_gagang_bunga | UNIT_DIFFERENT | mapping_benar | 15.69 | 15.64 | 17.07 |
| B01 | panjang mahkota (mm) | panjang_mahkota | UNIT_DIFFERENT | mapping_benar | 6.92 | 7.21 | 6.57 |
| B01 | panjang putik (mm) | panjang_putik | UNIT_DIFFERENT | mapping_benar | 7.66 | 7.17 | 6.39 |
| B01 | panjang kelopak bunga (mm) | panjang_kelopak_bunga | UNIT_DIFFERENT | mapping_benar | 3.29 | 3.49 | 3.07 |
| B01 | Panjang Buah muda (mm) | panjang_buah_muda | UNIT_DIFFERENT | mapping_benar | 39.22 | 29.66 | 29.39 |
| B01 | Panjang tangkai buah muda (mm) | panjang_tangkai_buah_muda | UNIT_DIFFERENT | mapping_benar | 31.42 | 24.28 | 26.64 |
| B01 | lebar mahkota bunga (mm) | lebar_mahkota_bunga | UNIT_DIFFERENT | mapping_benar | 3.88 | 3.58 | 3.59 |
| B01 | panjang benangsari (mm) | panjang_benangsari | UNIT_DIFFERENT | mapping_benar | 5.23 | 5.04 | 4.38 |
| B01 | Panjang tangkai buah masak (mm) | panjang_tangkai_buah_masak | UNIT_DIFFERENT | mapping_benar | 36.28 | 26.72 | 27.4 |
| B01 | Panjang Buah masak (mm) | panjang_buah_masak | UNIT_DIFFERENT | mapping_benar | 40.05 | 30.67 | 29.95 |
| B01 | Diameter kelopak buah masak (mm) | keliling_kelopak_buah_masak | UNIT_DIFFERENT | mapping_salah | 6.73 | 6.13 | 7.23 |
| B01 | Panjang kelopak buah (mm) (1) | panjang_kelopak_buah_masak | UNIT_DIFFERENT | mapping_salah | 6.17 | 6.38 | 5.05 |
| B01 | Diameter kelopak buah muda (mm) | keliling_kelopak_buah_muda | UNIT_DIFFERENT | mapping_salah | 6.74 | 6.37 | 6.75 |
