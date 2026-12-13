"""Buat workbook evaluasi B01 dari data morfologi Capsicum BRIN (berkas asli tidak diubah).

Sumber: inputs/sumber_brin/Data morfologi Capsicum spp untuk sharing ke Univ Telkom, Bandung.xlsx
  - "Karakter kuantitatif": 37 karakter terukur, 14 genotipe x 3 ulangan, dikelompokkan per fase.
  - "Karakter Kualitatif": 30 karakter berupa kode skor, 18 genotipe x 3 ulangan.
  - "Kode scoring karakter kualitati": arti tiap kode.

Yang dikerjakan skrip ini hanya hal yang di luar cakupan sistem (lihat PERUBAHAN_DATA_BRIN.md):
  1. tiga ulangan -> satu nilai per varietas (rata-rata untuk angka, modus untuk kode);
  2. kode skor -> teks, memakai sheet kode milik BRIN sendiri;
  3. dua sheet -> satu sheet transposed (kolom A "Karakter", satu kolom per varietas);
  4. label kembar diberi penanda fase atau nomor urut; label lain disalin apa adanya;
  5. genotipe berkode galur dikeluarkan (D19), sel ulangan rusak tidak dipakai.

Jalankan dari folder data_evaluasi:  python skrip/buat_workbook_brin.py
"""

from __future__ import annotations

import csv
import statistics
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font

SUMBER = Path("inputs/sumber_brin/Data morfologi Capsicum spp untuk sharing ke Univ Telkom, Bandung.xlsx")
KELUARAN = Path("inputs/B01_brin_morfologi_capsicum.xlsx")
RINCIAN = Path("inputs/sumber_brin/rincian_penyesuaian_B01.csv")
SHEET_KELUARAN = "Karakter Morfologi"

SHEET_KUANT = "Karakter kuantitatif"
SHEET_KUAL = "Karakter Kualitatif"
SHEET_KODE = "Kode scoring karakter kualitati"

# D19: hanya varietas/kultivar bernama. Nama berikut berupa kode galur/aksesi tanpa bukti pelepasan.
DIKELUARKAN_D19 = {"CKR -1", "CKR -2", "CF -1", "TMG", "WNS"}

# Sel ulangan yang tidak dipakai (nilai tidak masuk akal terhadap dua ulangan lain dan karakter terkait).
# (sheet, sel): alasan
SEL_DIKECUALIKAN = {
    (SHEET_KUANT, "O12"): "Genie ulangan 3: diameter batang 19,0 mm (ulangan lain 3,98 dan 4,18); tampak tertukar dengan tinggi batang",
    (SHEET_KUANT, "O13"): "Genie ulangan 3: tinggi batang 3,76 cm (ulangan lain 20 dan 19); tampak tertukar dengan diameter batang",
    (SHEET_KUANT, "AF13"): "Big red ulangan 2: tinggi batang 4,03 cm (ulangan lain 25 dan 20)",
    (SHEET_KUANT, "AF14"): "Big red ulangan 2: panjang daun 2,07 cm lebih kecil dari lebar daun 5,24 cm; blok AF13-AF17 tidak konsisten",
    (SHEET_KUANT, "AF15"): "Big red ulangan 2: lebar daun 5,24 cm lebih besar dari panjang daun 2,07 cm; blok AF13-AF17 tidak konsisten",
    (SHEET_KUANT, "AF16"): "Big red ulangan 2: luas daun 1,03 cm2 (ulangan lain 9,15 dan 10,45)",
    (SHEET_KUANT, "AF17"): "Big red ulangan 2: panjang tangkai daun 1,03 cm sama persis dengan luas daun AF16; blok AF13-AF17 tidak konsisten",
}


@dataclass
class Karakter:
    label: str  # label di workbook keluaran
    label_asli: str
    sheet: str
    baris: int
    fase: str | None
    nilai: dict[str, object] = field(default_factory=dict)  # varietas -> nilai keluaran


def _teks(v) -> str:
    return " ".join(str(v).split())


def _pisah_header(h: str) -> tuple[str, str]:
    spesies, _, varietas = str(h).partition(":")
    return _teks(spesies), _teks(varietas)


