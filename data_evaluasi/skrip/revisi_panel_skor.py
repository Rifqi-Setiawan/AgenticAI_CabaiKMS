"""Skor kesepakatan panel anotator LLM terhadap referensi penulis (revisi reviewer v29, R1.6). Tanpa LLM.

Masukan: <panel>/jawaban.jsonl dari skrip/revisi_panel_llm.py (disalin dari VPS).
Tugas A (pemetaan): label butir = kunci kanonik untuk ONE_TO_ONE, "NULL" untuk NO_MATCH, nama status untuk lainnya.
  Dinilai pada butir yang referensinya ONE_TO_ONE/NO_MATCH (butir yang dipakai metrik paper). Dilaporkan: kesepakatan
  mentah dan kappa Cohen (nominal) penulis-model dan model-model, serta butir yang KEDUA model sepakat berbeda dari
  penulis (kandidat salah label, diadjudikasi dengan jangkar IPGRI/UPOV di verifikasi_gold/).
Tugas B (baris baru): C1 (karakter atau bukan), C2, C3, C4 (duplikat atau bukan) dan lolos-semua, biner.

  python -I skrip/revisi_panel_skor.py --panel hasil_eksperimen/revisi_reviewer_2026-12-14/panel_llm
"""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

GOLD = {"P01": "gold/gold_P01_P02_pvt.csv", "B01": "gold/gold_B01_brin.csv"}
LEMBAR = "hasil_eksperimen/ekstensi_skema_2026-11-17/skor/lembar_penilaian_baris_baru_terisi.csv"
JANGKAR = "verifikasi_gold/jangkar_deskriptor_template.csv"


def read(p, delim=","):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=delim))


def kappa(a, b):
    n = len(a)
    if n == 0:
        return float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb.get(k, 0) for k in ca) / (n * n)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def label_gold(g):
    if g["gold_status"] == "ONE_TO_ONE":
        return g["gold_canonical_keys"].strip()
    return "NULL" if g["gold_status"] == "NO_MATCH" else g["gold_status"]


def label_model(j):
    if not isinstance(j, dict):
        return "TANPA_JAWABAN"
    st = str(j.get("status", "")).strip().upper()
    keys = [str(k).strip() for k in (j.get("keys") or []) if str(k).strip()]
    if st == "ONE_TO_ONE" and len(keys) == 1:
        return keys[0]
    if st == "NO_MATCH":
        return "NULL"
    return st or "TANPA_JAWABAN"


