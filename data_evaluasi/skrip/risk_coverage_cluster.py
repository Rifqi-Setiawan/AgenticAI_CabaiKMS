"""Kurva risk-coverage dan cluster bootstrap per workbook dari log yang sudah ada (tanpa panggilan LLM baru).

Sumber:
  - CABAI-KMS: hasil_eksperimen/hasil_harness/2026-11-07_bge-m3/rep*/.../mapping.csv (confidence LLM; exact-name = 1.0)
  - Retrieval top-1 (S2): kolom retrieval_s2_key, skor = 1 - retrieval_top1_distance
  - MagnetoLLM / Valentine: hasil_eksperimen/banding_skema_2026-11-14/*/per_butir_*.csv (kolom skor)
Gold: gold/final/gold_semua_dataset_final.csv, butir ONE_TO_ONE dan NO_MATCH (sama dengan skor_atribut_e2e.py).

Definisi (selective prediction):
  Untuk ambang tau, sistem MENULIS butir bila prediksi tidak kosong dan skor >= tau.
  coverage = butir ditulis / semua butir; risk = tulisan salah / butir ditulis.
  Tulisan benar hanya bila gold ONE_TO_ONE dan prediksi = gold_key; menulis apa pun ke butir NO_MATCH = salah.

Jalankan dari folder data_evaluasi:
  python -I skrip/risk_coverage_cluster.py --out hasil_eksperimen/risk_coverage_2026-11-16
"""
import argparse
import csv
import json
import random
import re
import statistics as st
from itertools import combinations_with_replacement
from pathlib import Path

