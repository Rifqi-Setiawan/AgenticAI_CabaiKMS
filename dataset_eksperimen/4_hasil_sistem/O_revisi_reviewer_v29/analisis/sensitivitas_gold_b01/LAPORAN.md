# Sensitivitas skor B01: gold ketat vs longgar (fase vegetatif)

Dihasilkan oleh `skrip/revisi_sensitivitas_gold_b01.py`. Sel = presisi / recall / F1 tulisan otomatis (salah tulis).

| Run | Rep | τ | Gold ketat | Gold longgar |
|---|---|---|---|---|
| 2026-12-13 | 2 | 0.6 | 0.744 / 0.941 / 0.831 (11) | 0.860 / 0.949 / 0.902 (6) |
| 2026-12-13 | 2 | 0.85 | 0.838 / 0.912 / 0.873 (6) | 0.973 / 0.923 / 0.947 (1) |
| 2026-12-13 | 3 | 0.6 | 0.689 / 0.912 / 0.785 (14) | 0.800 / 0.923 / 0.857 (9) |
| 2026-12-13 | 3 | 0.85 | 0.829 / 0.853 / 0.841 (6) | 0.971 / 0.872 / 0.919 (1) |
| 2026-12-14 | 1 | 0.6 | 0.744 / 0.941 / 0.831 (11) | 0.860 / 0.949 / 0.902 (6) |
| 2026-12-14 | 1 | 0.85 | 0.829 / 0.853 / 0.841 (6) | 0.971 / 0.872 / 0.919 (1) |

Butir yang diubah pada gold longgar (5): panjang daun (cm) - fase vegetatif → panjang_daun; lebar daun (cm) - fase vegetatif → lebar_daun; luas daun (cm) - fase vegetatif → luas_daun; panjang tangkai daun (cm) - fase vegetatif → panjang_tangkai_daun; Tinggi Tanaman (cm) - fase vegetatif → tinggi_tanaman
