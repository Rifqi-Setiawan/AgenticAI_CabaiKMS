# Padanan istilah karakter B01 (data BRIN) dan dasar gold usulan v2

Dokumen ini menjelaskan dasar setiap keputusan pada `gold/gold_B01_brin_usulan.csv` (usulan v2, 13 Des 2026).
Gold v2 menggantikan usulan v1: makna setiap karakter kini dicek terhadap empat sumber, bukan hanya kesamaan label.

## Sumber rujukan

> **Koreksi 14 Des 2026 (revisi v29):** tiga kutipan UPOV dicek ulang terhadap teks PDF TG/76/9: "attitude of peduncle"
> menjadi "Flower: attitude of pedicel" (karakteristik 21), "color of corolla" menjadi "Flower: color" (22), dan
> "Leaf blade: shape" dihapus karena TG/76/9 tidak punya karakteristik itu. Label gold tidak berubah. Padanan standar
> untuk semua baris template ada di `jangkar_deskriptor_template.csv`.

1. **Legenda kode BRIN** (sheet "Kode scoring karakter kualitati" di berkas asli). Definisi singkat dan skala skornya
   (0/3/5/7, 0/1, istilah Inggris seperti Glabrous, Rotate, Dentate, Annular constriction) mengikuti IPGRI 1995.
2. **IPGRI, AVRDC, CATIE (1995).** *Descriptors for Capsicum (Capsicum spp.)*. International Plant Genetic Resources
   Institute, Rome. http://hdl.handle.net/10568/72851. Nomor deskriptor (mis. 7.1.2.7) dikutip di kolom `standar_rujukan`.
3. **UPOV TG/76/9 (2024-08-09).** *Test Guidelines: Sweet pepper, hot pepper, paprika, chili (Capsicum annuum L.)*.
   https://www.upov.int/edocs/tgdocs/en/tg076.pdf. Dasar panduan uji BUSS/PPVT di Indonesia.
4. **Isi template kanonik** (`data/canonical/template_kanonik.xlsx`) dan **gold dataset lain** yang sudah terkunci, supaya
   keputusan B01 konsisten dengan R01-S03, P01, P02.

## Temuan yang mengubah usulan

| Karakter BRIN | v1 | v2 | Dasar |
|---|---|---|---|
| Panjang kelopak buah (mm) (1) | AMBIGUOUS | ONE_TO_ONE `panjang_kelopak_buah_muda` | Baris sumber 27-31 dan 32-36 adalah dua blok sejajar (kelopak, panjang, diameter, tangkai, diameter kelopak). Baris 27 membuka blok buah muda. Catatan v1 ("di antara karakter buah muda") keliru. |
| Panjang kelopak buah (mm) (2) | AMBIGUOUS | ONE_TO_ONE `panjang_kelopak_buah_masak` | Baris 32 membuka blok buah masak. Template juga punya pasangan sejajar (panjang dan keliling kelopak buah muda/masak). |
| Kedudukan daun | ONE_TO_ONE `kedudukan_daun` | NO_MATCH | Label sama, makna beda. BRIN: arah orientasi daun (merunduk/mendatar/tegak). Template: tata letak daun/filotaksis (contoh "bersilang"; gold S02 "Leaf arrangement along the stem"). IPGRI dan UPOV tidak punya karakter sikap daun. |
| Tepi Kelopak Bunga | AMBIGUOUS | NO_MATCH | IPGRI 7.2.1.15 Calyx margin (rata/sedang/bergigi) adalah karakter tersendiri. Template "bentuk kelopak bunga" berisi bentuk keseluruhan ("cup"). |
| jumlah bunga/ketiak | ONE_TO_ONE, keyakinan M, adjudikasi | ONE_TO_ONE, keyakinan H | IPGRI 7.2.1.2 Number of flowers per axil; gold P02 "Jumlah bunga per nodus" sudah ke baris yang sama; nilai template (1, 2-5) cocok. |
| Karakter fase vegetatif dan generatif | keyakinan M | keyakinan H | IPGRI mengukur tinggi tanaman dan daun dewasa saat 50% tanaman mulai berbuah masak, jadi fase generatif yang sepadan dengan deskripsi varietas. |