GOLD = "gold/final/gold_semua_dataset_final.csv"
HARNESS = "hasil_eksperimen/hasil_harness/2026-11-07_bge-m3"
BANDING = "hasil_eksperimen/banding_skema_2026-11-14"
HELD = ("R02", "N07", "N08", "N09")
DEV = ("S01", "S02", "S03")
SEED = 20261116
N_BOOT = 10000


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def fnum(x, default=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


class GoldIndex:
    def __init__(self, gold):
        self.exact = {(g["dataset_id"], g["source_attribute_display"].strip()): g for g in gold}
        self.fuzzy = {}
        for g in gold:
            self.fuzzy.setdefault((g["dataset_id"], norm(g["source_attribute_display"])), []).append(g)

    def find(self, ds, disp):
        g = self.exact.get((ds, (disp or "").strip()))
        if g is None:
            c = self.fuzzy.get((ds, norm(disp)), [])
            g = c[0] if len(c) == 1 else None
        return g


def harness_files(rep):
    root = Path(HARNESS) / f"rep{rep}"
    s = [(ds, root / "atribut" / ds / "mapping.csv") for ds in ("R02", "N07", "N09")]
    s.append(("N08", root / "atribut_n08var" / "N08" / "mapping.csv"))
    s += [(ds, root / "kombinasi" / ds / "mapping.csv") for ds in DEV]
    return s


def load_kms(gi, gold, rep):
    """Kembalikan {mapping_item_id: {...}} untuk CABAI-KMS (S4) dan retrieval top-1 (S2)."""
    kms, s2, ran = {}, {}, set()
    for ds, f in harness_files(rep):
        if not f.exists():
            continue
        ran.add(ds)
        for r in read(f):
            g = gi.find(ds, r["source_attribute_display"])
            if g is None:
                continue
            method = (r.get("mapping_method") or "").lower()
            prop = (r.get("proposed_target_canonical_key") or "").strip()
            conf = 1.0 if method.startswith("exact") else fnum(r.get("confidence"), 0.0)
            kms[g["mapping_item_id"]] = {"pred": prop, "skor": conf, "exact": method.startswith("exact"),
                                         "status": r.get("acceptance_status", ""),
                                         "verifier": r.get("verifier_status", "")}
            d = fnum(r.get("retrieval_top1_distance"))
            s2key = (r.get("retrieval_s2_key") or "").strip()
            if method.startswith("exact"):
                s2[g["mapping_item_id"]] = {"pred": prop, "skor": 1.0}
            else:
                s2[g["mapping_item_id"]] = {"pred": s2key, "skor": (1 - d) if d is not None else 0.0}
    return kms, s2, ran


def load_baseline(gi, path, metode, varian=None):
    out = {}
    for r in read(path):
        if r["metode"] != metode or (varian and r.get("varian_target") != varian):
            continue
        g = gi.find(r["dataset"], r["atribut"])
        if g is None:
            continue
        out[g["mapping_item_id"]] = {"pred": (r.get("top1") or "").strip(), "skor": fnum(r.get("skor"), 0.0),
                                     "pred_ambang": (r.get("pred_dengan_ambang_dev") or "").strip()}
    return out


def benar(item, pred):
    return item["gold_status"] == "ONE_TO_ONE" and pred == item["gold_key"]


def f1_items(items, key):
    tgt = [i for i in items if i["gold_status"] == "ONE_TO_ONE"]
    keyed = [i for i in items if i[key]]
    tp = sum(1 for i in tgt if i[key] == i["gold_key"])
    p = tp / len(keyed) if keyed else 0.0
    r = tp / len(tgt) if tgt else 0.0
    return 0.0 if p + r == 0 else 2 * p * r / (p + r)


def risk_coverage(items, pred_key, skor_key):
    """Titik (tau, coverage, risk, n_tulis, n_salah, recall_target) untuk setiap ambang unik."""
    n = len(items)
    n_tgt = sum(1 for i in items if i["gold_status"] == "ONE_TO_ONE")
    taus = sorted({i[skor_key] for i in items if i[pred_key]}, reverse=True)
    pts = []
    for t in taus:
        w = [i for i in items if i[pred_key] and i[skor_key] >= t]
        salah = sum(1 for i in w if not benar(i, i[pred_key]))
        tp = len(w) - salah
        pts.append({"tau": round(t, 4), "coverage": len(w) / n, "risk": salah / len(w) if w else 0.0,
                    "n_tulis": len(w), "n_salah": salah, "recall_target": tp / n_tgt if n_tgt else 0.0})
    return pts


def aurc(pts):
    """Luas di bawah kurva risk-coverage (trapesium, dari coverage 0). Lebih kecil = lebih baik."""
    if not pts:
        return None
    xs = [0.0] + [p["coverage"] for p in pts]
    ys = [pts[0]["risk"]] + [p["risk"] for p in pts]
    return sum((xs[k] - xs[k - 1]) * (ys[k] + ys[k - 1]) / 2 for k in range(1, len(xs)))


def ringkas(pts, batas):
    ok = [p for p in pts if p["risk"] <= batas]
    return max(ok, key=lambda p: p["coverage"]) if ok else None


def cluster_bootstrap(items, keys, datasets):
    """Resampel workbook (bukan butir). keys: {nama: kolom prediksi}. Juga selisih pasangan."""
    rng = random.Random(SEED)
    by = {d: [i for i in items if i["dataset"] == d] for d in datasets}
    hasil = {k: [] for k in keys}
    for _ in range(N_BOOT):
        pick = [datasets[rng.randrange(len(datasets))] for _ in datasets]
        s = [i for d in pick for i in by[d]]
        for k, col in keys.items():
            hasil[k].append(f1_items(s, col))
    # semua kombinasi multiset yang mungkin (untuk transparansi: berapa resampel berbeda)
    n_unik = len(list(combinations_with_replacement(datasets, len(datasets))))
    return hasil, n_unik


def ci(v):
    v = sorted(v)
    return v[int(0.025 * (len(v) - 1))], v[int(0.975 * (len(v) - 1))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    gold = [g for g in read(GOLD) if g["gold_status"] in ("ONE_TO_ONE", "NO_MATCH")]
    gi = GoldIndex(read(GOLD))
    gid = {g["mapping_item_id"]: g for g in gold}

    reps = sorted(int(p.name[3:]) for p in Path(HARNESS).glob("rep[0-9]*"))
    kms_reps = {}
    for rep in reps:
        kms, s2, ran = load_kms(gi, gold, rep)
        kms_reps[rep] = kms
        if rep == reps[0]:
            s2_r1, ran_r1 = s2, ran
    mag = load_baseline(gi, f"{BANDING}/magneto_llm_octa/per_butir_magneto.csv", "MagnetoLLM (bge-m3 + Gemini)")
    mag_mp = load_baseline(gi, f"{BANDING}/magneto_llm_octa/per_butir_magneto.csv", "MagnetoLLM (mpnet + Gemini)")
    sf = load_baseline(gi, f"{BANDING}/valentine/per_butir_valentine.csv", "Similarity Flooding", "label")

    def gabung(ds_set, rep):
        items = []
        for k, g in gid.items():
            if g["dataset_id"] not in ds_set or g["dataset_id"] not in ran_r1:
                continue
            km = kms_reps[rep].get(k, {"pred": "", "skor": 0.0})
            items.append({
                "id": k, "dataset": g["dataset_id"], "gold_status": g["gold_status"],
                "gold_key": g["gold_canonical_keys"],
                "kms": km["pred"], "kms_skor": km["skor"],
                "s1": km["pred"] if km.get("exact") else "",
                "s2": s2_r1.get(k, {}).get("pred", ""), "s2_skor": s2_r1.get(k, {}).get("skor", 0.0),
                "mag": mag.get(k, {}).get("pred", ""), "mag_skor": mag.get(k, {}).get("skor", 0.0),
                "mag_ambang": mag.get(k, {}).get("pred_ambang", ""),
                "magmp": mag_mp.get(k, {}).get("pred", ""), "magmp_skor": mag_mp.get(k, {}).get("skor", 0.0),
                "magmp_ambang": mag_mp.get(k, {}).get("pred_ambang", ""),
                "sf": sf.get(k, {}).get("pred", ""), "sf_skor": sf.get(k, {}).get("skor", 0.0),
                "sf_ambang": sf.get(k, {}).get("pred_ambang", ""),
            })
        return items

    held = gabung(HELD, reps[0])
    hasil = {"n_held": len(held), "n_target": sum(i["gold_status"] == "ONE_TO_ONE" for i in held),
             "cakupan_baseline": {"magneto_bge": sum(1 for i in held if i["id"] in mag),
                                  "sf": sum(1 for i in held if i["id"] in sf)}}

    # ---------- 1. Risk-coverage (held-out) ----------
    sistem = {"CABAI-KMS (confidence LLM)": ("kms", "kms_skor"),
              "MagnetoLLM BGE-M3 (skor)": ("mag", "mag_skor"),
              "MagnetoLLM MPNet (skor)": ("magmp", "magmp_skor"),
              "Similarity Flooding (skor)": ("sf", "sf_skor")}
    # Retrieval top-1 tidak dimasukkan: harness hanya mencatat jarak retrieval bila LLM mengusulkan baris,
    # sehingga butir NULL tidak punya skor dan kurvanya akan menyesatkan.
    rc = {}
    with open(out / "risk_coverage_titik.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["sistem", "tau", "coverage", "risk", "n_tulis", "n_salah", "recall_target"])
        for nama, (pk, sk) in sistem.items():
            pts = risk_coverage(held, pk, sk)
            rc[nama] = pts
            for p in pts:
                w.writerow([nama, p["tau"], f"{p['coverage']:.4f}", f"{p['risk']:.4f}", p["n_tulis"], p["n_salah"],
                            f"{p['recall_target']:.4f}"])
    max_cov = hasil["n_target"] / hasil["n_held"]
    hasil["coverage_maks_ideal"] = max_cov
    hasil["risk_coverage"] = {}
    for nama, pts in rc.items():
        r0 = ringkas(pts, 0.0)
        r2 = ringkas(pts, 0.02)
        r5 = ringkas(pts, 0.05)
        full = pts[-1] if pts else None
        hasil["risk_coverage"][nama] = {"aurc": aurc(pts), "risk0": r0, "risk2": r2, "risk5": r5, "penuh": full}

    # ambang gate 0.6 dan 0.85 pada CABAI-KMS
    gate = {}
    for t in (0.0, 0.6, 0.85, 0.9, 0.95):
        wr = [i for i in held if i["kms"] and i["kms_skor"] >= t]
        gate[t] = {"n_tulis": len(wr), "n_salah": sum(1 for i in wr if not benar(i, i["kms"])),
                   "recall_target": sum(1 for i in wr if benar(i, i["kms"])) / hasil["n_target"]}
    hasil["gate_kms"] = gate

    # stabilitas antar repetisi
    stab = {}
    for rep in reps:
        it = gabung(HELD, rep)
        wr = [i for i in it if i["kms"] and i["kms_skor"] >= 0.6]
        stab[rep] = {"n_tulis": len(wr), "n_salah": sum(1 for i in wr if not benar(i, i["kms"])),
                     "aurc": aurc(risk_coverage(it, "kms", "kms_skor")), "f1": f1_items(it, "kms")}
    hasil["per_rep"] = stab

    # ---------- 2. Cluster bootstrap per workbook (held-out) ----------
    keys = {"S1 exact-name": "s1", "S2 retrieval top-1": "s2", "S4 CABAI-KMS": "kms",
            "MagnetoLLM BGE-M3": "mag_ambang", "MagnetoLLM MPNet": "magmp_ambang", "Similarity Flooding": "sf_ambang"}
    boot, n_unik = cluster_bootstrap(held, keys, list(HELD))
    hasil["cluster_bootstrap"] = {"n_workbook": len(HELD), "n_resampel": N_BOOT, "n_kombinasi_unik": n_unik, "f1": {}}
    for k, col in keys.items():
        lo, hi = ci(boot[k])
        hasil["cluster_bootstrap"]["f1"][k] = {"titik": f1_items(held, col), "lo": lo, "hi": hi}
    for a_, b_ in (("S4 CABAI-KMS", "MagnetoLLM BGE-M3"), ("S4 CABAI-KMS", "MagnetoLLM MPNet"),
                   ("S4 CABAI-KMS", "S1 exact-name")):
        d = [x - y for x, y in zip(boot[a_], boot[b_])]
        lo, hi = ci(d)
        hasil["cluster_bootstrap"].setdefault("selisih", {})[f"{a_} - {b_}"] = {
            "titik": f1_items(held, keys[a_]) - f1_items(held, keys[b_]), "lo": lo, "hi": hi,
            "proporsi_le_0": sum(1 for x in d if x <= 0) / len(d)}

    # item-level bootstrap pembanding (sama seperti paper)
    rng = random.Random(SEED)
    di = []
    for _ in range(N_BOOT):
        s = [held[rng.randrange(len(held))] for _ in held]
        di.append(f1_items(s, "kms") - f1_items(s, "mag_ambang"))
    lo, hi = ci(di)
    hasil["item_bootstrap_S4_minus_MagnetoBGE"] = {"lo": lo, "hi": hi}

    # ---------- 3. F1 per workbook ----------
    pw = {}
    for d in HELD:
        s = [i for i in held if i["dataset"] == d]
        pw[d] = {"n_target": sum(i["gold_status"] == "ONE_TO_ONE" for i in s),
                 "n_null": sum(i["gold_status"] == "NO_MATCH" for i in s),
                 **{k: f1_items(s, col) for k, col in keys.items()}}
    hasil["per_workbook"] = pw

    (out / "risk_coverage_cluster.json").write_text(json.dumps(hasil, indent=1, ensure_ascii=False), encoding="utf-8")

    # ---------- markdown ----------
    md = ["# Risk-coverage dan cluster bootstrap (held-out, dari log; tanpa panggilan LLM baru)", "",
          f"Gold `{GOLD}`; CABAI-KMS `{HARNESS}` rep{reps}; baseline `{BANDING}`.",
          f"Held-out: {hasil['n_held']} butir ({hasil['n_target']} bertarget, {hasil['n_held'] - hasil['n_target']} NO_MATCH). "
          f"Coverage maksimum tanpa salah = {max_cov:.3f} (semua butir bertarget ditulis benar, semua NULL tidak ditulis).",
          f"Butir yang punya prediksi baseline: Magneto {hasil['cakupan_baseline']['magneto_bge']}, SF {hasil['cakupan_baseline']['sf']}.", "",
          "## 1. Risk-coverage", "",
          "Menulis = prediksi tidak kosong dan skor >= tau. Risk = tulisan salah / tulisan. AURC lebih kecil = lebih baik.", "",
          "| Sistem | AURC | Coverage maks @ risk 0 | Coverage maks @ risk <=2% | Coverage maks @ risk <=5% | Tanpa ambang: coverage / risk / salah |",
          "|---|---|---|---|---|---|"]

    def fmt(p):
        return "-" if p is None else f"{p['coverage']:.3f} (tau {p['tau']}, recall {p['recall_target']:.3f})"
    for nama, v in hasil["risk_coverage"].items():
        f = v["penuh"]
        md.append(f"| {nama} | {v['aurc']:.4f} | {fmt(v['risk0'])} | {fmt(v['risk2'])} | {fmt(v['risk5'])} | "
                  f"{f['coverage']:.3f} / {f['risk']:.3f} / {f['n_salah']} |")
    md += ["", "### Ambang gate pada CABAI-KMS (rep1)", "", "| tau | ditulis | salah | recall target |", "|---|---|---|---|"]
    for t, g in gate.items():
        md.append(f"| {t} | {g['n_tulis']} | {g['n_salah']} | {g['recall_target']:.3f} |")
    md += ["", "### Per repetisi (tau 0.6)", "", "| rep | ditulis | salah | AURC | F1 |", "|---|---|---|---|---|"]
    for r, s in stab.items():
        md.append(f"| {r} | {s['n_tulis']} | {s['n_salah']} | {s['aurc']:.4f} | {s['f1']:.3f} |")
    cb = hasil["cluster_bootstrap"]
    md += ["", f"## 2. Cluster bootstrap per workbook ({cb['n_workbook']} workbook, {N_BOOT} resampel; "
               f"hanya {cb['n_kombinasi_unik']} kombinasi workbook berbeda)", "",
           "| Metode | F1 | CI 95% (cluster) |", "|---|---|---|"]
    for k, v in cb["f1"].items():
        md.append(f"| {k} | {v['titik']:.3f} | [{v['lo']:.3f}, {v['hi']:.3f}] |")
    md += ["", "| Selisih | Titik | CI 95% (cluster) | Proporsi resampel <= 0 |", "|---|---|---|---|"]
    for k, v in cb["selisih"].items():
        md.append(f"| {k} | {v['titik']:+.3f} | [{v['lo']:+.3f}, {v['hi']:+.3f}] | {v['proporsi_le_0']:.3f} |")
    ib = hasil["item_bootstrap_S4_minus_MagnetoBGE"]
    md += ["", f"Pembanding: bootstrap per butir untuk S4 - MagnetoLLM BGE-M3 = [{ib['lo']:+.3f}, {ib['hi']:+.3f}].", "",
           "## 3. F1 per workbook (held-out)", "",
           "| Workbook | target/NULL | " + " | ".join(keys) + " |", "|---|---|" + "---|" * len(keys)]
    for d, v in pw.items():
        md.append(f"| {d} | {v['n_target']}/{v['n_null']} | " + " | ".join(f"{v[k]:.3f}" for k in keys) + " |")
    (out / "risk_coverage_cluster.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))

    # ---------- gambar pgfplots (siap \input di paper) ----------
    # CABAI-KMS digambar terakhir (di atas garis lain) dan tebal: kurvanya berimpit dengan sumbu risk = 0.
    warna = {"MagnetoLLM BGE-M3 (skor)": "blue!70!black, dashed, thick",
             "Similarity Flooding (skor)": "orange!85!black, dashdotted, thick",
             "CABAI-KMS (confidence LLM)": "red!75!black, line width=1.8pt"}
    label = {"CABAI-KMS (confidence LLM)": "CABAI-KMS", "MagnetoLLM BGE-M3 (skor)": "MagnetoLLM",
             "Similarity Flooding (skor)": "Sim.\\ Flooding"}
    tex = ["\\begin{tikzpicture}", "\\begin{axis}[width=\\columnwidth, height=4.6cm, xmin=0, xmax=1, ymin=-0.06, ymax=0.8,",
           "  xlabel={Coverage (share of items written)}, ylabel={Risk (wrong / written)},",
           "  label style={font=\\footnotesize}, tick label style={font=\\scriptsize},",
           "  legend style={font=\\scriptsize, draw=none, at={(0.02,0.98)}, anchor=north west}, legend cell align=left]",
           f"\\draw[black!45, densely dotted, thin] (axis cs:{max_cov:.4f},-0.06) -- (axis cs:{max_cov:.4f},0.8);",
           f"\\node[anchor=north west, font=\\tiny, black!60] at (axis cs:{max_cov:.4f},0.8) {{ideal}};"]
    for nama, gaya_ in warna.items():
        pts = rc[nama]
        coords = " ".join(f"({p['coverage']:.4f},{p['risk']:.4f})" for p in pts)
        tex.append(f"\\addplot[{gaya_}, const plot] coordinates {{{coords}}};")
        tex.append(f"\\addlegendentry{{{label[nama]}}}")
    akhir = rc["CABAI-KMS (confidence LLM)"][-1]
    tex += [f"\\addplot[only marks, mark=*, mark size=2pt, red!75!black, forget plot] coordinates "
            f"{{({akhir['coverage']:.4f},{akhir['risk']:.4f})}};",
            f"\\node[anchor=west, font=\\scriptsize, red!75!black] at (axis cs:{akhir['coverage'] + 0.015:.4f},0) "
            f"{{{akhir['n_tulis']} written, {akhir['n_salah']} wrong}};",
            "\\end{axis}", "\\end{tikzpicture}"]
    (out / "fig_risk_coverage.tex").write_text("\n".join(tex) + "\n", encoding="utf-8")

    # ---------- gambar ----------
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(3.5, 2.6), dpi=200)
        gaya = {"CABAI-KMS (confidence LLM)": ("#1b6e5a", "-"), "MagnetoLLM BGE-M3 (skor)": ("#2f5fb3", "--"),
                "MagnetoLLM MPNet (skor)": ("#7d9bd6", ":"), "Similarity Flooding (skor)": ("#d17a22", "-."),
                "Retrieval top-1 BGE-M3 (1-jarak)": ("#888888", (0, (1, 1)))}
        for nama, pts in rc.items():
            c, ls = gaya[nama]
            ax.step([p["coverage"] for p in pts], [p["risk"] for p in pts], where="post", color=c, linestyle=ls,
                    linewidth=1.4, label=nama.split(" (")[0])
        ax.axvline(max_cov, color="black", linewidth=0.6, alpha=0.5)
        ax.text(max_cov, 0.62, " ideal", fontsize=6, alpha=0.7)
        ax.set_xlabel("Coverage (share of items written)", fontsize=7)
        ax.set_ylabel("Risk (wrong writes / writes)", fontsize=7)
        ax.set_xlim(0, 1)
        ax.set_ylim(-0.02, 0.75)
        ax.tick_params(labelsize=6)
        ax.legend(fontsize=5.5, frameon=False, loc="upper left")
        fig.tight_layout()
        fig.savefig(out / "risk_coverage_heldout.png")
        print("gambar:", out / "risk_coverage_heldout.png")
    except ImportError:
        print("matplotlib tidak tersedia; gambar dilewati")


if __name__ == "__main__":
    main()
