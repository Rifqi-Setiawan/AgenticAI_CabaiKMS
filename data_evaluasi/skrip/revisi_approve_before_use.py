"""Kontrafaktual approve-before-use dan kriteria cek manual baris baru (revisi reviewer v29, R1.3 dan R2.6). Tanpa LLM.

Sumber: run ekstensi skema 17 Nov 2026 (`hasil_eksperimen/ekstensi_skema_2026-11-17/`, satu lintasan
R02 -> N07 -> N08 -> N09 -> P01, mode adaptif) dan lembar penilaian 72 baris akuisisi.

Kebijakan yang disimulasikan (approve-before-use): setiap penulisan ke baris akuisisi yang masih provisional, dan setiap
penulisan yang lahir dari langkah akuisisi (NEW_ROW atau MERGED_TO, termasuk penggabungan ke baris template), ditahan
di antrean review sampai kurator menyetujui baris itu. Penulisan biasa ke baris template tidak berubah.

Kriteria cek manual (C1-C4) per baris akuisisi:
  C1 karakteristik: baris menggambarkan karakter tanaman/agronomi/lingkungan tumbuh yang teramati (bukan identitas,
     lokasi, tanggal, catatan).
  C2 label tepat: label Indonesia setia pada makna atribut sumber.
  C3 satu makna: semua atribut yang digabung ke baris itu bermakna sama.
  C4 bukan duplikat: tidak ada baris template yang sudah bermakna sama (kolom seharusnya_gabung_ke kosong).
  Lolos = C1 dan C2 dan C3 dan C4.

Jalankan dari folder data_evaluasi:
  python -I skrip/revisi_approve_before_use.py --out hasil_eksperimen/revisi_reviewer_2026-12-14/approve_before_use
"""
import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent))
import hitung_metrik as hm  # noqa: E402
import konversi_ui as ku  # noqa: E402
from src.schema.canonical import CanonicalSchema  # noqa: E402

EXT = Path("hasil_eksperimen/ekstensi_skema_2026-11-17")
ORDER = ["R02", "N07", "N08", "N09", "P01"]
LEMBAR = EXT / "skor" / "lembar_penilaian_baris_baru_terisi.csv"
TKEYS = {r.canonical_key for r in CanonicalSchema.from_template().rows}


def read(p, delim=","):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=delim))


def gold_all():
    return read("gold/final/gold_semua_dataset_final.csv") + [
        g for g in read("gold/gold_P01_P02_pvt.csv") if g["dataset_id"] == "P01"]


def load(ds, gold):
    f = EXT / "rep1" / ("atribut_n08var" if ds == "N08" else "atribut") / ds / "mapping.csv"
    exact = {(g["dataset_id"], g["source_attribute_display"].strip()): g for g in gold}
    fuzzy = {}
    for g in gold:
        fuzzy.setdefault((g["dataset_id"], ku.norm(g["source_attribute_display"])), []).append(g)
    out = []
    for r in read(f):
        disp = r["source_attribute_display"].strip()
        g = exact.get((ds, disp))
        if g is None:
            c = fuzzy.get((ds, ku.norm(disp)), [])
            g = c[0] if len(c) == 1 else None
        prop = (r.get("proposed_target_canonical_key") or "").strip()
        acq = (r.get("acquisition_status") or "").split(":")[0].strip()
        write = (r.get("canonical_write") or "").strip().lower() in ("true", "1")
        out.append({"disp": disp, "gold": g["gold_status"] if g else "TANPA_GOLD",
                    "gkey": g["gold_canonical_keys"] if g else "", "prop": prop, "acq": acq, "write": write,
                    "ke_akuisisi": bool(prop) and prop not in TKEYS, "dari_akuisisi": acq in ("NEW_ROW", "MERGED_TO")})
    return out


def ditahan(r):
    return r["write"] and (r["ke_akuisisi"] or r["dari_akuisisi"])


