# CABAI-KMS — Akuisisi Data Multimodal

Prototipe penelitian **Adaptive Knowledge Acquisition berbasis Agentic AI** untuk mengubah spreadsheet karakterisasi cabai dan foto tanaman dari Google Drive menjadi workbook Excel berstruktur kanonik.

Dokumentasi diperbarui **14 Desember 2026** dan menggambarkan kondisi terbaru: identitas tanaman level varietas/kultivar (D19, D20), embedding `BAAI/bge-m3` (D22), klasifikasi foto buta nama berkas (D24), model `gemini-3.8-flash` lewat gateway OpenAI-compatible (9Router atau Gater, setara; D30), dan data BRIN sebagai workbook evaluasi B01 (D29). Hasil evaluasi terbaru ada di [SKOR METRIKS EVALUASI](docs/SKOR%20METRIKS%20EVALUASI.md).

## Kondisi proyek saat ini

- Pipeline Streamlit sudah menghubungkan parsing Excel, pencarian kandidat berbasis embedding, pemetaan atribut dengan LLM, normalisasi deterministik, klasifikasi citra opsional, dan ekspor `.xlsx`.
- Kolom varietas keluaran berasal dari input; baris karakter berasal dari `data/canonical/template_kanonik.xlsx`.
- LangGraph adalah koordinator runtime nyata: ingestion deterministik, schema matching/tabular, routing Drive, vision, lalu finalization. Checkpoint SQLite memakai `run_id` sebagai thread ID.
- Halaman **Hasil** menyediakan review untuk run aktif: approve usulan non-NULL, revise ke `canonical_key` aktif, atau `NO_MATCH`. Setelah seluruh item selesai, koreksi diterapkan deterministik dari output asli tanpa mengulang retrieval, LLM/reranker, verifier, atau vision; unduhan asli tetap tersedia dan event JSONL tetap append-only.
- UI hanya menerima `.xlsx`, menjalankan preflight lokal, dan menyediakan pilihan worksheet untuk workbook multi-sheet.
- Klasifikasi foto berjalan dua tahap (D24): model visi hanya menerima citra, daftar varietas run, dan deskripsi morfologi; nama berkas dicocokkan ke registri oleh kode lalu dibandingkan di tahap fusi.
- Kontrol gambar dibatasi 1–20 (default 5). Ringkasan run, selective acceptance, review, hasil vision, unduhan, serta status tahap disajikan tanpa membuat jalur eksekusi selain LangGraph.
- Identitas tanaman dan penulisan dokumen KMS difokuskan pada level varietas/kultivar terdaftar (D19, D20), mencegah peleburan varietas berbeda ke dalam satu dokumen jenis.
- Suite pengujian otomatis berisi 1.342 tes, mencakup unit, kontrak Pydantic, regresi matriks penimpaan, integrasi PostgreSQL KMS, dan evaluasi pengenalan visi.

## Mulai menjalankan

Jalankan dari direktori akar proyek menggunakan PowerShell. Jika `.venv` sudah tersedia dan berfungsi, lewati pembuatan environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
.\.venv\Scripts\python.exe -m streamlit run src/ui/app.py
```

## Provider LLM: gateway OpenAI-compatible (D30)

CABAI-KMS memanggil LLM lewat endpoint OpenAI-compatible. Gateway hanya jalur akses: 9Router dan Gater (`https://api.gater.ai.id/v1`, default) memberi model yang sama dan diperlakukan setara. **Satu model, `gemini-3.8-flash`, dipakai untuk teks dan visi**; tingkat penalaran teks diatur `NINEROUTER_REASONING_EFFORT` (evaluasi: `medium`). Nama variabel `NINEROUTER_*` dan selector `9router` dipertahankan untuk kompatibilitas; isinya adalah gateway OpenAI-compatible apa pun. Run yang memanggil LLM bisa dijalankan dari PC maupun VPS; API key dibaca dari env lokal yang tidak di-commit.

Salin `.env.example` menjadi `.env` tanpa menimpa berkas yang sudah ada, lalu isi `NINEROUTER_API_KEY`; `.env` diabaikan Git dan key tidak boleh di-commit. Semua hasil eksperimen memakai Gemini 3.8 Flash (teks penalaran medium, visi high); model tercatat di `meta.json` tiap run.

Model teks tidak dipanggil untuk semua kolom. Exact label/alias diselesaikan secara deterministik; hanya atribut unresolved yang melewati retrieval embedding dan reranker. Model vision hanya dipanggil bila folder Drive diberikan dan gambar ditemukan. Peta lengkap setiap flow, stack, logika, dan titik pemakaian model ada di [Tech Stack dan Alur Fitur](docs/TECH_STACK_AND_FLOWS.md).

