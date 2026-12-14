"""MagnetoLLM (bge-m3 + Gemini) diulang pada satu dataset uji (revisi v29, R1.7), ambang dev D27 tetap (0.85).

Sama dengan banding_p01_2026-11-16/jalankan_p01_llm_ambang_tetap.py, kecuali: dataset dan tag ulangan jadi argumen,
dan reasoning_effort dikirim eksplisit (medium) supaya LLM pembanding berkonfigurasi sama dengan sistem (D30).

  python jalankan_llm_ulang.py --magneto <repo> --skrip <folder banding_*.py> --data data --dataset P01 --tag u2 --out <folder>
Variabel: NINEROUTER_BASE_URL, NINEROUTER_API_KEY, NINEROUTER_TEXT_MODEL, NINEROUTER_REASONING_EFFORT.
"""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

VARIAN = "MagnetoLLM (bge-m3 + Gemini)"
AMBANG_DEV_D27 = 0.85


def coba_ulang_sabar(asli, stat):
    """Gangguan sementara gateway (CAPACITY/RATE_LIMIT/503/429/timeout) ditunggu sampai pulih (maks ~6 jam per panggilan).

    Ditambahkan 14 Des 2026 setelah Gater menolak semua model >1 jam (B01 u3 dan P01 u2 gagal dengan pembungkus 12 kali
    coba). Isi permintaan tidak diubah, jadi kondisi eksperimen sama.
    """
    def f(*args, **kwargs):
        for i in range(80):
            try:
                stat["panggilan"] += 1
                return asli(*args, **kwargs)
            except Exception as e:  # noqa: BLE001
                teks = str(e)
                sementara = ("403", "429", "503", "ServiceUnavailable", "RateLimit", "Timeout", "CAPACITY",
                             "RATE_LIMIT", "Coba lagi")
                if i == 79 or not any(x in teks for x in sementara):
                    raise
                stat["coba_ulang"] += 1
                time.sleep(min(300, 30 * (i + 1)))
    return f


def main():
    ap = argparse.ArgumentParser()
    for k in ("--magneto", "--skrip", "--data", "--dataset", "--tag", "--out"):
        ap.add_argument(k, required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.skrip)
    import banding_magneto as bm  # noqa: E402
    import banding_valentine as bv  # noqa: E402
    sys.path.insert(0, str(Path(a.magneto) / "algorithms" / "magneto"))
    import magneto.bp_reranker as _bp  # noqa: E402
    import magneto.utils.utils as _ut  # noqa: E402
    _bp.MatcherResults = dict
    _ut.MatcherResults = dict
    import magneto.llm_reranker as _lr  # noqa: E402
    _lr.completion = coba_ulang_sabar(_lr.completion, bm.STAT_LLM)
    from magneto.magneto import Magneto  # noqa: E402

    ds = a.dataset
    d, out = Path(a.data), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads((d / "sumber.json").read_text(encoding="utf-8"))
    target = json.loads((d / "target.json").read_text(encoding="utf-8"))
    tdf, tkey = bv.target_frame(target, alias=False)
    params = dict(bm.VARIAN[VARIAN])
    kw = {"api_base": os.environ["NINEROUTER_BASE_URL"], "api_key": os.environ["NINEROUTER_API_KEY"]}
    if os.environ.get("NINEROUTER_REASONING_EFFORT"):
        kw["reasoning_effort"] = os.environ["NINEROUTER_REASONING_EFFORT"]
    params.update({"llm_model": "openai/" + os.environ["NINEROUTER_TEXT_MODEL"], "llm_model_kwargs": kw})
    t0 = time.time()
    pred = {ds: bm.skor_terbaik(Magneto, params, data[ds], tdf, tkey)}
    detik = round(time.time() - t0, 1)
    tau_or = bv.pilih_ambang(pred, data, (ds,))
    baris = {"metode": VARIAN, "dataset": ds, "ulangan": a.tag, "ambang_dev_d27": AMBANG_DEV_D27, "detik": detik,
             "llm_panggilan": bm.STAT_LLM["panggilan"], "llm_coba_ulang": bm.STAT_LLM["coba_ulang"],
             "reasoning_effort": kw.get("reasoning_effort", "")}
    for lab, t in (("uji", AMBANG_DEV_D27), ("uji_oracle", tau_or)):
        m = bv.attr_metrics(bv.items_pada(pred, data, (ds,), t))
        baris.update({f"{lab}_{k}": (round(v, 3) if isinstance(v, float) else v) for k, v in m.items()
                      if k in ("precision", "recall", "f1", "recall_null")})
    baris["ambang_oracle_uji"] = round(tau_or, 4)
    print(json.dumps(baris, ensure_ascii=False), flush=True)
    stem = f"{ds.lower()}_{a.tag}"
    with open(out / f"ringkasan_magneto_llm_{stem}.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(baris), lineterminator="\n")
        w.writeheader()
        w.writerow(baris)
    with open(out / f"per_butir_magneto_llm_{stem}.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["metode", "dataset", "atribut", "gold_status", "gold_key", "top1", "skor",
                                           "pred_dengan_ambang_dev"], lineterminator="\n")
        w.writeheader()
        for r, (k, s) in zip(data[ds], pred[ds]):
            w.writerow({"metode": VARIAN, "dataset": ds, "atribut": r["display"], "gold_status": r["gold_status"],
                        "gold_key": r["gold_key"], "top1": k, "skor": round(s, 4),
                        "pred_dengan_ambang_dev": k if k and s >= AMBANG_DEV_D27 else ""})


if __name__ == "__main__":
    main()