def metrik_template(rows, kebijakan):
    """F1 template (60 baris). kebijakan: 'adaptif' (apa adanya) atau 'abu' (approve-before-use)."""
    items = []
    for r in rows:
        if r["gold"] not in ("ONE_TO_ONE", "NO_MATCH"):
            continue
        p = r["prop"] if r["write"] else ""
        if kebijakan == "abu" and ditahan(r):
            p = ""
        if p not in TKEYS:
            p = ""
        items.append({"gold_status": r["gold"], "gold_key": r["gkey"], "pred_key": p})
    return hm.attr_metrics(items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    gold = gold_all()

    lembar = read(LEMBAR, ";")
    kol = {k.split(" ")[0]: k for k in lembar[0]}
    nilai = {}
    for b in lembar:
        if not b[kol["jenis"]].strip():
            continue  # 2 baris tidak dinilai (lihat skor_f2d.md)
        c1 = b[kol["jenis"]].strip() in ("tanaman", "lingkungan", "agronomi")
        c2 = b[kol["label_tepat"]].strip() == "Y"
        c3 = b[kol["grup_benar"]].strip() == "Y"
        c4 = not b[kol["seharusnya_gabung_ke"]].strip()
        nilai[b["canonical_key"]] = {"C1": c1, "C2": c2, "C3": c3, "C4": c4, "lolos": c1 and c2 and c3 and c4}
    gagal = {k for k, v in nilai.items() if not v["lolos"]}

    hasil = {"kriteria": {}, "per_workbook": {}, "total": {}}
    for c in ("C1", "C2", "C3", "C4", "lolos"):
        hasil["kriteria"][c] = sum(v[c] for v in nilai.values())
    hasil["kriteria"]["dinilai"] = len(nilai)

    md = ["# Approve-before-use (kontrafaktual) dan kriteria cek manual baris baru", "",
          "Dihasilkan oleh `skrip/revisi_approve_before_use.py` dari run ekstensi skema 17 Nov 2026 (tanpa LLM).", "",
          "## Kriteria cek manual (70 baris dinilai, satu penilai)", "",
          "| Kriteria | Definisi | Lolos |", "|---|---|---|",
          f"| C1 | karakter tanaman/agronomi/lingkungan yang teramati | {hasil['kriteria']['C1']} |",
          f"| C2 | label Indonesia setia pada makna sumber | {hasil['kriteria']['C2']} |",
          f"| C3 | atribut yang digabung bermakna sama | {hasil['kriteria']['C3']} |",
          f"| C4 | bukan duplikat baris template | {hasil['kriteria']['C4']} |",
          f"| Semua | C1-C4 | {hasil['kriteria']['lolos']} |", "",
          "## Dampak approve-before-use per workbook", "",
          "| Workbook | Tulisan adaptif | Ditahan ke review | Ditahan, ke baris yang gagal cek | Ditahan, gold ONE_TO_ONE template | "
          "F1 template adaptif | F1 template approve-before-use | P adaptif → abu |",
          "|---|---|---|---|---|---|---|---|"]
    tot = {"tulis": 0, "tahan": 0, "tahan_gagal": 0, "tahan_o2o": 0}
    for ds in ORDER:
        rows = load(ds, gold)
        tulis = sum(r["write"] for r in rows)
        tahan = [r for r in rows if ditahan(r)]
        tahan_gagal = [r for r in tahan if r["prop"] in gagal]
        tahan_o2o = [r for r in tahan if r["gold"] == "ONE_TO_ONE"]
        m_ad, m_abu = metrik_template(rows, "adaptif"), metrik_template(rows, "abu")
        hasil["per_workbook"][ds] = {"tulis": tulis, "ditahan": len(tahan), "ditahan_ke_baris_gagal_cek": len(tahan_gagal),
                                     "ditahan_gold_one_to_one": [(r["disp"], r["gkey"], r["prop"], r["acq"]) for r in tahan_o2o],
                                     "f1_adaptif": m_ad, "f1_abu": m_abu}
        tot["tulis"] += tulis
        tot["tahan"] += len(tahan)
        tot["tahan_gagal"] += len(tahan_gagal)
        tot["tahan_o2o"] += len(tahan_o2o)
        md.append(f"| {ds} | {tulis} | {len(tahan)} | {len(tahan_gagal)} | {len(tahan_o2o)} | {m_ad['f1']:.3f} | {m_abu['f1']:.3f} | "
                  f"{m_ad['precision']:.3f} → {m_abu['precision']:.3f} |")
    hasil["total"] = tot
    md += [f"| Total | {tot['tulis']} | {tot['tahan']} | {tot['tahan_gagal']} | {tot['tahan_o2o']} | | | |", "",
           "Butir gold ONE_TO_ONE yang ditahan (atribut → usulan, status akuisisi):", ""]
    for ds, v in hasil["per_workbook"].items():
        for d, gk, p, acq in v["ditahan_gold_one_to_one"]:
            md.append(f"- {ds}: {d} (gold {gk}) → {p} [{acq or 'pakai ulang baris akuisisi'}]")
    md += ["", "Catatan: F1 template approve-before-use dihitung sebelum kurator meninjau antrean. Setelah kurator "
           "menyetujui/menggabungkan baris, penulisan yang ditahan diputar ulang secara deterministik (replay) tanpa "
           "panggilan LLM baru."]

    (out / "skor.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "LAPORAN.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
