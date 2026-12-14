# Kebijakan AUTO_LINK foto alternatif (tanpa LLM, 3 ulangan D24 dijumlahkan)

Cek: aturan produksi τ=0,85 mereproduksi keputusan AUTO_LINK tercatat pada 759/759 keputusan foto.

| Set foto (3 ulangan) | Kebijakan | Tautan otomatis | Benar | Salah | Recall KNOWN |
|---|---|---|---|---|---|
| pvt40_netral | produksi τ=0.85 | 22 | 8 | 14 | 0.140 |
| pvt40_netral | produksi τ=0.9 | 5 | 1 | 4 | 0.018 |
| pvt40_netral | produksi τ=0.95 | 2 | 0 | 2 | 0.000 |
| pvt40_netral | dua sinyal | 0 | 0 | 0 | 0.000 |
| pvt40_netral | review saja | 0 | 0 | 0 | 0.000 |
| pvt40_benar | produksi τ=0.85 | 15 | 11 | 4 | 0.193 |
| pvt40_benar | produksi τ=0.9 | 11 | 11 | 0 | 0.193 |
| pvt40_benar | produksi τ=0.95 | 11 | 11 | 0 | 0.193 |
| pvt40_benar | dua sinyal | 11 | 11 | 0 | 0.193 |
| pvt40_benar | review saja | 0 | 0 | 0 | 0.000 |
| pvt40_salah_terdaftar | produksi τ=0.85 | 6 | 0 | 6 | 0.000 |
| pvt40_salah_terdaftar | produksi τ=0.9 | 6 | 0 | 6 | 0.000 |
| pvt40_salah_terdaftar | produksi τ=0.95 | 6 | 0 | 6 | 0.000 |
| pvt40_salah_terdaftar | dua sinyal | 6 | 0 | 6 | 0.000 |
| pvt40_salah_terdaftar | review saja | 0 | 0 | 0 | 0.000 |
| pvt_tertutup | produksi τ=0.85 | 17 | 7 | 10 | 0.123 |
| pvt_tertutup | produksi τ=0.9 | 0 | 0 | 0 | 0.000 |
| pvt_tertutup | produksi τ=0.95 | 0 | 0 | 0 | 0.000 |
| pvt_tertutup | dua sinyal | 0 | 0 | 0 | 0.000 |
| pvt_tertutup | review saja | 0 | 0 | 0 | 0.000 |
| pvt_terlihat | produksi τ=0.85 | 37 | 24 | 13 | 0.421 |
| pvt_terlihat | produksi τ=0.9 | 20 | 14 | 6 | 0.246 |
| pvt_terlihat | produksi τ=0.95 | 8 | 5 | 3 | 0.088 |
| pvt_terlihat | dua sinyal | 0 | 0 | 0 | 0.000 |
| pvt_terlihat | review saja | 0 | 0 | 0 | 0.000 |
| commons | produksi τ=0.85 | 20 | 17 | 3 | 0.810 |
| commons | produksi τ=0.9 | 11 | 10 | 1 | 0.476 |
| commons | produksi τ=0.95 | 8 | 8 | 0 | 0.381 |
| commons | dua sinyal | 7 | 7 | 0 | 0.333 |
| commons | review saja | 0 | 0 | 0 | 0.000 |
| indonesia | produksi τ=0.85 | 39 | 36 | 3 | 0.750 |
| indonesia | produksi τ=0.9 | 25 | 25 | 0 | 0.521 |
| indonesia | produksi τ=0.95 | 18 | 18 | 0 | 0.375 |
| indonesia | dua sinyal | 11 | 11 | 0 | 0.229 |
| indonesia | review saja | 0 | 0 | 0 | 0.000 |

Catatan: pvt_tertutup = 40 foto kartu tertutup dengan nama netral (baris 'PVT, card masked' Tabel IV v28); pvt_terlihat = foto yang sama dengan kartu nama terlihat.

## Total nama berkas berpasangan (3 x 120 keputusan)

| Kebijakan | Tautan otomatis | Benar | Salah | Recall KNOWN |
|---|---|---|---|---|
| produksi τ=0.85 | 43 | 19 | 24 | 0.111 |
| produksi τ=0.9 | 22 | 12 | 10 | 0.070 |
| produksi τ=0.95 | 19 | 11 | 8 | 0.064 |
| dua sinyal | 17 | 11 | 6 | 0.064 |
| review saja | 0 | 0 | 0 | 0.000 |
