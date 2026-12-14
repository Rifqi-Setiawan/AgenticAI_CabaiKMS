# Approve-before-use (kontrafaktual) dan kriteria cek manual baris baru

Dihasilkan oleh `skrip/revisi_approve_before_use.py` dari run ekstensi skema 17 Nov 2026 (tanpa LLM).

## Kriteria cek manual (70 baris dinilai, satu penilai)

| Kriteria | Definisi | Lolos |
|---|---|---|
| C1 | karakter tanaman/agronomi/lingkungan yang teramati | 70 |
| C2 | label Indonesia setia pada makna sumber | 65 |
| C3 | atribut yang digabung bermakna sama | 61 |
| C4 | bukan duplikat baris template | 66 |
| Semua | C1-C4 | 56 |

## Dampak approve-before-use per workbook

| Workbook | Tulisan adaptif | Ditahan ke review | Ditahan, ke baris yang gagal cek | Ditahan, gold ONE_TO_ONE template | F1 template adaptif | F1 template approve-before-use | P adaptif → abu |
|---|---|---|---|---|---|---|---|
| R02 | 44 | 25 | 7 | 0 | 1.000 | 1.000 | 1.000 → 1.000 |
| N07 | 60 | 39 | 13 | 0 | 1.000 | 1.000 | 1.000 → 1.000 |
| N08 | 21 | 12 | 2 | 0 | 1.000 | 1.000 | 1.000 → 1.000 |
| N09 | 72 | 45 | 12 | 0 | 1.000 | 1.000 | 1.000 → 1.000 |
| P01 | 200 | 150 | 48 | 8 | 0.897 | 0.876 | 0.980 → 0.979 |
| Total | 397 | 271 | 82 | 8 | | | |

Butir gold ONE_TO_ONE yang ditahan (atribut → usulan, status akuisisi):

- P01: Orientasi tanaman (gold habitus) → habitus [MERGED_TO]
- P01: Gelombang tepi daun (gold tepi_daun) → undulasi_tepi_daun [MERGED_TO]
- P01: Warna filamen (gold warna_tangkai_sari) → warna_tangkai_sari [MERGED_TO]
- P01: Bulu pada buku (gold batang) → bulu_pada_buku_batang [NEW_ROW]
- P01: Undulasi tepi daun (gold tepi_daun) → undulasi_tepi_daun [NEW_ROW]
- P01: Lepuhan daun (gold tekstur_daun) → lepuhan_daun [NEW_ROW]
- P01: Orientasi pedunkel bunga (gold posisi_bunga) → orientasi_pedunkulus [pakai ulang baris akuisisi]
- P01: Posisi tangkai bunga (gold posisi_bunga) → orientasi_pedunkulus [pakai ulang baris akuisisi]

Catatan: F1 template approve-before-use dihitung sebelum kurator meninjau antrean. Setelah kurator menyetujui/menggabungkan baris, penulisan yang ditahan diputar ulang secara deterministik (replay) tanpa panggilan LLM baru.