def ya(v):
    return str(v).strip().upper() in ("Y", "YES", "TRUE")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", required=True)
    panel = Path(ap.parse_args().panel)
    jawab = {}
    for line in (panel / "jawaban.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r.get("jawaban") is not None or (r["tugas"], r["dataset"], r["id"], r["model"]) not in jawab:
            jawab[(r["tugas"], r["dataset"], r["id"], r["model"])] = r
    models = sorted({k[3] for k in jawab})
    jangkar = {r["canonical_key"]: r for r in read(JANGKAR)}
    hasil = {"model": models, "pemetaan": {}, "baris_baru": {}}
    md = ["# Panel anotator LLM sebagai anotator kedua yang buta", "",
          f"Model panel: {', '.join(models)} (bukan Gemini). Prompt dan butir: `prompt_*.txt`, `butir.json`. "
          "Dihasilkan oleh `skrip/revisi_panel_skor.py`.", "",
          "## A. Pemetaan atribut (butir referensi ONE_TO_ONE/NO_MATCH)", "",
          "| Dataset | Pasangan | n | Sepakat | Kappa |", "|---|---|---|---|---|"]
    beda_semua = []
    for ds, path in GOLD.items():
        gold = {g["mapping_item_id"]: g for g in read(path) if g["dataset_id"] == ds
                and g["gold_status"] in ("ONE_TO_ONE", "NO_MATCH")}
        ids = sorted(gold)
        lab = {"penulis": [label_gold(gold[i]) for i in ids]}
        for m in models:
            lab[m] = [label_model((jawab.get(("pemetaan", ds, i, m)) or {}).get("jawaban")) for i in ids]
        pasangan = [("penulis", m) for m in models] + [(models[x], models[y]) for x in range(len(models))
                                                        for y in range(x + 1, len(models))]
        hasil["pemetaan"][ds] = {}
        for a, b in pasangan:
            n = len(ids)
            sep = sum(x == y for x, y in zip(lab[a], lab[b]))
            k = kappa(lab[a], lab[b])
            hasil["pemetaan"][ds][f"{a}~{b}"] = {"n": n, "sepakat": sep, "kappa": round(k, 3)}
            md.append(f"| {ds} | {a} ~ {b} | {n} | {sep} ({sep / n:.2f}) | {k:.3f} |")
        if len(models) >= 2:
            for idx, i in enumerate(ids):
                lm = {lab[m][idx] for m in models}
                if len(lm) == 1 and lab["penulis"][idx] not in lm:
                    mk = next(iter(lm))
                    beda_semua.append({"dataset": ds, "atribut": gold[i]["source_attribute_display"],
                                       "penulis": lab["penulis"][idx], "panel": mk,
                                       "jangkar_penulis": jangkar.get(lab["penulis"][idx], {}).get("kecocokan", "-"),
                                       "jangkar_panel": jangkar.get(mk, {}).get("kecocokan", "-"),
                                       "alasan_panel": " / ".join(
                                           str((jawab[("pemetaan", ds, i, m)].get("jawaban") or {}).get("reason", ""))
                                           for m in models), "putusan_adjudikasi": "", "dasar_adjudikasi": ""})
            hasil["pemetaan"][ds]["panel_sepakat_beda_dari_penulis"] = sum(1 for x in beda_semua if x["dataset"] == ds)
    with open(panel / "ketidaksepakatan_untuk_adjudikasi.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(beda_semua[0]) if beda_semua else ["dataset"])
        w.writeheader()
        w.writerows(beda_semua)
    md += ["", f"Butir yang kedua model sepakat berbeda dari penulis: {len(beda_semua)} "
           "(`ketidaksepakatan_untuk_adjudikasi.csv`).", ""]

    lembar = [b for b in read(LEMBAR, ";")]
    kol = {k.split(" ")[0]: k for k in lembar[0]}
    md += ["## B. Baris baru ekstensi skema 17 Nov (kriteria C1-C4)", "",
           "| Kriteria | Model | n | Sepakat | Kappa | Lolos menurut penulis / model |", "|---|---|---|---|---|---|"]
    for m in models:
        rows = []
        for b in lembar:
            if not b[kol["jenis"]].strip():
                continue
            j = (jawab.get(("baris_baru", "ekstensi_2026-11-17", b["canonical_key"], m)) or {}).get("jawaban") or {}
            p = {"C1": b[kol["jenis"]].strip() in ("tanaman", "lingkungan", "agronomi"),
                 "C2": b[kol["label_tepat"]].strip() == "Y", "C3": b[kol["grup_benar"]].strip() == "Y",
                 "C4": not b[kol["seharusnya_gabung_ke"]].strip()}
            c4 = j.get("C4")
            q = {"C1": str(j.get("C1", "")).strip() in ("plant", "environment", "agronomy"), "C2": ya(j.get("C2")),
                 "C3": ya(j.get("C3")), "C4": c4 in (None, "", "null", "None")}
            p["lolos"], q["lolos"] = all(p.values()), all(q.values())
            rows.append((p, q))
        hasil["baris_baru"][m] = {}
        for c in ("C1", "C2", "C3", "C4", "lolos"):
            a = [p[c] for p, _ in rows]
            b_ = [q[c] for _, q in rows]
            sep = sum(x == y for x, y in zip(a, b_))
            k = kappa(a, b_)
            hasil["baris_baru"][m][c] = {"n": len(rows), "sepakat": sep, "kappa": round(k, 3),
                                         "ya_penulis": sum(a), "ya_model": sum(b_)}
            md.append(f"| {c} | {m} | {len(rows)} | {sep} | {k:.3f} | {sum(a)} / {sum(b_)} |")
    (panel / "skor.json").write_text(json.dumps(hasil, indent=2, ensure_ascii=False), encoding="utf-8")
    (panel / "LAPORAN.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