Periksa koneksi dan daftar model dari PowerShell tanpa menyimpan key ke skrip:

```powershell
$env:NINEROUTER_API_KEY = Read-Host "Enter the gateway API key"
Invoke-RestMethod `
  -Uri "https://api.gater.ai.id/v1/models" `
  -Headers @{ Authorization = "Bearer $env:NINEROUTER_API_KEY" }
```

Untuk rollback eksplisit, set `CABAI_KMS_TEXT_PROVIDER=legacy` dan `CABAI_KMS_VISION_PROVIDER=legacy`. Mode tersebut mempertahankan Groq → Ollama untuk teks, Gemini untuk vision, dan voter kedua OpenRouter → Ollama bila dipanggil secara eksplisit. Tidak ada fallback dari mode gateway ke provider legacy. Bila selector tidak diisi, kode memilih `9router`; `.env.example` juga menyatakannya eksplisit.

Klasifikasi foto juga memerlukan kredensial service account Drive dan akses folder. Folder Drive boleh dikosongkan di UI untuk pemrosesan tabular saja.

Pemakaian pertama embedding dapat mengunduh model dari Hugging Face. Permintaan LLM/vision mengirim data ke provider dan dapat memakai kuota API. Detail dependensi, konfigurasi, dan batasan ada di panduan lengkap.

Rate limiting pada runner UI bersifat opsional. Isi `CABAI_KMS_TEXT_RPM` dan/atau `CABAI_KMS_VISION_RPM` dengan angka positif untuk membatasi attempt provider teks dan vision secara terpisah; nilai kosong menonaktifkannya. Batas ini bekerja pada boundary attempt aplikasi—termasuk retry—bukan sebagai jaminan atas setiap request HTTP tersembunyi di dalam SDK provider.

Kegagalan provider diklasifikasikan sebelum retry: timeout/koneksi, status 429,
dan status 5xx dapat diulang; konfigurasi/autentikasi/request permanen gagal cepat.
Default maksimum yang terlihat aplikasi adalah tiga attempt untuk kegagalan transien,
satu attempt untuk kegagalan non-retryable, atau tiga pemanggilan verifier kontrak (satu awal +
dua revisi) untuk output terstruktur yang invalid. Repair internal Instructor dan
fallback Groq → Ollama hanya berlaku pada legacy mode. OpenAI SDK memakai `max_retries=0`
untuk gateway; repair Instructor tetap dibedakan dari retry transport aplikasi. Catatan normalisasi dan
alasan vision tidak ditulis tersedia pada hasil/trace. Resume dari checkpoint setelah
schema/tabular tidak mengulang pemanggilan schema-matching yang sudah selesai; replay
human-review tetap merupakan alur deterministik terpisah.

## Pengujian lokal

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider -m "not indexing and not llm_fallback_live and not ninerouter_live"
```

Perintah ini mengecualikan tes embedding dan koneksi fallback live; keberhasilannya bukan bukti API eksternal atau akurasi model sudah terverifikasi.

Setelah `NINEROUTER_API_KEY` diisi (dari jaringan Indonesia), jalankan preflight live yang memeriksa reachability, `/v1/models`, structured text, dan citra PNG minimal nyata:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider -m ninerouter_live
```

Alternatif developer-facing yang menampilkan diagnostik tersanitasi dan mengembalikan exit code non-zero ketika gagal:

```powershell
.\.venv\Scripts\python.exe -B -m scripts.ninerouter_preflight
```

## Arsitektur Dokumen JSONB & Penyimpanan Pengetahuan (KMS V2)

KMS mengimplementasikan model penyimpanan dokumen pengetahuan berbasis **JSONB** (`kms.knowledge_documents`) menggunakan kontrak `KnowledgeDocument`:
- **Identitas Berpasangan**: Dokumen diidentifikasi oleh pasangan varietas tanaman dan habitat administratif teresolusi (`variety_id:habitat_id`), bukan varietas semata. Resolusi **habitat administratif** diturunkan dari hierarki wilayah administratif desa (`province`, `regency`, `district`, `village`) secara deterministik tanpa terpengaruh elevasi atau pH tanah.
- **Siklus Hidup Staging & Commit Transaksional**: Perubahan diproses melalui siklus hidup **staging** (`POST /runs/v2/stage`) dan diakhiri dengan **commit** transaksional all-or-nothing (`POST /runs/v2/{id}/commit`) setelah seluruh item review terselesaikan.
- **Migrasi Data Legacy & Kebijakan Retensi**: Migrasi dari skema relasional lama diatur melalui panduan operasional di [`docs/KMS_JSONB_MIGRATION.md`](docs/KMS_JSONB_MIGRATION.md). Data historis tanpa metadata habitat administratif dialihkan ke antrean **karantina** (*quarantine*). Tabel historis legacy dilindungi oleh kebijakan **retensi** transisi minimal 30 hari tanpa perintah purge otomatis di kode produk.
- **Status Aktivasi Konfigurasi**: Fitur penyimpanan dokumen JSONB dikendalikan oleh flag konfigurasi `kms_enabled` (atau variabel lingkungan `CABAI_KMS_ENABLED`). Secara default di lingkungan produksi, flag ini bernilai `false` (**nonaktif** / disabled) hingga seluruh gerbang pengujian formal (Gate 4) disetujui, memastikan kapabilitas yang telah teruji tidak diklaim aktif di produksi secara prematur.

