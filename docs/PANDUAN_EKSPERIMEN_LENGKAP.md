# Panduan Lengkap Eksperimen CABAI-KMS

Diperbarui **10 Desember 2026**. Dokumen ini menjelaskan apa yang diuji, data dan gold yang dipakai, definisi metrik, dan
cara menjalankan serta menghitung ulang setiap eksperimen. **Angka hasil tidak ditulis di sini**; semua angka terbaru
(sama dengan draf paper v28) ada di `docs/SKOR METRIKS EVALUASI.md`.

Daftar isi:
1. Apa yang diuji
2. Data
3. Kunci jawaban (gold)
4. Metrik
5. Menjalankan dan menghitung ulang eksperimen
6. Hal terbuka
7. Peta berkas

---

## 1. Apa yang diuji

### 1.1 Sistem
CABAI-KMS mengubah spreadsheet karakterisasi cabai (format apa pun) menjadi **template kanonik 60 baris** (55 karakter
morfologi dalam domain vegetatif, daun, bunga, buah, biji; 1 baris Lokasi; 4 baris Gambar Daun/Batang/Buah/Bunga), lalu
menautkan foto dari folder Google Drive ke kolom varietas yang benar.

Alur atribut: parser -> kolom varietas (anchor) -> **nama persis** (label/alias) -> bila tidak cocok: **retrieval embedding**
`BAAI/bge-m3` (8 kandidat) -> **LLM reranker** (pilih baris atau NULL) -> **verifier** deterministik -> **gerbang penerimaan**
(AUTO_ACCEPT ditulis bila keyakinan >= 0,6; REVIEW tidak ditulis) -> normalisasi nilai -> workbook kanonik.

Alur foto (visi dua tahap, D24): registri = varietas run (+ varietas di database KMS) -> **tahap 1**, model visi menerima foto,
daftar varietas, dan deskripsi morfologinya, **tanpa nama berkas** -> KNOWN / OTHER / UNCERTAIN + varietas + bagian tanaman +
keyakinan -> **tahap 2**, kode mencocokkan nama berkas ke registri -> **aturan fusi**:
- REVIEW_MISMATCH: nama berkas menyebut varietas terdaftar yang berbeda dari jawaban visual.
- AUTO_LINK: KNOWN, varietas terdaftar, keyakinan >= 0,85 (>= 0,60 bila sama dengan nama berkas) -> link foto ditulis.
- CANDIDATE: OTHER, keyakinan >= 0,80 -> antrean varietas baru.
- REVIEW_UNCERTAIN: selebihnya.

Skema dinamis (opsional, `KMS_DYNAMIC_SCHEMA=1`): atribut tanpa pasangan dinilai LLM dan dapat menjadi baris provisional baru
di bawah template. Semua eksperimen lain mematikannya.

Model: Gemini 3.8 Flash (teks penalaran medium, visi high) lewat gateway OpenAI-compatible; 9Router dan Gater setara (D30).
Model setiap run tercatat di `meta.json`.

### 1.2 Varian pembanding
| Varian | Isi |
|---|---|
| **S1** | hanya pencocokan nama persis |
| **S2** | kandidat retrieval peringkat 1 untuk semua atribut, tidak pernah menolak |
| **S4** | sistem penuh |
| Valentine (COMA, Cupid, Similarity Flooding, Jaccard-Levenshtein) | pembanding klasik, ambang dari pengembangan |
| Magneto ZS / LLM (mpnet atau bge-m3) | pembanding retrieve-then-rerank, ambang dari pengembangan |
| `single_call` | mode visi lama (nama berkas masuk prompt), pembanding untuk `two_stage` |
| Model visi lain | `CABAI_KMS_EVAL_VISION_MODEL` (khusus eksperimen, D26) |

---

## 2. Data

Salinan semua input dan keluaran sistem ada di `dataset_eksperimen/` (rinci: `KETERANGAN_DATA.txt`,
`DESKRIPSI_PEMBUATAN_DAN_TUJUAN_DATA.txt`, checksum `SHA256SUMS.txt`). Semua data cabai sampai level varietas/kultivar (D19);
data yang dikeluarkan disimpan lokal di `_dikeluarkan_bukan_varietas/` (tidak di-push).