Yang tetap AMBIGUOUS hanya **Bulu halus daun**: IPGRI 7.1.2.17 Leaf pubescence (kerapatan bulu) berbeda dari tekstur
daun (kasap/halus, padanan UPOV blistering). Tetapi bulu bisa membuat daun terasa kasap, jadi butir ini tidak dinilai.

## Hal yang perlu diketahui saat review

- **Kedudukan daun adalah jebakan label.** Pencocokan nama eksak di sistem akan memetakannya ke `kedudukan_daun`. Dengan
  gold NO_MATCH, itu dihitung salah. Kalau Anda menilai "kedudukan daun" di template juga boleh berarti sikap daun, ubah
  ke ONE_TO_ONE; kalau ragu, AMBIGUOUS (tidak dinilai).
- **Habitus.** Contoh template berisi perdu/terna (bentuk hidup), sedangkan BRIN dan IPGRI "growth habit" berisi
  tegak/kompak/menjalar. Usulan tetap ONE_TO_ONE `habitus` agar konsisten dengan enam gold lain (R02, N07, N08, P01,
  P02, S01). Mengubahnya di B01 saja akan membuat gold antardataset tidak konsisten.
- **Diameter dan keliling.** IPGRI mengukur lebar buah di titik terlebar (Fruit width), UPOV "Fruit: diameter". Template
  memakai keliling, jadi semua karakter diameter tetap NO_MATCH (aturan sama dengan R02, N07, N08, P01).

## Tabel lengkap (68 butir)