## Siklus Hidup Dokumen Pengetahuan, Migrasi & Integritas (KMS V2)

KMS mengelola persistensi, proteksi kurasi manusia, dan integritas skema sebagai berikut:
- **Urutan Migrasi Skema DDL**:
  1. `0001` (`schema.sql`): Skema relasional dasar `kms` (`acquisition_runs`, `source_artifacts`, media, dan tabel operasional).
  2. `0002` (`schema_0002_jsonb.sql`): Kolom dokumen `JSONB` pada `kms.knowledge_documents` beserta indeks GIN dan metadata identitas.
  3. `0003` (`schema_0003_attribute_changes.sql`): Tabel ledger append-only `kms.document_attribute_changes` dengan trigger proteksi mutasi `reject_mutation`.
  4. `0004` (`schema_0004_image_candidates.sql`): Tabel antrean kandidat citra varietas baru `kms.image_candidates` dan indeks penolakan `kms.discarded_images`.
  5. `0005` (`schema_0005_app_grants.sql`): Izin akses aditif hak minimal role aplikasi `cabai_app` (`DELETE` pada `knowledge_documents` dan `UPDATE` pada `discarded_images`).
  6. `0006` (`schema_0006_attribute_catalog_ext.sql`): Katalog atribut persisten append-only (`kms.attribute_catalog_ext`, `kms.attribute_alias_ext`, `kms.attribute_rejections`) untuk atribut baru yang disetujui kurator pada lapisan dokumen KMS.
  7. `0007` (`schema_0007_schema_rows_ext.sql`): Baris kanonik hasil akuisisi (`kms.schema_rows_ext`, hanya status dan alias yang dapat berubah, dijaga trigger), alias penggabungan (`kms.schema_aliases_ext`), dan jejak peristiwa (`kms.schema_row_events`).
  Penerapan migrasi berjalan sekuensial transaksional via `src/storage/migrate.py` yang memverifikasi sha256 checksum setiap berkas DDL terhadap rekaman di `kms.schema_migrations`.
- **Perlindungan Nilai Human Review (Keputusan D2)**:
  Nilai tersimpan dengan `resolution = "HUMAN_REVIEW"` merupakan nilai hasil validasi kurator manusia dan berstatus dilindungi (`EXISTING_HUMAN_PROTECTED`). Penimpaan otomatis oleh `AUTO_ACCEPT` dilarang secara ketat. Upaya penimpaan otomatis akan dialihkan ke antrean review kurator dengan kategori `OVERWRITE_BLOCKED` atau `UNIT_MISMATCH`.
- **Antrean Review & Resolusi**:
  Kurator menyelesaikan review melalui tiga aksi terarah:
  - `KEEP_EXISTING`: Mempertahankan nilai lama yang dilindungi.
  - `APPLY_INCOMING`: Menerapkan nilai baru yang masuk (wajib disertai alasan kurasi minimal 10 karakter).
  - `REVISE`: Mengoreksi nilai dan satuan atribut (wajib alasan kurasi minimal 10 karakter, konfirmasi nilai serta satuan yang kompatibel).
  Pada kategori `UNIT_MISMATCH`, tombol langsung "Terapkan Baru" ditiadakan demi mencegah bug salah satuan (misal "85 kg" tertulis sebagai "85 cm").
- **Antrean Kandidat Citra Varietas Baru & Penanda habitat_unknown (Ronde 3, D10–D13)**:
  Citra yang diidentifikasi model visi sebagai varietas baru masuk ke status `CANDIDATE`. Kurator meninjau item per item melalui endpoint `/candidates` dan antarmuka Streamlit. Aksi `PROMOTE` diizinkan tanpa habitat administratif definitif menggunakan penanda `habitat_unknown` (D11), yang disajikan pada antrean "Dokumen Perlu Habitat" untuk direkonsiliasi kemudian.
- **Kontrak API Resolusi Review**:
  Endpoint `POST /runs/v2/{run_id}/reviews/{item_id}/resolve` menerima payload datar maupun payload bersarang dengan tepat satu kunci `{"decision": {...}}` yang secara otomatis dibuka via `_unwrap_decision` dan divalidasi mewajibkan `action` atau `status`.
