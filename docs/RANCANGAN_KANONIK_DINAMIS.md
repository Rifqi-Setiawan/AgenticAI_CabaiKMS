# Rancangan: skema kanonik dinamis (fase 2)

Status (10 Desember 2026): **diimplementasikan** (migrasi 0007, akuisisi, penyatuan, panel kurator; saklar `KMS_DYNAMIC_SCHEMA` mati bawaan) dan dievaluasi pada 17 November 2026 (bagian 5). Keputusan: D17 di `DESIGN_DECISIONS.md`.

## 1. Tujuan (dari peneliti)

1. Atribut masukan yang di luar kanonik awal ikut menjadi **baris kanonik** untuk semua run berikutnya, sehingga sistem fleksibel untuk akuisisi atribut.
2. **Tanpa duplikat:** atribut bernama berbeda tetapi bermakna sama disatukan menjadi satu baris.
3. **Keluaran Excel tetap persis seperti sekarang** untuk baris kanonik awal; bila ada atribut baru, **baris bertambah**.

## 2. Yang dipelajari dari kode

| Hal | Fakta |
|---|---|
| Definisi baris kanonik | `CanonicalSchema.from_template()` membaca `template_kanonik.xlsx` (60 baris) dan tiga YAML (`row_keys`, `row_domains`, `row_aliases`). Setiap baris punya `id` posisional (`r_1`..`r_60`), `canonical_key`, `label`, `domain`, contoh, alias |
| Pemetaan | Retrieval Chroma (top-k dari seluruh baris) lalu rerank LLM, lalu verifier. Atribut tanpa padanan keluar sebagai NULL |
| Indeks | Satu koleksi Chroma bersama (`ensure_indexed`); bila jumlah baris atau hash representasi berubah, **seluruh koleksi dihapus dan dibangun ulang** |
| Keluaran Excel | `CanonicalOutputBuilder` mengisi satu baris per `schema.rows`; tidak ada baris lain |
| Fingerprint evaluasi | memuat `schema_version`, `template_hash`, hash prompt verifier; baris tambahan akan mengubahnya |

Akibat desain: menambah baris di **akhir** daftar menjaga id lama dan urutan Excel lama; menyisipkan di tengah akan menggeser id, indeks, dan hasil lama.

## 3. Rancangan

### 3.1 Skema = template + ekstensi persisten

- Tabel katalog ekstensi (migrasi 0006, sudah ada) dilengkapi kolom yang dibutuhkan pemetaan: `domain`, contoh nilai, alias, `status`, `seq` (urutan penambahan).
- `CanonicalSchema.from_template(extensions=...)` menambahkan baris ekstensi **setelah** 60 baris template, dengan id `r_61`, `r_62`, ... berurutan `seq`. Id baris yang sudah ada tidak berubah.
- Saklar `KMS_DYNAMIC_SCHEMA` (**mati secara bawaan**). Mati = identik dengan sistem yang dievaluasi. Hidup = skema memuat ekstensi dan fingerprint mencantumkan `extension_hash`.

### 3.2 Pemetaan dan penyatuan makna (anti duplikat)

Penyatuan terjadi di tiga tempat, berurutan:

1. **Saat pemetaan.** Karena baris ekstensi ada di indeks, atribut baru dengan nama lain tetapi makna sama otomatis dipetakan ke baris yang sudah ada (retrieval + rerank + verifier yang sama). Ini mekanisme utama.
2. **Saat mengusulkan baris baru.** Atribut yang tetap NULL menjadi *kandidat baris baru*. Sebelum dibuat, kandidat dibandingkan dengan seluruh baris dan alias (kemiripan embedding dan penilai LLM "apakah dua atribut ini bermakna sama?"). Bila sama, kandidat dijadikan **alias** baris itu; bila tidak, dibuat baris baru.
3. **Dalam satu run.** Kandidat baru yang saling bermakna sama (mis. "Kadar capsaicin" dan "Capsaicin content") dikelompokkan dulu, satu baris per kelompok.

Penyatuan setelahnya (kurator menemukan dua baris bermakna sama) dilakukan dengan **penggabungan**: baris yang kalah ditandai `merged_into` dan menjadi alias; id lama tetap ada di data lama agar riwayat tidak putus.

### 3.3 Penjaga kualitas (agar kolom sampah tidak menjadi kanonik)

- Daftar kolom identitas dan metadata yang tidak pernah diakuisisi (nomor urut, lokasi, koordinat, varietas, catatan bebas) dipakai bersama dengan penilai LLM "apakah ini karakter tanaman atau lingkungan yang dapat diukur?".
- Syarat minimum: kolom punya nilai pada sebagian baris data, bukan hanya header.
- Status baris baru: `provisional` (muncul di keluaran Excel dengan label baris yang sama, dapat digabung atau dibuang kurator) lalu `approved`. Catatan: status tidak mengubah tampilan Excel.

