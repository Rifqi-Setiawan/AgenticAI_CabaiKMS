"""Sweep ambang keyakinan dan risk-coverage pada workbook held-out P01 dan B01 (revisi reviewer v29, R1.2 dan R2.2/5).

Tanpa panggilan LLM baru: memakai mapping.csv run yang sudah ada.

Definisi (sama dengan risk_coverage_cluster.py):
  Pada ambang tau, sistem MENULIS butir bila prediksi tidak kosong, verifier tidak menolak, dan skor >= tau
  (exact-name = 1.0). coverage = ditulis / semua butir; risk = salah / ditulis; tulisan benar hanya bila gold
  ONE_TO_ONE dan prediksi = gold_key; menulis ke butir NO_MATCH = salah.
  coverage ternormalisasi = tulisan benar / butir bertarget (= recall tulisan otomatis).
  Hubungan: presisi = 1 - risk; recall = coverage * N / T * (1 - risk).
Pemeriksaan: pada tau = 0.6 jumlah butir ditulis harus sama dengan AUTO_ACCEPT di mapping.csv.

Run sah dicari otomatis: rep dengan meta.json status ok dan tanpa butir dinilai yang gagal dipanggil LLM
(aturan skor_brin.galat_llm). Run baru cukup ditambahkan ke folder harness lalu skrip dijalankan ulang.

Jalankan dari folder data_evaluasi:
  python -I skrip/revisi_ambang_heldout.py --out hasil_eksperimen/revisi_reviewer_2026-12-14/ambang
"""
import argparse
import csv
import json
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import skor_atribut_e2e as se  # noqa: E402
import skor_brin as sb  # noqa: E402

GOLD = {"P01": "gold/gold_P01_P02_pvt.csv", "B01": "gold/gold_B01_brin.csv"}
# (workbook, label run, folder harness). Rep dicari di dalam folder.
RUNS = [
    ("P01", "2026-11-07", "hasil_eksperimen/hasil_harness/2026-11-07_P01"),
    ("P01", "2026-12-13", "hasil_eksperimen/hasil_harness/2026-12-13_P01"),
    ("B01", "2026-12-13", "hasil_eksperimen/hasil_harness/2026-12-13_B01"),
]
EXTRA_RUN_GLOB = "hasil_eksperimen/hasil_harness/2026-12-1[4-9]_*"  # run tambahan revisi (P01/B01)
MAGNETO_P01 = "hasil_eksperimen/banding_p01_2026-11-16/magneto_llm_octa/per_butir_magneto_llm_p01.csv"
TAUS = (0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.0)
TAU_PROD = 0.6


def gold_index(ds):
    gold = se.read(GOLD[ds])
    gold = [g for g in gold if g["dataset_id"] == ds]
    exact = {g["source_attribute_display"].strip(): g for g in gold}
    fuzzy = {}
    for g in gold:
        fuzzy.setdefault(se.ku.norm(g["source_attribute_display"]), []).append(g)

    def find(disp):
        g = exact.get((disp or "").strip())
        if g is None:
            c = fuzzy.get(se.ku.norm(disp), [])
            g = c[0] if len(c) == 1 else None
        return g
    return gold, find


