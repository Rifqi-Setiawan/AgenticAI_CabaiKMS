# Perubahan data morfologi BRIN menjadi workbook evaluasi B01

Disusun 13 Desember 2026. Status: **siap diperiksa, belum dijalankan ke sistem.** Gold label belum dibuat.

| Berkas | Peran | SHA-256 |
|---|---|---|
| `sumber_brin/Data morfologi Capsicum spp untuk sharing ke Univ Telkom, Bandung.xlsx` | data asli BRIN, **tidak diubah** | `d755cc24b5f9653b652a35ec3877041c8086bbb599950aa081e37e2a7b451d64` |
| `B01_brin_morfologi_capsicum.xlsx` (sheet `Karakter Morfologi`) | input evaluasi hasil penyesuaian | `3485185a6287c82fbf9817b5547461dec2686e826c49dc1bb20b63ec870501c6`* |
| `sumber_brin/rincian_penyesuaian_B01.csv` | asal-usul setiap sel keluaran (1.058 baris) | `6a42ecc555cba5cc298ddd9f36212bd42c41a54f6e96752bfc9dfb5b397c77e9` |
| `skrip/buat_workbook_brin.py` | skrip yang membuat dua berkas di atas | |
| `tests/test_buat_workbook_brin.py` | 7 tes: perhitungan, terjemahan kode, keterbacaan oleh parser sistem | |

\*Hash xlsx berubah setiap kali skrip dijalankan ulang karena openpyxl menulis waktu pembuatan; isinya sama. Data asli tetap
menjadi acuan; workbook B01 selalu bisa dibuat ulang: `python skrip/buat_workbook_brin.py` dari folder `data_evaluasi`.

## 1. Data asli

| Sheet | Isi |
|---|---|
| Karakter kuantitatif | 37 karakter terukur (7 fase vegetatif, 30 fase generatif), 14 genotipe x 3 ulangan |
| Karakter Kualitatif | 30 karakter berupa kode skor, 18 genotipe x 3 ulangan |
| Kode scoring karakter kualitati | arti kode untuk 49 karakter (sheet kualitatif hanya memakai nomor 1-30) |

Bentuk asli: genotipe sebagai kolom, judul gabungan "Spesies : Varietas" di atas tiga kolom ulangan, nomor ulangan di baris 3,
label karakter di kolom C (kuantitatif) atau B (kualitatif), fase di kolom B. Parser sistem tidak bisa membaca bentuk ini
(butuh label "Karakter" di kolom A dan satu kolom per varietas); tes `test_berkas_asli_ditolak_parser_transposed` memastikan
berkas asli ditolak, bukan dibaca salah.

## 2. Perubahan yang dilakukan

Prinsip: hanya mengubah hal yang **di luar cakupan sistem**. Nama karakter tetap teks asli BRIN (hanya spasi berlebih dirapikan),
karena justru itu yang diuji: sistem harus memetakan label BRIN ke template kanonik sendiri.

| # | Perubahan | Alasan | Jumlah |
|---|---|---|---|
| P1 | Tiga ulangan digabung: **rata-rata** untuk angka (2 desimal), **modus** untuk kode | template kanonik satu kolom per varietas | 318 sel angka, 378 sel kode |
| P2 | Kode skor diterjemahkan ke teks dari sheet kode BRIN, mis. Warna hipokotil 2 -> `Ungu (Purple)` | angka kode tidak bermakna di KMS; arti kode milik BRIN sendiri, tidak dikarang | 30 karakter |
| P3 | Dua sheet digabung menjadi satu sheet transposed: kolom A `Karakter`, satu kolom per varietas; kuantitatif dulu, lalu kualitatif | bentuk yang dibaca parser (sama dengan N09) | 1 sheet, 68 baris karakter |
| P4 | Judul "Spesies : Varietas" dipisah: nama varietas menjadi judul kolom, spesies menjadi baris baru `Spesies` | registri varietas memakai nama varietas; informasi spesies tidak dibuang | 1 baris baru |
| P5 | Label kembar beda fase diberi akhiran `- fase vegetatif` / `- fase generatif` | parser menolak label kembar; fase tetap terbaca | 7 pasang (Tinggi Tanaman, Diameter batang, Tinggi Batang, panjang daun, lebar daun, luas daun, panjang tangkai daun) |
| P6 | Label kembar dalam fase sama diberi nomor urut: `Panjang kelopak buah (mm) (1)` (baris asli 27) dan `(2)` (baris asli 32) | sumber menulis label yang sama dua kali dengan nilai berbeda | 1 pasang |
| P7 | Genotipe berkode galur dikeluarkan: CKR -1, CKR -2, CF -1, TMG, WNS | D19: hanya varietas/kultivar bernama; data aslinya tetap ada di berkas sumber | 5 genotipe (224 sel rincian) |
| P8 | Sel ulangan yang rusak tidak dipakai dalam rata-rata (lihat bagian 3) | nilai tidak masuk akal terhadap ulangan lain dan karakter terkait | 7 sel |
| P9 | Satu angka yang tersimpan sebagai teks (`'3.97'`, Big top, panjang daun generatif, sel AH14) dibaca sebagai angka | tipe sel salah di sumber | 1 sel |

