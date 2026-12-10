# F2 ulang: skema kanonik dinamis pada data dan sistem sekarang (satu sekuens)

Urutan R02 -> N07 -> N08 -> N09 -> P01; database evaluasi kosong di awal. Mode beku pembanding: run paper (2026-11-07_bge-m3 rep1, 2026-11-07_P01 rep1). Template = 60 baris kanonik.

## M1 hasil akuisisi per kandidat

| Workbook | Atribut | Kandidat | NEW_ROW | MERGED_TO baris baru | MERGED_TO template | NOT_CHARACTERISTIC | FAILED | Lain |
|---|---|---|---|---|---|---|---|---|
| R02 | 53 | 34 | 25 | 0 | 0 | 9 | 0 | 0 |
| N07 | 69 | 15 | 7 | 0 | 0 | 8 | 0 | 0 |
| N08 | 22 | 7 | 5 | 1 | 0 | 1 | 0 | 0 |
| N09 | 80 | 8 | 0 | 0 | 0 | 8 | 0 | 0 |
| P01 | 233 | 69 | 35 | 11 | 4 | 7 | 12 | 0 |
| **Total** | | 133 | 72 | 12 | 4 | 33 | 12 | 0 |

## M4 pemetaan template: beku vs adaptif (butir ONE_TO_ONE + NO_MATCH)

Adaptif (template saja): prediksi ke baris akuisisi dianggap NULL. Adaptif (ketat): prediksi ke baris akuisisi dihitung sebagai prediksi, sehingga NO_MATCH yang diakuisisi menjadi salah positif terhadap gold.

| Workbook | F1 beku | F1 adaptif (template saja) | F1 adaptif (ketat) | P / R adaptif (template saja) | NULL recall adaptif (template saja) |
|---|---|---|---|---|---|
| R02 | 1.000 | 1.000 | 0.610 | 1.000 / 1.000 | 1.000 |
| N07 | 1.000 | 1.000 | 0.526 | 1.000 / 1.000 | 1.000 |
| N08 | 1.000 | 1.000 | 0.643 | 1.000 / 1.000 | 1.000 |
| N09 | 1.000 | 1.000 | 0.545 | 1.000 / 1.000 | 1.000 |
| P01 | 0.926 | 0.897 | 0.374 | 0.980 / 0.828 | 0.994 |

## M2 merge ke baris yang sudah ada

- Ke baris **template**: 4 merge; benar 2, salah 0, ambigu/komposit 2 (menurut gold).
- Ke **baris baru** (sinonim): 12 merge; 1 seharusnya ke baris template menurut gold, sisanya perlu penilaian manusia.

| Workbook | Atribut | Digabung ke | Jenis | Gold | Kunci gold | Penilaian |
|---|---|---|---|---|---|---|
| N08 | Leaf size as recorded | `ukuran_daun` | baris_baru | AMBIGUOUS |  | perlu penilaian manusia |
| P01 | Kelopak | `kedudukan_kelopak_bunga` | template | AMBIGUOUS |  | ambigu/komposit |
| P01 | Orientasi tanaman | `habitus` | template | ONE_TO_ONE | habitus | benar |
| P01 | Pewarnaan antosianin pada buku | `intensitas_pewarnaan_antosianin_buku` | baris_baru | NO_MATCH |  | perlu penilaian manusia |
| P01 | Gelombang tepi daun | `undulasi_tepi_daun` | baris_baru | ONE_TO_ONE | tepi_daun | salah: seharusnya baris template tepi_daun |
| P01 | Warna filamen | `warna_tangkai_sari` | template | ONE_TO_ONE | warna_tangkai_sari | benar |
| P01 | Panjang tangkai buah (cm) | `panjang_tangkai_buah_masak` | template | AMBIGUOUS |  | ambigu/komposit |
| P01 | Bunga: Pewarnaan antosianin pada Filamen | `pewarnaan_antosianin_filamen` | baris_baru | NO_MATCH |  | perlu penilaian manusia |
| P01 | Penampang melintang buah | `bentuk_penampang_melintang_buah` | baris_baru | NO_MATCH |  | perlu penilaian manusia |
| P01 | Sinuasi perikarp pada bagian basal | `sinuasi_perikarp_bagian_basal` | baris_baru | NO_MATCH |  | perlu penilaian manusia |
| P01 | Pangkal buah | `bentuk_pangkal_buah` | baris_baru | NO_MATCH |  | perlu penilaian manusia |
| P01 | Sinuasi pada perikap bagian basal | `sinuasi_perikarp_bagian_basal` | baris_baru | NO_MATCH |  | perlu penilaian manusia |
| P01 | Ketebalan tangkai buah (cm) | `diameter_tangkai_buah` | baris_baru | NO_MATCH |  | perlu penilaian manusia |
| P01 | Sinuasi (kerutan) pangkal buah | `sinuasi_perikarp_bagian_basal` | baris_baru | NO_MATCH |  | perlu penilaian manusia |
| P01 | Jumlah lokul/rongga buah | `jumlah_lokul` | baris_baru | NO_MATCH |  | perlu penilaian manusia |
| P01 | Ketebalan tangkai buah (mm) | `diameter_tangkai_buah` | baris_baru | NO_MATCH |  | perlu penilaian manusia |