def _blok_varietas(ws, baris_header: int, kolom_awal: int) -> list[tuple[str, str, int]]:
    """[(varietas, spesies, kolom pertama ulangan)] dari header gabungan 'Spesies : Varietas'."""
    hasil = []
    for c in range(kolom_awal, ws.max_column + 1):
        v = ws.cell(baris_header, c).value
        if v is not None and ":" in str(v):
            spesies, varietas = _pisah_header(v)
            hasil.append((varietas, spesies, c))
    return hasil


def _baca_kode(ws) -> dict[int, tuple[str, dict[int, str]]]:
    kode: dict[int, tuple[str, dict[int, str]]] = {}
    nomor = None
    for r in range(2, ws.max_row + 1):
        a, b, c, d = (ws.cell(r, k).value for k in range(1, 5))
        if a is not None:
            nomor = int(a)
            kode[nomor] = (_teks(b), {})
        if nomor is not None and c is not None and d is not None:
            kode[nomor][1][int(c)] = _teks(d)
    return kode


def _angka(v) -> float | None:
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    return float(str(v).strip().replace(",", "."))


def _format_angka(x: float) -> float | int:
    x = round(x, 2)
    return int(x) if x == int(x) else x


def bangun(sumber: Path = SUMBER):
    wb = openpyxl.load_workbook(sumber, data_only=True)
    ws_n, ws_q, ws_k = wb[SHEET_KUANT], wb[SHEET_KUAL], wb[SHEET_KODE]
    blok_n = _blok_varietas(ws_n, 1, 4)
    blok_q = _blok_varietas(ws_q, 1, 3)

    urutan: list[str] = []
    spesies: dict[str, str] = {}
    for varietas, sp, _ in blok_n + blok_q:
        if varietas not in urutan:
            urutan.append(varietas)
            spesies[varietas] = sp
    varietas_dipakai = [v for v in urutan if v not in DIKELUARKAN_D19]

    rincian: list[dict] = []
    karakter: list[Karakter] = []

    # --- kuantitatif
    fase = None
    label_n = []
    for r in range(4, ws_n.max_row + 1):
        if ws_n.cell(r, 2).value is not None:
            fase = _teks(ws_n.cell(r, 2).value)
        lab = ws_n.cell(r, 3).value
        if lab is None:
            continue
        label_n.append((r, fase, _teks(lab)))
    hitung = Counter(l.casefold() for _, _, l in label_n)
    for r, fs, lab in label_n:
        karakter.append(Karakter(lab, lab, SHEET_KUANT, r, fs))
    # label kembar: beda fase -> penanda fase; fase sama -> nomor urut
    for kunci, n in hitung.items():
        if n < 2:
            continue
        sama = [k for k in karakter if k.sheet == SHEET_KUANT and k.label_asli.casefold() == kunci]
        if len({k.fase for k in sama}) == len(sama):
            for k in sama:
                k.label = f"{k.label_asli} - fase {k.fase.lower()}"
        else:
            for i, k in enumerate(sama, start=1):
                k.label = f"{k.label_asli} ({i})"

    for k in [k for k in karakter if k.sheet == SHEET_KUANT]:
        for varietas, sp, c in blok_n:
            sel = [ws_n.cell(k.baris, c + i) for i in range(3)]
            nilai, dipakai, catatan = [], [], []
            for i, s in enumerate(sel):
                x = _angka(s.value)
                nilai.append(s.value)
                if x is None:
                    continue
                if isinstance(s.value, str):
                    catatan.append(f"{s.coordinate} tersimpan sebagai teks '{s.value}', dibaca sebagai angka")
                alasan = SEL_DIKECUALIKAN.get((SHEET_KUANT, s.coordinate))
                if alasan:
                    catatan.append(f"{s.coordinate} tidak dipakai: {alasan}")
                    continue
                dipakai.append(x)
            hasil = _format_angka(statistics.mean(dipakai)) if dipakai else None
            status = "dikeluarkan_D19" if varietas in DIKELUARKAN_D19 else ("kosong_di_sumber" if hasil is None else "rata_rata")
            if varietas not in DIKELUARKAN_D19 and hasil is not None:
                k.nilai[varietas] = hasil
            rincian.append(dict(
                sheet=k.sheet, baris_sumber=k.baris, sel_sumber=f"{sel[0].coordinate}:{sel[2].coordinate}",
                karakter_asli=k.label_asli, karakter_keluaran=k.label, varietas=varietas,
                ulangan_1=nilai[0], ulangan_2=nilai[1], ulangan_3=nilai[2],
                ulangan_dipakai=len(dipakai), nilai_keluaran=hasil if varietas not in DIKELUARKAN_D19 else None,
                cara=status, catatan="; ".join(catatan),
            ))

    # --- kualitatif
    kode = _baca_kode(ws_k)
    for r in range(4, ws_q.max_row + 1):
        lab = ws_q.cell(r, 2).value
        if lab is None:
            continue
        nomor = int(ws_q.cell(r, 1).value)
        nama_kode, arti = kode[nomor]
        k = Karakter(_teks(lab), _teks(lab), SHEET_KUAL, r, None)
        karakter.append(k)
        for varietas, sp, c in blok_q:
            sel = [ws_q.cell(r, c + i) for i in range(3)]
            nilai = [s.value for s in sel]
            ada = [int(v) for v in nilai if v is not None]
            catatan = []
            hasil = None
            if ada:
                frek = Counter(ada).most_common()
                if len(frek) > 1 and frek[0][1] == frek[1][1]:
                    raise ValueError(f"modus seri: {varietas} {lab} {ada}")
                skor = frek[0][0]
                if skor not in arti:
                    raise ValueError(f"kode {skor} tidak ada di sheet kode untuk {nama_kode}")
                hasil = arti[skor]
                if len(set(ada)) > 1:
                    catatan.append(f"ulangan berbeda {ada}, dipakai modus {skor}")
                catatan.append(f"kode {skor} -> '{hasil}' (sheet kode no. {nomor}: {nama_kode[:60]})")
            status = "dikeluarkan_D19" if varietas in DIKELUARKAN_D19 else ("kosong_di_sumber" if hasil is None else "kode_ke_teks")
            if varietas not in DIKELUARKAN_D19 and hasil is not None:
                k.nilai[varietas] = hasil
            rincian.append(dict(
                sheet=k.sheet, baris_sumber=r, sel_sumber=f"{sel[0].coordinate}:{sel[2].coordinate}",
                karakter_asli=k.label_asli, karakter_keluaran=k.label, varietas=varietas,
                ulangan_1=nilai[0], ulangan_2=nilai[1], ulangan_3=nilai[2],
                ulangan_dipakai=len(ada), nilai_keluaran=hasil if varietas not in DIKELUARKAN_D19 else None,
                cara=status, catatan="; ".join(catatan),
            ))

    labels = [k.label.casefold() for k in karakter]
    dup = [l for l, n in Counter(labels).items() if n > 1]
    if dup:
        raise ValueError(f"label keluaran masih kembar: {dup}")
    return varietas_dipakai, spesies, karakter, rincian