def fnum(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def load_run(ds, root, rep):
    gold, find = gold_index(ds)
    f = Path(root) / f"rep{rep}" / "atribut" / ds / "mapping.csv"
    items, auto = {}, 0
    for r in se.read(f):
        g = find(r["source_attribute_display"])
        if g is None or g["gold_status"] not in ("ONE_TO_ONE", "NO_MATCH"):
            continue
        method = (r.get("mapping_method") or "").lower()
        pred = (r.get("proposed_target_canonical_key") or "").strip()
        ver = (r.get("verifier_status") or "").upper()
        if ver in ("REJECT", "REJECTED", "FAIL"):
            pred = ""
        skor = 1.0 if method.startswith("exact") else fnum(r.get("confidence"))
        items[g["mapping_item_id"]] = {"id": g["mapping_item_id"], "atribut": g["source_attribute_display"],
                                       "gold_status": g["gold_status"], "gold_key": g["gold_canonical_keys"],
                                       "pred": pred, "skor": skor, "status": r.get("acceptance_status", "")}
        auto += r.get("acceptance_status") == "AUTO_ACCEPT"
    for g in gold:  # butir dinilai yang tidak muncul di mapping = tidak ditulis
        if g["gold_status"] in ("ONE_TO_ONE", "NO_MATCH") and g["mapping_item_id"] not in items:
            items[g["mapping_item_id"]] = {"id": g["mapping_item_id"], "atribut": g["source_attribute_display"],
                                           "gold_status": g["gold_status"], "gold_key": g["gold_canonical_keys"],
                                           "pred": "", "skor": 0.0, "status": "TIDAK_DIHASILKAN"}
    return list(items.values()), auto


def load_magneto_p01():
    gold, find = gold_index("P01")
    out = {}
    for r in se.read(MAGNETO_P01):
        g = find(r["atribut"])
        if g is None or g["gold_status"] not in ("ONE_TO_ONE", "NO_MATCH"):
            continue
        out[g["mapping_item_id"]] = {"id": g["mapping_item_id"], "atribut": g["source_attribute_display"],
                                     "gold_status": g["gold_status"], "gold_key": g["gold_canonical_keys"],
                                     "pred": (r.get("top1") or "").strip(), "skor": fnum(r.get("skor")),
                                     "status": ""}
    return list(out.values())


def benar(i):
    return i["gold_status"] == "ONE_TO_ONE" and i["pred"] == i["gold_key"]


def titik(items, tau):
    n = len(items)
    t = sum(1 for i in items if i["gold_status"] == "ONE_TO_ONE")
    w = [i for i in items if i["pred"] and i["skor"] >= tau - 1e-9]
    ok = sum(1 for i in w if benar(i))
    p = ok / len(w) if w else 1.0
    r = ok / t if t else 0.0
    return {"tau": tau, "n": n, "target": t, "ditulis": len(w), "benar": ok, "salah": len(w) - ok,
            "precision": p, "recall": r, "f1": 0.0 if p + r == 0 else 2 * p * r / (p + r),
            "coverage": len(w) / n if n else 0.0, "coverage_norm": r, "coverage_maks": t / n if n else 0.0,
            "risk": 1 - p if w else 0.0, "review": n - len(w)}


def kurva(items):
    taus = sorted({i["skor"] for i in items if i["pred"]}, reverse=True)
    return [titik(items, t) for t in taus]


def item_level(items):
    """F1 tingkat butir seperti di paper v28 (semua prediksi tidak kosong dihitung, termasuk yang masuk review)."""
    return titik(items, -1.0)


def run_sah(ds, root):
    gold = se.read(GOLD[ds])
    out = []
    for rep in se.reps_di(root):
        m = sb.meta(root, rep, ds)
        if not m or m.get("status") != "ok":
            continue
        _, gagal_dinilai = sb.galat_llm(root, rep, ds, gold)
        if gagal_dinilai:
            continue
        out.append(rep)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    runs = list(RUNS)
    for p in sorted(Path(".").glob(EXTRA_RUN_GLOB)):
        for ds in ("P01", "B01"):
            if any((p / f"rep{r}" / "atribut" / ds).exists() for r in se.reps_di(p)):
                runs.append((ds, p.name.split("_")[0], str(p)))

    hasil, md = {"runs": [], "magneto_p01": None}, []
    md += ["# Sweep ambang dan risk-coverage pada workbook held-out (P01, B01)", "",
           "Dihasilkan oleh `skrip/revisi_ambang_heldout.py` (tanpa panggilan LLM). Menulis = prediksi tidak kosong, "
           "verifier lolos, skor >= ambang (exact-name = 1,0). Coverage = ditulis / semua butir; coverage ternormalisasi = "
           "tulisan benar / butir bertarget.", ""]

    sweep_rows = []
    for ds, label, root in runs:
        for rep in run_sah(ds, root):
            items, auto = load_run(ds, root, rep)
            pts = {tau: titik(items, tau) for tau in TAUS}
            cek = pts[TAU_PROD]["ditulis"] == auto
            il = item_level(items)
            rec = {"workbook": ds, "run": label, "rep": rep, "root": root, "auto_accept_mapping_csv": auto,
                   "cek_ambang_0_6": cek, "item_level_v28": il, "sweep": pts, "kurva": kurva(items),
                   "salah_0_6": [{"atribut": i["atribut"], "gold": f"{i['gold_status']} {i['gold_key']}".strip(),
                                  "pred": i["pred"], "skor": i["skor"]}
                                 for i in items if i["pred"] and i["skor"] >= TAU_PROD and not benar(i)]}
            hasil["runs"].append(rec)
            for tau, p in pts.items():
                sweep_rows.append({"workbook": ds, "run": label, "rep": rep, **p})

    mag = load_magneto_p01()
    hasil["magneto_p01"] = {"sweep": {tau: titik(mag, tau) for tau in TAUS}, "kurva": kurva(mag),
                            "ambang_dev_0_85": titik(mag, 0.85)}
    for tau, p in hasil["magneto_p01"]["sweep"].items():
        sweep_rows.append({"workbook": "P01", "run": "MagnetoLLM-BGE 2026-11-16", "rep": 1, **p})

    # Tabel per run
    md += ["## Per run: ambang vs ditulis / salah / presisi / recall", "",
           "| Workbook | Run | Rep | Cek 0,6 = AUTO_ACCEPT | " + " | ".join(f"τ={t}" for t in TAUS) + " |",
           "|---|---|---|---|" + "---|" * len(TAUS)]
    for r in hasil["runs"]:
        sel = " | ".join(f"{r['sweep'][t]['ditulis']}/{r['sweep'][t]['salah']}" for t in TAUS)
        md.append(f"| {r['workbook']} | {r['run']} | {r['rep']} | {'ya' if r['cek_ambang_0_6'] else 'TIDAK'} | {sel} |")
    m = hasil["magneto_p01"]["sweep"]
    md.append("| P01 | MagnetoLLM-BGE | 1 | - | " + " | ".join(f"{m[t]['ditulis']}/{m[t]['salah']}" for t in TAUS) + " |")
    md += ["", "Sel = ditulis otomatis / salah tulis.", ""]

    # Rata-rata per workbook
    md += ["## Rata-rata per workbook (semua run sah sistem)", "",
           "| Workbook | Jumlah run | τ | Ditulis | Salah | Presisi | Recall | F1 | Coverage | Coverage maks | Review |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    rata = {}
    for ds in ("P01", "B01"):
        rs = [r for r in hasil["runs"] if r["workbook"] == ds]
        if not rs:
            continue
        rata[ds] = {}
        for tau in TAUS:
            ps = [r["sweep"][tau] for r in rs]
            agg = {k: st.mean(p[k] for p in ps) for k in ("ditulis", "salah", "precision", "recall", "f1",
                                                         "coverage", "coverage_maks", "review")}
            agg["sd_f1"] = st.pstdev([p["f1"] for p in ps]) if len(ps) > 1 else 0.0
            agg["sd_salah"] = st.pstdev([p["salah"] for p in ps]) if len(ps) > 1 else 0.0
            agg["n_run"] = len(ps)
            rata[ds][tau] = agg
            md.append(f"| {ds} | {len(ps)} | {tau} | {agg['ditulis']:.1f} | {agg['salah']:.1f} ± {agg['sd_salah']:.1f} | "
                      f"{agg['precision']:.3f} | {agg['recall']:.3f} | {agg['f1']:.3f} ± {agg['sd_f1']:.3f} | "
                      f"{agg['coverage']:.3f} | {agg['coverage_maks']:.3f} | {agg['review']:.1f} |")
    hasil["rata_per_workbook"] = rata

    md += ["", "## F1 tingkat butir (definisi v28) vs F1 tulisan otomatis (τ = 0,6)", "",
           "F1 v28 menghitung semua prediksi tidak kosong, termasuk yang keyakinannya < 0,6 dan masuk review. "
           "F1 tulisan otomatis hanya menghitung yang benar-benar ditulis tanpa review.", "",
           "| Workbook | Run | Rep | P / R / F1 (v28) | P / R / F1 (tulisan otomatis) |", "|---|---|---|---|---|"]
    for r in hasil["runs"]:
        a1, a2 = r["item_level_v28"], r["sweep"][TAU_PROD]
        md.append(f"| {r['workbook']} | {r['run']} | {r['rep']} | {a1['precision']:.3f} / {a1['recall']:.3f} / {a1['f1']:.3f} | "
                  f"{a2['precision']:.3f} / {a2['recall']:.3f} / {a2['f1']:.3f} |")

    md += ["", "## Tulisan otomatis yang salah pada τ = 0,6 (keyakinan)", ""]
    for r in hasil["runs"]:
        md.append(f"- {r['workbook']} {r['run']} rep{r['rep']}: " + "; ".join(
            f"{s['atribut']} → {s['pred']} ({s['skor']:.2f})" for s in sorted(r["salah_0_6"], key=lambda s: -s["skor"])))

    with open(out / "sweep_ambang.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sweep_rows[0].keys()))
        w.writeheader()
        w.writerows(sweep_rows)
    # Titik kurva untuk figur risk-coverage (pgfplots): rata-rata per workbook tidak bermakna pada tau unik,
    # jadi kurva ditulis per run.
    with open(out / "kurva_risk_coverage.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["seri", "tau", "coverage", "coverage_norm", "risk", "ditulis", "salah"])
        for r in hasil["runs"]:
            for p in r["kurva"]:
                w.writerow([f"{r['workbook']}_{r['run']}_rep{r['rep']}", p["tau"], f"{p['coverage']:.4f}",
                            f"{p['coverage_norm']:.4f}", f"{p['risk']:.4f}", p["ditulis"], p["salah"]])
        for p in hasil["magneto_p01"]["kurva"]:
            w.writerow(["P01_MagnetoLLM-BGE", p["tau"], f"{p['coverage']:.4f}", f"{p['coverage_norm']:.4f}",
                        f"{p['risk']:.4f}", p["ditulis"], p["salah"]])
    (out / "skor.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (out / "LAPORAN.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
