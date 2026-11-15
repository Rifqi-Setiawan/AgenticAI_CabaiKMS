"""D27 cek reproduksi: Magneto zero-shot pada benchmark GDC miliknya sendiri, dibandingkan angka makalah.

Target makalah (Liu et al., PVLDB 18, 2025, Tabel 4): Magneto-zs-bp, serialisasi "repeat", priority sampling, GDC:
Recall@GT 0,344 +/- 0,081 dan MRR 0,591 +/- 0,094 (rerata 10 studi). Data: gold dan tabel target GDC dari Zenodo
(doi:10.5281/zenodo.14963587); tabel sumber 10 studi dari repo VIDA-NYU/data-harmonization-benchmark (GDC_new).
MRR dan Recall@GT dihitung dengan definisi skrip resmi (experiments/benchmarks/benchmark_utils.py dan
RecallAtSizeofGroundTruth valentine lama). Sebagai pembanding klasik juga dijalankan COMA (skema) dari valentine.

  python reproduksi_magneto_gdc.py --magneto <repo> --gdc-zenodo <folder data/> --gdc-sumber <folder GDC_new> --out <folder>
"""
import argparse
import csv
import json
import statistics as st
import sys
import time
from pathlib import Path

import pandas as pd

STUDI = ["Cao", "Clark", "Dou", "Gillette", "Huang", "Krug", "McDermott", "Satpathy", "Vasaikar", "Wang"]


def urut(matches):
    per = {}
    for ((_, s), (_, t)), sc in dict(matches).items():
        per.setdefault(s, []).append((t, float(sc)))
    for s in per:
        per[s].sort(key=lambda x: -x[1])
    return per


def mrr_adjusted(matches, gt):
    """Sama dengan compute_mean_ranking_reciprocal_adjusted: kolom sumber tanpa gold diabaikan."""
    gtp = {}
    for s, t in gt:
        gtp.setdefault(s, set()).add(t)
    per, total, n = urut(matches), 0.0, 0
    for s, cand in per.items():
        g = gtp.get(s, set())
        if not g:
            continue
        n += 1
        for i, (t, _) in enumerate(cand):
            if t in g:
                total += 1 / (i + 1)
                break
    return total / n if n else 0.0


def recall_at_gt(matches, gt):
    """RecallAtSizeofGroundTruth (valentine lama): pasangan teratas sebanyak |gold|, lalu porsi gold yang tertangkap."""
    top = sorted(dict(matches).items(), key=lambda kv: -float(kv[1]))[: len(gt)]
    pred = {(s, t) for ((_, s), (_, t)), _ in top}
    return sum(1 for p in gt if tuple(p) in pred) / len(gt) if gt else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--magneto", required=True)
    ap.add_argument("--gdc-zenodo", required=True)
    ap.add_argument("--gdc-sumber", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.magneto) / "algorithms" / "magneto"))
    import magneto.bp_reranker as _bp  # noqa: E402
    import magneto.utils.utils as _ut  # noqa: E402
    _bp.MatcherResults = dict
    _ut.MatcherResults = dict
    from magneto.magneto import Magneto  # noqa: E402
    from valentine import valentine_match  # noqa: E402
    from valentine.algorithms import Coma  # noqa: E402

    z = Path(a.gdc_zenodo)
    df_t = pd.read_csv(z / "target-tables" / "gdc_unique_columns_concat_values.csv", low_memory=False)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for nama in STUDI:
        gtdf = pd.read_csv(z / "ground-truth" / f"{nama}.csv").dropna()
        gt = list(gtdf.itertuples(index=False, name=None))
        folder = {"Gillette": "gilette"}.get(nama, nama.lower())  # ejaan folder di repo data-harmonization-benchmark
        df_s = pd.read_csv(Path(a.gdc_sumber) / folder / "source.csv")
        hilang = sorted({s for s, _ in gt} - set(df_s.columns))
        for metode in ("Magneto-zs-bp (repeat, priority)", "COMA (skema)"):
            t0 = time.time()
            if metode.startswith("Magneto"):
                m = Magneto(embedding_model="mpnet", encoding_mode="header_values_repeat",
                            sampling_mode="priority_sampling").get_matches(df_s, df_t)
            else:
                res = valentine_match([df_s, df_t], Coma(use_instances=False), df_names=["source", "target"])
                m = {((p.source_table, p.source_column), (p.target_table, p.target_column)): s for p, s in dict(res).items()}
            r = {"studi": nama, "metode": metode, "n_gold": len(gt), "kolom_gold_tak_ada_di_sumber": len(hilang),
                 "mrr": round(mrr_adjusted(m, gt), 4), "recall_at_gt": round(recall_at_gt(m, gt), 4),
                 "detik": round(time.time() - t0, 1)}
            rows.append(r)
            print(json.dumps(r, ensure_ascii=False), flush=True)
    ring = []
    for metode in sorted({r["metode"] for r in rows}):
        rs = [r for r in rows if r["metode"] == metode]
        ring.append({"metode": metode, "mrr_rerata": round(st.mean(r["mrr"] for r in rs), 3),
                     "mrr_sb": round(st.stdev(r["mrr"] for r in rs), 3),
                     "recall_at_gt_rerata": round(st.mean(r["recall_at_gt"] for r in rs), 3),
                     "recall_at_gt_sb": round(st.stdev(r["recall_at_gt"] for r in rs), 3)})
    ring.append({"metode": "Makalah: Magneto-zs-bp (repeat, priority), Tabel 4", "mrr_rerata": 0.591, "mrr_sb": 0.094,
                 "recall_at_gt_rerata": 0.344, "recall_at_gt_sb": 0.081})
    for nama, data in (("per_studi.csv", rows), ("ringkasan.csv", ring)):
        with open(out / nama, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(data[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(data)
    print(json.dumps(ring, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