### 3.4 Indeks Chroma

Koleksi untuk skema ekstensi **terpisah** dari koleksi template (nama koleksi memuat `extension_hash`), supaya run evaluasi (saklar mati) tidak memicu pembangunan ulang yang saling menimpa. Penambahan satu baris cukup meng-upsert baris itu.

### 3.5 Keluaran Excel

`CanonicalOutputBuilder` tetap memakai `schema.rows`. Dengan ekstensi, 60 baris awal identik dalam isi dan urutan, ditambah baris ekstensi di bawah. Kolom Nomor dan Karakter, varietas, dan sel tidak berubah bentuk. Ada uji: keluaran saklar mati harus identik byte-per-sel dengan keluaran lama.

### 3.6 Hubungan dengan fase 1

Katalog persisten fase 1 tetap menjadi sumber kebenaran atribut. Fase 2 menambahkan: kolom domain dan contoh, pembacaan oleh `CanonicalSchema`, serta aliran akuisisi pada tahap pemetaan (bukan hanya pada draf dokumen). Penulisan ke dokumen KMS tetap hanya untuk tata letak Resume Data (opsi A).

## 4. Dampak pada evaluasi yang ada

| Komponen | Dengan saklar mati | Dengan saklar hidup |
|---|---|---|
| Mapping F1, recall atribut baru, foto | tidak berubah (dijaga uji regresi identik) | berubah menurut isi ekstensi; **bukan** bagian skor inti, dilaporkan sebagai eksperimen terpisah |
| Fingerprint | sama | memuat `extension_hash` |

## 5. Hasil evaluasi (17 November 2026)

Satu lintasan R02 → N07 → N08 → N09 → P01 dari database evaluasi kosong (`cabai_kms_eval`, DB produksi tidak disentuh), kode `c0c866a`, model `ag/gemini-3.8-flash-medium`. Data: `data_evaluasi/hasil_eksperimen/ekstensi_skema_2026-11-17/`.

| Workbook | Kandidat | Baris baru | Digabung | Ditolak (bukan karakter) | Gagal | F1 template beku / adaptif |
|---|---|---|---|---|---|---|
| R02 | 34 | 25 | 0 | 9 | 0 | 1,000 / 1,000 |
| N07 | 15 | 7 | 0 | 8 | 0 | 1,000 / 1,000 |
| N08 | 7 | 5 | 1 | 1 | 0 | 1,000 / 1,000 |
| N09 | 8 | 0 | 0 | 8 | 0 | 1,000 / 1,000 |
| P01 | 69 | 35 | 15 | 7 | 12 | 0,926 / 0,897 |
| Total | 133 | 72 | 16 | 33 | 12 | |

- Workbook berikutnya memetakan 197 atribut ke baris akuisisi (penggunaan ulang).
- Penilaian manual 70 baris (satu penilai): semua karakter, label tepat 65, satu makna 61, lolos semua cek 56 (80%).
- Kesalahan utama: 4 baris akuisisi menduplikasi baris template (`undulasi_tepi_daun`, `orientasi_pedunkulus`, `bulu_pada_buku_batang`, `lepuhan_daun`); satu penggabungan ke baris akuisisi bertentangan dengan gold; satu batch 12 kandidat gagal validasi.
- Akibat: penggabungan melewati verifier dan ambang, baris akuisisi dipakai sebelum disetujui kurator, dan duplikat template belum dideteksi. Perbaikan yang paling berdampak: cek kemiripan terhadap baris template sebelum baris baru dibuat.

## 6. Risiko

| Risiko | Mitigasi |
|---|---|
| Pencemaran skema oleh kolom bukan atribut | penjaga 3.3, status `provisional`, kurator dapat membuang atau menggabung |
| Duplikat makna lolos | penyatuan tiga tahap, penilai LLM, penggabungan retroaktif lewat alias |
| Perubahan skema mengganggu hasil lama | saklar mati bawaan, koleksi Chroma terpisah, fingerprint, uji regresi identik |
| Urutan run memengaruhi skema (jalur bergantung data) | catat urutan; reset skema ekstensi antar eksperimen; stabilitas antarlintasan belum diukur (baru satu lintasan) |
| Biaya pemanggilan LLM bertambah (penilai kemiripan) | hanya untuk kandidat NULL, dengan cache keputusan per label |
| Dampak ke dokumen KMS lama | hanya menambah atribut; id lama tetap; penggabungan memakai alias, bukan penghapusan |