## Baris baru untuk atribut yang punya baris template (gold ONE_TO_ONE): 3

- P01: Bulu pada buku -> baris baru `bulu_pada_buku_batang`, seharusnya `batang`
- P01: Undulasi tepi daun -> baris baru `undulasi_tepi_daun`, seharusnya `tepi_daun`
- P01: Lepuhan daun -> baris baru `lepuhan_daun`, seharusnya `tekstur_daun`

## Tulisan otomatis ke baris template yang salah menurut gold: 1

- P01 (matcher): Tekstur permukaan -> `tekstur_daun`; gold NO_MATCH 

## M5 pemakaian ulang baris akuisisi oleh matcher: 197 atribut

Per workbook: R02 0, N07 33, N08 6, N09 45, P01 113

- N07: kepala putik -> `warna_kepala_putik` (gold NO_MATCH)
- N07: benang sari -> `warna_benang_sari` (gold AMBIGUOUS)
- N07: Tebal kulit buah -> `tebal_daging_buah` (gold NO_MATCH)
- N07: Berat per buah -> `bobot_buah_masak` (gold NO_MATCH)
- N07: Tinggi dikotomus -> `panjang_dikotomus` (gold NO_MATCH)
- N07: Bentuk batang -> `bentuk_penampang_batang` (gold NO_MATCH)
- N07: Umur berbunga -> `umur_mulai_berbunga` (gold NO_MATCH)
- N07: Umur panen -> `umur_mulai_panen` (gold NO_MATCH)
- N07: Bobot per buah -> `bobot_buah_masak` (gold NO_MATCH)
- N07: Umur daya simpan -> `daya_simpan_buah` (gold NO_MATCH)
- N07: Produktivitas (Potensi hasil) -> `hasil_buah_per_hektar` (gold NO_MATCH)
- N07: Daya simpan buah pada suhu 24-27°C -> `daya_simpan_buah` (gold NO_MATCH)
- N07: Daya simpan buah pada suhu 25-31°C -> `daya_simpan_buah` (gold NO_MATCH)
- N07: Bobot buah pertanaman -> `bobot_buah_per_tanaman` (gold NO_MATCH)
- N07: Berat 1000 biji -> `bobot_1000_biji` (gold NO_MATCH)
- N07: Warna benangsari -> `warna_benang_sari` (gold AMBIGUOUS)
- N07: Populasi Tanaman per hektar -> `populasi_per_hektar` (gold NO_MATCH)
- N07: Bentuk penampang batang -> `bentuk_penampang_batang` (gold NO_MATCH)
- N07: Diameter batang -> `diameter_batang` (gold NO_MATCH)
- N07: Warna batang -> `warna_batang` (gold NO_MATCH)
- N07: Umur mulai berbunga -> `umur_mulai_berbunga` (gold NO_MATCH)
- N07: Umur mulai panen -> `umur_mulai_panen` (gold NO_MATCH)
- N07: Rasa buah -> `rasa_buah` (gold NO_MATCH)
- N07: Bentuk biji -> `bentuk_biji` (gold NO_MATCH)
- N07: Jumlah buah per tanaman -> `jumlah_buah_per_tanaman` (gold NO_MATCH)
- N07: Berat buah per tanaman -> `bobot_buah_per_tanaman` (gold NO_MATCH)
- N07: Ketahanan terhadap penyakit -> `ketahanan_terhadap_penyakit` (gold NO_MATCH)
- N07: Hasil buah per hektar -> `hasil_buah_per_hektar` (gold NO_MATCH)
- N07: Populasi per hektar -> `populasi_per_hektar` (gold NO_MATCH)
- N07: Kebutuhan benih per hektar -> `kebutuhan_benih_per_hektar` (gold NO_MATCH)
- N07: Warna kepala putik -> `warna_kepala_putik` (gold NO_MATCH)
- N07: Diameter buah -> `diameter_buah` (gold NO_MATCH)
- N07: Tebal daging buah -> `tebal_daging_buah` (gold NO_MATCH)
- N08: Crown diameter -> `lebar_tajuk` (gold NO_MATCH)
- N08: Intermediate fruit colour -> `warna_buah_intermediat` (gold NO_MATCH)
- N08: Fruit diameter -> `diameter_buah` (gold NO_MATCH)
- N08: Stem diameter -> `diameter_batang` (gold NO_MATCH)
- N08: Pericarp thickness -> `tebal_daging_buah` (gold NO_MATCH)
- N08: Mature fruit weight -> `bobot_buah_masak` (gold NO_MATCH)
- N09: Berat per buah -> `bobot_buah_masak` (gold NO_MATCH)
- N09: Benang sari -> `warna_benang_sari` (gold AMBIGUOUS)
- N09: Tebal kulit buah (cm) -> `tebal_daging_buah` (gold NO_MATCH)
- N09: Kepala Putik -> `warna_kepala_putik` (gold NO_MATCH)
- N09: Daya simpan buah pada suhu 25 - 27 oC -> `daya_simpan_buah` (gold NO_MATCH)
- N09: Daya simpan buah pada suhu 27-31 oC -> `daya_simpan_buah` (gold NO_MATCH)
- N09: Tebal kulit buah -> `tebal_daging_buah` (gold NO_MATCH)
- N09: Daya simpan buah pada suhu 24-27 oC -> `daya_simpan_buah` (gold NO_MATCH)
- N09: Ukuran buah Diameter -> `diameter_buah` (gold NO_MATCH)
- N09: Daya simpan buah pada suhu (25-30 oC) -> `daya_simpan_buah` (gold NO_MATCH)
- N09: Umur mulai berbunga (hari) -> `umur_mulai_berbunga` (gold NO_MATCH)
- N09: Daya simpan buah pada suhu kamar (24-27 oC) -> `daya_simpan_buah` (gold NO_MATCH)
- N09: Kebutuhan benih per hektar (g) -> `kebutuhan_benih_per_hektar` (gold NO_MATCH)
- N09: Daya simpan buah pada suhu (25-27 oC) -> `daya_simpan_buah` (gold NO_MATCH)
- N09: Profil potongan melintang -> `profil_penampang_melintang_daun` (gold NO_MATCH)
- N09: Berat 1000 biji -> `bobot_1000_biji` (gold NO_MATCH)
- N09: Populasi Tanaman per ha -> `populasi_per_hektar` (gold NO_MATCH)
- N09: Diameter batang (cm) -> `diameter_batang` (gold NO_MATCH)
- N09: Umur mulai panen (hari) -> `umur_mulai_panen` (gold NO_MATCH)
- N09: Bentuk penampang batang -> `bentuk_penampang_batang` (gold NO_MATCH)
- N09: Diameter batang -> `diameter_batang` (gold NO_MATCH)
- N09: Warna batang -> `warna_batang` (gold NO_MATCH)
- N09: Ukuran daun -> `ukuran_daun` (gold COMPOSITE)
- N09: Warna kepala putik -> `warna_kepala_putik` (gold NO_MATCH)
- N09: Warna benang sari -> `warna_benang_sari` (gold AMBIGUOUS)
- N09: Umur mulai berbunga -> `umur_mulai_berbunga` (gold NO_MATCH)
- N09: Umur mulai panen -> `umur_mulai_panen` (gold NO_MATCH)
- N09: Ukuran buah -> `ukuran_buah` (gold AMBIGUOUS)
- N09: Rasa buah -> `rasa_buah` (gold NO_MATCH)
- N09: Bentuk biji -> `bentuk_biji` (gold NO_MATCH)
- N09: Berat 1.000 biji -> `bobot_1000_biji` (gold NO_MATCH)
- N09: Jumlah buah per tanaman -> `jumlah_buah_per_tanaman` (gold NO_MATCH)
- N09: Berat buah per tanaman -> `bobot_buah_per_tanaman` (gold NO_MATCH)
- N09: Ketahanan terhadap hama -> `ketahanan_terhadap_hama` (gold NO_MATCH)
- N09: Ketahanan terhadap penyakit -> `ketahanan_terhadap_penyakit` (gold NO_MATCH)
- N09: Hasil buah per hektar -> `hasil_buah_per_hektar` (gold NO_MATCH)
- N09: Populasi per hektar -> `populasi_per_hektar` (gold NO_MATCH)
- N09: Kebutuhan benih per hektar -> `kebutuhan_benih_per_hektar` (gold NO_MATCH)
- N09: Kebutuhan benih per ha -> `kebutuhan_benih_per_hektar` (gold NO_MATCH)
- N09: Hasil buah per hektar (ton) -> `hasil_buah_per_hektar` (gold NO_MATCH)
- N09: Populasi per hektar (tanaman) -> `populasi_per_hektar` (gold NO_MATCH)
- N09: Panjang dikotomus -> `panjang_dikotomus` (gold NO_MATCH)
- N09: Panjang ruas batang -> `panjang_ruas_batang` (gold NO_MATCH)
- N09: Orientasi pedunkulus -> `orientasi_pedunkulus` (gold AMBIGUOUS)
- N09: Diameter buah -> `diameter_buah` (gold NO_MATCH)
- P01: Bobot per buah besar -> `bobot_buah_masak` (gold NO_MATCH)
- P01: Tebal buah (cm) -> `tebal_daging_buah` (gold NO_MATCH)
- P01: Lebar buah (cm) -> `diameter_buah` (gold NO_MATCH)
- P01: Diameter buah lebar -> `diameter_buah` (gold NO_MATCH)
- P01: Antosian pada percabangan/buku 1 -> `intensitas_pewarnaan_antosianin_buku` (gold NO_MATCH)
- P01: Antosianin pada buku -> `intensitas_pewarnaan_antosianin_buku` (gold NO_MATCH)
- P01: Pemendekan ruas -> `pemendekan_ruas_batang` (gold NO_MATCH)
- P01: Panjang ruas (cm) -> `panjang_ruas_batang` (gold NO_MATCH)
- P01: Orientasi pedunkel bunga -> `orientasi_pedunkulus` (gold ONE_TO_ONE)
- P01: Pemunculan stigma bunga -> `posisi_kepala_putik_terhadap_kepala_sari` (gold NO_MATCH)
- P01: Tinggi dikotomus (cm) -> `panjang_dikotomus` (gold NO_MATCH)
- P01: Umur panen (HST) -> `umur_mulai_panen` (gold NO_MATCH)
- P01: Bobot per buah (g) -> `bobot_buah_masak` (gold NO_MATCH)
- P01: Potensi hasil (ton/ha) -> `hasil_buah_per_hektar` (gold NO_MATCH)
- P01: Daging buah tebal -> `tebal_daging_buah` (gold NO_MATCH)
- P01: Potensi hasil (Ton Ha-1) -> `hasil_buah_per_hektar` (gold NO_MATCH)
- P01: Berat per buah (g) -> `bobot_buah_masak` (gold NO_MATCH)
- P01: Tebal kulit buah -> `tebal_daging_buah` (gold NO_MATCH)
- P01: Berat per buah -> `bobot_buah_masak` (gold NO_MATCH)
- P01: Tebal kulit buah (cm) -> `tebal_daging_buah` (gold NO_MATCH)
- P01: Berat per buah (gr) -> `bobot_buah_masak` (gold NO_MATCH)
- P01: Keunggulan varietas (ton/ ha) -> `hasil_buah_per_hektar` (gold NO_MATCH)
- P01: Tebal kulit buah (mm) -> `tebal_daging_buah` (gold NO_MATCH)
- P01: Umur panen -> `umur_mulai_panen` (gold NO_MATCH)
- P01: Bentuk batang -> `bentuk_penampang_batang` (gold NO_MATCH)
- P01: Posisi tangkai bunga -> `orientasi_pedunkulus` (gold ONE_TO_ONE)
- P01: Antosian pada percabangan/buku -> `intensitas_pewarnaan_antosianin_buku` (gold NO_MATCH)
- P01: Warna bunga: Benang Sari -> `warna_benang_sari` (gold AMBIGUOUS)
- P01: Posisi putik -> `posisi_kepala_putik_terhadap_kepala_sari` (gold NO_MATCH)
- P01: Berat per buah (gram) -> `bobot_buah_masak` (gold NO_MATCH)
- P01: Lebar kanopi (cm) -> `lebar_tajuk` (gold NO_MATCH)
- P01: Orientasi pedunkel -> `orientasi_pedunkulus` (gold AMBIGUOUS)
- P01: Pemunculan stigma -> `posisi_kepala_putik_terhadap_kepala_sari` (gold NO_MATCH)
- P01: Daya simpan buah pada suhu 27-30°C (hari) -> `daya_simpan_buah` (gold NO_MATCH)
- P01: Panjang batang (cm) -> `panjang_batang` (gold NO_MATCH)
- P01: Umur berbunga (HST) -> `umur_mulai_berbunga` (gold NO_MATCH)
- P01: Warna buah intermediet -> `warna_buah_intermediat` (gold NO_MATCH)
- P01: Diameter buah (cm) -> `diameter_buah` (gold NO_MATCH)
- P01: Jumlah buah per tanaman (buah) -> `jumlah_buah_per_tanaman` (gold NO_MATCH)
- P01: Bobot buah per tanaman (g) -> `bobot_buah_per_tanaman` (gold NO_MATCH)
- P01: Daya simpan buah pada suhu ruang (HSP) -> `daya_simpan_buah` (gold NO_MATCH)
- P01: Populasi tanaman per hektar -> `populasi_per_hektar` (gold NO_MATCH)
- P01: Jumlah buah per tanaman(buah) -> `jumlah_buah_per_tanaman` (gold NO_MATCH)
- P01: Tebal daging buah (cm) -> `tebal_daging_buah` (gold NO_MATCH)
- P01: Ukuran daun (cm) -> `ukuran_daun` (gold COMPOSITE)
- P01: Umur mulai berbunga (hst) -> `umur_mulai_berbunga` (gold NO_MATCH)
- P01: Ukuran buah (cm) -> `ukuran_buah` (gold AMBIGUOUS)
- P01: Berat 1000 biji (g) -> `bobot_1000_biji` (gold NO_MATCH)
- P01: Berat buah per tanaman (kg) -> `bobot_buah_per_tanaman` (gold NO_MATCH)
- P01: Daya simpan buah pada suhu 27-30 oC (hsp) -> `daya_simpan_buah` (gold NO_MATCH)
- P01: Warna benangsari -> `warna_benang_sari` (gold AMBIGUOUS)
- P01: Daya simpan buah pada suhu 25-31°C -> `daya_simpan_buah` (gold NO_MATCH)
- P01: Daya simpan buah 25 - 27°C (HSP) -> `daya_simpan_buah` (gold NO_MATCH)
- P01: Berat buah per tanaman (g) -> `bobot_buah_per_tanaman` (gold NO_MATCH)
- P01: Berat buah pertanaman -> `bobot_buah_per_tanaman` (gold NO_MATCH)
- P01: Daya simpan buah pada suhu (25 – 30 °C) -> `daya_simpan_buah` (gold NO_MATCH)
- P01: Intensitas antosianin buku -> `intensitas_pewarnaan_antosianin_buku` (gold NO_MATCH)
- P01: Produktivitas (Ton/Ha) -> `hasil_buah_per_hektar` (gold NO_MATCH)
- P01: Warna bunga: Kepala Putik -> `warna_kepala_putik` (gold NO_MATCH)
- P01: Berat buah per tanaman (gram) -> `bobot_buah_per_tanaman` (gold NO_MATCH)
- P01: Daya simpan buah pada suhu 25 - 27°C (HSP) -> `daya_simpan_buah` (gold NO_MATCH)
- P01: Warna buah antara -> `warna_buah_intermediat` (gold NO_MATCH)
- P01: Ketebalan daging (mm) -> `tebal_daging_buah` (gold NO_MATCH)
- P01: Jumlah buah/tanaman -> `jumlah_buah_per_tanaman` (gold NO_MATCH)
- P01: Berat buah / tanaman (kg) -> `bobot_buah_per_tanaman` (gold NO_MATCH)
- P01: Hasil buah/ha (ton) -> `hasil_buah_per_hektar` (gold NO_MATCH)
- P01: Populasi tanaman/Ha -> `populasi_per_hektar` (gold NO_MATCH)
- P01: Daya simpan buah (suhu 25 - 27°C) -> `daya_simpan_buah` (gold NO_MATCH)
- P01: Daya simpan buah pada suhu 25 - 27°C -> `daya_simpan_buah` (gold NO_MATCH)
- P01: Diameter batang (cm) -> `diameter_batang` (gold NO_MATCH)
- P01: Ketebalan daging buah -> `tebal_daging_buah` (gold NO_MATCH)
- P01: Tebal daging buah (mm) -> `tebal_daging_buah` (gold NO_MATCH)
- P01: Hasil buah per hektar (ton/ha) -> `hasil_buah_per_hektar` (gold NO_MATCH)
- P01: Kebutuhan benih per hektar (gr) -> `kebutuhan_benih_per_hektar` (gold NO_MATCH)
- P01: Hasil buah per hektar (Ton Ha-1) -> `hasil_buah_per_hektar` (gold NO_MATCH)
- P01: Berat 1,000 biji (gram) -> `bobot_1000_biji` (gold NO_MATCH)
- P01: Populasi per hektar (tanaman/Ha) -> `populasi_per_hektar` (gold NO_MATCH)
- P01: Berat buah per tanaman (gr) -> `bobot_buah_per_tanaman` (gold NO_MATCH)
- P01: Populasi/Ha -> `populasi_per_hektar` (gold NO_MATCH)
- P01: Intensitas pewarnaan antosianin pada buku -> `intensitas_pewarnaan_antosianin_buku` (gold NO_MATCH)
- P01: Profil potongan melintang daun -> `profil_penampang_melintang_daun` (gold NO_MATCH)
- P01: Warna buah intermediate -> `warna_buah_intermediat` (gold NO_MATCH)
- P01: Diameter batang (mm) -> `diameter_batang` (gold NO_MATCH)
- P01: Warna batang -> `warna_batang` (gold NO_MATCH)
- P01: Bentuk penampang batang -> `bentuk_penampang_batang` (gold NO_MATCH)
- P01: Warna kepala putik -> `warna_kepala_putik` (gold NO_MATCH)
- P01: Rasa buah -> `rasa_buah` (gold NO_MATCH)
- P01: Bentuk biji -> `bentuk_biji` (gold NO_MATCH)
- P01: Bobot biji 1000 butir (g) -> `bobot_1000_biji` (gold NO_MATCH)
- P01: Warna benang sari -> `warna_benang_sari` (gold AMBIGUOUS)
- P01: Umur mulai panen (hst) -> `umur_mulai_panen` (gold NO_MATCH)
- P01: Ketahanan terhadap penyakit -> `ketahanan_terhadap_penyakit` (gold NO_MATCH)
- P01: Populasi per hektar (tanaman) -> `populasi_per_hektar` (gold NO_MATCH)
- P01: Kebutuhan benih per hektar (g) -> `kebutuhan_benih_per_hektar` (gold NO_MATCH)
- P01: Diameter batang -> `diameter_batang` (gold NO_MATCH)
- P01: Ukuran daun -> `ukuran_daun` (gold COMPOSITE)
- P01: Umur mulai berbunga -> `umur_mulai_berbunga` (gold NO_MATCH)
- P01: Umur mulai panen -> `umur_mulai_panen` (gold NO_MATCH)
- P01: Ukuran buah -> `ukuran_buah` (gold AMBIGUOUS)
- P01: Berat 1.000 biji -> `bobot_1000_biji` (gold NO_MATCH)
- P01: Jumlah buah per tanaman -> `jumlah_buah_per_tanaman` (gold NO_MATCH)
- P01: Berat buah per tanaman -> `bobot_buah_per_tanaman` (gold NO_MATCH)
- P01: Hasil buah per hektar -> `hasil_buah_per_hektar` (gold NO_MATCH)
- P01: Populasi per hektar -> `populasi_per_hektar` (gold NO_MATCH)
- P01: Kebutuhan benih per hektar -> `kebutuhan_benih_per_hektar` (gold NO_MATCH)
- P01: Berat 1.000 biji (gr) -> `bobot_1000_biji` (gold NO_MATCH)
- P01: Ketahanan terhadap hama -> `ketahanan_terhadap_hama` (gold NO_MATCH)
- P01: Hasil buah per hektar (ton) -> `hasil_buah_per_hektar` (gold NO_MATCH)
- P01: Berat 1.000 biji (g) -> `bobot_1000_biji` (gold NO_MATCH)
- P01: Lebar tajuk (cm) -> `lebar_tajuk` (gold NO_MATCH)
- P01: Pemendekan ruas-internode -> `pemendekan_ruas_batang` (gold NO_MATCH)
- P01: Posisi stigma terhadap anther -> `posisi_kepala_putik_terhadap_kepala_sari` (gold NO_MATCH)
- P01: Kebutuhan benih per hektar (gram/Ha) -> `kebutuhan_benih_per_hektar` (gold NO_MATCH)