Yang **tidak** diubah:
- label karakter, satuan (mis. `luas daun (cm)` ditulis apa adanya walau mestinya cm2), dan ejaan teks kode;
- sel kosong tetap kosong (karakter buah hanya diisi untuk Kerinci, Bara, Purbaya; Andalas hanya punya 18 karakter kualitatif);
- tidak ada nilai yang ditebak, diisi, atau dibetulkan.

## 3. Sel ulangan yang tidak dipakai (P8)

| Sel asli | Varietas, karakter (fase generatif) | Nilai | Ulangan lain | Hasil di B01 |
|---|---|---|---|---|
| O12 | Genie, Diameter batang (mm) | 19,0 | 3,98; 4,18 | 4,08 |
| O13 | Genie, Tinggi Batang (cm) | 3,76 | 20; 19 | 19,5 |
| AF13 | Big red, Tinggi Batang (cm) | 4,03 | 25; 20 | 22,5 |
| AF14 | Big red, panjang daun (cm) | 2,07 | 5,2; 5,47 | 5,33 |
| AF15 | Big red, lebar daun (cm) | 5,24 | 2,8; 3,03 | 2,92 |
| AF16 | Big red, luas daun (cm) | 1,03 | 9,15; 10,45 | 9,8 |
| AF17 | Big red, panjang tangkai daun (cm) | 1,03 | 1,7; 2,17 | 1,94 |

Genie ulangan 3 tampak tertukar antara diameter dan tinggi batang. Blok Big red ulangan 2 (AF13-AF17) tidak konsisten
(lebar daun lebih besar dari panjang daun; panjang tangkai daun sama persis dengan luas daun). **Perlu dikonfirmasi ke BRIN.**
Selisih rasio lebih dari 2 kali juga ditemukan pada luas daun Pilar (vegetatif) dan Thunder long (generatif), tetapi nilainya
konsisten dengan panjang x lebar daun ulangan yang sama, jadi tetap dipakai.

## 4. Varietas di B01

| Varietas | Spesies | Data kuantitatif | Data kualitatif | Status D19 |
|---|---|---|---|---|
| Kerinci, Bara, Purbaya | *C. frutescens* | lengkap (termasuk buah) | 30 karakter | nama kultivar; SK pelepasan belum dicek |
| Genie | *C. frutescens* | tanpa karakter buah | 30 | nama kultivar; SK belum dicek |
| Balebat, Baja, Red kriss, Tangguh 77, Pilar, Big red, Big top, Thunder long | *C. annuum* | tanpa karakter buah | 30 | nama dagang/kultivar; SK belum dicek |
| Andalas | *C. annuum* | tidak ada | 18 | nama kultivar; SK belum dicek |
| ~~CKR -1, CKR -2, CF -1, TMG, WNS~~ | | | | **dikeluarkan**: kode galur |

Sumber web hanya menunjukkan sebagian nama ini sebagai varietas komersial (Balebat F1, Pilar F1, Bara, Genie, Baja muncul di
penelitian IPB); status pelepasan Kementan untuk semua nama belum terverifikasi. Bila ada yang ternyata bukan varietas
terdaftar, atau bila CKR/CF/TMG/WNS ternyata varietas yang dilepas BRIN, cukup ubah `DIKELUARKAN_D19` di skrip lalu jalankan ulang.

## 5. Catatan lain dari sumber (dibiarkan)

- `jumlah mahkota bunga` dan `Jumlah benang sari` bernilai identik di semua sel kecuali satu (AS20 = 5, AS21 = 7,2; genotipe
  CKR -2 yang dikeluarkan), sehingga di B01 kedua baris identik.
- `jumlah bunga/ketiak` dan karakter `Jumlah Bunga per Buku` di sheet kode adalah karakter yang sama, tetapi di sheet kuantitatif
  ditulis sebagai angka, bukan kode.
- Ejaan header `Capsicum annum : Big red` (seharusnya *annuum*) hanya ada di header; baris `Spesies` mengikuti teks sumber setelah
  spasi dirapikan.
- Beberapa teks di sheet kode kehilangan tanda kurung tutup, mis. `Ungu tua (Dark purple`; disalin apa adanya.

## 6. Yang perlu Anda cek sebelum dijalankan

1. Buka `B01_brin_morfologi_capsicum.xlsx` dan bandingkan beberapa sel dengan `rincian_penyesuaian_B01.csv`
   (kolom `ulangan_1..3`, `ulangan_dipakai`, `nilai_keluaran`, `catatan`).
2. Setujui atau ubah pengecualian sel di bagian 3 dan daftar varietas di bagian 4.
3. Setelah disetujui: susun gold label B01, kunci, lalu jalankan sekali (harness `--tanpa-foto`, `KMS_DYNAMIC_SCHEMA=0`,
   gateway Octa `gemini-3.8-flash` dari PC di Indonesia).
