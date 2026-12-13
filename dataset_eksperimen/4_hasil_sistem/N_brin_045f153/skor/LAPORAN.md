# Run BRIN (B01) dan run ulang P01 (13 Des 2026)

Model B01 (dari provider_trace): gemini-3.8-flash (penalaran medium). `KMS_DYNAMIC_SCHEMA=0`, tanpa foto, k=8, bge-m3. Gold B01: `gold/gold_B01_brin.csv` (terverifikasi). Gold P01: `gold/gold_P01_P02_pvt.csv`. Dihasilkan oleh `skrip/skor_brin.py`.

## B01: pemetaan atribut

| Rep | Varian | P | R | F1 | Recall NULL |
|---|---|---|---|---|---|
| 1 | - | tidak sah, dipindah ke _tidak_sah (lihat RIWAYAT_ULANG.txt) | | | |
| 2 | S1 | 0.917 | 0.324 | 0.478 | 0.970 |
| 2 | S2 | 0.448 | 0.882 | 0.594 | 0.000 |
| 2 | S4 | 0.711 | 0.941 | 0.810 | 0.636 |
| 3 | S1 | 0.917 | 0.324 | 0.478 | 0.970 |
| 3 | S2 | 0.448 | 0.882 | 0.594 | 0.000 |
| 3 | S4 | 0.681 | 0.941 | 0.790 | 0.576 |

F1 S4 rata-rata 0.800 (sd 0.010, 2 rep); CI 95% bootstrap butir rep2 0.687-0.895. Butir dinilai: 34 ONE_TO_ONE + 33 NO_MATCH.

Beban review (S4) per rep: rep2 {'AUTO_ACCEPT_benar': 32, 'AUTO_ACCEPT_salah': 11, 'REVIEW_NULL': 22, 'REVIEW_RAGU': 2, 'lain': 0}; rep3 {'AUTO_ACCEPT_benar': 31, 'AUTO_ACCEPT_salah': 14, 'REVIEW_NULL': 20, 'REVIEW_RAGU': 2, 'lain': 0}

## B01: akurasi isi sel (mode ketat)

| Rep | Benar | Salah tulis | Terlewat | Harapan | P | R | F1 | detik |
|---|---|---|---|---|---|---|---|---|
| 2 | 266 | 93 | 86 | 352 | 0.741 | 0.756 | 0.748 | 644.0 |
| 3 | 249 | 116 | 103 | 352 | 0.682 | 0.707 | 0.695 | 680.5 |

### Butir S4 yang salah (rep2)

| Atribut | Gold | Prediksi | Metode | Status |
|---|---|---|---|---|
| Panjang kelopak buah (mm) (2) | ONE_TO_ONE panjang_kelopak_buah_masak | panjang_kelopak_buah_muda | retrieve_rerank | REVIEW_RAGU |
| Tepi Kelopak Bunga | NO_MATCH  | bentuk_kelopak_bunga | retrieve_rerank | REVIEW_RAGU |
| Bulu halus hipokotil | NO_MATCH  | batang | retrieve_rerank | AUTO_ACCEPT |
| Bentuk daun kotiledon | NO_MATCH  | bentuk_daun | retrieve_rerank | AUTO_ACCEPT |
| Tinggi Batang (cm) - fase generatif | NO_MATCH  | tinggi_tanaman | retrieve_rerank | AUTO_ACCEPT |
| Panjang kelopak buah (mm) (1) | ONE_TO_ONE panjang_kelopak_buah_muda | (kosong) | retrieve_rerank | REVIEW_NULL |
| Warna daun kotiledon | NO_MATCH  | warna_daun | retrieve_rerank | AUTO_ACCEPT |
| Tinggi Batang (cm) - fase vegetatif | NO_MATCH  | tinggi_tanaman | retrieve_rerank | AUTO_ACCEPT |
| luas daun (cm) - fase vegetatif | NO_MATCH  | luas_daun | retrieve_rerank | AUTO_ACCEPT |
| panjang daun (cm) - fase vegetatif | NO_MATCH  | panjang_daun | retrieve_rerank | AUTO_ACCEPT |
| lebar daun (cm) - fase vegetatif | NO_MATCH  | lebar_daun | retrieve_rerank | AUTO_ACCEPT |
| panjang tangkai daun (cm) - fase vegetatif | NO_MATCH  | panjang_tangkai_daun | retrieve_rerank | AUTO_ACCEPT |
| Tinggi Tanaman (cm) - fase vegetatif | NO_MATCH  | tinggi_tanaman | retrieve_rerank | AUTO_ACCEPT |
| Kedudukan daun | NO_MATCH  | kedudukan_daun | exact_name | AUTO_ACCEPT |

