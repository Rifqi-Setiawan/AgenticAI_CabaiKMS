# Panduan Lengkap CABAI-KMS Akuisisi

**Diperbarui 10 Desember 2026.** Dokumen ini menjelaskan apa yang tersedia pada kode saat ini. Nama model dan nilai default di sini adalah konfigurasi kode, bukan jaminan ketersediaan layanan eksternal. Hasil evaluasi terbaru ada di [SKOR METRIKS EVALUASI.md](SKOR%20METRIKS%20EVALUASI.md). Ringkasan per fitur tersedia di [TECH_STACK_AND_FLOWS.md](TECH_STACK_AND_FLOWS.md).

## Daftar isi

1. [Tujuan dan cakupan](#1-tujuan-dan-cakupan)
2. [Status implementasi](#2-status-implementasi)
3. [Arsitektur dan alur eksekusi](#3-arsitektur-dan-alur-eksekusi)
4. [Struktur repositori](#4-struktur-repositori)
5. [Input dan skema kanonik](#5-input-dan-skema-kanonik)
6. [Kontrak data dan hasil](#6-kontrak-data-dan-hasil)
7. [Instalasi dan konfigurasi](#7-instalasi-dan-konfigurasi)
8. [Penggunaan UI dan API Python](#8-penggunaan-ui-dan-api-python)
9. [Review dan evaluasi](#9-review-dan-evaluasi)
10. [Reliability dan checkpoint](#10-reliability-dan-checkpoint)
11. [Pengujian dan troubleshooting](#11-pengujian-dan-troubleshooting)
12. [Keterbatasan dan pekerjaan lanjutan](#12-keterbatasan-dan-pekerjaan-lanjutan)
13. [Pemeliharaan, keamanan, dan pembersihan](#13-pemeliharaan-keamanan-dan-pembersihan)

## 1. Tujuan dan cakupan

Data lapangan cabai dapat menggunakan nama atribut berbeda, susunan spreadsheet berbeda, nilai rentang/desimal tidak konsisten, serta foto tanaman tanpa pengelompokan bagian tanaman. Proyek ini membantu menyelaraskan data tersebut ke template kanonik untuk CABAI-KMS.

Masukan utama adalah workbook Excel; foto dari satu folder Google Drive bersifat opsional. Keluaran UI adalah workbook `hasil_akuisisi.xlsx`, tabel pemetaan, hasil klasifikasi citra, status agen, dan log proses.

Ini adalah **prototipe penelitian**, bukan sistem produksi, API backend, atau platform pengelolaan knowledge base lengkap. Normalisasi nilai saat ini menggunakan aturan Python; LLM melakukan pemetaan semantik atribut dan LVM melakukan interpretasi citra.

## 2. Status implementasi

| Komponen | Kondisi pada kode |
|---|---|
| Skema kanonik dan domain | Aktif; dibaca dari Excel dan YAML, jumlah baris dinamis |
| Parsing spreadsheet | Aktif untuk dua bentuk `.xlsx` dengan batasan struktur pada §5 |
| Workbook Structure Profiler | Deterministik, faktual, dan sparse-safe; dipakai oleh `source-ir-gated` atau shadow eksplisit, bukan backend `legacy` biasa |
| Structure Understanding Agent | Dipakai oleh `source-ir-gated` atau shadow eksplisit; evidence ringkas, output Pydantic, dan retry evidence terarah yang dibatasi |
| Structure Verifier | Deterministik dan wajib lulus sebelum struktur boleh menjadi Source IR |
| Source ingestion | `legacy` tetap default; `legacy + shadow` hanya observasi; `source-ir-gated` dapat menjadi input produksi hanya setelah parity `MATCH` |
| Anchor varietas | Aktif, embedding header, ambang similarity `0.7` |
| Exact-name resolution | Label/alias eksplisit yang unik diselesaikan sebelum retrieval; konflik nama bersifat `AMBIGUOUS` dan jatuh ke jalur semantik |
| Retrieval | Chroma HNSW cosine tetap default; exact exhaustive cosine tersedia sebagai opt-in; diinisialisasi lazy; default top-k `8`; profil lengkap digabung dengan header-only fallback `k=10` |
| Reranking | Aktif melalui gateway OpenAI-compatible (9Router atau Gater, setara; D30) dengan model teks `gemini-3.8-flash` (penalaran medium); output Instructor/Pydantic; legacy Groq → Ollama hanya rollback eksplisit |
| Mapping Verifier | Phase 7C1 aktif; deterministik, tanpa LLM, mengumpulkan evidence dan memblokir hanya pelanggaran hard invariant |
| Normalisasi | Aktif, deterministik; bukan ekstraksi/penalaran bebas oleh LLM |
| Google Drive | Aktif, service account read-only, daftar foto anak langsung folder |
| Vision | Aktif melalui gateway yang sama dengan `gemini-3.8-flash`; mode `two_stage` (D24): model tidak menerima nama file, nama file dicocokkan ke registri oleh kode lalu dibandingkan di fusi; single-voter tervalidasi; consensus hanya tersedia pada API Python dalam mode legacy |
| Penulisan Excel | Aktif, varietas dari input, URL citra untuk hasil `KNOWN` |
| Retry dan validasi ulang | Dipakai runner UI melalui reliability wrappers |
| Rate limiter | Terintegrasi opsional pada runner UI; limiter teks dan vision terpisah per run |
| Manual review | Alur run aktif tersedia di halaman Hasil: approve/revise/NO_MATCH dan replay deterministik ke output terkoreksi |
| LangGraph | Koordinator runtime nyata dengan checkpoint/resume SQLite per `run_id` |
| UI | Tiga halaman Streamlit: preflight/input `.xlsx`, status Progres, serta ringkasan/inspektor/review/download pada Hasil |
| Evaluasi | Harness ekspor untuk review manual; belum ada perhitungan Macro-F1 |

**Implikasi:** status “selesai” menunjukkan eksekusi selesai, bukan seluruh data sudah benar atau telah disetujui manusia. Baca detail pemetaan dan log sebelum menggunakan hasil untuk penelitian.

### Status Phase 4–6: pemahaman struktur dan migrasi tergate

Alur baru `WorkbookProfile -> StructureProposal -> VerifiedStructure -> SourceIR`
telah tersedia untuk pengujian independen. Profiler hanya mencatat observasi fisik.
Agent menerima view evidence yang dibatasi, bukan dump seluruh profil, dan dapat
meminta maksimal dua putaran range kecil yang divalidasi. Evidence terarah bersifat
kumulatif, memakai anggaran global 1.500 posisi sel, dan permintaan range normalisasi
yang sama tidak boleh diulang. Proposal model berstatus
`RESOLVED` tetap tidak dipercaya sampai verifier geometrik deterministik lulus.
`AMBIGUOUS` dan `UNSUPPORTED` adalah hasil abstain yang sah dan tidak menghasilkan
Source IR.

Source IR mempertahankan koordinat header dan nilai, termasuk posisi kosong, tanpa
normalisasi atau schema matching. Node LangGraph `source_ingestion` memanggil
`prepare_gated_runtime_source()` ketika backend `source-ir-gated` dipilih. Pada backend
`legacy`, profiler/agent/verifier/Source IR tidak berjalan kecuali shadow diaktifkan
dengan `enable_structure_shadow=True`; hasil shadow tidak pernah mengganti keluaran
legacy. Pada backend `source-ir-gated`, seluruh jalur tersebut dipakai dan Source IR
menjadi input downstream hanya setelah parity tepat `MATCH`. Karena gate masih
membutuhkan referensi legacy yang sukses dan setara, ini belum memperluas cakupan
format produksi di luar kemampuan parser legacy.
Pada setiap `SourceValueIR`, `coordinate` adalah posisi logis dalam geometri tabel,
sedangkan `source_coordinate` adalah sel fisik yang menyimpan nilai atau anchor
kiri-atas merge. Posisi kosong memiliki `source_coordinate = None`.

### Jalur produksi dan shadow

Jalur produksi adalah `parser -> anchor/entity -> exact-name resolution`, lalu match
unik langsung menuju acceptance sedangkan no-match/ambiguity melalui
`retrieval -> reranking -> acceptance`; setelah itu keduanya memakai normalization dan
canonical output yang sama. Bila flag shadow diaktifkan, satu
jalur observasi terisolasi menjalankan `WorkbookProfile -> Structure Understanding ->
Verifier -> Source IR -> compatibility adapter -> parity report`. Status `MATCH`
hanya berarti keluaran logisnya setara dengan parser legacy, bukan bukti bahwa keduanya
benar terhadap ground truth. Status berbeda, abstain, atau gagal hanya dicatat dan
tidak mengubah hasil produksi.

### Tiga status backend ingestion

1. `legacy` adalah backend produksi default. Tidak ada profiling struktur, parity,
   atau biaya model struktur kecuali shadow diminta terpisah.
2. `legacy + shadow` diaktifkan dengan `enable_structure_shadow=True`. Parser legacy
   tetap menjadi sumber produksi; jalur baru hanya menghasilkan laporan.
3. `source-ir-gated` adalah opt-in eksplisit melalui `source_backend`. Pipeline
   menyiapkan referensi legacy, membangun satu kandidat Source IR, dan mempromosikan
   kandidat itu hanya bila laporan parity tepat `MATCH`. `DIFFERENT`, abstain,
   kegagalan verifier/model, serta legacy-fail/new-success berhenti sebelum indexing
   dan tidak menghasilkan output kanonik. Flag shadow yang redundan memakai laporan
   gate yang sama dan tidak menjalankan agen struktur dua kali.

Setelah promosi, pipeline memakai atribut runtime Source IR pada loop schema matching
yang sama. Selain nama atribut, konteks, contoh nilai, dan tipe heuristik lama, profil
Source IR dapat membawa hierarki header terverifikasi dan tipe nilai sumber ke query
retrieval/reranking. ID atribut dan koordinat fisik tidak di-embed. Provenance write
yang benar-benar diakui builder menyimpan
`source_cells` sebagai sel fisik nilai dan `source_header_cells` sebagai sel fisik
identitas header; backend legacy tetap memakai daftar koordinat kosong.

Bytes XLSX sengaja diserialisasi deterministik untuk reproduksibilitas pengujian.
Timestamp ZIP dan metadata `modified` dinormalisasi, sehingga metadata tersebut bukan
waktu ekspor aktual.

## 3. Arsitektur dan alur eksekusi

Lima lapisan utama adalah data/skema, ingestion, agen, orkestrasi/reliability, serta UI/evaluasi. `src/llm/` menyediakan akses provider lintas agen.

Untuk matriks setiap flow/fitur beserta tech stack, logika, dan model yang dipakai, lihat [Tech Stack dan Alur Fitur](TECH_STACK_AND_FLOWS.md).

```text
run_pipeline_ui(Input .xlsx)
  -> LangGraph source_ingestion
       -> parser legacy, atau Source IR terverifikasi untuk source-ir-gated
  -> schema_matching_tabular
       -> exact/retrieval/rerank -> verifier -> selective acceptance
       -> normalisasi -> provenance -> workbook tabular
  -> [opsional] drive_crawler -> metadata citra Drive
  -> [opsional] vision_classification -> URL foto pada sel Gambar
  -> finalization
  -> PipelineRunResult

LangGraph mengoordinasikan pemrosesan nyata dan menulis checkpoint SQLite
setelah setiap node selesai.
```

### Jalur aplikasi nyata

Fungsi `run_pipeline_ui()` di `src/ui/pipeline_runner.py` menjalankan LangGraph secara sinkron:

1. Membaca worksheet pilihan; UI menampilkan selector untuk workbook multi-sheet dan menggunakan sheet pertama sebagai default.
2. Pada format row-oriented, mendeteksi kolom varietas dari embedding teks header saja. Pada transposed, memakai nama kolom setelah `Karakter`.
3. Memuat `CanonicalSchema`; indeks retrieval baru dibuat secara lazy bila ada atribut yang tidak selesai melalui exact-name.
4. Untuk setiap atribut non-anchor, mencoba label/alias exact. Atribut unresolved mengambil kandidat dari profil lengkap dan, bila memiliki contoh nilai, query header-only `k=10`; kandidat digabung memakai distance terbaik dan diurutkan sebelum `safe_rerank()`.
5. Mapping melewati gerbang acceptance deterministik. Hanya `AUTO_ACCEPT` yang boleh dinormalisasi dan ditulis; `REVIEW` dan `NO_WRITE` tidak boleh mengubah workbook kanonik. Mapping `NULL`, target tidak valid, dan kegagalan lain berhenti sebagai `NO_WRITE`.
6. Menggabungkan nilai per varietas dengan pemisah `; `, lalu membangun workbook dari template. Sel referensi varietas lama dibersihkan pada salinan yang berada di memori, bukan file template asli.
7. Jika URL/ID Drive diberikan, node `drive_crawler` mengambil metadata foto lalu membatasi hasil ke maksimal lima gambar secara default. Pembatasan dilakukan setelah listing, bukan membatasi jumlah metadata yang diminta dari Drive.
8. Node `vision_classification` membaca deskripsi varietas template sekali melalui `VisionSession`, mengunduh foto, dan memanggil `safe_classify_image()`.
9. Menulis URL Drive hanya jika status `KNOWN`, varietas ada di kolom output, dan baris bagian tanaman ditemukan. Tidak ada threshold confidence numerik tambahan di penulis sel.
10. Node finalization mengembalikan kontrak hasil UI dari state graph yang sama; tidak ada eksekusi pipeline kedua.

### Jalur evaluasi manual

`eval/review_schema_matching.py` memakai parser, anchor, retrieval, reranker, dan normalizer yang sama, tetapi tanpa wrapper reliability UI, tanpa foto, dan tanpa workbook kanonik akhir. Hasilnya tabel pemetaan untuk dinilai manusia, bukan laporan metrik otomatis.

## 4. Struktur repositori

```text
project/
├── README.md                    Pintu masuk dan cara cepat menjalankan
├── CLAUDE.md                    Ringkasan konvensi kontribusi
├── requirements.txt             Dependensi runtime dan pytest (belum dipin)
├── pyproject.toml               Konfigurasi pytest; bukan manifest paket lengkap
├── .env.example                Contoh konfigurasi tanpa rahasia
├── .gitignore
├── docs/                       Panduan aktif, keputusan, profiling, dan runbook
├── data/
│   ├── canonical/              template_kanonik.xlsx, input utama
│   ├── samples/                Tiga workbook contoh nyata/sintetis
│   ├── gold/                   Dua workbook review historis, dipertahankan
│   ├── review/                 Queue JSONL lokal, dibuat saat diperlukan
│   ├── .chroma/                Indeks embedding lokal
│   └── .checkpoints/           SQLite checkpoint runtime LangGraph
├── data_input_dummy/           Fixture input efektif D01–D04 dan fixture historis T01–T08
├── src/
│   ├── schema/                 Skema, domain, alias, kontrak, shared state
│   ├── agents/
│   │   ├── schema_matching/    Parsing sampai review/normalisasi
│   │   ├── drive_crawler.py
│   │   ├── vision_classification.py
│   │   └── tabular_update.py
│   ├── llm/                    Provider teks dan vision
│   ├── orchestrator/           Graf runtime nyata dan checkpoint/resume
│   ├── reliability/            Retry, rate limiter, verifier, wrappers
│   └── ui/                     Aplikasi, runner, output builder, state
│       └── pages/              2_Progress.py dan 3_Hasil.py
├── eval/review_schema_matching.py
└── tests/                      Tes modul dan halaman Streamlit
```

`.venv/`, `.env`, dan `credentials.json` dapat tersedia secara lokal; bukan bagian source yang perlu dibagikan. File `__init__.py` kosong merupakan penanda paket dan tetap dipertahankan.

### Tanggung jawab modul

| Modul | Tanggung jawab |
|---|---|
| `schema/canonical.py` | Memuat label/contoh, lookup domain/alias, membuat ID dan hash template |
| `schema/contracts.py` | Validasi `SchemaMapping`, `VisionResult`, `ImageMetadata` |
| `schema/state.py` | `GlobalState`, struktur state graf |
| `schema/row_domains.yaml` | Domain berdasarkan label, bukan prediksi LLM |
| `schema/row_aliases.yaml` | Alias opsional untuk representasi retrieval; bukan file tidak terpakai |
| `agents/schema_matching/source_parsing.py` | Dua parser dan `ParsedAttribute`, menjaga posisi nilai terhadap varietas |
| `ingestion/workbook_profiler.py` | Profil struktur fisik workbook secara deterministik dan standalone |
| `agents/schema_matching/anchor.py` | Deteksi kolom identitas varietas |
| `agents/schema_matching/indexing.py` | Model embedding, persistent client, koleksi, reindex |
| `agents/schema_matching/retrieval.py` | Profil atribut, deteksi tipe heuristik, top-k kandidat |
| `agents/schema_matching/reranking.py` | Prompt pemilihan kandidat/NULL, pemanggilan provider terstruktur |
| `agents/schema_matching/normalize.py` | Pembersihan notasi dan pencocokan vocabulary konservatif |
| `agents/schema_matching/review_queue.py` | Event log enqueue/approve/revise serta patch error trace |
| `agents/drive_crawler.py` | Autentikasi service account, normalisasi folder ID, pagination dan filter MIME |
| `agents/vision_classification.py` | Deskripsi varietas, klasifikasi visual buta nama file (D24), sinyal nama file deterministik, download citra |
| `agents/tabular_update.py` | Penulisan URL citra tanpa menambah kolom varietas |
| `llm/providers.py`, `llm/vision_providers.py` | Klien provider melalui instructor dan penanganan fallback |
| `reliability/retry.py`, `rate_limit.py` | Backoff dan pembatas permintaan opsional |
| `reliability/verifier.py`, `wrappers.py` | Validasi ulang, pemanggilan aman, pencatatan error |
| `orchestrator/graph.py` | Graf runtime, routing Drive/vision, resource context, dan resume checkpoint |
| `ui/app.py` | Preflight `.xlsx`, pilihan worksheet, readiness, parameter pengguna, file sementara, satu pemanggilan pipeline |
| `ui/demo_support.py` | Helper deterministik untuk preflight, ringkasan, status tahap, pesan aman, dan nama unduhan |
| `ui/pipeline_runner.py` | Integrasi agen nyata yang dipakai UI |
| `ui/output_builder.py` | Pengelompokan nilai, konstruksi workbook, tabel preview |
| `ui/state.py` | Akses session state untuk hasil, log, input terakhir, status berjalan |
| `ui/pages/2_Progress.py` | Status SUCCESS/SKIPPED/WARNING/FAILED per tahap, error trace, log run |
| `ui/pages/3_Hasil.py` | Ringkasan run, selective mapping, review, vision, download, dan Advanced/Debug |

## 5. Input dan skema kanonik

### Template

`data/canonical/template_kanonik.xlsx` menggunakan `Sheet1`, dengan header pada baris pertama: `Nomor`, `Karakter`, lalu kolom varietas referensi. Berdasarkan snapshot profiling, template memiliki 60 karakter, enam domain, dan sepuluh varietas referensi. Angka ini bukan konstanta yang boleh di-hardcode.

- Loader mengambil baris dengan `Nomor` dan label karakter tidak kosong.
- `CanonicalRow.id` (`r_1 ... r_N`) mengikuti posisi pemuatan dan dapat berubah jika template diurutkan ulang.
- `CanonicalRow.canonical_key` berasal dari `src/schema/row_keys.yaml`; ini adalah identitas semantik stabil yang tidak bergantung pada posisi baris. `CanonicalRow.label` tetap menjadi teks tampilan dan pencocokan yang dapat dibaca manusia.
- `schema_version` (`cabai-kms-canonical-v1`) menyatakan versi spesifikasi identitas kanonik, sedangkan `template_hash` adalah fingerprint tepat dari urutan/label template yang sedang dimuat. Reordering mengubah hash dan `r_N`, tetapi tidak mengubah canonical key.
- Domain dan alias dihubungkan melalui teks label yang di-trim. Nama sumber yang sama persis dengan label/alias terkurasi dipetakan secara deterministik tanpa bergantung pada recall embedding atau keputusan LLM; contohnya `Seeds per mature fruit` → `jumlah biji/buah masak`.
- Domain saat ini: `vegetatif`, `daun`, `bunga`, `buah`, `biji`, `lokasi`.
- Label `Lokasi` menampung informasi lokasi; `Gambar Daun/Batang/Buah/Bunga` untuk URL citra. Domain `Gambar Batang` adalah `vegetatif`.
- Varietas referensi digunakan untuk contoh nilai dan pengetahuan vision, bukan otomatis menjadi kolom output.
- Loader, output builder, dan penulis sel belum sepenuhnya bebas asumsi tata letak: pertahankan `Sheet1`, kolom A/B, dan baris karakter berurutan tanpa celah untuk output yang konsisten.

### Format row-oriented

Contoh: `data/samples/data_input.xlsx` dan `data_input_sintetis_1.xlsx`.

- Header satu baris: baris 1 berisi nama kolom (`Variety`, `Growth habit`, dan sebagainya); data mulai baris 2. Observasi pertama tetap disertakan.
- Header dua baris: baris 1 berisi kelompok/atribut mandiri, baris 2 berisi subheader. Bila subheader kosong, parser memakai header mandiri dari baris 1; data mulai baris 3.
- Mode otomatis mengenali header bertingkat melalui merged cells pada dua baris pertama. Header lengkap tanpa merge dianggap satu baris. Pilih **Jumlah baris header → 2 baris** untuk struktur bertingkat tanpa merge; pilihan 1/2 baris juga tersedia sebagai override.
- Header kosong, nama atribut duplikat dalam kelompok yang sama, atau struktur sparse yang ambigu ditolak dengan pesan pemeriksaan input. Subheader yang sama pada kelompok berbeda diperbolehkan dan ditampilkan sebagai nama berkualifikasi, misalnya `Young Fruit / Fruit Length` dan `Mature Fruit / Fruit Length`; nama leaf dan parent tetap dikirim terpisah ke retrieval/LLM. Deteksi otomatis belum merupakan parser universal untuk seluruh variasi workbook.
- Kolom identitas varietas dapat berpindah posisi; anchor detector memilihnya dari nama header. Referensi embedding mencakup `Variety` dalam bahasa Inggris. Jika kolom varietas tidak ditemukan, tidak memiliki nilai, atau observasi berisi data tetapi varietasnya kosong, runner berhenti sebelum indexing/LLM agar data tidak hilang diam-diam.
- Data beberapa observasi dengan nama varietas sama digabung; bukan dihitung rata-ratanya.
- Baris yang seluruh selnya kosong dipertahankan sebagai posisi kosong lalu diabaikan saat kontribusi dikelompokkan. Baris kosong berurutan aman. Sebaliknya, baris yang kolom varietasnya kosong tetapi kolom lain berisi data ditolak agar nilai tidak dikaitkan ke varietas yang salah.

Contoh nyata `data_input.xlsx` berisi lokasi, koordinat, fisiologi, tanah, dan mikroklimat. Banyak atribut tersebut tidak memiliki padanan karakter morfologi di template; hasil `NULL` tidak otomatis berarti bug. Sampel sintetis merupakan bahan pengujian, bukan bukti akurasi pada data lapangan.

### Format transposed

Contoh: `data/samples/sample_transposed_sintetis.xlsx`.

- Parser mencari baris yang sel pertamanya sama persis dengan `Karakter` setelah trim.
- Sel berikutnya adalah nama varietas; atribut dan nilainya berada pada baris-baris setelah header.
- Baris setelah header yang tidak memiliki label atribut pada kolom pertama dilewati, termasuk satu atau beberapa baris kosong.
- Boleh ada judul sebelum header. Jangan sisipkan kolom varietas kosong di tengah header karena parser memadatkan nama tetapi mengambil nilai berdasarkan posisi.
- Template kanonik dengan `Nomor` di kolom pertama **tidak langsung cocok** sebagai input parser transposed ini.

Format dipilih pengguna; aplikasi tidak otomatis menentukan orientasi. Semua parser saat ini memakai `openpyxl`, bukan parser CSV. Formula dibaca sebagai nilai tersimpan (`data_only=True`), sehingga workbook perlu sudah memiliki hasil kalkulasi dari aplikasi spreadsheet.

### Data input dummy

Folder `data_input_dummy/` menyimpan fixture yang sengaja menggabungkan beberapa kondisi agar satu file menguji lebih dari satu cabang:

| File | Fokus pengujian |
|---|---|
| `D01_transposed_indonesia_mixed.xlsx` | Format transposed berbahasa Indonesia, nama atribut campuran, nilai noisy/missing, dan baris kosong |
| `D02_row_flat_english_semantic.xlsx` | Satu-satunya fixture utama berbahasa Inggris; istilah sumber sengaja berbeda dari label kanonik tetapi bermakna setara, serta memuat baris kosong |
| `D03_row_multilevel_indonesia.xlsx` | Row-oriented dengan header bertingkat berbahasa Indonesia dan konteks parent/leaf |
| `D04_varietas_kosong_invalid.xlsx` | Negative test: baris memiliki nilai atribut tetapi identitas varietas kosong, sehingga ingestion harus berhenti |

File D01–D03 menguji keberhasilan alur dan D04 menguji fail-fast. Status exact/retrieval, confidence, atau jumlah review tidak dijadikan angka tetap karena dapat berubah bersama alias, template, model embedding, prompt, dan model provider. Gunakan mapping table serta decision status untuk memeriksa penyebab setiap hasil.

### Deterministic Workbook Structure Profiler

`src/ingestion/workbook_profiler.py` menyediakan `profile_workbook()` dengan kontrak Pydantic berversi `workbook-structure-v1`. Profiler membuka workbook dengan ekspresi formula dipertahankan dan mencatat seluruh worksheet secara berurutan: batas dimensi openpyxl versus batas konten nyata, koordinat/nilai/tipe/style sel non-kosong, merge, baris dan kolom tersembunyi, freeze panes, statistik baris/kolom, rentang kosong, serta candidate content regions.

Profiler tidak menentukan orientasi, header, metadata, kolom varietas, atau tabel sebenarnya. `candidate_region` hanya persegi panjang konten yang dipisahkan gap baris/kolom kosong secara deterministik; kandidat tersebut bukan konfirmasi bahwa suatu area adalah tabel. `pipeline_runner` memakainya pada backend `source-ir-gated` dan ketika shadow legacy diminta; backend `legacy` tanpa shadow tidak memakainya.

Penemuan sel dilakukan secara sparse terhadap sel openpyxl yang benar-benar terinstansiasi. Akses private `_cells` sengaja diisolasi dalam satu helper karena API publik `iter_rows` akan memindai persegi panjang penuh dan tidak aman untuk dimensi yang membengkak akibat formatting; perubahan ini tidak menambahkan interpretasi semantik.

### Normalisasi

`normalize()` merapikan token kosong, desimal koma, penulisan rentang menjadi `--`, pemisah multi-nilai menjadi `; `, dan spasi. Vocabulary matching memakai kecocokan tepat tanpa membedakan kapitalisasi terhadap contoh pada baris kanonik.

Tidak ada konversi satuan otomatis, penghitungan rerata, penerjemahan warna bebas ke kode RHS, atau penyusunan koordinat `Lokasi` secara terstruktur. Nilai ambigu dapat dipertahankan dengan catatan. Untuk write `AUTO_ACCEPT`, runner mempertahankan catatan tersebut pada provenance sel dan `error_trace`; catatan informasional tidak mengubah write menjadi `REVIEW`.

**Gerbang tulis D31.** Sebelum ditulis, setiap mapping `AUTO_ACCEPT` dicek satuannya (`unit_check.py`, kamus `src/schema/unit_dimensions.yaml`): satuan header/nilai yang berdimensi lain, satuan berbeda pada dimensi sama (mm ke baris cm), header yang bertentangan dengan labelnya, atau nilai jauh di luar rentang contoh baris menjadi `REVIEW` dengan kode di `acceptance_reason`. Tidak ada konversi otomatis. Nilai ke baris akuisisi yang belum disetujui kurator juga menjadi `REVIEW` dan ditulis lewat replay setelah disetujui (D31).

## 6. Kontrak data dan hasil

| Struktur | Field penting dan arti |
|---|---|
| `ParsedAttribute` | `attribute_name`, `structural_context`, `row_values`; `sample_values` menyaring nilai `None` |
| `RuntimeSourceAttribute` | Bentuk backend-neutral; Source IR menambahkan `header_path`, tipe nilai terdeteksi, ID atribut, serta koordinat logis/fisik yang tervalidasi alignment-nya; legacy membiarkan evidence tambahan kosong |
| `SourceAttributeProfile` | Query semantik lama tetap identik untuk legacy; Source IR dapat menambahkan hierarki header dan tipe sumber terverifikasi, sementara ID/koordinat hanya untuk traceability |
| `SchemaMapping` | Atribut/konteks/format sumber, `target_canonical_row`, confidence `[0,1]`, reasoning, `normalization_required` |
| `SchemaMapping.target_domain` | Field turunan dari target row; `None` jika target `NULL` |
| `ImageMetadata` | `file_id`, `filename`, `mime_type`, `size`, `created_time`; tidak ada path hierarki |
| `VisionResult` | `classification_status` (`KNOWN/OTHER/UNCERTAIN`), `matched_variety`, `identified_part` (`DAUN/BATANG/BUAH/BUNGA`), confidence, bukti visual |
| `MappingVerificationResult` | Evidence verifier berversi: metode, target, exact-name status, hard issues/warnings, confidence observasional, dan retrieval rank/distance/margin bila berlaku |
| `CellProvenanceRecord` | Run dan fingerprint sumber, atribut/konteks, varietas, sel nilai/header sumber bila tersedia, referensi kanonik posisi+stabil, nilai mentah+normal, metode mapping, verifier status/hard issues, keputusan acceptance, serta versi/hash skema untuk satu penulisan sel nyata |
| `PipelineRunResult` | Data/output lama ditambah `source_backend`, `source_ir_version`, `mapping_verifications`, dan laporan opsional `structure_shadow`; Source IR lengkap tidak dimasukkan |

`SchemaMapping` memvalidasi row ID terhadap skema default yang di-cache. Setelah mengubah template dalam proses Python yang sama, panggil `clear_default_schema_cache()` atau restart aplikasi.

Workbook keluaran mempertahankan struktur template, mengisi varietas dari sumber, serta membiarkan sel tak terpetakan kosong. Beberapa nilai pada sel yang sama ditambahkan dengan `; `, bukan menimpa nilai lama. Foto disimpan sebagai URL `https://drive.google.com/file/d/<file_id>/view`, **bukan gambar tertanam**, dan aksesnya tetap tunduk pada izin Drive. Sheet tambahan template dapat tetap ikut tersalin.

Preview dibentuk dari worksheet yang sudah mengalami penulisan tabular dan vision. Unduhan memakai bytes workbook tersebut. Hasil UI disimpan dalam session state; tidak otomatis disimpan sebagai file hasil permanen pada server.

`provenance_records` saat ini hanya mencakup penulisan kanonik dari schema matching; penulisan vision belum memiliki provenance pada fase ini. Provenance sel dibuat hanya setelah penulisan kanonik non-kosong benar-benar mengubah builder. `REVIEW`, `NO_WRITE`, nilai kosong, dan penulisan duplikat/no-op tidak menghasilkan provenance. Backend `legacy` belum menyediakan koordinat sumber sehingga `source_cells` kosong. Backend `source-ir-gated` yang lulus `MATCH` mempropagasikan koordinat fisik nilai dan header Source IR ke provenance kanonik.

### Arsitektur Dokumen JSONB (KnowledgeDocument) dan Endpoint API V2

KMS mengadopsi model penyimpanan terstruktur berbasis **JSONB** (`kms.knowledge_documents`) menggunakan kontrak `KnowledgeDocument`:
- **Struktur Dokumen**: Setiap dokumen mengikat pasangan identitas varietas tanaman (`PlantIdentity`) dan habitat administratif (`HabitatIdentity`), kumpulan atribut dinamis (`attributes`), dan referensi media terverifikasi (`media_refs`).
- **Endpoint API V2**:
  - `POST /runs/v2/stage`: Melakukan *staging* `DocumentDraft` yang memuat usulan dokumen dan review item.
  - `POST /runs/v2/{id}/commit`: Melakukan *commit* transaksional all-or-nothing setelah seluruh pending review terselesaikan.
  - `POST /runs/v2/{id}/reviews/{item_id}/resolve`: Menyelesaikan item review kurasi. Menerima payload datar maupun payload dibungkus dengan satu kunci `{"decision": {...}}` (otomatis dibuka lewat `_unwrap_decision`). Wajib memuat kunci `action` atau `status`.
  - `GET /documents`: Melakukan kueri pencarian dokumen pengetahuan aktif.
  - `GET /readyz`: Pemeriksaan kesiapan operasional terotentikasi (`Depends(authenticate)`). Memverifikasi koneksi database, eksistensi 4 tabel wajib, dan validasi checksum migrasi (`0001`, `0002`, `0003`). Respons 503 tersanitasi tanpa membocorkan pesan exception mentah.
  - `GET /livez` & `GET /healthz`: Pemeriksaan liveness kontainer tanpa autentikasi (200 OK `{"status": "alive"}`).
- **Tiga Aksi Resolusi Review Foto**:
  - `ASSIGN_EXISTING`: Menautkan foto ke dokumen varietas yang sudah ada pada habitat terkait dan melepaskan status review.
  - `CREATE_NEW_DOCUMENT`: Membentuk dokumen baru untuk varietas baru yang tervalidasi tanpa mengarang taksonomi artifisial.
  - `DISCARD`: Menolak foto secara non-destruktif tanpa menghapus blob fisik di storage CAS.
- **Kategori Review Penimpaan Atribut & Resolusi (Decision D2 & Migrasi 0003)**:
  - `OVERWRITE_BLOCKED`: Terjadi bila nilai baru terhalang aturan proteksi `HUMAN_REVIEW` (`EXISTING_HUMAN_PROTECTED`), perbedaan tipe data, atau ketidakcocokan label.
  - `UNIT_MISMATCH`: Terjadi bila satuan nilai baru tidak kompatibel dengan dimensi satuan tersimpan (`UNIT_INCOMPATIBLE`).
  - Aksi Resolusi: `KEEP_EXISTING` (status rejected, mempertahankan nilai lama), `APPLY_INCOMING` (status approved, menerapkan nilai baru berstatus HUMAN_REVIEW; wajib persetujuan kurator dengan reason jika menyangkut nilai terlindungi), `REVISE` (status revised, memasukkan nilai dan satuan terkoreksi).
  - Audit Trail Perubahan: Setiap atribut yang berhasil ditimpa dicatat pada tabel append-only `kms.document_attribute_changes` via migrasi 0003. Guard commit membatalkan transaksi (`Conflict`) bila penimpaan tanpa izin dilakukan langsung.


## 7. Instalasi dan konfigurasi

### Dependensi

Proyek memakai Python dengan `pandas`, `openpyxl`, Pydantic, dotenv, YAML, LangGraph/SQLite checkpoint, ChromaDB, sentence-transformers, instructor, Groq/OpenAI-compatible clients, Google API/auth, tenacity, aiolimiter, Streamlit, dan pytest.

`requirements.txt` belum mengunci versi dan `pyproject.toml` belum mendeklarasikan rentang Python yang diuji. Jangan menganggap instalasi pada semua versi Python otomatis kompatibel. `torchvision` dicantumkan sebagai kebutuhan kompatibilitas stack embedding yang pernah digunakan. Versi pasangan yang tertulis pada komentar lama adalah catatan lingkungan terdahulu, bukan hasil verifikasi ulang audit ini. `google-genai` tidak dipakai langsung; Gemini memakai klien OpenAI-compatible. `langchain-core` dapat terpasang transitif lewat LangGraph, tetapi tidak diimpor langsung oleh kode proyek.

### PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
.\.venv\Scripts\python.exe -m streamlit run src/ui/app.py
```

Jika environment sudah tersedia, gunakan terlebih dahulu; jangan membuat ulang atau menghapusnya tanpa kebutuhan. Pemanggilan interpreter eksplisit tidak memerlukan aktivasi `Activate.ps1`. Untuk shell POSIX, interpreter environment umumnya `.venv/bin/python`, bukan `.venv/Scripts/python.exe`.

### Variabel lingkungan yang benar-benar dibaca kode

| Variabel | Kegunaan | Default/perilaku |
|---|---|---|
| `CABAI_KMS_TEXT_PROVIDER` | Pilihan provider teks | `9router`; gunakan `legacy` hanya untuk rollback eksplisit |
| `CABAI_KMS_VISION_PROVIDER` | Pilihan provider vision | `9router`; secondary consensus dinonaktifkan |
| `NINEROUTER_BASE_URL` | Endpoint gateway OpenAI-compatible | Default `https://api.gater.ai.id/v1`; 9Router setara; wajib berakhiran `/v1` |
| `NINEROUTER_API_KEY` | API key gateway | Wajib di mode `9router`; jangan commit `.env` |
| `NINEROUTER_TEXT_MODEL` | Model teks | Wajib persis `gemini-3.8-flash` |
| `NINEROUTER_VISION_MODEL` | Model vision untuk klasifikasi citra | Wajib persis `gemini-3.8-flash` |
| `NINEROUTER_TIMEOUT_SECONDS` | Timeout request gateway | `60`; wajib positif |
| `NINEROUTER_REASONING_EFFORT` | Tingkat penalaran model teks | `low`/`medium`/`high`; evaluasi `medium`; kosong = tidak dikirim (D30) |
| `GROQ_API_KEY` | Provider teks legacy utama | Hanya `legacy`; jika kosong/gagal, mencoba Ollama |
| `OLLAMA_BASE_URL` | Endpoint fallback teks dan vision | `http://localhost:11434/v1` |
| `GOOGLE_API_KEY` | Gemini vision legacy | Hanya dibutuhkan dalam mode `legacy` |
| `GEMINI_MODEL_NAME` | Nama model vision Gemini | `gemini-flash-latest`, dibaca saat import |
| `OPENROUTER_API_KEY` | Voter kedua consensus legacy | Tidak pernah dipakai dalam mode `9router` |
| `GOOGLE_DRIVE_CREDENTIALS_PATH` | JSON service account Drive | Wajib untuk akses Drive; bukan OAuth client JSON |
| `GOOGLE_DRIVE_FOLDER_ID` | Folder default bagi `list_images()` | Boleh ID/URL; UI tetap perlu input folder secara eksplisit |
| `CABAI_KMS_TEXT_RPM` | Batas attempt provider schema-matching per menit | Kosong/tidak ada: disabled; wajib angka positif bila diisi |
| `CABAI_KMS_VISION_RPM` | Batas attempt provider klasifikasi vision per menit | Kosong/tidak ada: disabled; wajib angka positif bila diisi |
| `KMS_UNIT_CHECK` | Cek satuan/rentang sebelum write `AUTO_ACCEPT` (D31) | Nyala; `0` mematikan (reproduksi hasil sebelum D31) |
| `KMS_ACQUIRED_ROWS_REQUIRE_APPROVAL` | Nilai ke baris akuisisi menunggu persetujuan kurator (D31) | Nyala; `0` = perilaku D25/D26 (ditulis langsung) |

`CHROMA_PERSIST_DIR` dari contoh konfigurasi lama **tidak dibaca kode** dan telah dihapus dari `.env.example`. Default sebenarnya adalah `data/.chroma/`, ditentukan di `indexing.py`. API indexing/retrieval menerima parameter lokasi penyimpanan; UI tidak menyediakan pengaturan lokasi tersebut.

Runner membaca konfigurasi RPM sekali per run. Limiter teks dipakai ulang untuk semua
attempt reranker dan limiter vision dipakai ulang untuk semua attempt klasifikasi;
exact-name tidak memperoleh kapasitas teks dan run tanpa folder Drive tidak memperoleh
kapasitas vision. Download berkas dari Drive tetap memakai retry tetapi tidak dihitung
sebagai request Gemini. Setiap retry provider memperoleh kapasitas lagi. Limiter yang
dibuat runner selalu ditutup setelah sukses maupun gagal, sedangkan limiter yang
diinjeksi caller tetap dimiliki caller.

Scope limiter berada pada boundary attempt provider yang terlihat oleh aplikasi.
Implementasi ini tidak mengamati atau menjamin pembatasan setiap HTTP request internal
yang mungkin dibuat oleh instructor atau SDK provider. Limiter juga process-local,
bukan kuota global lintas worker atau pengguna.

### Backend retrieval Phase 7A

`retrieval_backend="chroma"` adalah default kompatibel: canonical row disimpan pada
Chroma PersistentClient dengan HNSW approximate cosine. Opt-in
`retrieval_backend="exact"` menghitung cosine secara exhaustive terhadap seluruh
canonical row di memori dan sama sekali tidak membuka atau memperbarui Chroma.
Keduanya memakai model embedding, `CanonicalRow.serialize()`, query
`SourceAttributeProfile`, serta kontrak `RetrievalHit.distance` yang sama.

Runner lebih dahulu melakukan retrieval dengan profil lengkap: nama, konteks, maksimal
10 contoh nilai, tipe heuristik, dan evidence struktur bila tersedia. Bila profil
memiliki contoh nilai dan query utama menghasilkan `k` kandidat lengkap, runner juga
melakukan query header-only dengan `k=10`. Dua hasil digabung berdasarkan row ID,
distance terkecil dipertahankan, lalu seluruh kandidat diurutkan ascending. View kedua
meningkatkan recall ketika nilai numerik/kategorik generik menenggelamkan makna header;
reranker dan verifier tetap menentukan keputusan akhir.

Exact index menormalisasi matriks dan query secara defensif, menolak zero vector,
serta memecahkan skor sama/nyaris sama dengan `canonical_key` agar ranking
deterministik. Canonical embeddings dibangun dalam satu batch dan disimpan pada cache
process-local berdasarkan nama model dan fingerprint SHA-256 representasi. Cache
tersebut bukan persistence database; restart process akan membangunnya lagi. Exact
search menghapus approximation ANN, tetapi **tidak** menghapus error semantik model
embedding dan tidak berarti kandidat otomatis benar.

### Exact-name dan profil struktur Phase 7B

Sebelum backend vector disiapkan, leaf `attribute_name` dibandingkan secara exact
setelah whitespace dinormalisasi dan huruf di-casefold terhadap label kanonik dan
alias terkurasi. Satu pemilik nama menghasilkan metode `exact_name` dengan confidence
`1.0` dan melewati embedding, retrieval, serta LLM. Nol pemilik atau dua pemilik lebih
memakai metode percobaan `retrieve_rerank`; khusus konflik, status `AMBIGUOUS` dan
candidate canonical keys dicatat pada tabel mapping. Label tidak mengalahkan alias
milik row lain, dan urutan template tidak pernah memecahkan konflik.

Persiapan Chroma maupun exact index bersifat lazy sampai atribut pertama yang benar-
benar memerlukan retrieval. Workbook yang semua atributnya match exact tidak membuka
Chroma dan tidak memuat model embedding. `mapping_method` (`exact_name` atau
`retrieve_rerank`) dicatat pada mapping dan pada provenance hanya untuk write yang
diakui. Selective acceptance tetap menjadi satu-satunya gerbang penulisan.

### Independent Mapping Verifier Phase 7C1

Setelah proposal `SchemaMapping` dibuat, verifier deterministik yang terpisah dari LLM
memeriksa konsistensi format/atribut/konteks, exact-name target, keunikan kandidat,
dan—untuk metode `retrieve_rerank`—bahwa target benar-benar terdapat dalam top-k yang
diberikan kepada reranker. Target global yang valid tetapi berada di luar candidate
set adalah pelanggaran kontrak dan menghasilkan `NO_WRITE`.

Verifier merekam rank target, distance target, top-1/top-2, margin
`top2_distance - top1_distance`, dan gap target terhadap top-1 tanpa membulatkan nilai
internal. Belum ada threshold distance atau margin produksi: sinyal numerik menunggu
kalibrasi validation ground truth pada Phase 7C2. `verifier PASS` hanya berarti tidak
ada pelanggaran deterministik yang teramati, **bukan bukti mapping benar** dan tidak
dapat mengubah keputusan legacy `REVIEW` menjadi `AUTO_ACCEPT`. Soft verifier
`REVIEW` masih shadow-only; hanya `REJECT` karena hard invariant yang mengalahkan
acceptance lama. Dataset kalibrasi dapat dibangun melalui
`eval/mapping_verifier_dataset.py`; gold hanya dimasukkan bila diberikan eksplisit.

Runtime default memakai satu model, `gemini-3.8-flash` lewat gateway OpenAI-compatible (9Router atau Gater, setara; D30), untuk reranking, pemahaman struktur opt-in, dan klasifikasi foto. Nama model legacy yang menjadi konstanta kode adalah teks Groq `openai/gpt-oss-120b`, teks Ollama `llama3.1:8b`, voter kedua OpenRouter `qwen/qwen2.5-vl-72b-instruct`, dan fallback vision Ollama `qwen2.5-vl:7b`; vision utama legacy memakai `GEMINI_MODEL_NAME` dengan default `gemini-flash-latest`. Embedding lokal menggunakan `BAAI/bge-m3` (D22) dan bukan LLM generatif.

`.env` dimuat ketika modul provider/crawler diimpor. Restart aplikasi setelah mengganti konfigurasi. Lihat [DRIVE_SETUP.md](DRIVE_SETUP.md) untuk pengaturan akun dan akses folder.

## 8. Penggunaan UI dan API Python

### Alur pengguna

1. Jalankan Streamlit, lalu buka alamat lokal yang ditampilkan terminal.
2. Unggah `.xlsx`; preflight hanya memeriksa ekstensi, keterbacaan workbook, dan daftar worksheet tanpa memanggil provider.
3. Untuk workbook multi-sheet, pilih worksheet; lalu pilih orientasi dan opsi header yang sesuai.
4. Kosongkan folder Drive untuk uji tabular, atau isi URL/ID yang plausibel dan pilih batas 1–20 gambar (default 5).
5. Periksa **Runtime readiness**. Ini hanya status konfigurasi dan tidak mengklaim provider/Ollama dapat dijangkau.
6. Klik **Jalankan Pipeline**; log diperbarui pada halaman Input selama proses sinkron berjalan.
7. Buka **Progres** untuk status tiap tahap dan log run. Halaman ini bukan monitor worker latar belakang.
8. Buka **Hasil** untuk ringkasan, perbedaan prediksi versus accepted write, review, dan hasil citra termasuk alasan non-write.
9. Jika koreksi manusia sudah diterapkan, unduh output corrected yang direkomendasikan; output asli tetap tersedia.

Input upload disalin ke file sementara dan dihapus dalam blok `finally`. Runtime/API memiliki checkpoint resume melalui `resume_pipeline_ui()` selama sumber dan konfigurasi identik serta file sumber masih tersedia. Streamlit saat ini tidak menyediakan tombol **Resume** dan tidak otomatis melanjutkan run setelah browser atau proses dimulai ulang. Tidak ada antrean job. Saat run baru dimulai, hasil sebelumnya dibersihkan dari session state agar run gagal tidak menawarkan unduhan lama.

### Memanggil runner dari Python

Contoh berikut melakukan pemrosesan nyata dan dapat memanggil provider teks:

```python
from pathlib import Path
from src.ui.pipeline_runner import run_pipeline_ui

result = run_pipeline_ui(
    Path("data/samples/sample_transposed_sintetis.xlsx"),
    source_format="transposed",
    drive_folder_id=None,
    k=8,
    max_images=5,
    on_progress=print,
    retrieval_backend="exact",  # opsional; default tetap "chroma"
)
print(result.canonical_df)
print(result.error_trace)
# result.workbook_bytes adalah konten .xlsx untuk disimpan/diunduh.
```

`sheet_name` dan `header_rows=None/1/2` dapat disuplai melalui API Python (`None` berarti otomatis; header_rows hanya untuk row-oriented). Consensus dapat digunakan melalui `VisionSession(consensus=True)` atau parameter klasifikasi, tetapi `run_pipeline_ui()` belum mengekspos mode tersebut.

## 9. Review dan evaluasi

### Manual review queue

Mapping masuk queue jika target `NULL` atau confidence `< 0.6`. File default: `data/review/manual_review_queue.jsonl`. Setiap enqueue/approve/revise/NO_MATCH menambahkan event baru; status terkini ditentukan oleh event terakhir untuk `item_id` yang sama.

Inspeksi tanpa mengubah data:

```python
from src.agents.schema_matching.review_queue import list_pending

for item in list_pending():
    print(item.item_id, item.mapping.source_attribute, item.reason)
```

API lama tetap kompatibel secara terbatas untuk record historis tanpa `run_id`. Untuk item run-bound, `approve()` hanya sah bila AI sudah mengusulkan `proposed_canonical_key` non-NULL. Proposal NULL harus direvisi melalui `revise_to_canonical_key()` ke key yang valid pada schema aktif atau diselesaikan melalui `mark_no_match()`. Revisi run-bound selalu membutuhkan final canonical key; validasi gagal sebelum event baru ditambahkan.

**Pembaruan Runtime Hardening R1:** halaman **Hasil** kini menampilkan item `REVIEW`
yang terikat ke run aktif. Pengguna dapat menyetujui usulan, memilih target lain dari
`CanonicalSchema` aktif (yang disimpan sebagai `canonical_key`), atau menetapkan
`NO_MATCH`. Setiap keputusan menambah event JSONL baru; event lama tidak ditulis ulang.

Setelah semua item run aktif diselesaikan, **Terapkan Koreksi** memuat salinan bersih
dari bytes output asli dan menerapkan nilai sumber yang sudah ditangkap saat pipeline
pertama berjalan. Replay menjalankan normalisasi/output deterministik saja: retrieval,
embedding, reranker/LLM, verifier, dan vision tidak dipanggil ulang. Output asli tetap
tersedia bila replay gagal, dan halaman Hasil menyediakan kontrol unduh terpisah untuk
workbook terkoreksi yang berhasil dibuat. Provenance write hasil review menggunakan
`mapping_method=human_review`, mempertahankan usulan/confidence/verifier awal, target
akhir, reviewer, dan status resolusi.

Kampanye evaluasi lanjutan tetap ditunda. Rangkaian review/replay runtime ini tidak
mengubah retrieval, reranker, threshold acceptance, atau artefak evaluasi.

Keterbatasan: review hanya tersedia selama `PipelineRunResult` run tersebut masih ada
di session Streamlit; belum ada browser historis atau pemuatan ulang snapshot run dari
disk. Queue tetap file JSONL lokal dan belum menyediakan locking multi-proses atau
autentikasi/otorisasi reviewer. Graf checkpoint mengoordinasikan akuisisi runtime,
tetapi review/replay tetap workflow deterministik terpisah dan bukan graph interrupt.

Kegagalan provider tanpa mapping serta masalah vision dicatat melalui trace tertentu, bukan semuanya menjadi `ReviewItem`. Jangan menyamakan jumlah queue, jumlah error trace, dan jumlah kesalahan di output.

### Harness evaluasi current (Phase 7C2A)

Gold calibration-grade dibuat dari observasi pipeline saat ini dengan output eksplisit:

```powershell
.\.venv\Scripts\python.exe eval/create_mapping_annotations.py --file data/samples/data_input.xlsx --format row-oriented --source-backend legacy --retrieval-backend exact --output data/outputs/annotations_A.xlsx
```

Script ini memanggil `run_pipeline_ui()` sehingga observasinya mencakup exact-name,
profil Source IR bila backend gated dipilih, retrieval backend yang dipilih, Mapping
Verifier, dan acceptance saat ini. `--output` wajib dan file yang sudah ada ditolak
kecuali `--force` diberikan. Kolom `gold_status`, `gold_canonical_keys`,
`annotator_id`, `annotation_round`, dan `notes` selalu kosong pada keluaran awal;
prediksi tidak pernah dijadikan gold.

Pipeline produksi memperlakukan identitas evaluasi sebagai observability tambahan.
Jika display berulang dan backend legacy tidak menyediakan coordinate-backed
`source_attribute_id`, mapping tetap diproses normal tetapi menghasilkan
`mapping_item_id=None`, `mapping_identity_kind=unavailable`, dan issue
`STABLE_MAPPING_IDENTITY_UNAVAILABLE`. Hanya pembuatan artefak anotasi yang menolak
kondisi tersebut; gunakan `source-ir-gated` bila atribut logis berulang memerlukan
identitas koordinat stabil.

Identitas anotasi `mapping_item_id` adalah SHA-256 deterministik atas hash bytes file,
sheet, format, dan display identity lintas-backend yang terbukti unik; coordinate-backed
`source_attribute_id` dipakai untuk membedakan display yang berulang bila tersedia.
ID ini tidak mengandung prediksi, confidence, target row, atau urutan DataFrame.
Gold menggunakan `canonical_key`, bukan `r_N` yang posisional.

Dua annotator pseudonim (misalnya `annotator_A` dan `annotator_B`) bekerja independen.
`compare_annotators()` menggabungkan hanya melalui `mapping_item_id`, melaporkan exact
agreement, raw agreement, dan Cohen's kappa untuk label resolved (`canonical_key` atau
`NO_MATCH`). Disagreement memerlukan keputusan adjudikasi eksplisit; template
adjudikasi mempertahankan kedua keputusan awal dan tidak diisi otomatis.
Setiap file first-pass harus memiliki tepat satu annotator dan satu round; ID A dan B
harus berbeda dan seluruh record harus `human_independent`. Perfect raw agreement dapat
berpasangan dengan Cohen's kappa `None` ketika semua item hanya memiliki satu kelas,
karena denominator kappa saat itu nol.

Setelah manusia mengisi file, muat kembali melalui validator ketat—bukan langsung ke
kalibrasi:

```powershell
.\.venv\Scripts\python.exe eval/validate_mapping_annotations.py --annotations data/outputs/annotations_A.xlsx
.\.venv\Scripts\python.exe eval/validate_mapping_annotations.py --annotations data/outputs/annotations_A.xlsx --compare data/outputs/annotations_B.xlsx
```

Loader CSV/XLSX memverifikasi ulang hash identitas immutable, completion fields,
encoding canonical key dengan pemisah `|`, dan keanggotaan key dalam schema aktif.
Kolom prediksi hanya konteks dan tidak pernah menjadi gold.

Manifest `schema-mapping-eval-v1` membagi data pada tingkat workbook/SHA, bukan atribut.
SHA yang sama tidak boleh muncul pada validation dan test. Calibration/sweep hanya boleh
memakai validation; test disimpan untuk evaluasi akhir setelah policy dibekukan.
`ONE_TO_ONE` dan `NO_MATCH` eligible untuk kalibrasi single-target saat ini.
`AMBIGUOUS`, `COMPOSITE`, dan `EXCLUDE` tetap disimpan dan dihitung, tetapi tidak masuk
perhitungan threshold. Workbook historis di `data/gold/` berstatus
`legacy_unverified` dan tidak calibration-eligible sampai dikonfirmasi manusia dalam
kontrak baru.

`src/schema/calibration.py` menyediakan join berbasis ID, pemisahan correctness dari
acceptance, baseline policy evaluation, metrik precision/coverage/review/no-write/
silent-error/selective-risk, Wilson 95%, stratifikasi per mapping method, ringkasan
sinyal, dan data risk-coverage. `eval/analyze_mapping_calibration.py` hanya menghasilkan
analisis validation; tidak menulis threshold ke production.
Setiap artefak juga membekukan source/retrieval backend, k, schema version/template
hash, verifier version, dan embedding model dalam `evaluation_config_fingerprint`.
Builder calibration menolak fingerprint campuran dan memvalidasi ulang fingerprint
serta canonical gold. Belum ada threshold produksi yang dipilih.

### Harness historis (legacy)

Gunakan nama output baru agar label manual historis tidak tertimpa:

```powershell
.\.venv\Scripts\python.exe eval/review_schema_matching.py --help
.\.venv\Scripts\python.exe eval/review_schema_matching.py --file data/samples/data_input.xlsx --format row-oriented --output data/outputs/review_row_run01.xlsx
.\.venv\Scripts\python.exe eval/review_schema_matching.py --file data/samples/sample_transposed_sintetis.xlsx --format transposed --output data/outputs/review_transposed_run01.xlsx
```

Ganti nama output jika file tersebut sudah ada. Argumen tersedia: `--file`, `--format`, `--sheet`, `--output`, `--k`. Default top-k adalah 8; retrieval membatasi k pada 5–10.

Kolom laporan: `source_attribute`, `source_format`, `predicted_row`, `predicted_label`, `target_domain`, `confidence`, `normalization_required`, `reasoning`, serta kolom kosong `gold_row`, `is_correct`, `catatan`. Urutan confidence rendah lebih dahulu.

**Peringatan:** `eval/review_schema_matching.py` adalah harness Phase 3 historis dan
tidak valid untuk kalibrasi Mapping Verifier saat ini. Menjalankannya tanpa `--output`
dapat menimpa `data/gold/schema_matching_review.xlsx`. Dua workbook di `data/gold/`
adalah artefak historis yang belum diverifikasi ulang dan bukan gold calibration-grade.
Tidak ada klaim precision/recall/F1 atau akurasi vision berdasarkan keberadaan file itu saja.

## 10. Reliability dan checkpoint

- Kegagalan provider memiliki klasifikasi kecil dan eksplisit: `retryable_transient`, `non_retryable_configuration`, dan `non_retryable_request`. Timeout/koneksi, status 408/409/429, dan status 5xx dianggap transien. Status autentikasi/otorisasi dan model tidak ditemukan (401/403/404) dianggap konfigurasi; bad request lain dan error tanpa sinyal terstruktur dianggap request non-retryable secara konservatif.
- Retry tenacity hanya mengulang provider error yang eksplisit transien, default maksimum tiga attempt aplikasi, dengan backoff dasar 1 detik dan maksimum 10 detik. Error konfigurasi/request permanen berhenti pada attempt pertama tanpa backoff.
- Transport dan revisi kontrak terpisah. Provider transien yang habis setelah tiga attempt langsung masuk safe no-write dengan `provider_retry_exhausted`; konfigurasi/request permanen memakai `provider_configuration_error`/`provider_request_error`. Ketiganya tidak memasuki loop revisi kontrak.
- `ValidationError`/output terstruktur invalid tetap dapat memakai verifier aplikasi: satu pemanggilan awal ditambah maksimum dua revisi (`contract_revision_exhausted` bila semuanya gagal). Di dalam satu pemanggilan tersebut provider juga meneruskan `max_retries=2` kepada Instructor untuk repair kontrak; mekanisme ini terpisah dari retry transport.
- Angka tersebut adalah attempt yang dikontrol aplikasi. Pada mode gateway tidak ada fallback ke provider legacy. Dalam satu attempt teks mode legacy, fallback Groq ke Ollama dapat dijalankan. Instructor dapat melakukan revisi kontrak yang dicatat terpisah dari retry transport aplikasi.
- `safe_rerank()` menangani mapping gagal/NULL/low-confidence. `safe_classify_image()` mencoba download, klasifikasi, dan mencatat kegagalan/`UNCERTAIN`.
- `RateLimiter` teks/vision dibuat per run dari konfigurasi RPM environment bila diaktifkan, dipakai ulang untuk semua attempt yang sesuai, dan tetap process-local. Limiter injeksi caller tidak ditutup runner.
- Pada mode gateway, vision memakai satu model tervalidasi tanpa fallback legacy atau second voter. Pada mode legacy, Gemini utama tidak memiliki fallback sendiri; OpenRouter → Ollama hanya jalur voter kedua ketika consensus diminta eksplisit.

Graf runtime berurutan `source_ingestion -> schema_matching_tabular -> drive_crawler? -> vision_classification? -> finalization`. Ingestion, Drive, tabular write, dan finalization adalah node workflow deterministik; AI hanya dipakai oleh struktur ketika backend terkait diaktifkan, reranker untuk atribut unresolved, dan klasifikasi vision. Tanpa folder Drive, dua node multimodal dilewati sepenuhnya.

SQLite menyimpan checkpoint setelah setiap superstep, termasuk boundary penting sesudah `schema_matching_tabular`. State checkpoint hanya membawa identitas/config, output serializable, workbook bytes, mapping/provenance, metadata citra, trace, dan status; API key, payload provider, serta objek `RateLimiter`/event loop tidak disimpan. `run_id` adalah thread ID. Resume memvalidasi fingerprint sumber dan konfigurasi, lalu melanjutkan node berikutnya; schema matching yang sudah checkpoint tidak dipanggil ulang. Discovery Drive yang sudah selesai juga dapat dilanjutkan dari metadata checkpoint. Interupsi di tengah sebuah node belum menyediakan checkpoint per item.

`resume_pipeline_ui()` memerlukan sumber/config yang identik dan runtime resources baru. Limiter buatan runner pada eksekusi resume dibuat sekali untuk kelanjutan itu lalu ditutup; limiter injeksi tetap milik caller. Human review/replay tidak dipindahkan menjadi LangGraph interrupt dan tetap deterministik/model-free.

Pada hasil runtime, note normalisasi untuk write `AUTO_ACCEPT` disimpan di provenance dan `error_trace`. Setiap baris hasil vision juga membawa `write_applied` serta `write_reason`; alasan deterministik untuk status, varietas, atau baris target yang tidak write-eligible ikut disimpan di trace, bukan hanya dicetak pada progress log.

## 11. Pengujian dan troubleshooting

### Perintah tes

Tes lokal tanpa kelompok embedding/live fallback:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider -m "not indexing and not llm_fallback_live and not ninerouter_live"
```

Tes embedding/retrieval/anchor (model harus sudah di-cache atau dapat diunduh):

```powershell
.\.venv\Scripts\python.exe -m pytest -q -m indexing
```

Seluruh suite, termasuk percobaan koneksi localhost untuk fallback:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Marker `llm_fallback_live` menguji koneksi fallback nyata yang diharapkan gagal saat server Ollama tidak berjalan. Baca tes sebelum menjalankannya pada mesin dengan Ollama aktif. Sebagian besar tes agen memakai klien mock/injeksi; `test_ui.py` memakai `Streamlit AppTest`, bukan browser end-to-end dengan API produksi.

Marker `ninerouter_live` bersifat opt-in dan memeriksa endpoint, daftar model, structured text, serta request vision multimodal nyata. Jalankan hanya dari jaringan Indonesia ketika gateway dapat dijangkau dan key tersedia.

Kelompok tes mencakup skema/kontrak, indexing/retrieval/anchor, reranking/normalisasi/review, Drive/vision/provider, penulisan output, retry/limiter/verifier/wrappers, graf/resume, dan halaman UI. `test_source_parsing.py` menguji header satu/dua baris serta sampel lama. `test_pipeline_runner.py` memeriksa alur parsing sampai bytes Excel dan kesamaan preview dengan workbook yang dibaca ulang, dengan provider/index/checkpoint mock; ini belum membuktikan akurasi model atau integrasi seluruh layanan nyata.

Perintah di atas memverifikasi kode lokal sesuai marker yang dipilih. Bukti layanan eksternal harus diperoleh ulang melalui preflight live; hasil historis tidak dianggap status terkini.

### Gejala umum

| Gejala | Pemeriksaan/tindakan |
|---|---|
| `.venv` gagal menjalankan Python | Periksa instalasi Python asal dan izin eksekusi; environment virtual tidak portabel antarinstalasi/mesin |
| `ModuleNotFoundError` | Pastikan pip dan Streamlit/pytest menggunakan interpreter `.venv` yang sama |
| Upload CSV gagal | Simpan sebagai `.xlsx` dengan struktur §5; mengganti ekstensi saja tidak cukup |
| Header `Karakter` tidak ditemukan | Untuk transposed, tempatkan teks tersebut di kolom pertama header |
| Kolom varietas tidak ditemukan | Periksa log header, pilihan 1/2 baris, serta nama kolom identitas; runner menghentikan run sebelum pemetaan |
| Banyak `NULL` | Cocokkan cakupan atribut sumber dengan template; atribut mikroklimat belum tentu punya target |
| Banyak sel kosong | Bisa karena tidak ada padanan, provider gagal, nilai kosong, atau identitas varietas hilang; lihat log dan mapping |
| Foto tidak ditulis | Periksa `KNOWN`, kecocokan nama varietas output, label baris Gambar, dan log alasan penolakan |
| Folder `.env` terisi tetapi vision dilewati | UI tidak memakai folder env sebagai fallback; isi URL/ID pada form |
| Kredensial/Drive 404 | Periksa path JSON service account, ID folder, dan sharing Viewer; jangan tempel isi private key pada log |
| Gateway connectivity/auth/model error | Jalankan `python -B -m scripts.ninerouter_preflight`; periksa endpoint `/v1`, key, model wajib, timeout, dan dukungan multimodal |
| Groq/Gemini/Ollama error | Hanya relevan pada rollback `legacy`; periksa key, endpoint lokal, model, dan kuota provider terkait |
| Embedding lambat/gagal di awal | Periksa cache model, akses unduhan, dan kompatibilitas dependensi embedding |
| Mengubah alias/domain tidak mengubah retrieval | Restart aplikasi; fingerprint representasi akan memicu rebuild indeks. Gunakan `ensure_indexed(force=True)` jika indeks berasal dari versi lama |
| Hasil lama dari sebelum pembaruan | Restart aplikasi dan jalankan ulang pipeline; versi baru membersihkan hasil lama ketika run baru dimulai |

## 12. Keterbatasan dan pekerjaan lanjutan

Batas implementasi saat ini:

1. **Review dan replay kini interaktif untuk run aktif.** `REVIEW` dan `NO_WRITE` tetap tidak menulis pada run awal; keputusan manusia pada item `REVIEW` dapat diterapkan deterministik ke salinan output asli. Persistensi snapshot run lintas restart dan review historis belum tersedia.
2. **CSV belum didukung dan tidak ditawarkan UI.** Runner dan uploader hanya menerima `.xlsx`. Phase 4 dapat merepresentasikan judul sebelum tabel, header bertingkat, merge, dan layout transposed setelah verifikasi; jalur itu sudah terintegrasi melalui `source_ingestion` untuk shadow dan `source-ir-gated`, tetapi gate produksi saat ini hanya mempromosikan hasil yang tepat setara dengan referensi legacy. Coverage Source IR tetap perlu diverifikasi ulang ketika fixture atau parser berubah.
3. **Validasi anchor kini menghentikan runner.** Header salah/ambigu atau identitas varietas yang hilang menghasilkan error sebelum pemetaan. Error provider dan mapping NULL masih harus diperiksa terpisah; validasi input bukan jaminan semua atribut akan terpetakan.
4. **Koreksi manual memiliki audit event lokal.** Identitas run/source/schema dan provenance replay sudah tersedia, tetapi queue JSONL belum memiliki locking multi-proses, autentikasi reviewer, atau penyimpanan snapshot run lintas restart.
5. **Resume masih coarse-grained dan lokal.** LangGraph sudah mengoordinasikan runtime nyata, tetapi checkpoint hanya tersedia antarnode; crash di tengah schema matching atau loop vision dapat mengulang node yang belum selesai. SQLite lokal belum memberi layanan resume multi-user.
6. **Rate limiter runner bersifat opsional dan process-local.** Ia membatasi attempt provider yang terlihat aplikasi, bukan seluruh request internal SDK atau kuota global lintas worker. Klasifikasi kegagalan memakai status/tipe terstruktur yang tersedia, tetapi tidak dapat menjamin klasifikasi sempurna ketika SDK hanya memberi error generik.
7. **Observability tetap lokal dan sederhana.** Trace mencakup terminal provider failure, note normalisasi, dan alasan vision non-write, tetapi belum merupakan distributed tracing atau event system persisten.
8. **Pengenalan varietas dari foto masih lemah untuk varietas yang mirip.** Pada foto PVT kecil dengan kartu nama tertutup Top-1 hanya 0,175; ambang AUTO_LINK 0,85 belum aman untuk foto seperti itu. Nama file yang menyebut varietas tidak terdaftar belum dipakai sebagai sinyal CANDIDATE.
9. **Lokasi belum disusun sesuai rancangan komposit.** Pemetaan beberapa atribut ke `Lokasi` baru menggabungkan nilai, belum merakit nama/koordinat/elevasi dengan semantik khusus.
10. **Skema dinamis belum aman sepenuhnya.** Sejak D31 nilai ke baris akuisisi menunggu persetujuan kurator, tetapi duplikat semantik terhadap baris template baru dicek lewat kecocokan label persis, dan belum ada revert per run untuk nilai yang sudah di-commit ke KMS (riwayat perubahan sudah append-only).
11. **Gold diverifikasi oleh satu penulis.** Anotasi ulang buta mengukur konsistensi intra-anotator (kappa 0,97), bukan validitas independen; anotator pakar independen belum ada. Revisi v29 menambah jangkar deskriptor IPGRI/UPOV, panel anotator LLM lintas keluarga, dan analisis sensitivitas gold B01 sebagai pengganti sementara. Hasil panel (14 Des 2026, Claude Haiku 5.5 dan GPT-4o): kappa terhadap referensi 0,77-0,84 (P01) dan 0,65-0,74 (B01); 17 butir yang disanggah kedua model semuanya bertahan setelah adjudikasi terhadap deskriptor (lihat `SKOR METRIKS EVALUASI.md` 6.15). Evaluasi memakai harness yang memanggil fungsi pipeline produksi, sehingga unduhan Drive, commit KMS, dan replay koreksi kurator belum dievaluasi.
12. **Belum siap produksi.** Belum tersedia lockfile dependensi, autentikasi aplikasi, job queue, isolation per pengguna untuk review/checkpoint, kebijakan retensi, deployment teruji, dan monitoring layanan.
13. **Cek satuan D31 hanya mengenali satuan di kamus `unit_dimensions.yaml`.** Satuan lain lolos tanpa tanda; rentang nilai hanya untuk baris yang contoh nilainya numerik.

Prioritas lanjutan yang masuk akal adalah kampanye anotasi nyata dan evaluasi terukur, perluasan parser yang tervalidasi di luar parity legacy, persistensi review/checkpoint multi-user, serta hardening deployment dan monitoring. Perubahan semantik penelitian tetap perlu keputusan pemilik proyek.

## 13. Pemeliharaan, keamanan, dan pembersihan

### Mengubah template

1. Simpan salinan aman template sebelum mengedit.
2. Pertahankan tata letak yang didukung, label unik, serta `Nomor`/`Karakter` pada sheet utama.
3. Tambahkan atau sesuaikan label pada `row_domains.yaml` dan alias bila diperlukan.
4. Restart aplikasi agar cache kontrak/deskripsi varietas diperbarui.
5. Jalankan `ensure_indexed(force=True)` setelah perubahan contoh, domain, alias, atau model; ini mengganti indeks turunan, bukan template.
6. Jalankan tes skema, indexing, dan output. Tinjau ulang gold/queue lama karena row ID dapat berubah saat urutan berubah.

### Data dan rahasia

- Jangan commit `.env`, JSON private key, isi upload sensitif, atau token provider.
- Share folder Drive minimum Viewer kepada service account; program tidak membuat folder publik.
- Provider teks menerima nama/konteks/contoh nilai; provider vision menerima bytes foto, daftar varietas run, dan deskripsi morfologinya (tanpa nama file). Pastikan data memang boleh dikirim ke layanan tersebut.
- Queue dan checkpoint dapat memuat input/path/reasoning. Jangan membagikannya sebagai log publik tanpa pemeriksaan.
- `data/gold/` dapat mengandung anotasi manusia; jangan jalankan harness dengan output menimpa file tersebut secara tidak sengaja.
- Output baru dapat ditempatkan di `data/outputs/` (diabaikan Git); folder ini dibuat ketika diperlukan oleh harness.

Dokumen historis dipertahankan hanya bila masih menjadi evidence desain atau fixture aktif. Lihat [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md) dan [PROFILING.md](PROFILING.md) untuk konteks penelitian yang masih dirujuk implementasi.
