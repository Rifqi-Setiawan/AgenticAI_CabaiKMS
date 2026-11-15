"""D27: Magneto (Liu et al., PVLDB 18, 2025; github.com/VIDA-NYU/magneto-matcher) pada data atribut CABAI-KMS.

Tabel sumber/target, aturan keputusan (top-1 per atribut, NULL di bawah ambang), pemilihan ambang di pengembangan
(S01-S03), dan metrik sama dengan banding_valentine.py. Varian:
  - MagnetoZS: retrieval embedding + bipartite reranker (tanpa LLM), embedding bawaan (mpnet) atau bge-m3.
  - MagnetoLLM: sama + LLM reranker Magneto (prompt asli), LLM = model teks CABAI-KMS (Gemini 3.8 Flash medium lewat
    9router, OpenAI-compatible) supaya pembanding memakai LLM yang sama dengan sistem.

  python banding_magneto.py --magneto <repo magneto-matcher> --data <folder ekspor> --out <folder> [--varian ...]
Variabel: NINEROUTER_BASE_URL, NINEROUTER_API_KEY, NINEROUTER_TEXT_MODEL (untuk varian LLM).
"""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import banding_valentine as bv  # noqa: E402

VARIAN = {
    "MagnetoZS (mpnet)": {"embedding_model": "mpnet"},
    "MagnetoZS (bge-m3)": {"embedding_model": "BAAI/bge-m3"},
    # Sama dengan get_matcher("MagnetoGPT") di experiments/benchmarks/gdc_benchmark.py: bipartite reranker dimatikan.
    "MagnetoLLM (mpnet + Gemini)": {"embedding_model": "mpnet", "use_gpt_reranker": True, "use_bp_reranker": False},
    "MagnetoLLM (bge-m3 + Gemini)": {"embedding_model": "BAAI/bge-m3", "use_gpt_reranker": True,
                                     "use_bp_reranker": False},
}
STAT_LLM = {"panggilan": 0, "coba_ulang": 0}


def completion_dengan_ulang(asli):
    """Batas laju provider (403/429/503 sementara) dicoba ulang dengan jeda; isi permintaan tidak diubah."""
    def f(*args, **kwargs):
        for i in range(12):
            try:
                STAT_LLM["panggilan"] += 1
                return asli(*args, **kwargs)
            except Exception as e:  # noqa: BLE001
                teks = str(e)
                if i == 11 or not any(x in teks for x in ("403", "429", "503", "ServiceUnavailable", "RateLimit", "Timeout")):
                    raise
                STAT_LLM["coba_ulang"] += 1
                time.sleep(min(150, 30 * (i + 1)))
    return f


def skor_terbaik(Magneto, params, sumber_rows, tdf, tkey):
    sdf, snames = bv.frame([(r["display"], r["values"]) for r in sumber_rows])
    res = Magneto(**params).get_matches(sdf, tdf)
    best = {}
    for ((_, scol), (_, tcol)), s in dict(res).items():
        s = float(s)
        if scol not in best or s > best[scol][1]:
            best[scol] = (tkey.get(tcol, ""), s)
    return [best.get(n, ("", 0.0)) for n in snames]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--magneto", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--varian", nargs="*", default=list(VARIAN))
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.magneto) / "algorithms" / "magneto"))
    # Magneto ditulis untuk valentine < 1.0, saat MatcherResults masih turunan dict. Di valentine 1.1 kelas itu tidak
    # punya pop(); wadah hasil diganti dict biasa (format kunci dan skor sama, algoritma tidak berubah).
    import magneto.bp_reranker as _bp  # noqa: E402
    import magneto.utils.utils as _ut  # noqa: E402
    _bp.MatcherResults = dict
    _ut.MatcherResults = dict
    import magneto.llm_reranker as _lr  # noqa: E402
    _lr.completion = completion_dengan_ulang(_lr.completion)
    from magneto.magneto import Magneto  # noqa: E402
    d, out = Path(a.data), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads((d / "sumber.json").read_text(encoding="utf-8"))
    target = json.loads((d / "target.json").read_text(encoding="utf-8"))
    tdf, tkey = bv.target_frame(target, alias=False)
    llm = {"llm_model": "openai/" + os.environ.get("NINEROUTER_TEXT_MODEL", "ag/gemini-3.8-flash-medium"),
           "llm_model_kwargs": {"api_base": os.environ.get("NINEROUTER_BASE_URL", ""),
                                "api_key": os.environ.get("NINEROUTER_API_KEY", "")}}
    hasil, per_butir = [], []
    for nama in a.varian:
        params = dict(VARIAN[nama])
        if params.get("use_gpt_reranker"):
            params.update(llm)
        t0 = time.time()
        pred = {ds: skor_terbaik(Magneto, params, data[ds], tdf, tkey) for ds in bv.DEV + bv.UJI}
        detik = round(time.time() - t0, 1)
        tau = bv.pilih_ambang(pred, data, bv.DEV)
        tau_or = bv.pilih_ambang(pred, data, bv.UJI)
        baris = {"metode": nama, "ambang_dev": round(tau, 4), "detik": detik,
                 "llm_panggilan": STAT_LLM["panggilan"], "llm_coba_ulang": STAT_LLM["coba_ulang"]}
        STAT_LLM.update(panggilan=0, coba_ulang=0)
        for lab, sets, t in (("dev", bv.DEV, tau), ("uji", bv.UJI, tau), ("uji_oracle", bv.UJI, tau_or)):
            m = bv.attr_metrics(bv.items_pada(pred, data, sets, t))
            baris.update({f"{lab}_{k}": (round(v, 3) if isinstance(v, float) else v) for k, v in m.items()
                          if k in ("precision", "recall", "f1", "recall_null")})
        baris["ambang_oracle_uji"] = round(tau_or, 4)
        hasil.append(baris)
        print(json.dumps(baris, ensure_ascii=False), flush=True)
        for ds in bv.DEV + bv.UJI:
            for r, (k, s) in zip(data[ds], pred[ds]):
                per_butir.append({"metode": nama, "dataset": ds, "atribut": r["display"], "gold_status": r["gold_status"],
                                  "gold_key": r["gold_key"], "top1": k, "skor": round(s, 4),
                                  "pred_dengan_ambang_dev": k if k and s >= tau else ""})
        with open(out / "ringkasan_magneto.csv", "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(hasil[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(hasil)
        with open(out / "per_butir_magneto.csv", "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(per_butir[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(per_butir)


if __name__ == "__main__":
    main()