def tulis(varietas, spesies, karakter, rincian, keluaran: Path = KELUARAN, path_rincian: Path = RINCIAN):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = SHEET_KELUARAN
    ws.append(["Karakter", *varietas])
    ws.append(["Spesies", *[spesies[v] for v in varietas]])
    for k in karakter:
        ws.append([k.label, *[k.nilai.get(v) for v in varietas]])
    for c in ws[1]:
        c.font = Font(bold=True)
    ws.column_dimensions["A"].width = 46
    for col in ws.iter_cols(min_col=2, max_col=ws.max_column):
        ws.column_dimensions[col[0].column_letter].width = 16
        for c in col:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B2"
    keluaran.parent.mkdir(parents=True, exist_ok=True)
    wb.save(keluaran)

    with open(path_rincian, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rincian[0]))
        w.writeheader()
        w.writerows(rincian)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--timpa", action="store_true",
                    help="tulis ulang B01 walau sudah ada (hash berubah; gold B01 harus dibuat ulang)")
    args = ap.parse_args()
    if KELUARAN.exists() and not args.timpa:
        raise SystemExit(f"{KELUARAN} sudah ada dan dibekukan untuk gold B01; pakai --timpa bila memang perlu dibuat ulang")
    varietas, spesies, karakter, rincian = bangun()
    tulis(varietas, spesies, karakter, rincian)
    terisi = sum(len(k.nilai) for k in karakter)
    print(f"{KELUARAN}: {len(varietas)} varietas, {len(karakter) + 1} baris karakter (termasuk Spesies), {terisi} sel nilai")
    print(f"{RINCIAN}: {len(rincian)} baris rincian")


if __name__ == "__main__":
    main()
