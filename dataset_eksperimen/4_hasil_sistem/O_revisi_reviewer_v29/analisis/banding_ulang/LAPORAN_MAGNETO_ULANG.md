# MagnetoLLM-BGE diulang pada workbook held-out

Dihasilkan oleh `skrip/revisi_magneto_ulang.py`. Ambang dev D27 = 0,85. P01 ulangan 1 = run 16 Nov.

| Workbook | Run | P | R | F1 | NULL R | Ditulis/salah per τ 0.6 0.7 0.8 0.85 0.9 0.95 |
|---|---|---|---|---|---|---|
| P01 | per_butir_magneto_llm_p01.csv | 0.860 | 0.845 | 0.852 | 0.950 | 85/33 72/21 60/11 57/8 42/1 35/0 |
| P01 | per_butir_magneto_llm_p01_u2.csv | 0.794 | 0.862 | 0.826 | 0.925 | 96/42 81/27 68/16 63/13 51/4 43/1 |
| P01 | per_butir_magneto_llm_p01_u3.csv | 0.769 | 0.862 | 0.813 | 0.906 | 105/51 85/31 72/20 65/15 53/6 45/3 |
| P01 | rata-rata 3 run | 0.808 | 0.856 | 0.831 ± 0.020 | 0.927 | 95.3/42.0 79.3/26.3 66.7/15.7 61.7/12.0 48.7/3.7 41.0/1.3 |
| B01 | per_butir_magneto_llm_b01_u1.csv | 0.667 | 0.882 | 0.759 | 0.606 | 55/23 51/19 48/17 45/15 37/10 31/6 |
| B01 | per_butir_magneto_llm_b01_u2.csv | 0.646 | 0.912 | 0.756 | 0.545 | 54/22 53/21 51/20 48/17 36/10 25/5 |
| B01 | per_butir_magneto_llm_b01_u3.csv | 0.653 | 0.941 | 0.771 | 0.545 | 58/26 53/21 51/19 49/17 38/9 30/6 |
| B01 | rata-rata 3 run | 0.655 | 0.912 | 0.762 ± 0.008 | 0.566 | 55.7/23.7 52.3/20.3 50.0/18.7 47.3/16.3 37.0/9.7 28.7/5.7 |