### 2.1 Workbook atribut
| ID | Sumber | Bentuk | Kelompok | Atribut | Target / NULL dinilai |
|---|---|---|---|---|---|
| S01 | sintetis | transposed, ID/EN | pengembangan | 21 | 20 / 1 |
| S02 | sintetis | baris, EN | pengembangan | 26 | 22 / 4 |
| S03 | sintetis | baris, header 2 tingkat, ID | pengembangan | 30 | 28 / 2 |
| R02 | Zenodo + Kementan | baris, ID/EN | evaluasi | 54 | 18 / 32 |
| N07 | SK pelepasan varietas Kementan | baris, ID | evaluasi | 70 | 20 / 45 |
| N08* | Zenodo *Capsicum* | baris, EN | evaluasi | 23 | 9 / 12 |
| N09 | deskripsi varietas | transposed, ID | evaluasi | 80 | 24 / 48 |
| P01 | Berita Resmi PVT, 24 varietas | baris, ID | evaluasi (ditambahkan terakhir, dijalankan sekali) | 233 | 58 / 160 |
| B01 | data morfologi BRIN, disesuaikan lewat skrip (D29) | kolom, ID | evaluasi tambahan (13 Des 2026) | 68 | 34 / 33 |
| S04 | sintetis, sengaja tidak valid | baris | uji penolakan | 8 | - |

\*Header anchor N08 asli (*Genotype name*) diganti *Variety*; berkas asli diuji penolakan. Input run evaluasi:
`/srv/hermes-control/eval/cabai-ui-experiment/inputs_d22/` di VPS (salinan di `dataset_eksperimen/1_input_spreadsheet/`).
Total 503 butir dinilai (199 bertarget, 304 NULL); butir AMBIGUOUS/COMPOSITE di luar skor inti.

### 2.2 Foto
| Set | Jumlah | Registri | Kegunaan |
|---|---|---|---|
| PVT (Berita Resmi PVT) | 40 dari 317 (19 KNOWN, 21 OTHER), 125-164 px, kartu nama terlihat/tertutup | 24 varietas P01 | uji utama dan nama file berpasangan |
| Commons (Wikimedia) | 35 (7 KNOWN, 28 OTHER) | Hungarian Wax | uji kewajaran |
| Indonesia (koleksi peneliti) | 6 foto x spreadsheet S01, S02, S03 (18 keputusan) | varietas spreadsheet run | uji kewajaran |

Kondisi nama berkas (D23): NETRAL (`IMG_41xx`), BENAR (nama varietas foto), SALAH TERDAFTAR (varietas terdaftar lain yang
paling mirip).

### 2.3 Template
`data/canonical/template_kanonik.xlsx` (salinan `dataset_eksperimen/3_template_kanonik/`): 60 baris. Kunci baris stabil di
`src/schema/row_keys.yaml`.

---

## 3. Kunci jawaban (gold)

| Gold | Berkas | Catatan |
|---|---|---|
| Pemetaan atribut | `data_evaluasi/gold/final/gold_semua_dataset_final.csv` | 312 butir, diverifikasi penulis (`terverifikasi_v1`) |
| Pemetaan atribut P01 | `data_evaluasi/gold/gold_P01_P02_pvt.csv` | P01 terverifikasi; P02 belum, tidak dipakai |
| Konsistensi gold | skrip `buat_subset_anotasi_buta.py`, `skor_anotasi_buta.py` | 100 butir dianotasi ulang buta oleh penulis yang sama; kappa 0,97 / 0,96 (intra-anotator). Folder lembar dan laporan (`anotasi_buta/`) tidak ada di repo maupun VPS per 10 Des 2026 |
| Isi sel | `data_evaluasi/gold/kunci_sel/` | otomatis dari gold pemetaan + nilai mentah sumber |
| Foto PVT | `data_evaluasi/gambar/manifest/gold_foto_pvt_317.csv`, `gold_kanonik_foto_pvt.csv` | varietas resmi; bagian, kartu, kelayakan diverifikasi penulis; tindakan diturunkan aturan D21/D23 |
| Nama file berpasangan | `data_evaluasi/gold/nama_file_berpasangan/` | aturan D23 |
| Foto Commons | `data_evaluasi/gambar/manifest/gold_gambar_manifest_final.csv` | 35 foto, terverifikasi |
| Foto Indonesia | `data_evaluasi/gambar_id/gold_peneliti/gold_kombinasi_peneliti.csv` | diisi peneliti |
| Skema dinamis | `data_evaluasi/hasil_eksperimen/ekstensi_skema_2026-11-17/skor/lembar_penilaian_baris_baru_terisi.csv` | 70 baris dinilai satu penilai |

Gold tidak disalin ke `dataset_eksperimen/`. Keterbatasan: gold diverifikasi oleh satu penulis; kappa mengukur konsistensi,
bukan validitas independen.

---

## 4. Metrik

