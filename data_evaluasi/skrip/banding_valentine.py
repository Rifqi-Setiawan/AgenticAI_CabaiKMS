"""D27: matcher klasik Valentine (Koutras et al., ICDE 2021) pada data atribut CABAI-KMS.

Masukan = keluaran ekspor_tabel_banding.py. Untuk setiap workbook: DataFrame sumber (kolom = atribut sumber, baris =
semua nilai mentah) dicocokkan ke DataFrame target (kolom = label baris kanonik, baris = contoh nilai template).
Prediksi per atribut = kolom target dengan skor tertinggi; NULL bila skor < ambang. Ambang dipilih di data
pengembangan (S01-S03, F1 maksimum) lalu dipakai apa adanya di uji baru (R02, N07, N08, N09). Sebagai batas atas
dilaporkan juga ambang terbaik di uji (oracle). Metrik = hitung_metrik.attr_metrics (precision, recall, F1 ONE_TO_ONE;
recall NULL NO_MATCH).

Varian target: "label" (label + contoh nilai) dan "label+alias" (tiap alias template jadi kolom tambahan yang
menunjuk ke kunci yang sama; alias disusun saat pengembangan sistem).

  python banding_valentine.py --data <folder ekspor> --out <folder>   (venv dengan paket valentine)
"""
import argparse
import csv
import json
import time
from pathlib import Path

import pandas as pd
from valentine import valentine_match
from valentine.algorithms import Coma, Cupid, DistributionBased, JaccardDistanceMatcher, SimilarityFlooding

DEV = ("S01", "S02", "S03")
UJI = ("R02", "N07", "N08", "N09")
MATCHERS = {
    "COMA (skema)": lambda: Coma(use_instances=False),
    "COMA (skema + nilai)": lambda: Coma(use_instances=True),
    "Cupid": lambda: Cupid(),
    "Similarity Flooding": lambda: SimilarityFlooding(),
    "Jaccard-Levenshtein": lambda: JaccardDistanceMatcher(),
    "Distribution-based": lambda: DistributionBased(),
}


def f1(p, r):
    return 2 * p * r / (p + r) if p + r else 0.0


def attr_metrics(items):
    """Sama dengan hitung_metrik.attr_metrics."""
    target = [i for i in items if i["gold_status"] == "ONE_TO_ONE"]
    notarget = [i for i in items if i["gold_status"] == "NO_MATCH"]
    keyed = [i for i in target + notarget if i["pred_key"]]
    tp = sum(1 for i in target if i["pred_key"] == i["gold_key"])
    p = tp / len(keyed) if keyed else 0.0
    r = tp / len(target) if target else 0.0
    return {"n_target": len(target), "n_tanpa_target": len(notarget), "precision": p, "recall": r, "f1": f1(p, r),
            "recall_null": sum(1 for i in notarget if not i["pred_key"]) / len(notarget) if notarget else None}


def frame(cols):
    """cols: list (nama, nilai[]) -> DataFrame dengan nama kolom unik dan panjang kolom disamakan."""
    n = max([len(v) for _, v in cols] + [1])
    data, names = {}, []
    for name, vals in cols:
        base, k = name or "(kosong)", 1
        while name in data or not name:
            k += 1
            name = f"{base} #{k}"
        data[name] = list(vals) + [None] * (n - len(vals))
        names.append(name)
    return pd.DataFrame(data), names


def target_frame(target, alias):
    cols, kunci = [], []
    for t in target:
        cols.append((t["label"], t["examples"]))
        kunci.append(t["key"])
        if alias:
            for a in t["alt_labels"]:
                cols.append((a, t["examples"]))
                kunci.append(t["key"])
    df, names = frame(cols)
    return df, dict(zip(names, kunci))


def skor_terbaik(sumber_rows, tdf, tkey, matcher):
    sdf, snames = frame([(r["display"], r["values"]) for r in sumber_rows])
    res = valentine_match([sdf, tdf], matcher, df_names=["sumber", "target"])
    best = {}
    for pair, s in dict(res).items():
        scol, tcol = pair.source_column, pair.target_column
        if pair.source_table != "sumber":
            scol, tcol = tcol, scol
        if scol not in best or s > best[scol][1]:
            best[scol] = (tkey.get(tcol, ""), float(s))
    return [best.get(n, ("", 0.0)) for n in snames]


def items_pada(pred, data, sets, tau):
    out = []
    for ds in sets:
        for r, (k, s) in zip(data[ds], pred[ds]):
            out.append({"gold_status": r["gold_status"], "gold_key": r["gold_key"], "pred_key": k if k and s >= tau else ""})
    return out


def pilih_ambang(pred, data, sets):
    cand = sorted({0.0} | {s for ds in sets for _, s in pred[ds]})
    best = max(cand, key=lambda t: (attr_metrics(items_pada(pred, data, sets, t))["f1"], -t))
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    d, out = Path(a.data), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads((d / "sumber.json").read_text(encoding="utf-8"))
    target = json.loads((d / "target.json").read_text(encoding="utf-8"))
    hasil, per_butir = [], []
    for varian in ("label", "label+alias"):
        tdf, tkey = target_frame(target, alias=varian == "label+alias")
        for nama, mk in MATCHERS.items():
            t0 = time.time()
            try:
                pred = {ds: skor_terbaik(data[ds], tdf, tkey, mk()) for ds in DEV + UJI}
            except Exception as e:  # noqa: BLE001 - satu matcher gagal tidak menghentikan yang lain
                gagal = {"varian_target": varian, "metode": nama, "galat": f"{type(e).__name__}: {str(e)[:160]}"}
                print(json.dumps(gagal, ensure_ascii=False), flush=True)
                (out / "gagal.jsonl").open("a", encoding="utf-8").write(json.dumps(gagal, ensure_ascii=False) + "\n")
                continue
            detik = round(time.time() - t0, 1)
            tau = pilih_ambang(pred, data, DEV)
            tau_or = pilih_ambang(pred, data, UJI)
            baris = {"varian_target": varian, "metode": nama, "ambang_dev": round(tau, 4), "detik": detik}
            for lab, sets, t in (("dev", DEV, tau), ("uji", UJI, tau), ("uji_oracle", UJI, tau_or)):
                m = attr_metrics(items_pada(pred, data, sets, t))
                baris.update({f"{lab}_{k}": (round(v, 3) if isinstance(v, float) else v) for k, v in m.items()
                              if k in ("precision", "recall", "f1", "recall_null")})
            baris["ambang_oracle_uji"] = round(tau_or, 4)
            hasil.append(baris)
            print(json.dumps(baris, ensure_ascii=False), flush=True)
            for ds in DEV + UJI:
                for r, (k, s) in zip(data[ds], pred[ds]):
                    per_butir.append({"varian_target": varian, "metode": nama, "dataset": ds, "atribut": r["display"],
                                      "gold_status": r["gold_status"], "gold_key": r["gold_key"], "top1": k,
                                      "skor": round(s, 4), "pred_dengan_ambang_dev": k if k and s >= tau else ""})
    with open(out / "ringkasan_valentine.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(hasil[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(hasil)
    with open(out / "per_butir_valentine.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_butir[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(per_butir)


if __name__ == "__main__":
    main()
