"""Baseline S1 (exact-name saja) dan S2 (top-1 retrieval tanpa NULL) pada workbook held-out (revisi v29). Tanpa LLM.

Dihitung dari mapping.csv run sistem: S1 = kunci hasil exact-name, NULL untuk lainnya; S2 = retrieval_s2_key yang dicatat
harness (top-1 retrieval untuk setiap atribut, dasar varian S2 di paper v28). Keduanya deterministik, jadi satu run cukup (dicek sama di semua run).

  python -I skrip/revisi_s1_s2_heldout.py
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hitung_metrik as hm  # noqa: E402
import revisi_ambang_heldout as ra  # noqa: E402

RUNS = {"P01": ["hasil_eksperimen/hasil_harness/2026-11-07_P01", "hasil_eksperimen/hasil_harness/2026-12-13_P01"],
        "B01": ["hasil_eksperimen/hasil_harness/2026-12-13_B01", "hasil_eksperimen/hasil_harness/2026-12-14_B01"]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for ds, roots in RUNS.items():
        gold, find = ra.gold_index(ds)
        hasil = set()
        for root in roots:
            for mp in sorted(Path(root).glob(f"rep*/atribut/{ds}/mapping.csv")):
                pred = {}
                for r in csv.DictReader(open(mp, encoding="utf-8-sig")):
                    g = find(r["source_attribute_display"])
                    if g is None or g["gold_status"] not in ("ONE_TO_ONE", "NO_MATCH"):
                        continue
                    ex = (r.get("mapping_method") or "").lower().startswith("exact")
                    k = (r.get("proposed_target_canonical_key") or "").strip()
                    pred[g["mapping_item_id"]] = (k if ex else "", (r.get("retrieval_s2_key") or "").strip())
                out = []
                for nama, idx in (("S1", 0), ("S2", 1)):
                    items = [{"gold_status": g["gold_status"], "gold_key": g["gold_canonical_keys"],
                              "pred_key": pred.get(g["mapping_item_id"], ("", ""))[idx]}
                             for g in gold if g["gold_status"] in ("ONE_TO_ONE", "NO_MATCH")]
                    m = hm.attr_metrics(items)
                    out.append(f"{nama} P {m['precision']:.3f} R {m['recall']:.3f} F1 {m['f1']:.3f} "
                               f"NULL-R {m['recall_atribut_baru']:.3f}")
                hasil.add(" | ".join(out))
                print(ds, mp.parts[-5], mp.parts[-4], " | ".join(out))
        print(ds, "identik di semua run:", len(hasil) == 1)


if __name__ == "__main__":
    main()
