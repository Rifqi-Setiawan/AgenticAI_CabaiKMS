"""Sensitivitas skor B01 terhadap keputusan gold yang bisa diperdebatkan (revisi reviewer v29, R1.6C). Tanpa LLM.

Gold ketat (terverifikasi, D29): karakter "fase vegetatif" = NO_MATCH, karena deskriptor IPGRI 1995 mengukur tinggi
tanaman, ukuran daun, dsb. saat buah pertama masak (fase generatif); karakter bibit (hipokotil, kotiledon) dan
"Kedudukan daun" = NO_MATCH.
Gold longgar: setiap "<karakter> - fase vegetatif" yang padanan fase generatifnya ONE_TO_ONE dianggap boleh dipetakan
ke baris yang sama (kualifikasi fase diabaikan). Karakter bibit dan "Kedudukan daun" tetap NO_MATCH.
Catatan: pada gold longgar, nilai fase vegetatif dan generatif jatuh ke sel yang sama untuk satu varietas, jadi satu
nilai menimpa yang lain; gold longgar hanya dipakai sebagai analisis sensitivitas.

Skor: tulisan otomatis (tau 0,6 dan 0,85) per run sah B01, definisi sama dengan revisi_ambang_heldout.py.

Jalankan dari folder data_evaluasi:
  python -I skrip/revisi_sensitivitas_gold_b01.py --out hasil_eksperimen/revisi_reviewer_2026-12-14/sensitivitas_gold_b01
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import revisi_ambang_heldout as ra  # noqa: E402

TAUS = (0.6, 0.85)


def longgar(items):
    by = {re.sub(r"\s+", " ", i["atribut"]).strip().lower(): i for i in items}
    out, diubah = [], []
    for i in items:
        j = dict(i)
        a = re.sub(r"\s+", " ", i["atribut"]).strip().lower()
        if "fase vegetatif" in a and i["gold_status"] == "NO_MATCH":
            gen = by.get(a.replace("fase vegetatif", "fase generatif"))
            if gen and gen["gold_status"] == "ONE_TO_ONE":
                j["gold_status"], j["gold_key"] = "ONE_TO_ONE", gen["gold_key"]
                diubah.append((i["atribut"], gen["gold_key"]))
        out.append(j)
    return out, diubah


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    runs = [r for r in ra.RUNS if r[0] == "B01"]
    for p in sorted(Path(".").glob(ra.EXTRA_RUN_GLOB)):
        if any((p / f"rep{r}" / "atribut" / "B01").exists() for r in ra.se.reps_di(p)):
            runs.append(("B01", p.name.split("_")[0], str(p)))
    hasil, md = [], ["# Sensitivitas skor B01: gold ketat vs longgar (fase vegetatif)", "",
                     "Dihasilkan oleh `skrip/revisi_sensitivitas_gold_b01.py`. Sel = presisi / recall / F1 tulisan otomatis "
                     "(salah tulis).", "", "| Run | Rep | τ | Gold ketat | Gold longgar |", "|---|---|---|---|---|"]
    diubah = []
    for ds, label, root in runs:
        for rep in ra.run_sah(ds, root):
            items, _ = ra.load_run(ds, root, rep)
            lg, diubah = longgar(items)
            for tau in TAUS:
                k, l = ra.titik(items, tau), ra.titik(lg, tau)
                hasil.append({"run": label, "rep": rep, "tau": tau, "ketat": k, "longgar": l})
                md.append(f"| {label} | {rep} | {tau} | {k['precision']:.3f} / {k['recall']:.3f} / {k['f1']:.3f} ({k['salah']}) | "
                          f"{l['precision']:.3f} / {l['recall']:.3f} / {l['f1']:.3f} ({l['salah']}) |")
    md += ["", f"Butir yang diubah pada gold longgar ({len(diubah)}): " + "; ".join(f"{x} → {k}" for x, k in diubah)]
    (out / "skor.json").write_text(json.dumps({"hasil": hasil, "diubah": diubah}, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "LAPORAN.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