- **Endpoint Health & Readiness**:
  - `/livez` dan `/healthz`: Endpoint publik tanpa autentikasi (mengembalikan 200 `{"status": "alive"}`).
  - `/readyz`: Endpoint kesiapan operasional terotentikasi bearer token (`Depends(authenticate)`). Memverifikasi koneksi database, eksistensi tabel wajib, dan kecocokan checksum migrasi `0001`, `0002`, `0003`, `0004`, `0005`. Respons 503 disanitasi penuh tanpa membocorkan pesan error mentah atau informasi rahasia server.
  - `/varieties`: Endpoint daftar varietas unik terdaftar dari seluruh dokumen KMS.

## Peta dokumentasi

| Dokumen | Isi |
|---|---|
| [Tech stack dan alur fitur](docs/TECH_STACK_AND_FLOWS.md) | Peta end-to-end setiap fitur, logika keputusan, komponen deterministik, embedding, serta LLM/model vision yang dipakai pada setiap step |
| [Panduan lengkap proyek](docs/PROJECT_GUIDE.md) | Status implementasi, arsitektur, struktur file, kontrak data, alur, konfigurasi, penggunaan, testing, keterbatasan, dan pemeliharaan |
| [Klasifikasi Citra & Antrean Kandidat](docs/IMAGE_CLASSIFICATION.md) | Alur fusi tiga sinyal, antrean kandidat varietas baru (CANDIDATE), dokumen habitat_unknown, dan harness evaluasi visi |
| [Panduan migrasi dokumen JSONB](docs/KMS_JSONB_MIGRATION.md) | Panduan operasional migrasi data legacy ke dokumen JSONB, akuntansi rekonsiliasi, karantina data tanpa habitat, dan kebijakan retensi 30 hari |
| [Runbook demo](docs/DEMO_RUNBOOK.md) | Checklist persiapan, alur demo langsung, dan fallback kegagalan |
| [Penyiapan Google Drive](docs/DRIVE_SETUP.md) | Langkah service account dan akses folder |
| [Keputusan desain](docs/DESIGN_DECISIONS.md) | Keputusan dan alasan; dibedakan dari implementasi yang sudah tersedia |
| [Skor dan metrik evaluasi](docs/SKOR%20METRIKS%20EVALUASI.md) | Ringkasan semua hasil evaluasi terbaru (sesuai draf paper v28) |
| [Panduan eksperimen](docs/PANDUAN_EKSPERIMEN_LENGKAP.md) | Data, gold, metrik, cara menjalankan dan menghitung ulang setiap eksperimen |
| [Data evaluasi](data_evaluasi/README_DATA_EVALUASI.md) | Workbook input, gold anotasi, dan indeks hasil eksperimen |
| [Profiling data](docs/PROFILING.md) | Catatan historis bentuk template dan contoh input |
| [Konvensi kontribusi](CLAUDE.md) | Ringkasan aturan proyek untuk kontributor/asisten |

Jangan hapus template, sampel, label review, atau kredensial hanya karena tidak diimpor langsung oleh Python. File tersebut merupakan aset atau konfigurasi proyek.

## Skema Kanonik Dinamis (opsional, mati secara bawaan)

Saklar lingkungan `KMS_DYNAMIC_SCHEMA=true` mengaktifkan akuisisi atribut: atribut sumber yang tidak menemukan padanan pada 60 baris kanonik template dinilai satu kali per run oleh model teks
(karakter tanaman atau bukan, domain, label ringkas, kelompok sinonim, sama dengan baris yang ada atau tidak). Tiap kelompok sinonim menjadi paling banyak satu baris kanonik tambahan (`r_61` dan seterusnya, id mengikuti nomor urut tersimpan)
melalui endpoint idempoten `POST /attributes/schema-rows`; label atau alias yang sudah dikenal tidak pernah dibuat ulang. Baris baru berstatus `provisional`, ikut ke keluaran Excel di bawah 60 baris template, dan dapat disetujui, digabung (menjadi alias), atau dibuang
oleh kurator lewat panel di halaman KMS. Dengan saklar mati, keluaran sistem identik dengan versi tanpa fitur ini. Rancangan: `docs/RANCANGAN_KANONIK_DINAMIS.md`. Evaluasi terbaru (satu lintasan R02 → N07 → N08 → N09 → P01 dari database kosong, 17 Nov 2026): 72 baris baru, 56 dari 70 yang dinilai lolos cek manual, F1 template P01 turun 0,926 → 0,897; rincian di `docs/SKOR METRIKS EVALUASI.md` bagian 6.10.