| # | Karakter B01 | Status | Kunci / kandidat | Yakin | Adjudikasi | Rujukan standar |
|---|---|---|---|---|---|---|
| 1 | Spesies | NO_MATCH | `-` | H | N | - |
| 2 | Tinggi Tanaman (cm) - fase vegetatif | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.2.6 Plant height |
| 3 | Diameter batang (mm) - fase vegetatif | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.2.10 Stem diameter |
| 4 | Tinggi Batang (cm) - fase vegetatif | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.2.9 Stem length |
| 5 | panjang daun (cm) - fase vegetatif | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.2.18 Mature leaf length |
| 6 | lebar daun (cm) - fase vegetatif | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.2.19 Mature leaf width |
| 7 | luas daun (cm) - fase vegetatif | NO_MATCH | `-` | H | N | tidak ada di IPGRI/UPOV |
| 8 | panjang tangkai daun (cm) - fase vegetatif | NO_MATCH | `-` | H | N | tidak ada di IPGRI/UPOV |
| 9 | Tinggi Tanaman (cm) - fase generatif | ONE_TO_ONE | `tinggi_tanaman` | H | N | IPGRI 1995 7.1.2.6 Plant height; UPOV TG/76/9 Plant: height |
| 10 | Diameter batang (mm) - fase generatif | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.2.10 Stem diameter |
| 11 | Tinggi Batang (cm) - fase generatif | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.2.9 Stem length; UPOV TG/76/9 Stem: length |
| 12 | panjang daun (cm) - fase generatif | ONE_TO_ONE | `panjang_daun` | H | N | IPGRI 1995 7.1.2.18 Mature leaf length; UPOV TG/76/9 Leaf blade: length |
| 13 | lebar daun (cm) - fase generatif | ONE_TO_ONE | `lebar_daun` | H | N | IPGRI 1995 7.1.2.19 Mature leaf width; UPOV TG/76/9 Leaf blade: width |
| 14 | luas daun (cm) - fase generatif | ONE_TO_ONE | `luas_daun` | H | N | tidak ada di IPGRI/UPOV; ada di deskripsi varietas |
| 15 | panjang tangkai daun (cm) - fase generatif | ONE_TO_ONE | `panjang_tangkai_daun` | H | N | tidak ada di IPGRI/UPOV; ada di deskripsi varietas |
| 16 | panjang mahkota (mm) | ONE_TO_ONE | `panjang_mahkota` | H | N | IPGRI 1995 7.2.1.7 Corolla length |
| 17 | lebar mahkota bunga (mm) | ONE_TO_ONE | `lebar_mahkota_bunga` | H | N | tidak ada di IPGRI/UPOV; ada di deskripsi varietas |
| 18 | jumlah mahkota bunga | ONE_TO_ONE | `jumlah_mahkota_bunga` | H | N | tidak ada di IPGRI/UPOV; ada di deskripsi varietas |
| 19 | Jumlah benang sari | NO_MATCH | `-` | H | N | tidak ada di IPGRI/UPOV |
| 20 | panjang putik (mm) | ONE_TO_ONE | `panjang_putik` | H | N | tidak ada di IPGRI/UPOV; ada di deskripsi varietas |
| 21 | panjang benangsari (mm) | ONE_TO_ONE | `panjang_benangsari` | H | N | IPGRI 1995 7.2.1.11 Filament length |
| 22 | Panjang tangkai bunga (mm) | ONE_TO_ONE | `panjang_gagang_bunga` | H | N | istilah: pedicel |
| 23 | jumlah bunga/ketiak | ONE_TO_ONE | `jumlah_gagang_bunga_ruas` | H | N | IPGRI 1995 7.2.1.2 Number of flowers per axil |
| 24 | panjang kelopak bunga (mm) | ONE_TO_ONE | `panjang_kelopak_bunga` | H | N | tidak ada di IPGRI/UPOV; ada di deskripsi varietas |
| 25 | Panjang kelopak buah (mm) (1) | ONE_TO_ONE | `panjang_kelopak_buah_muda` | M | Y | - |
| 26 | Panjang Buah muda (mm) | ONE_TO_ONE | `panjang_buah_muda` | H | N | IPGRI 1995 7.2.2.8 Fruit length |
| 27 | Diameter buah muda (mm) | NO_MATCH | `-` | H | N | IPGRI 1995 7.2.2.9 Fruit width; UPOV TG/76/9 Fruit: diameter |
| 28 | Panjang tangkai buah muda (mm) | ONE_TO_ONE | `panjang_tangkai_buah_muda` | H | N | IPGRI 1995 7.2.2.11 Fruit pedicel length |
| 29 | Diameter kelopak buah muda (mm) | NO_MATCH | `-` | H | N | - |
| 30 | Panjang kelopak buah (mm) (2) | ONE_TO_ONE | `panjang_kelopak_buah_masak` | M | Y | - |
| 31 | Panjang Buah masak (mm) | ONE_TO_ONE | `panjang_buah_masak` | H | N | IPGRI 1995 7.2.2.8 Fruit length |
| 32 | Diameter buah masak (mm) | NO_MATCH | `-` | H | N | IPGRI 1995 7.2.2.9 Fruit width; UPOV TG/76/9 Fruit: diameter |
| 33 | Panjang tangkai buah masak (mm) | ONE_TO_ONE | `panjang_tangkai_buah_masak` | H | N | IPGRI 1995 7.2.2.11 Fruit pedicel length |
| 34 | Diameter kelopak buah masak (mm) | NO_MATCH | `-` | H | N | - |
| 35 | Ketebalan dinding buah | NO_MATCH | `-` | H | N | IPGRI 1995 7.2.2.12 Fruit wall thickness; UPOV TG/76/9 Fruit: thickness of flesh |
| 36 | Jumlah biji per buah | ONE_TO_ONE | `jumlah_biji_buah_masak` | H | N | IPGRI 1995 Seeds per fruit |
| 37 | Berat per buah (g) | NO_MATCH | `-` | H | N | IPGRI 1995 7.2.2.10 Fruit weight |
| 38 | Jumlah buah per tanaman | NO_MATCH | `-` | H | N | - |
| 39 | Warna hipokotil | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.1.1 Hypocotyl colour |
| 40 | Bulu halus hipokotil | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.1.2 Hypocotyl pubescence |
| 41 | Warna daun kotiledon | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.1.3 Cotyledonous leaf colour |
| 42 | Bentuk daun kotiledon | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.1.4 Cotyledonous leaf shape |
| 43 | Warna batang muda | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.2.2 Stem colour |
| 44 | Bulu halus batang | ONE_TO_ONE | `batang` | H | N | IPGRI 1995 7.1.2.5 Stem pubescence; UPOV TG/76/9 Stem: hairiness of nodes |
| 45 | Bentuk batang | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.2.4 Stem shape |
| 46 | Warna batang utama | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.2.2 Stem colour |
| 47 | Warna buku batang | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.2.3 Nodal anthocyanin; UPOV TG/76/9 Stem: intensity of anthocyanin coloration of nodes |
| 48 | Perawakan tanaman | ONE_TO_ONE | `habitus` | H | N | IPGRI 1995 7.1.2.7 Plant growth habit; UPOV TG/76/9 Plant: habit |
| 49 | Antosianin Buku Batang Dewasa | NO_MATCH | `-` | H | N | IPGRI 1995 7.1.2.3 Nodal anthocyanin |
| 50 | Bulu halus daun | AMBIGUOUS | `kandidat: tekstur_daun` | M | Y | IPGRI 1995 7.1.2.17 Leaf pubescence |
| 51 | Warna daun | ONE_TO_ONE | `warna_daun` | H | N | IPGRI 1995 7.1.2.14 Leaf colour |
| 52 | Bentuk ujung daun | ONE_TO_ONE | `bentuk_ujung_daun` | H | N | deskripsi varietas |
| 53 | Bentuk pangkal daun | ONE_TO_ONE | `bentuk_pangkal_daun` | H | N | deskripsi varietas |
| 54 | Bentuk daun | ONE_TO_ONE | `bentuk_daun` | H | N | IPGRI 1995 7.1.2.15 Leaf shape |
| 55 | Tepi daun | ONE_TO_ONE | `tepi_daun` | H | N | IPGRI 1995 7.1.2.16 Lamina margin |
| 56 | Kedudukan daun | NO_MATCH | `-` | M | Y | IPGRI/UPOV: tidak ada; filotaksis (morfologi tumbuhan) |
| 57 | Posisi bunga | ONE_TO_ONE | `posisi_bunga` | H | N | IPGRI 1995 7.2.1.3 Flower position; UPOV TG/76/9 Flower: attitude of pedicel |
| 58 | Warna mahkota bunga | ONE_TO_ONE | `warna_mahkota` | H | N | IPGRI 1995 7.2.1.4 Corolla colour; UPOV TG/76/9 Flower: color |
| 59 | Warna bercak mahkota | NO_MATCH | `-` | H | N | IPGRI 1995 7.2.1.5 Corolla spot colour |
| 60 | Bentuk mahkota bunga | ONE_TO_ONE | `bentuk_bunga` | H | N | IPGRI 1995 7.2.1.6 Corolla shape |
| 61 | Warna Kepala putik | NO_MATCH | `-` | H | N | istilah: stigma |
| 62 | Warna tangkai putik | ONE_TO_ONE | `warna_tangkai_putik` | H | N | istilah: style |
| 63 | Warna kepala sari | ONE_TO_ONE | `warna_kepala_sari` | H | N | IPGRI 1995 7.2.1.8 Anther colour |
| 64 | Warna tangkai sari | ONE_TO_ONE | `warna_tangkai_sari` | H | N | IPGRI 1995 7.2.1.10 Filament colour |
| 65 | Warna gagang bunga | ONE_TO_ONE | `warna_gagang_bunga` | H | N | istilah: pedicel |
| 66 | Tepi Kelopak Bunga | NO_MATCH | `-` | M | Y | IPGRI 1995 7.2.1.15 Calyx margin |
| 67 | Penyempitan Melingkar Kelopak | NO_MATCH | `-` | H | N | IPGRI 1995 7.2.1.16 Calyx annular constriction |
| 68 | Gigi Kelopak Bunga | NO_MATCH | `-` | H | N | IPGRI 1995 7.2.1.15 Calyx margin |
