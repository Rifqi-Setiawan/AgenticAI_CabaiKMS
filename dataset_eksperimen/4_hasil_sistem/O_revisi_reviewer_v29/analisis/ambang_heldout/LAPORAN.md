# Sweep ambang dan risk-coverage pada workbook held-out (P01, B01)

Dihasilkan oleh `skrip/revisi_ambang_heldout.py` (tanpa panggilan LLM). Menulis = prediksi tidak kosong, verifier lolos, skor >= ambang (exact-name = 1,0). Coverage = ditulis / semua butir; coverage ternormalisasi = tulisan benar / butir bertarget.

## Per run: ambang vs ditulis / salah / presisi / recall

| Workbook | Run | Rep | Cek 0,6 = AUTO_ACCEPT | τ=0.5 | τ=0.6 | τ=0.7 | τ=0.8 | τ=0.85 | τ=0.9 | τ=0.95 | τ=1.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P01 | 2026-11-07 | 1 | ya | 50/0 | 50/0 | 50/0 | 50/0 | 50/0 | 48/0 | 45/0 | 18/0 |
| P01 | 2026-12-13 | 1 | ya | 69/15 | 67/13 | 56/7 | 45/2 | 42/1 | 41/1 | 34/0 | 16/0 |
| B01 | 2026-12-13 | 2 | ya | 44/12 | 43/11 | 41/9 | 40/8 | 37/6 | 35/6 | 29/5 | 12/1 |
| B01 | 2026-12-13 | 3 | ya | 47/15 | 45/14 | 41/10 | 39/8 | 35/6 | 34/6 | 25/3 | 12/1 |
| B01 | 2026-12-14 | 1 | ya | 43/11 | 43/11 | 40/9 | 36/7 | 35/6 | 33/6 | 30/4 | 12/1 |
| P01 | 2026-12-14 | 1 | ya | 70/14 | 60/8 | 54/4 | 46/2 | 42/0 | 40/0 | 35/0 | 16/0 |
| P01 | MagnetoLLM-BGE | 1 | - | 98/46 | 85/33 | 72/21 | 60/11 | 57/8 | 42/1 | 35/0 | 13/0 |

Sel = ditulis otomatis / salah tulis.

## Rata-rata per workbook (semua run sah sistem)

| Workbook | Jumlah run | τ | Ditulis | Salah | Presisi | Recall | F1 | Coverage | Coverage maks | Review |
|---|---|---|---|---|---|---|---|---|---|---|
| P01 | 3 | 0.5 | 63.0 | 9.7 ± 6.8 | 0.861 | 0.920 | 0.884 ± 0.031 | 0.289 | 0.266 | 155.0 |
| P01 | 3 | 0.6 | 59.0 | 7.0 ± 5.4 | 0.891 | 0.897 | 0.890 ± 0.026 | 0.271 | 0.266 | 159.0 |
| P01 | 3 | 0.7 | 53.3 | 3.7 ± 2.9 | 0.934 | 0.856 | 0.893 ± 0.027 | 0.245 | 0.266 | 164.7 |
| P01 | 3 | 0.8 | 47.0 | 1.3 ± 0.9 | 0.971 | 0.787 | 0.869 ± 0.041 | 0.216 | 0.266 | 171.0 |
| P01 | 3 | 0.85 | 44.7 | 0.3 ± 0.5 | 0.992 | 0.764 | 0.862 ± 0.046 | 0.205 | 0.266 | 173.3 |
| P01 | 3 | 0.9 | 43.0 | 0.3 ± 0.5 | 0.992 | 0.736 | 0.843 ± 0.044 | 0.197 | 0.266 | 175.0 |
| P01 | 3 | 0.95 | 38.0 | 0.0 ± 0.0 | 1.000 | 0.655 | 0.789 ± 0.061 | 0.174 | 0.266 | 180.0 |
| P01 | 3 | 1.0 | 16.7 | 0.0 ± 0.0 | 1.000 | 0.287 | 0.446 ± 0.019 | 0.076 | 0.266 | 201.3 |
| B01 | 3 | 0.5 | 44.7 | 12.7 ± 1.7 | 0.717 | 0.941 | 0.814 ± 0.017 | 0.667 | 0.507 | 22.3 |
| B01 | 3 | 0.6 | 43.7 | 12.0 ± 1.4 | 0.726 | 0.931 | 0.816 ± 0.022 | 0.652 | 0.507 | 23.3 |
| B01 | 3 | 0.7 | 40.7 | 9.3 ± 0.5 | 0.771 | 0.922 | 0.839 ± 0.011 | 0.607 | 0.507 | 26.3 |
| B01 | 3 | 0.8 | 38.3 | 7.7 ± 0.5 | 0.800 | 0.902 | 0.848 ± 0.015 | 0.572 | 0.507 | 28.7 |
| B01 | 3 | 0.85 | 35.7 | 6.0 ± 0.0 | 0.832 | 0.873 | 0.851 ± 0.015 | 0.532 | 0.507 | 31.3 |
| B01 | 3 | 0.9 | 34.0 | 6.0 ± 0.0 | 0.823 | 0.824 | 0.823 ± 0.014 | 0.507 | 0.507 | 33.0 |
| B01 | 3 | 0.95 | 28.0 | 4.0 ± 0.8 | 0.858 | 0.706 | 0.773 ± 0.028 | 0.418 | 0.507 | 39.0 |
| B01 | 3 | 1.0 | 12.0 | 1.0 ± 0.0 | 0.917 | 0.324 | 0.478 ± 0.000 | 0.179 | 0.507 | 55.0 |

