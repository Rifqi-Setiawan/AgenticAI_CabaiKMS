"""Ringkasan MagnetoLLM-BGE diulang (revisi reviewer v29, R1.7). Tanpa LLM.

Membaca per_butir_magneto_llm_*.csv: P01 ulangan 1 = run 16 Nov (banding_p01_2026-11-16/magneto_llm_octa), ulangan 2-3
dan B01 1-3 = run 14 Des (revisi_reviewer_2026-12-14/banding_ulang/magneto_llm). Metrik pada ambang dev D27 (0,85):
P/R/F1/NULL R tulisan otomatis, rata-rata ± SD; juga sweep ambang (ditulis/salah) untuk dibandingkan dengan sistem.

  python -I skrip/revisi_magneto_ulang.py --out hasil_eksperimen/revisi_reviewer_2026-12-14/banding_ulang
"""
import argparse
import csv
import json
import statistics as st
import sys
from pathlib import Path

R = Path("hasil_eksperimen")
SUMBER = {"P01": [R / "banding_p01_2026-11-16/magneto_llm_octa/per_butir_magneto_llm_p01.csv"]
         + sorted((R / "revisi_reviewer_2026-12-14/banding_ulang/magneto_llm").glob("per_butir_magneto_llm_p01_u*.csv")),
          "B01": sorted((R / "revisi_reviewer_2026-12-14/banding_ulang/magneto_llm").glob("per_butir_magneto_llm_b01_u*.csv"))}
AMBANG_DEV = 0.85
TAUS = (0.6, 0.7, 0.8, 0.85, 0.9, 0.95)


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def metrik(rows, tau):
    t = [r for r in rows if r["gold_status"] == "ONE_TO_ONE"]
    n = [r for r in rows if r["gold_status"] == "NO_MATCH"]
    w = [r for r in rows if r["top1"] and float(r["skor"]) >= tau]
    ok = sum(1 for r in w if r["gold_status"] == "ONE_TO_ONE" and r["top1"] == r["gold_key"])
    p = ok / len(w) if w else 0.0
    rec = ok / len(t)
    f1 = 2 * p * rec / (p + rec) if p + rec else 0.0
    nr = sum(1 for r in n if not (r["top1"] and float(r["skor"]) >= tau)) / len(n)
    return {"ditulis": len(w), "salah": len(w) - ok, "precision": p, "recall": rec, "f1": f1, "null_recall": nr}


def ms(xs):
    return (st.mean(xs), st.stdev(xs) if len(xs) > 1 else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    out = Path(ap.parse_args().out)
    hasil = {}
    md = ["# MagnetoLLM-BGE diulang pada workbook held-out", "",
          "Dihasilkan oleh `skrip/revisi_magneto_ulang.py`. Ambang dev D27 = 0,85. P01 ulangan 1 = run 16 Nov.", "",
          "| Workbook | Run | P | R | F1 | NULL R | Ditulis/salah per τ " + " ".join(f"{t}" for t in TAUS) + " |",
          "|---|---|---|---|---|---|---|"]
    for ds, files in SUMBER.items():
        per = [(f.name, metrik(read(f), AMBANG_DEV), [metrik(read(f), t) for t in TAUS]) for f in files if f.exists()]
        if not per:
            continue
        for nama, m, sw in per:
            md.append(f"| {ds} | {nama} | {m['precision']:.3f} | {m['recall']:.3f} | {m['f1']:.3f} | "
                      f"{m['null_recall']:.3f} | " + " ".join(f"{x['ditulis']}/{x['salah']}" for x in sw) + " |")
        agg = {k: ms([m[k] for _, m, _ in per]) for k in ("precision", "recall", "f1", "null_recall", "ditulis", "salah")}
        sweep = {str(t): {k: st.mean(sw[i][k] for _, _, sw in per) for k in ("ditulis", "salah", "f1")}
                 for i, t in enumerate(TAUS)}
        hasil[ds] = {"n_run": len(per), "pada_ambang_dev": {k: {"mean": round(a, 3), "sd": round(b, 3)}
                                                            for k, (a, b) in agg.items()}, "sweep": sweep}
        md.append(f"| {ds} | rata-rata {len(per)} run | {agg['precision'][0]:.3f} | {agg['recall'][0]:.3f} | "
                  f"{agg['f1'][0]:.3f} ± {agg['f1'][1]:.3f} | {agg['null_recall'][0]:.3f} | "
                  + " ".join(f"{sweep[str(t)]['ditulis']:.1f}/{sweep[str(t)]['salah']:.1f}" for t in TAUS) + " |")
    (out / "ringkasan_magneto_llm_ulang.json").write_text(json.dumps(hasil, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "LAPORAN_MAGNETO_ULANG.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