Kode inti: `data_evaluasi/skrip/hitung_metrik.py`.

### 4.1 Pemetaan atribut
Hanya butir ONE_TO_ONE (bertarget) dan NO_MATCH (NULL) yang dinilai.
- **Precision** = prediksi baris yang benar / semua prediksi tidak NULL
- **Recall** = prediksi baris yang benar / semua butir bertarget
- **F1** = 2PR / (P + R)
- **Recall NULL** = butir NO_MATCH yang dibiarkan NULL / semua butir NO_MATCH

Contoh P01: 58 bertarget, sistem menulis 50 dan semuanya benar. P = 50/50 = 1,000; R = 50/58 = 0,862; F1 = 0,926.

### 4.2 Risk-coverage
Menulis = prediksi tidak NULL dan skor >= ambang tau. Coverage = tulisan / semua butir; risk = tulisan salah / tulisan.
Dilaporkan coverage maksimum pada risk 0, <= 2%, dan <= 5% (ambang disapu per metode). Coverage ideal = butir bertarget /
semua butir.

### 4.3 Isi spreadsheet per sel
Definisi lengkap di docstring `data_evaluasi/skrip/akurasi_sel.py`. Sel harapan = nilai mentah atribut ONE_TO_ONE ke baris
itu; sel benar = terisi, di kolom varietas yang benar (mode ketat: dicocokkan lewat nama varietas), dan nilainya sama setelah
penyeragaman ringan. Baris Gambar tidak dinilai.

### 4.4 Foto
- **Top-1 KNOWN**: foto gold KNOWN yang dijawab KNOWN dengan varietas benar / semua foto gold KNOWN.
- **Tindakan sesuai gold**: tindakan fusi sama dengan tindakan yang diturunkan aturan D21/D23.
- **AUTO_LINK benar / salah**: tautan otomatis ke varietas dan baris Gambar yang benar / yang salah.
- **Ikut nama berkas**: pada nama SALAH TERDAFTAR, model menjawab varietas yang disebut nama berkas.

### 4.5 Skema dinamis
Per kandidat: NEW_ROW, MERGED (ke template / ke baris baru), NOT_CHARACTERISTIC, FAILED. F1 template beku vs adaptif
(prediksi ke baris akuisisi dihitung NULL). Penggunaan ulang = atribut workbook berikutnya yang dipetakan ke baris akuisisi.
Penilaian manual per baris: karakter atau bukan, label tepat, satu makna, seharusnya digabung ke baris lain.

### 4.6 Statistik
- CI 95% atribut: bootstrap **per workbook** (10.000 resampel) untuk R02-N09 (hanya 35 komposisi berbeda, eksploratif);
  bootstrap per butir untuk P01.
- Foto: rerata ± SB dari 3 ulangan (variasi model, bukan ketidakpastian sampel).

---

## 5. Menjalankan dan menghitung ulang eksperimen

Aturan umum:
- Run yang memanggil LLM bisa dijalankan di PC atau VPS dengan `NINEROUTER_BASE_URL`, `NINEROUTER_API_KEY` (dari env lokal,
  tidak di-commit) dan `NINEROUTER_REASONING_EFFORT=medium`. Pakai env bersih tanpa `DATABASE_URL` agar tidak menulis ke KMS.
- Set `KMS_DYNAMIC_SCHEMA=0` untuk semua run kecuali skema dinamis; run harness dengan env layanan VPS dapat **menulis** ke DB
  KMS bila saklar hidup. Skema dinamis memakai database terpisah `cabai_kms_eval`.
- Setiap run baru disalin ke `dataset_eksperimen/` mengikuti gaya yang ada (`skrip/kumpulkan_dataset_eksperimen.py`), lalu
  `SHA256SUMS.txt` dibuat ulang.
- Skrip di `data_evaluasi/skrip/` dijalankan dari folder `data_evaluasi`.

