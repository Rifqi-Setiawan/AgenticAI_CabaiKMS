"""MagnetoLLM (bge-m3 + Gemini) hanya pada P01, dengan ambang dev dari run D27 (14-15 Nov, S01-S03).

Dev tidak dijalankan ulang untuk menghemat panggilan LLM: data dev sama dengan D27, dan ambang dev D27 untuk varian ini
0.85 (ringkasan_magneto.csv di banding_skema_2026-11-14/magneto_llm_octa). Prediksi P01 memakai fungsi, parameter, dan
aturan keputusan yang sama dengan banding_magneto.py (top-1 per atribut, NULL di bawah ambang).

  python jalankan_p01_llm_ambang_tetap.py --magneto <repo magneto-matcher> --data data --out magneto_llm_octa
"""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import banding_magneto as bm  # noqa: E402
import banding_valentine as bv  # noqa: E402

VARIAN = "MagnetoLLM (bge-m3 + Gemini)"
AMBANG_DEV_D27 = 0.85


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--magneto", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.magneto) / "algorithms" / "magneto"))
    import magneto.bp_reranker as _bp  # noqa: E402
    import magneto.utils.utils as _ut  # noqa: E402
    _bp.MatcherResults = dict
    _ut.MatcherResults = dict
    import magneto.llm_reranker as _lr  # noqa: E402
    _lr.completion = bm.completion_dengan_ulang(_lr.completion)
    from magneto.magneto import Magneto  # noqa: E402

    d, out = Path(a.data), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads((d / "sumber.json").read_text(encoding="utf-8"))
    target = json.loads((d / "target.json").read_text(encoding="utf-8"))
    tdf, tkey = bv.target_frame(target, alias=False)
    params = dict(bm.VARIAN[VARIAN])
    params.update({"llm_model": "openai/" + os.environ["NINEROUTER_TEXT_MODEL"],
                   "llm_model_kwargs": {"api_base": os.environ["NINEROUTER_BASE_URL"],
                                        "api_key": os.environ["NINEROUTER_API_KEY"]}})
    t0 = time.time()
    pred = {"P01": bm.skor_terbaik(Magneto, params, data["P01"], tdf, tkey)}
    detik = round(time.time() - t0, 1)
    tau_or = bv.pilih_ambang(pred, data, ("P01",))
    baris = {"metode": VARIAN, "ambang_dev_d27": AMBANG_DEV_D27, "detik": detik,
             "llm_panggilan": bm.STAT_LLM["panggilan"], "llm_coba_ulang": bm.STAT_LLM["coba_ulang"]}
    for lab, t in (("uji", AMBANG_DEV_D27), ("uji_oracle", tau_or)):
        m = bv.attr_metrics(bv.items_pada(pred, data, ("P01",), t))
        baris.update({f"{lab}_{k}": (round(v, 3) if isinstance(v, float) else v) for k, v in m.items()
                      if k in ("precision", "recall", "f1", "recall_null")})
    baris["ambang_oracle_uji"] = round(tau_or, 4)
    print(json.dumps(baris, ensure_ascii=False), flush=True)
    with open(out / "ringkasan_magneto_llm_p01.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(baris), lineterminator="\n")
        w.writeheader()
        w.writerow(baris)
    with open(out / "per_butir_magneto_llm_p01.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["metode", "dataset", "atribut", "gold_status", "gold_key", "top1", "skor",
                                           "pred_dengan_ambang_dev"], lineterminator="\n")
        w.writeheader()
        for r, (k, s) in zip(data["P01"], pred["P01"]):
            w.writerow({"metode": VARIAN, "dataset": "P01", "atribut": r["display"], "gold_status": r["gold_status"],
                        "gold_key": r["gold_key"], "top1": k, "skor": round(s, 4),
                        "pred_dengan_ambang_dev": k if k and s >= AMBANG_DEV_D27 else ""})


if __name__ == "__main__":
    main()