## M7 butir P01 yang terlewat di mode beku: 8

| Atribut | Kunci gold | Beku | Adaptif | Status akuisisi |
|---|---|---|---|---|
| Orientasi | habitus | NULL | NULL | FAILED |
| Orientasi tanaman | habitus | NULL | habitus | MERGED_TO:habitus |
| Gelombang tepi daun | tepi_daun | NULL | undulasi_tepi_daun | MERGED_TO:undulasi_tepi_daun |
| Undulasi (gelombang) tepi daun | tepi_daun | NULL | NULL | FAILED |
| Undulasi pada tepi daun | tepi_daun | NULL | NULL | FAILED |
| Bulu pada buku | batang | NULL | bulu_pada_buku_batang | NEW_ROW |
| Undulasi tepi daun | tepi_daun | NULL | undulasi_tepi_daun | NEW_ROW |
| Lepuhan daun | tekstur_daun | NULL | lepuhan_daun | NEW_ROW |

## Baris akuisisi akhir: 72

- `diameter_buah` | diameter buah | buah | alias: fruit diameter
- `diameter_batang` | diameter batang | vegetatif | alias: stem diameter
- `tebal_daging_buah` | tebal daging buah | buah | alias: pericarp thickness
- `bobot_buah_masak` | bobot buah masak | buah | alias: mature fruit weight
- `profil_penampang_melintang_daun` | profil penampang melintang daun | daun | alias: profil potongan melintang daun
- `warna_batang` | warna batang | vegetatif | alias: -
- `bentuk_penampang_batang` | bentuk penampang batang | vegetatif | alias: -
- `panjang_dikotomus` | panjang dikotomus | vegetatif | alias: -
- `panjang_ruas_batang` | panjang ruas batang | vegetatif | alias: -
- `warna_kepala_putik` | warna kepala putik | bunga | alias: -
- `warna_benang_sari` | warna benang sari | bunga | alias: -
- `orientasi_pedunkulus` | orientasi pedunkulus | bunga | alias: -
- `umur_mulai_berbunga` | umur mulai berbunga | vegetatif | alias: -
- `umur_mulai_panen` | umur mulai panen | vegetatif | alias: -
- `rasa_buah` | rasa buah | buah | alias: -
- `bentuk_biji` | bentuk biji | biji | alias: -
- `bobot_1000_biji` | bobot 1000 biji | biji | alias: berat 1.000 biji
- `jumlah_buah_per_tanaman` | jumlah buah per tanaman | buah | alias: -
- `bobot_buah_per_tanaman` | bobot buah per tanaman | buah | alias: berat buah per tanaman
- `daya_simpan_buah` | daya simpan buah | buah | alias: -
- `ketahanan_terhadap_hama` | ketahanan terhadap hama | vegetatif | alias: -
- `ketahanan_terhadap_penyakit` | ketahanan terhadap penyakit | vegetatif | alias: -
- `hasil_buah_per_hektar` | hasil buah per hektar | buah | alias: -
- `populasi_per_hektar` | populasi per hektar | vegetatif | alias: -
- `kebutuhan_benih_per_hektar` | kebutuhan benih per hektar | biji | alias: -
- `intensitas_pewarnaan_antosianin_buku` | intensitas pewarnaan antosianin buku | vegetatif | alias: intensitas pewarnaan antosianin pada buku
- `ukuran_daun` | ukuran daun | daun | alias: -
- `ukuran_buah` | ukuran buah | buah | alias: -
- `lebar_tajuk` | lebar tajuk | vegetatif | alias: -
- `pemendekan_ruas_batang` | pemendekan ruas batang | vegetatif | alias: pemendekan ruas-internode
- `posisi_kepala_putik_terhadap_kepala_sari` | posisi kepala putik terhadap kepala sari | bunga | alias: posisi stigma terhadap anther
- `warna_buah_intermediat` | warna buah intermediat | buah | alias: warna buah intermediate
- `bobot_segar_daging_buah` | bobot segar daging buah | buah | alias: fresh mass of seedless fruit tissue
- `kerapatan_percabangan` | kerapatan percabangan | vegetatif | alias: branching density
- `bobot_kering_daging_buah` | bobot kering daging buah | buah | alias: dry mass of seedless fruit tissue
- `panjang_batang` | panjang batang | vegetatif | alias: stem length
- `diameter_mahkota_bunga` | diameter mahkota bunga | bunga | alias: corolla diameter
- `pewarnaan_antosianin_hipokotil` | pewarnaan antosianin hipokotil | vegetatif | alias: pewarnaan antosianin pada hipokotil
- `jumlah_ruas_antara_bunga_pertama_dan_ruas_memendek` | jumlah ruas antara bunga pertama dan ruas memendek | vegetatif | alias: jumlah ruas antara bunga pertama dan ruas yang memendek
- `bulu_pada_buku_batang` | bulu pada buku batang | vegetatif | alias: bulu pada buku
- `pewarnaan_antosianin_daun` | pewarnaan antosianin daun | daun | alias: pewarnaan antosianin pada daun
- `undulasi_tepi_daun` | undulasi tepi daun | daun | alias: -
- `lepuhan_daun` | lepuhan daun | daun | alias: -
- `kilapan_daun` | kilapan daun | daun | alias: -
- `pewarnaan_antosianin_antera` | pewarnaan antosianin antera | bunga | alias: pewarnaan antosianin pada antera
- `warna_antera_setelah_pecah` | warna antera setelah pecah | bunga | alias: -
- `pewarnaan_antosianin_filamen` | pewarnaan antosianin filamen | bunga | alias: pewarnaan antosianin pada filamen
- `warna_sekunder_mahkota_bunga` | warna sekunder mahkota bunga | bunga | alias: warna sekunder pada mahkota
- `pewarnaan_antosianin_buah` | pewarnaan antosianin buah | buah | alias: pewarnaan antosianin pada buah
- `rasio_panjang_per_diameter_buah` | rasio panjang per diameter buah | buah | alias: rasio panjang/diameter
- `puntiran_buah` | puntiran buah | buah | alias: puntiran
- `bentuk_penampang_melintang_buah` | bentuk penampang melintang buah | buah | alias: bentuk potongan melintang
- `sinuasi_perikarp_bagian_basal` | sinuasi perikarp bagian basal | buah | alias: sinuasi pada pericarp bagian basal
- `sinuasi_perikarp_selain_bagian_basal` | sinuasi perikarp selain bagian basal | buah | alias: sinuasi pada pericarp selain bagian basal
- `kilapan_buah` | kilapan buah | buah | alias: -
- `rongga_tangkai_buah` | rongga tangkai buah | buah | alias: -
- `kedalaman_rongga_tangkai_buah` | kedalaman rongga tangkai buah | buah | alias: -
- `kedalaman_alur_dalam_lokul` | kedalaman alur dalam lokul | buah | alias: -
- `jumlah_lokul` | jumlah lokul | buah | alias: -
- `diameter_tangkai_buah` | diameter tangkai buah | buah | alias: ketebalan tangkai
- `kandungan_kapsaisin_plasenta` | kandungan kapsaisin plasenta | buah | alias: capsaisin dalam plasenta
- `intensitas_kapsaisin_plasenta` | intensitas kapsaisin plasenta | buah | alias: intensitas capsaisin pada plasenta
- `bentuk_pangkal_buah` | bentuk pangkal buah | buah | alias: -
- `tingkat_kepedasan` | tingkat kepedasan | buah | alias: kadar kepedasan (shu)
- `hasil_buah_per_petak` | hasil buah per petak | buah | alias: -
- `warna_serbuk_sari` | warna serbuk sari | bunga | alias: -
- `bentuk_ujung_mahkota_bunga` | bentuk ujung mahkota bunga | bunga | alias: bentuk ujung helaian mahkota bunga
- `tekstur_permukaan_buah` | tekstur permukaan buah | buah | alias: -
- `intensitas_warna_buah_masak` | intensitas warna buah masak | buah | alias: intensitas warna buah matang
- `kedudukan_kelopak_buah` | kedudukan kelopak buah | buah | alias: kelopak buah
- `pewarnaan_antosianin_tangkai_bunga` | pewarnaan antosianin tangkai bunga | bunga | alias: antosianin tangkai bunga
- `garis_melintang_buah_muda` | garis melintang buah muda | buah | alias: garis melintang pada buah muda