## F1 tingkat butir (definisi v28) vs F1 tulisan otomatis (τ = 0,6)

F1 v28 menghitung semua prediksi tidak kosong, termasuk yang keyakinannya < 0,6 dan masuk review. F1 tulisan otomatis hanya menghitung yang benar-benar ditulis tanpa review.

| Workbook | Run | Rep | P / R / F1 (v28) | P / R / F1 (tulisan otomatis) |
|---|---|---|---|---|
| P01 | 2026-11-07 | 1 | 1.000 / 0.862 / 0.926 | 1.000 / 0.862 / 0.926 |
| P01 | 2026-12-13 | 1 | 0.783 / 0.931 / 0.850 | 0.806 / 0.931 / 0.864 |
| B01 | 2026-12-13 | 2 | 0.711 / 0.941 / 0.810 | 0.744 / 0.941 / 0.831 |
| B01 | 2026-12-13 | 3 | 0.681 / 0.941 / 0.790 | 0.689 / 0.912 / 0.785 |
| B01 | 2026-12-14 | 1 | 0.727 / 0.941 / 0.821 | 0.744 / 0.941 / 0.831 |
| P01 | 2026-12-14 | 1 | 0.767 / 0.966 / 0.855 | 0.867 / 0.897 / 0.881 |

## Tulisan otomatis yang salah pada τ = 0,6 (keyakinan)

- P01 2026-11-07 rep1: 
- P01 2026-12-13 rep1: Warna sekunder pada mahkota → warna_mahkota (0.93); Tinggi dikotomus (cm) → tinggi_tanaman (0.82); Bentuk potongan melintang buah → bentuk_buah (0.72); Orientasi → posisi_bunga (0.72); Warna daun bawah → warna_daun (0.72); Pewarnaan antosianin pada daun → warna_daun (0.70); Tekstur permukaan → tekstur_daun (0.70); Pewarnaan antosianin pada antera → warna_kepala_sari (0.60); Bunga: Pewarnaan antosianin pada Filamen → warna_tangkai_sari (0.60); Bentuk mahkota bunga → bentuk_kelopak_bunga (0.60); Lekuk keriting buah → bentuk_buah (0.60); Pewarnaan antosianin daun → warna_daun (0.60); Intensitas warna buah matang → warna_buah_masak (0.60)
- B01 2026-12-13 rep2: Kedudukan daun → kedudukan_daun (1.00); Tinggi Tanaman (cm) - fase vegetatif → tinggi_tanaman (0.97); panjang daun (cm) - fase vegetatif → panjang_daun (0.95); lebar daun (cm) - fase vegetatif → lebar_daun (0.95); panjang tangkai daun (cm) - fase vegetatif → panjang_tangkai_daun (0.95); luas daun (cm) - fase vegetatif → luas_daun (0.92); Tinggi Batang (cm) - fase vegetatif → tinggi_tanaman (0.82); Warna daun kotiledon → warna_daun (0.80); Tinggi Batang (cm) - fase generatif → tinggi_tanaman (0.72); Bulu halus hipokotil → batang (0.60); Bentuk daun kotiledon → bentuk_daun (0.60)
- B01 2026-12-13 rep3: Kedudukan daun → kedudukan_daun (1.00); panjang daun (cm) - fase vegetatif → panjang_daun (0.97); lebar daun (cm) - fase vegetatif → lebar_daun (0.97); Tinggi Tanaman (cm) - fase vegetatif → tinggi_tanaman (0.93); panjang tangkai daun (cm) - fase vegetatif → panjang_tangkai_daun (0.93); luas daun (cm) - fase vegetatif → luas_daun (0.90); Warna daun kotiledon → warna_daun (0.82); Tinggi Batang (cm) - fase vegetatif → tinggi_tanaman (0.80); Tinggi Batang (cm) - fase generatif → tinggi_tanaman (0.72); Warna bercak mahkota → warna_mahkota (0.72); Panjang kelopak buah (mm) (1) → panjang_kelopak_buah_masak (0.65); Diameter kelopak buah masak (mm) → keliling_kelopak_buah_masak (0.60); Bulu halus hipokotil → batang (0.60); Tepi Kelopak Bunga → bentuk_kelopak_bunga (0.60)
- B01 2026-12-14 rep1: Kedudukan daun → kedudukan_daun (1.00); Tinggi Tanaman (cm) - fase vegetatif → tinggi_tanaman (0.97); luas daun (cm) - fase vegetatif → luas_daun (0.95); panjang tangkai daun (cm) - fase vegetatif → panjang_tangkai_daun (0.95); lebar daun (cm) - fase vegetatif → lebar_daun (0.93); panjang daun (cm) - fase vegetatif → panjang_daun (0.90); Tinggi Batang (cm) - fase vegetatif → tinggi_tanaman (0.82); Tinggi Batang (cm) - fase generatif → tinggi_tanaman (0.75); Diameter kelopak buah muda (mm) → keliling_kelopak_buah_muda (0.75); Bentuk daun kotiledon → bentuk_daun (0.65); Warna daun kotiledon → warna_daun (0.60)
- P01 2026-12-14 rep1: Warna sekunder pada mahkota → warna_mahkota (0.82); Tinggi dikotomus (cm) → tinggi_tanaman (0.80); Bunga: Pewarnaan antosianin pada Filamen → warna_tangkai_sari (0.75); Bentuk mahkota bunga → bentuk_kelopak_bunga (0.72); Puntiran → lokasi (0.60); Tekstur permukaan → tekstur_daun (0.60); Intensitas warna buah matang → warna_buah_masak (0.60); Antosianin tangkai bunga → warna_gagang_bunga (0.60)
