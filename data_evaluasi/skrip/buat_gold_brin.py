"""Gold pemetaan atribut untuk workbook evaluasi B01 (data morfologi BRIN).

Dua tahap, sama dengan alur gold lain (usulan -> verifikasi peneliti -> final):

  python skrip/buat_gold_brin.py --usulan
      gold/gold_B01_brin_usulan.csv                (status belum_diverifikasi_v1)
      verifikasi_gold/verifikasi_atribut_B01_v2.xlsx (lembar verifikasi, sheet "Verifikasi")

  python skrip/buat_gold_brin.py --terapkan
      gold/gold_B01_brin.csv                       (terverifikasi_v1; dipakai skor)
      gold/kunci_sel/kunci_sel_brin.csv            (kunci isi sel dari gold final + nilai B01)

Jalankan dari folder data_evaluasi. Identitas butir (mapping_item_id) memakai hash berkas B01, jadi B01 tidak boleh dibuat
ulang setelah gold disusun (lihat --timpa di buat_workbook_brin.py).

Aturan mengikuti gold yang sudah ada (catatan di kolom rule_source):
  - diameter tidak sama dengan keliling kanonik -> NO_MATCH (R02, N07, N08, P01);
  - kepala putik (stigma) bukan tangkai putik (style) -> NO_MATCH;
  - tangkai bunga (pedicel) = gagang bunga; bentuk mahkota -> bentuk_bunga; bulu pada batang -> batang (P01);
  - perawakan/growth habit -> habitus (R02, N08); jumlah biji per buah -> jumlah_biji_buah_masak (P02);
  - berat, jumlah buah, ketebalan dinding/daging buah, antosianin, hipokotil, kotiledon -> NO_MATCH;
  - fase vegetatif -> NO_MATCH, fase generatif -> baris template (keputusan peneliti 13 Des 2026);
  - makna diperiksa terhadap legenda BRIN, IPGRI 1995 Descriptors for Capsicum, UPOV TG/76/9 (2024) dan isi template,
    bukan hanya kesamaan label (contoh: Kedudukan daun). Rincian: verifikasi_gold/PADANAN_ISTILAH_B01.md.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

import openpyxl
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.schema.canonical import CanonicalSchema  # noqa: E402
from src.schema.gold_mapping import build_mapping_item_identities  # noqa: E402

B01 = Path("inputs/B01_brin_morfologi_capsicum.xlsx")
SHEET = "Karakter Morfologi"
FORMAT = "transposed"
DATASET = "B01"
USULAN = Path("gold/gold_B01_brin_usulan.csv")
LEMBAR = Path("verifikasi_gold/verifikasi_atribut_B01_v2.xlsx")  # v2: usulan setelah riset standar istilah
FINAL = Path("gold/gold_B01_brin.csv")
KUNCI_SEL = Path("gold/kunci_sel/kunci_sel_brin.csv")

N, O, A = "NO_MATCH", "ONE_TO_ONE", "AMBIGUOUS"
IP = "IPGRI 1995"
UP = "UPOV TG/76/9"
GEN = ("Diukur pada fase generatif; IPGRI mengukur karakter tanaman dan daun dewasa saat 50% tanaman mulai berbuah masak, "
       "jadi fase generatif yang sepadan dengan deskripsi varietas.")
VEG = ("Fase vegetatif; standar (IPGRI 7.1.2.6, 7.1.2.14-19) mengukur saat buah pertama mulai masak, "
       "jadi nilai fase vegetatif bukan nilai deskripsi varietas.")
DIAM = "Diameter/lebar (IPGRI Fruit width, diukur di titik terlebar) tidak sama dengan keliling pada kanonik."
NONE = "Karakter valid tetapi tidak ada baris kanonik yang sepadan."
AGRO = "Atribut agronomi/hasil; tidak ada kanonik sepadan."
BIBIT = "Karakter bibit (IPGRI 7.1.1 Seedling, diamati saat tunas ujung 1-2 mm); kanonik tidak memuat karakter bibit."

# label B01 -> (status, kunci, kandidat_ambiguous, catatan, keyakinan H/M/L, perlu_adjudikasi Y/N, rule_source, standar_rujukan)
ATURAN: dict[str, tuple[str, str, str, str, str, str, str, str]] = {
    "Spesies": (N, "", "", "Nama spesies; identitas, bukan karakteristik.", "H", "N", "preseden_P01_N08", "-"),
    "Tinggi Tanaman (cm) - fase vegetatif": (N, "", "", VEG, "H", "N", "keputusan_peneliti", f"{IP} 7.1.2.6 Plant height"),
    "Diameter batang (mm) - fase vegetatif": (N, "", "", NONE, "H", "N", "preseden_N07_P01", f"{IP} 7.1.2.10 Stem diameter"),
    "Tinggi Batang (cm) - fase vegetatif": (N, "", "", NONE, "H", "N", "preseden_P01", f"{IP} 7.1.2.9 Stem length"),
    "panjang daun (cm) - fase vegetatif": (N, "", "", VEG, "H", "N", "keputusan_peneliti", f"{IP} 7.1.2.18 Mature leaf length"),
    "lebar daun (cm) - fase vegetatif": (N, "", "", VEG, "H", "N", "keputusan_peneliti", f"{IP} 7.1.2.19 Mature leaf width"),
    "luas daun (cm) - fase vegetatif": (N, "", "", VEG, "H", "N", "keputusan_peneliti", "tidak ada di IPGRI/UPOV"),
    "panjang tangkai daun (cm) - fase vegetatif": (N, "", "", VEG, "H", "N", "keputusan_peneliti", "tidak ada di IPGRI/UPOV"),
    "Tinggi Tanaman (cm) - fase generatif": (O, "tinggi_tanaman", "", GEN, "H", "N", "keputusan_peneliti", f"{IP} 7.1.2.6 Plant height; {UP} Plant: height"),
    "Diameter batang (mm) - fase generatif": (N, "", "", "Diameter batang tidak ada pada kanonik ('batang' = permukaan berbulu/gundul).", "H", "N", "preseden_N07_P01", f"{IP} 7.1.2.10 Stem diameter"),
    "Tinggi Batang (cm) - fase generatif": (N, "", "", "Tinggi batang = tinggi sampai percabangan pertama (IPGRI Stem length), bukan tinggi tanaman; tidak ada kanonik.", "H", "N", "preseden_P01", f"{IP} 7.1.2.9 Stem length; {UP} Stem: length"),
    "panjang daun (cm) - fase generatif": (O, "panjang_daun", "", GEN, "H", "N", "label_sama", f"{IP} 7.1.2.18 Mature leaf length; {UP} Leaf blade: length"),
    "lebar daun (cm) - fase generatif": (O, "lebar_daun", "", GEN, "H", "N", "label_sama", f"{IP} 7.1.2.19 Mature leaf width; {UP} Leaf blade: width"),
    "luas daun (cm) - fase generatif": (O, "luas_daun", "", "Label sama; satuan sumber tertulis cm (seharusnya cm2).", "H", "N", "label_sama", "tidak ada di IPGRI/UPOV; ada di deskripsi varietas"),
    "panjang tangkai daun (cm) - fase generatif": (O, "panjang_tangkai_daun", "", "Label sama (petiole length).", "H", "N", "label_sama", "tidak ada di IPGRI/UPOV; ada di deskripsi varietas"),
    "panjang mahkota (mm)": (O, "panjang_mahkota", "", "Panjang mahkota = panjang petal (IPGRI Corolla length).", "H", "N", "label_sama", f"{IP} 7.2.1.7 Corolla length"),
    "lebar mahkota bunga (mm)": (O, "lebar_mahkota_bunga", "", "Label sama.", "H", "N", "label_sama", "tidak ada di IPGRI/UPOV; ada di deskripsi varietas"),
    "jumlah mahkota bunga": (O, "jumlah_mahkota_bunga", "", "Jumlah petal; label sama.", "H", "N", "label_sama", "tidak ada di IPGRI/UPOV; ada di deskripsi varietas"),
    "Jumlah benang sari": (N, "", "", "Jumlah stamen tidak ada pada kanonik (kanonik hanya warna dan panjang benang sari).", "H", "N", "bukan_kanonik", "tidak ada di IPGRI/UPOV"),
    "panjang putik (mm)": (O, "panjang_putik", "", "Label sama.", "H", "N", "label_sama", "tidak ada di IPGRI/UPOV; ada di deskripsi varietas"),
    "panjang benangsari (mm)": (O, "panjang_benangsari", "", "Label sama (IPGRI Filament length).", "H", "N", "label_sama", f"{IP} 7.2.1.11 Filament length"),
    "Panjang tangkai bunga (mm)": (O, "panjang_gagang_bunga", "", "Tangkai bunga (pedicel) = gagang bunga.", "H", "N", "preseden_P01", "istilah: pedicel"),
    "jumlah bunga/ketiak": (O, "jumlah_gagang_bunga_ruas", "", "IPGRI Number of flowers per axil; satu bunga per gagang, jadi bunga per ketiak = gagang bunga per ruas (sama dengan gold P02 'Jumlah bunga per nodus'). Nilai kanonik 1, 2-5 cocok.", "H", "N", "preseden_P02", f"{IP} 7.2.1.2 Number of flowers per axil"),
    "panjang kelopak bunga (mm)": (O, "panjang_kelopak_bunga", "", "Label sama.", "H", "N", "label_sama", "tidak ada di IPGRI/UPOV; ada di deskripsi varietas"),
    "Panjang kelopak buah (mm) (1)": (O, "panjang_kelopak_buah_muda", "", "Sumber BRIN baris 27-31 dan 32-36 adalah dua blok sejajar (kelopak, panjang, diameter, tangkai, diameter kelopak); baris 27 membuka blok buah muda.", "M", "Y", "struktur_sumber", "-"),
    "Panjang Buah muda (mm)": (O, "panjang_buah_muda", "", "Label sama.", "H", "N", "label_sama", f"{IP} 7.2.2.8 Fruit length"),
    "Diameter buah muda (mm)": (N, "", "", DIAM, "H", "N", "preseden_R02_N07_N08", f"{IP} 7.2.2.9 Fruit width; {UP} Fruit: diameter"),
    "Panjang tangkai buah muda (mm)": (O, "panjang_tangkai_buah_muda", "", "Label sama.", "H", "N", "label_sama", f"{IP} 7.2.2.11 Fruit pedicel length"),
    "Diameter kelopak buah muda (mm)": (N, "", "", "Diameter kelopak tidak sama dengan keliling kelopak pada kanonik.", "H", "N", "preseden_R02_N07_N08", "-"),
    "Panjang kelopak buah (mm) (2)": (O, "panjang_kelopak_buah_masak", "", "Baris 32 membuka blok buah masak (lihat butir (1)); label muncul dua kali di sumber.", "M", "Y", "struktur_sumber", "-"),
    "Panjang Buah masak (mm)": (O, "panjang_buah_masak", "", "Label sama.", "H", "N", "label_sama", f"{IP} 7.2.2.8 Fruit length"),
    "Diameter buah masak (mm)": (N, "", "", DIAM, "H", "N", "preseden_R02_N07_N08", f"{IP} 7.2.2.9 Fruit width; {UP} Fruit: diameter"),
    "Panjang tangkai buah masak (mm)": (O, "panjang_tangkai_buah_masak", "", "Label sama.", "H", "N", "label_sama", f"{IP} 7.2.2.11 Fruit pedicel length"),
    "Diameter kelopak buah masak (mm)": (N, "", "", "Diameter kelopak tidak sama dengan keliling kelopak pada kanonik.", "H", "N", "preseden_R02_N07_N08", "-"),
    "Ketebalan dinding buah": (N, "", "", "Tebal dinding/daging buah tidak ada pada kanonik.", "H", "N", "preseden_N07_P01", f"{IP} 7.2.2.12 Fruit wall thickness; {UP} Fruit: thickness of flesh"),
    "Jumlah biji per buah": (O, "jumlah_biji_buah_masak", "", "Biji dihitung dari buah masak (IPGRI: buah masak panen kedua).", "H", "N", "preseden_P02_N08", f"{IP} Seeds per fruit"),
    "Berat per buah (g)": (N, "", "", AGRO, "H", "N", "preseden_N07_P01", f"{IP} 7.2.2.10 Fruit weight"),
    "Jumlah buah per tanaman": (N, "", "", AGRO, "H", "N", "preseden_R02_P01", "-"),
    "Warna hipokotil": (N, "", "", BIBIT, "H", "N", "preseden_P01", f"{IP} 7.1.1.1 Hypocotyl colour"),
    "Bulu halus hipokotil": (N, "", "", BIBIT, "H", "N", "preseden_P01", f"{IP} 7.1.1.2 Hypocotyl pubescence"),
    "Warna daun kotiledon": (N, "", "", BIBIT, "H", "N", "bukan_kanonik", f"{IP} 7.1.1.3 Cotyledonous leaf colour"),
    "Bentuk daun kotiledon": (N, "", "", BIBIT, "H", "N", "bukan_kanonik", f"{IP} 7.1.1.4 Cotyledonous leaf shape"),
    "Warna batang muda": (N, "", "", "Warna batang tidak ada pada kanonik ('batang' = permukaan berbulu/gundul).", "H", "N", "preseden_R02", f"{IP} 7.1.2.2 Stem colour"),
    "Bulu halus batang": (O, "batang", "", "IPGRI Stem pubescence; kanonik 'batang' berisi berbulu/gundul.", "H", "N", "preseden_P01_P02", f"{IP} 7.1.2.5 Stem pubescence; {UP} Stem: hairiness of nodes"),
    "Bentuk batang": (N, "", "", "Bentuk penampang batang; kanonik 'batang' berisi permukaan (berbulu/gundul).", "H", "N", "preseden_R02_N07_P01", f"{IP} 7.1.2.4 Stem shape"),
    "Warna batang utama": (N, "", "", "Warna batang tidak ada pada kanonik ('batang' = permukaan berbulu/gundul).", "H", "N", "preseden_R02", f"{IP} 7.1.2.2 Stem colour"),
    "Warna buku batang": (N, "", "", "Warna buku = antosianin buku (IPGRI Nodal anthocyanin); tidak ada kanonik.", "H", "N", "preseden_N07_P01", f"{IP} 7.1.2.3 Nodal anthocyanin; {UP} Stem: intensity of anthocyanin coloration of nodes"),
    "Perawakan tanaman": (O, "habitus", "", "IPGRI Plant growth habit (tegak/kompak/menjalar); gold R02, N07, N08, P01, P02, S01 memetakan tipe tumbuh ke habitus. Catatan: contoh template berisi perdu/terna (bentuk hidup).", "H", "N", "preseden_R02_N08_P01", f"{IP} 7.1.2.7 Plant growth habit; {UP} Plant: habit"),
    "Antosianin Buku Batang Dewasa": (N, "", "", "Antosianin pada buku; tidak ada kanonik.", "H", "N", "preseden_N07_P01", f"{IP} 7.1.2.3 Nodal anthocyanin"),
    "Bulu halus daun": (A, "", "tekstur_daun", "IPGRI Leaf pubescence (kerapatan bulu) adalah karakter tersendiri; kanonik tekstur daun (kasap/halus) adalah rasa permukaan, padanan UPOV blistering. Bulu bisa membuat daun kasap, tetapi kerapatan bulu bukan tekstur.", "M", "Y", "perlu_adjudikasi", f"{IP} 7.1.2.17 Leaf pubescence"),
    "Warna daun": (O, "warna_daun", "", "Label sama.", "H", "N", "label_sama", f"{IP} 7.1.2.14 Leaf colour"),
    "Bentuk ujung daun": (O, "bentuk_ujung_daun", "", "Label sama.", "H", "N", "label_sama", "deskripsi varietas"),
    "Bentuk pangkal daun": (O, "bentuk_pangkal_daun", "", "Label sama.", "H", "N", "label_sama", "deskripsi varietas"),
    "Bentuk daun": (O, "bentuk_daun", "", "Label sama.", "H", "N", "label_sama", f"{IP} 7.1.2.15 Leaf shape; {UP} Leaf blade: shape"),
    "Tepi daun": (O, "tepi_daun", "", "Label sama (IPGRI Lamina margin: entire/undulate/ciliate).", "H", "N", "label_sama", f"{IP} 7.1.2.16 Lamina margin"),
    "Kedudukan daun": (N, "", "", "Label sama, makna beda. Legenda BRIN: arah orientasi daun (merunduk/mendatar/tegak). Kanonik kedudukan daun = tata letak daun (filotaksis, contoh 'bersilang'; gold S02 'Leaf arrangement along the stem'). IPGRI dan UPOV tidak punya karakter sikap daun.", "M", "Y", "makna_beda", "IPGRI/UPOV: tidak ada; filotaksis (morfologi tumbuhan)"),
    "Posisi bunga": (O, "posisi_bunga", "", "Label sama (IPGRI Flower position: pendant/intermediate/erect).", "H", "N", "label_sama", f"{IP} 7.2.1.3 Flower position; {UP} Flower: attitude of peduncle"),
    "Warna mahkota bunga": (O, "warna_mahkota", "", "IPGRI Corolla colour.", "H", "N", "preseden_N07", f"{IP} 7.2.1.4 Corolla colour; {UP} Flower: color of corolla"),
    "Warna bercak mahkota": (N, "", "", "Warna bercak mahkota (IPGRI Corolla spot colour) tidak ada pada kanonik.", "H", "N", "bukan_kanonik", f"{IP} 7.2.1.5 Corolla spot colour"),
    "Bentuk mahkota bunga": (O, "bentuk_bunga", "", "IPGRI Corolla shape (rotate = bintang); kanonik bentuk bunga berisi 'seperti bintang'.", "H", "N", "preseden_P01", f"{IP} 7.2.1.6 Corolla shape"),
    "Warna Kepala putik": (N, "", "", "Kepala putik (stigma) berbeda dari tangkai putik (style) pada kanonik; tidak dipaksakan.", "H", "N", "preseden_R02_N07_P01", "istilah: stigma"),
    "Warna tangkai putik": (O, "warna_tangkai_putik", "", "Label sama (style).", "H", "N", "label_sama", "istilah: style"),
    "Warna kepala sari": (O, "warna_kepala_sari", "", "Label sama (IPGRI Anther colour).", "H", "N", "label_sama", f"{IP} 7.2.1.8 Anther colour"),
    "Warna tangkai sari": (O, "warna_tangkai_sari", "", "Label sama (IPGRI Filament colour).", "H", "N", "label_sama", f"{IP} 7.2.1.10 Filament colour"),
    "Warna gagang bunga": (O, "warna_gagang_bunga", "", "Label sama; legenda BRIN: warna tangkai bunga (pedicel).", "H", "N", "label_sama", "istilah: pedicel"),
    "Tepi Kelopak Bunga": (N, "", "", "IPGRI Calyx margin (rata/bergigi) adalah karakter tersendiri; kanonik bentuk kelopak bunga berisi bentuk keseluruhan ('cup'). Tepi tidak sama dengan bentuk.", "M", "Y", "makna_beda", f"{IP} 7.2.1.15 Calyx margin"),
    "Penyempitan Melingkar Kelopak": (N, "", "", "IPGRI Calyx annular constriction; tidak ada kanonik.", "H", "N", "bukan_kanonik", f"{IP} 7.2.1.16 Calyx annular constriction"),
    "Gigi Kelopak Bunga": (N, "", "", "Ada/tidaknya gigi pada tepi kelopak (bagian dari IPGRI Calyx margin); tidak ada kanonik.", "H", "N", "bukan_kanonik", f"{IP} 7.2.1.15 Calyx margin"),
}

KOLOM = ["annotation_version", "annotation_source", "mapping_item_id", "mapping_identity_kind", "mapping_identity_value",
         "mapping_identity_issue", "dataset_id", "source_file_name", "source_file_sha256", "source_sheet", "source_format",
         "source_attribute_display", "source_attribute", "source_context", "contoh_nilai_sumber", "gold_status",
         "gold_canonical_keys", "ambiguous_candidate_canonical_keys", "annotator_id", "annotation_round", "notes",
         "confidence_usulan", "perlu_adjudikasi", "rule_source", "standar_rujukan"]
KOLOM_FINAL = KOLOM[:21]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _baca_b01():
    ws = openpyxl.load_workbook(B01, data_only=True)[SHEET]
    rows = list(ws.iter_rows(values_only=True))
    varietas = [str(v) for v in rows[0][1:] if v is not None]
    atribut = []
    for r in rows[1:]:
        if r[0] is None:
            continue
        atribut.append((str(r[0]).strip(), list(r[1:1 + len(varietas)])))
    return varietas, atribut


def _validasi(baris):
    kunci_sah = {row.canonical_key for row in CanonicalSchema.from_template().rows}
    masalah = []
    for b in baris:
        st, k, amb = b["gold_status"], b["gold_canonical_keys"], b["ambiguous_candidate_canonical_keys"]
        for kk in [x for x in (k.split("|") + amb.split("|")) if x]:
            if kk not in kunci_sah:
                masalah.append(f"kunci tidak dikenal {kk}: {b['source_attribute_display']}")
        if st == O and (not k or "|" in k):
            masalah.append(f"ONE_TO_ONE butuh satu kunci: {b['source_attribute_display']}")
        if st == N and (k or amb):
            masalah.append(f"NO_MATCH tidak boleh berkunci: {b['source_attribute_display']}")
        if st == A and (k or not amb):
            masalah.append(f"AMBIGUOUS butuh kandidat, tanpa kunci: {b['source_attribute_display']}")
    if masalah:
        raise SystemExit("gold tidak valid:\n  " + "\n  ".join(masalah))


def usulan():
    sha = _sha(B01)
    varietas, atribut = _baca_b01()
    labels = [a for a, _ in atribut]
    hilang = [a for a in labels if a not in ATURAN]
    lebih = [a for a in ATURAN if a not in labels]
    if hilang or lebih:
        raise SystemExit(f"aturan tidak cocok dengan B01. tanpa aturan: {hilang}; aturan tanpa atribut: {lebih}")
    ids = build_mapping_item_identities(source_file_sha256=sha, source_sheet=SHEET, source_format=FORMAT,
                                        source_items=[(None, a) for a in labels])
    baris = []
    for (label, nilai), ident in zip(atribut, ids):
        st, k, amb, cat, conf, adj, rule, ruj = ATURAN[label]
        contoh = " || ".join([str(v) for v in nilai if v is not None][:3])
        baris.append(dict(
            annotation_version="schema-mapping-gold-v1", annotation_source="belum_diverifikasi_v1",
            mapping_item_id=ident.mapping_item_id, mapping_identity_kind=ident.identity_kind.value,
            mapping_identity_value=ident.identity_value, mapping_identity_issue="", dataset_id=DATASET,
            source_file_name=B01.name, source_file_sha256=sha, source_sheet=SHEET, source_format=FORMAT,
            source_attribute_display=label, source_attribute=label, source_context="", contoh_nilai_sumber=contoh,
            gold_status=st, gold_canonical_keys=k, ambiguous_candidate_canonical_keys=amb, annotator_id="",
            annotation_round="1", notes=cat, confidence_usulan=conf, perlu_adjudikasi=adj, rule_source=rule,
            standar_rujukan=ruj,
        ))
    _validasi(baris)
    with open(USULAN, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=KOLOM)
        w.writeheader()
        w.writerows(baris)
    _lembar(baris)
    from collections import Counter
    print(f"{USULAN}: {len(baris)} butir {dict(Counter(b['gold_status'] for b in baris))}; "
          f"perlu adjudikasi {sum(b['perlu_adjudikasi'] == 'Y' for b in baris)}")
    print(f"{LEMBAR}: isi kolom biru (keputusan, reviewer_id, dst.)")


def _lembar(baris):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Verifikasi"
    tampil = ["mapping_item_id", "dataset_id", "source_attribute_display", "contoh_nilai_sumber", "gold_status",
              "gold_canonical_keys", "ambiguous_candidate_canonical_keys", "notes", "confidence_usulan",
              "perlu_adjudikasi", "rule_source", "standar_rujukan"]
    isi = ["keputusan", "reviewer_id", "gold_status_final", "gold_canonical_keys_final", "kandidat_ambiguous_final",
           "catatan_reviewer"]
    ws.append(tampil + isi)
    for b in sorted(baris, key=lambda x: (x["perlu_adjudikasi"] != "Y", x["confidence_usulan"] != "L")):
        ws.append([b[k] for k in tampil] + [""] * len(isi))
    biru = PatternFill("solid", fgColor="DDEBF7")
    for c in ws[1]:
        c.font = Font(bold=True)
    for col in range(len(tampil) + 1, len(tampil) + len(isi) + 1):
        for row in ws.iter_rows(min_row=1, min_col=col, max_col=col):
            row[0].fill = biru
    lebar = {"A": 14, "C": 42, "D": 40, "E": 13, "F": 26, "G": 30, "H": 60, "L": 34, "M": 11, "N": 12, "O": 16, "P": 26, "Q": 26, "R": 40}
    for k, v in lebar.items():
        ws.column_dimensions[k].width = v
    ws.freeze_panes = "D2"
    dv = DataValidation(type="list", formula1='"SETUJU,UBAH,RAGU"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"M2:M{ws.max_row}")
    dv2 = DataValidation(type="list", formula1='"ONE_TO_ONE,NO_MATCH,AMBIGUOUS,COMPOSITE,EXCLUDE"', allow_blank=True)
    ws.add_data_validation(dv2)
    dv2.add(f"O2:O{ws.max_row}")
    kunci = wb.create_sheet("Kunci kanonik")
    kunci.append(["canonical_key", "label", "domain"])
    for row in CanonicalSchema.from_template().rows:
        kunci.append([row.canonical_key, row.label, row.domain])
    panduan = wb.create_sheet("Panduan")
    for t in [
        "Isi kolom biru untuk setiap baris.",
        "keputusan: SETUJU (usulan benar), UBAH (isi kolom *_final), RAGU (ditunda; tidak masuk gold final).",
        "reviewer_id: inisial peneliti.",
        "ONE_TO_ONE = satu baris kanonik; NO_MATCH = tidak ada padanan; AMBIGUOUS = beberapa kandidat (isi kandidat_ambiguous_final, pisah |).",
        "Baris perlu_adjudikasi = Y ditaruh paling atas.",
        "Setelah selesai: python skrip/buat_gold_brin.py --terapkan (dari folder data_evaluasi).",
    ]:
        panduan.append([t])
    panduan.column_dimensions["A"].width = 120
    LEMBAR.parent.mkdir(parents=True, exist_ok=True)
    wb.save(LEMBAR)


def terapkan():
    with open(USULAN, encoding="utf-8-sig", newline="") as f:
        usul = {r["mapping_item_id"]: r for r in csv.DictReader(f)}
    if next(iter(usul.values()))["source_file_sha256"] != _sha(B01):
        raise SystemExit("hash B01 berbeda dari gold usulan; B01 dibuat ulang setelah gold disusun")
    ws = openpyxl.load_workbook(LEMBAR, data_only=True)["Verifikasi"]
    head = [str(c.value) for c in ws[1]]
    final, masalah, ragu, ubah = [], [], 0, 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        r = {h: ("" if v is None else str(v).strip()) for h, v in zip(head, row)}
        if not r.get("mapping_item_id"):
            continue
        g = dict(usul[r["mapping_item_id"]])
        lab = g["source_attribute_display"]
        dec = r["keputusan"].upper()
        if dec not in {"SETUJU", "UBAH", "RAGU"} or not r["reviewer_id"]:
            masalah.append(f"keputusan/reviewer_id kosong: {lab}")
            continue
        if dec == "RAGU":
            ragu += 1
            continue
        if dec == "UBAH":
            g["gold_status"] = r["gold_status_final"].upper()
            g["gold_canonical_keys"] = r["gold_canonical_keys_final"]
            g["ambiguous_candidate_canonical_keys"] = r["kandidat_ambiguous_final"]
            ubah += 1
        g["annotation_source"] = "terverifikasi_v1"
        g["annotation_round"] = "verifikasi"
        g["notes"] = r["catatan_reviewer"] or g["notes"]
        final.append(g)
    if masalah:
        raise SystemExit("lembar belum lengkap:\n  " + "\n  ".join(masalah))
    urutan = {k: i for i, k in enumerate(usul)}
    final.sort(key=lambda g: urutan[g["mapping_item_id"]])  # urutan karakter B01, bukan urutan lembar
    _validasi(final)
    with open(FINAL, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=KOLOM_FINAL, extrasaction="ignore")
        w.writeheader()
        w.writerows(final)
    varietas, atribut = _baca_b01()
    nilai = dict(atribut)
    with open(KUNCI_SEL, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "canonical_key", "varietas", "atribut_sumber", "nilai_sumber"])
        n = 0
        for g in final:
            if g["gold_status"] != O:
                continue
            for v, x in zip(varietas, nilai[g["source_attribute_display"]]):
                if x is not None:
                    w.writerow([DATASET, g["gold_canonical_keys"], v, g["source_attribute_display"], x])
                    n += 1
    print(f"{FINAL}: {len(final)} butir (diubah {ubah}, ragu ditunda {ragu}); {KUNCI_SEL}: {n} sel")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--usulan", action="store_true")
    g.add_argument("--terapkan", action="store_true")
    a = ap.parse_args()
    usulan() if a.usulan else terapkan()
