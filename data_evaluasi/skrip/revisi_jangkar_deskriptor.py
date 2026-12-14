"""Jangkar deskriptor standar untuk referensi pemetaan (revisi reviewer v29, R1.6). Tanpa LLM.

Membaca verifikasi_gold/jangkar_deskriptor_template.csv (baris template -> IPGRI 1995 / UPOV TG/76/9, diperiksa
terhadap teks PDF kedua standar pada 14 Des 2026) lalu menghitung berapa butir gold ONE_TO_ONE di setiap dataset
yang baris tujuannya punya padanan standar (persis / dekat / tidak ada). Baris yang tidak ada di standar hanya dapat
dibenarkan lewat label dan contoh nilai template; butir inilah yang paling bergantung pada penilaian penulis.

  python -I skrip/revisi_jangkar_deskriptor.py --out hasil_eksperimen/revisi_reviewer_2026-12-14/jangkar_deskriptor
"""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
from src.schema.canonical import CanonicalSchema  # noqa: E402

GOLD = [("R02", "gold/final/gold_semua_dataset_final.csv"), ("N07", "gold/final/gold_semua_dataset_final.csv"),
        ("N08", "gold/final/gold_semua_dataset_final.csv"), ("N09", "gold/final/gold_semua_dataset_final.csv"),
        ("P01", "gold/gold_P01_P02_pvt.csv"), ("B01", "gold/gold_B01_brin.csv")]


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    schema = CanonicalSchema.from_template()
    jangkar = {r["canonical_key"]: r for r in read("verifikasi_gold/jangkar_deskriptor_template.csv")}
    keys = [r.canonical_key for r in schema.rows]
    hilang = [k for k in keys if k not in jangkar]
    asing = [k for k in jangkar if schema.row_by_key(k) is None]
    if hilang or asing:
        raise SystemExit(f"tabel jangkar tidak sinkron dengan template: hilang={hilang} asing={asing}")
    baris = Counter(jangkar[k]["kecocokan"] for k in keys)
    hasil, md = {"baris_template": dict(baris), "n_baris": len(keys)}, []
    md += ["# Jangkar deskriptor standar untuk referensi pemetaan", "",
           "Sumber: IPGRI, AVRDC, CATIE (1995) *Descriptors for Capsicum*; UPOV TG/76/9 (2024-08-09). Tabel per baris: "
           "`verifikasi_gold/jangkar_deskriptor_template.csv`. Dihasilkan oleh `skrip/revisi_jangkar_deskriptor.py`.", "",
           f"Baris template ({len(keys)}): " + ", ".join(f"{k} {v}" for k, v in sorted(baris.items())), "",
           "| Dataset | Butir ONE_TO_ONE | Persis | Dekat | Tidak ada di standar | Berjangkar (persis+dekat) |",
           "|---|---|---|---|---|---|"]
    for ds, path in GOLD:
        g = [x for x in read(path) if x["dataset_id"] == ds and x["gold_status"] == "ONE_TO_ONE"]
        c = Counter(jangkar[x["gold_canonical_keys"]]["kecocokan"] for x in g)
        n = len(g)
        hasil[ds] = {"n": n, **c}
        md.append(f"| {ds} | {n} | {c['persis']} | {c['dekat']} | {c['tidak_ada']} | "
                  f"{(c['persis'] + c['dekat']) / n:.2f} |")
    tot = Counter()
    for ds, _ in GOLD:
        tot.update({k: v for k, v in hasil[ds].items()})
    hasil["total"] = dict(tot)
    md.append(f"| Total | {tot['n']} | {tot['persis']} | {tot['dekat']} | {tot['tidak_ada']} | "
              f"{(tot['persis'] + tot['dekat']) / tot['n']:.2f} |")
    (out / "skor.json").write_text(json.dumps(hasil, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "LAPORAN.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