## Berkas BRIN mentah (tanpa penyesuaian)

| Run | Sheet | Rep | Status | Galat |
|---|---|---|---|---|
| B01M1 | Karakter kuantitatif | 1 | gagal | ValueError('no header row starting with "Karakter" found in data_evaluasi/inputs/sumber_brin/Data morfologi Capsicum spp untuk sharing ke Univ Telkom, Bandung.x |
| B01M1 | Karakter kuantitatif | 2 | gagal | ValueError('no header row starting with "Karakter" found in data_evaluasi/inputs/sumber_brin/Data morfologi Capsicum spp untuk sharing ke Univ Telkom, Bandung.x |
| B01M1 | Karakter kuantitatif | 3 | gagal | ValueError('no header row starting with "Karakter" found in data_evaluasi/inputs/sumber_brin/Data morfologi Capsicum spp untuk sharing ke Univ Telkom, Bandung.x |
| B01M2 | Karakter Kualitatif | 1 | gagal | ValueError('no header row starting with "Karakter" found in data_evaluasi/inputs/sumber_brin/Data morfologi Capsicum spp untuk sharing ke Univ Telkom, Bandung.x |
| B01M2 | Karakter Kualitatif | 2 | gagal | ValueError('no header row starting with "Karakter" found in data_evaluasi/inputs/sumber_brin/Data morfologi Capsicum spp untuk sharing ke Univ Telkom, Bandung.x |
| B01M2 | Karakter Kualitatif | 3 | gagal | ValueError('no header row starting with "Karakter" found in data_evaluasi/inputs/sumber_brin/Data morfologi Capsicum spp untuk sharing ke Univ Telkom, Bandung.x |

## P01: run 7 Nov 2026 (angka paper) vs run ulang 13 Des 2026

| Run | Varian | P | R | F1 | Recall NULL |
|---|---|---|---|---|---|
| 7 Nov | model | gemini-3.8-flash (penalaran medium) | | | |
| 7 Nov | S1 | 1.000 | 0.276 | 0.432 | 1.000 |
| 7 Nov | S2 | 0.212 | 0.793 | 0.335 | 0.006 |
| 7 Nov | S4 | 1.000 | 0.862 | 0.926 | 1.000 |
| 13 Des | model | gemini-3.8-flash (penalaran medium) | | | |
| 13 Des | catatan | panggilan LLM gagal pada butir yang tidak dinilai: Warna benangsari | | | |
| 13 Des | S1 | 1.000 | 0.276 | 0.432 | 1.000 |
| 13 Des | S2 | 0.212 | 0.793 | 0.335 | 0.006 |
| 13 Des | S4 | 0.783 | 0.931 | 0.850 | 0.919 |

Butir dengan prediksi S4 berbeda: 20.

| Atribut | Gold | 7 Nov | 13 Des |
|---|---|---|---|
| Orientasi | ONE_TO_ONE habitus | - | posisi_bunga |
| Bulu pada buku | ONE_TO_ONE batang | - | batang |
| Tekstur permukaan | NO_MATCH  | - | tekstur_daun |
| Bunga: Pewarnaan antosianin pada Filamen | NO_MATCH  | - | warna_tangkai_sari |
| Bentuk mahkota bunga | ONE_TO_ONE bentuk_bunga | bentuk_bunga | bentuk_kelopak_bunga |
| Undulasi (gelombang) tepi daun | ONE_TO_ONE tepi_daun | - | tepi_daun |
| Undulasi pada tepi daun | ONE_TO_ONE tepi_daun | - | tepi_daun |
| Warna daun bawah | NO_MATCH  | - | warna_daun |
| Intensitas warna buah matang | NO_MATCH  | - | warna_buah_masak |
| Pewarnaan antosianin pada daun | NO_MATCH  | - | warna_daun |
| Undulasi tepi daun | ONE_TO_ONE tepi_daun | - | tepi_daun |
| Pewarnaan antosianin pada antera | NO_MATCH  | - | warna_kepala_sari |
| Warna sekunder pada mahkota | NO_MATCH  | - | warna_mahkota |
| Gelombang tepi daun | ONE_TO_ONE tepi_daun | - | tepi_daun |
| Warna serbuk Sari | NO_MATCH  | - | warna_kepala_sari |
| Lekuk keriting buah | NO_MATCH  | - | bentuk_buah |
| Bentuk potongan melintang buah | NO_MATCH  | - | bentuk_buah |
| Tinggi dikotomus (cm) | NO_MATCH  | - | tinggi_tanaman |
| Penampang melintang buah | NO_MATCH  | - | bentuk_buah |
| Pewarnaan antosianin daun | NO_MATCH  | - | warna_daun |