| Eksperimen | Menjalankan | Menghitung skor | Hasil |
|---|---|---|---|
| Retrieval (tanpa LLM) | `banding_embedding.py` | (langsung) | `hasil_retrieval/banding_embedding/` |
| Pemetaan atribut end-to-end | `harness_vps.py` (`--tanpa-foto`, 3 pengulangan) | `skor_atribut_e2e.py` | `hasil_harness/2026-11-07_bge-m3/`, `2026-11-07_P01/`, `skor_atribut_e2e_bge-m3/` |
| Isi sel | dari run atribut | `akurasi_sel.py` | `akurasi_sel/` |
| Data BRIN (B01) dan P01 ulang | `buat_workbook_brin.py`, `buat_gold_brin.py --terapkan`, lalu `harness_vps.py --tanpa-foto --ids B01M1,B01M2,B01` (3 pengulangan) dan `--ids P01` | `skor_brin.py` | `hasil_harness/2026-12-13_B01/`, `2026-12-13_P01/`, `brin_2026-12-13/` |
| Pembanding eksternal | `ekspor_tabel_banding.py`, `banding_valentine.py`, `banding_magneto.py` (venv `.venv-banding`); P01: `banding_p01_2026-11-16/jalankan_p01.py` | (langsung) | `banding_skema_2026-11-14/`, `banding_p01_2026-11-16/` |
| Reproduksi Magneto di GDC | `reproduksi_magneto_gdc.py` | (langsung) | `banding_skema_2026-11-14/` |
| Risk-coverage dan cluster bootstrap | - (dari log) | `risk_coverage_cluster.py` | `risk_coverage_2026-11-16/` |
| Foto dua tahap | `foto_two_stage_2026-11-12/job_m2.sh` (`uji_visi_commons_vps.py --kanonik --mode two_stage --db-dari-meta`) | `skor_foto_ulang.py`, `skor_nama_file_berpasangan.py`, `ablasi_fusi_m2.py`, `rekap_ulangan_m2.py` | `foto_two_stage_2026-11-12/` |
| Foto pembanding `single_call` | `foto_ulang_2026-11-07/job_foto.sh` | `skor_foto_ulang.py`, `skor_nama_file_berpasangan.py` | `foto_ulang_2026-11-07/`, `foto_nama_berpasangan_2026-11-07/` |
| Model visi lain | `CABAI_KMS_EVAL_VISION_MODEL` (+ `_BASE_URL`, `_API_KEY`) pada harness foto | `banding_model_visi.py`, `presisi_known_visi.py` | `model_visi_2026-11-14/` |
| Skema dinamis | `ekstensi_skema_2026-11-17/run_f2e.sh` (DB `cabai_kms_eval`, API port 18095) | `skor_f2d.py`, `skor_tambahan.py` (di folder hasil) | `ekstensi_skema_2026-11-17/` |
| Nama file berpasangan (data dan gold) | `buat_nama_file_berpasangan.py` | - | `data_evaluasi/gold/nama_file_berpasangan/` |
| Gold kanonik foto PVT | `gold_kanonik_foto_pvt.py --buat-lembar` / `--turunkan` | - | `gambar/manifest/` |

---

## 6. Hal terbuka

- Anotator pakar independen untuk gold (masukan dosen poin 1) belum ada.
- Eksperimen atribut dengan LLM open-weight (poin 5) belum dijalankan.
- Skema dinamis: cek kemiripan terhadap baris template sebelum baris baru dibuat; ulangi lebih dari satu lintasan.
- Nama berkas yang menyebut varietas tidak terdaftar belum dipakai sebagai sinyal CANDIDATE (D24).
- Ambang AUTO_LINK 0,85 tidak aman untuk foto PVT kecil kartu tertutup; perlu kalibrasi per model.
- Uji jalur produksi penuh (Drive + `vision_hook` + commit KMS + replay kurator) belum dijalankan.
- Gold atribut P02 belum diverifikasi.
- Lembar dan laporan anotasi ulang buta (`data_evaluasi/anotasi_buta/`) perlu dicari dan disimpan; angka kappa hanya tercatat di dokumen.
- 31 baris kanonik provisional di DB KMS produksi (rerun N07/R02, 4 Nov) dibiarkan sesuai keputusan peneliti.

---

## 7. Peta berkas

| Yang dicari | Lokasi |
|---|---|
| Semua angka hasil terbaru | `docs/SKOR METRIKS EVALUASI.md` |
| Keputusan desain (D1-D28) | `docs/DESIGN_DECISIONS.md` |
| Input dan keluaran sistem per run | `dataset_eksperimen/` |
| Gold, skrip, dan hasil eksperimen | `data_evaluasi/` (indeks hasil: `data_evaluasi/hasil_eksperimen/README.md`) |
| Klasifikasi level varietas | `data_evaluasi/KLASIFIKASI_LEVEL_VARIETAS.md` |
| Paper (LaTeX dan PDF) | VPS `/srv/hermes-control/personal/paper-cabai-kms/` (compile `sudo -u hermes bash scripts/compile.sh`); salinan lokal `docs/paper/` (tidak di-push) |
| Masukan dosen | `docs/paper/DAFTAR_PERBAIKAN_PAPER.txt` (lokal) |
