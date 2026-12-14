"""Panel anotator LLM lintas keluarga sebagai anotator kedua yang buta (revisi reviewer v29, R1.6).

Dua tugas, dinilai terpisah oleh setiap model panel (bukan Gemini, karena sistem memakai Gemini):
  A. Pemetaan atribut sumber -> baris template (P01 dan B01, semua butir gold). Panel hanya melihat label sumber, konteks
     struktur, contoh nilai, dan daftar baris template (label, domain, contoh nilai), dengan definisi kategori dari
     docs/annotation_guidelines_v1.md. Gold, keluaran sistem, skor, dan retrieval tidak diberikan.
  B. Kriteria C1-C4 untuk baris baru hasil ekstensi skema 17 Nov 2026 (lembar penilaian yang sama dengan penulis,
     tanpa kolom isian penulis).

Keluaran mentah per (tugas, butir, model) ditulis ke <out>/jawaban.jsonl dan bisa dilanjutkan (butir yang sudah ada
dilewati). Skor kesepakatan dihitung terpisah oleh skrip/revisi_panel_skor.py.

Dijalankan di VPS dari root repo (butuh parser repo), key gateway lewat stdin:
  ... python -B data_evaluasi/skrip/revisi_panel_llm.py --out <folder> --models cc/claude-haiku-5-5,gh/gpt-4o <<< "$KEY"
Variabel: PANEL_BASE_URL (gateway OpenAI-compatible).
"""
import argparse
import csv
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from src.agents.schema_matching.source_parsing import load_row_oriented_columns, load_transposed_rows  # noqa: E402
from src.schema.canonical import CanonicalSchema  # noqa: E402

DE = ROOT / "data_evaluasi"
GOLD = {"P01": DE / "gold/gold_P01_P02_pvt.csv", "B01": DE / "gold/gold_B01_brin.csv"}
EXT = DE / "hasil_eksperimen/ekstensi_skema_2026-11-17"
LEMBAR = EXT / "skor/lembar_penilaian_baris_baru_terisi.csv"
N_NILAI = 6

PEDOMAN = """You are an independent annotator for an agricultural data-standardization study on chili (Capsicum) variety
descriptions. Decide which characteristic of a canonical template a source spreadsheet attribute expresses.
Use only the source label, its structural context, its sample values, and the canonical reference list.

Decision categories:
- ONE_TO_ONE: the attribute expresses exactly one canonical characteristic. Give exactly one key. A spelling variant
  or an established synonym is still one-to-one when context and values agree. Units and formatting do not create a
  different concept; use them only as semantic evidence.
- NO_MATCH: a valid attribute, but no canonical characteristic represents its meaning (e.g. identity or administrative
  fields, or a plant characteristic the template does not contain). Do not force a broad or lexically close key.
- AMBIGUOUS: the evidence is insufficient to choose among two or more plausible keys; list them as candidates.
  Difficulty alone is not ambiguity: if only one candidate remains after using context, values, units and the
  canonical examples, use ONE_TO_ONE.
- COMPOSITE: one attribute contains several canonical concepts (e.g. "length x width"); give every key.
- EXCLUDE: malformed or unusable item (parser artifact, unreadable); explain why.
A characteristic measured differently from the canonical one (for example a diameter versus a circumference, or a
different plant part or growth stage) is a different concept.

Answer with one JSON object only, no prose:
{"status": "ONE_TO_ONE|NO_MATCH|AMBIGUOUS|COMPOSITE|EXCLUDE", "keys": ["<canonical_key>", ...], "reason": "<max 25 words>"}
"keys" holds the single key for ONE_TO_ONE, all keys for COMPOSITE, the candidate keys for AMBIGUOUS, and is empty
otherwise. Use canonical keys exactly as written in the reference list."""

PEDOMAN_BARIS = """You are an independent curator for an agricultural knowledge base on chili (Capsicum) varieties.
An automated system proposed a NEW canonical row (characteristic) because some source attributes matched no existing
template row. Judge the proposed row against four criteria, using only the information given:
- C1 kind: what the row describes. "plant" (an observable plant characteristic), "environment" (growing environment),
  "agronomy" (cultivation/yield practice or performance), or "not_characteristic" (identity, administrative, source
  metadata, free text, or anything that is not a characteristic of the variety).
- C2 label faithful: is the Indonesian label a faithful name for the meaning of the source attribute(s)? Y or N.
- C3 single meaning: do ALL grouped source attributes mean the same characteristic (same plant part, same measure,
  same stage)? Y or N.
- C4 duplicate: if an EXISTING template row already has the same meaning, give its key; otherwise null.

Answer with one JSON object only, no prose:
{"C1": "plant|environment|agronomy|not_characteristic", "C2": "Y|N", "C3": "Y|N", "C4": "<template key or null>",
 "reason": "<max 25 words>"}"""


def read(p, delim=","):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=delim))


def referensi(schema):
    baris = []
    for r in schema.rows:
        if r.canonical_key.startswith("gambar_") or r.canonical_key == "lokasi":
            continue  # baris foto/lokasi bukan target pemetaan atribut
        contoh = "; ".join(str(v) for v in r.contoh_nilai[:3])
        baris.append(f"- {r.canonical_key} | label: {r.label} | domain: {r.domain} | examples: {contoh}")
    return "Canonical reference list (key | label | domain | examples):\n" + "\n".join(baris)


def butir_pemetaan():
    out = []
    for ds, path in GOLD.items():
        gold = [g for g in read(path) if g["dataset_id"] == ds]
        g0 = gold[0]
        p = DE / "inputs" / g0["source_file_name"]
        parsed = (load_transposed_rows(p, g0["source_sheet"])[0] if g0["source_format"] == "transposed"
                  else load_row_oriented_columns(p, g0["source_sheet"]))
        attrs = {a.display_name.strip(): a for a in parsed}
        for g in gold:
            a = attrs.get(g["source_attribute_display"].strip())
            nilai = []
            if a is not None:
                for v in a.row_values:
                    s = "" if v is None else str(v).strip()
                    if s and s not in nilai:
                        nilai.append(s)
                    if len(nilai) >= N_NILAI:
                        break
            out.append({"tugas": "pemetaan", "dataset": ds, "id": g["mapping_item_id"],
                        "label": g["source_attribute_display"].strip(), "konteks": g.get("source_context", "").strip(),
                        "nilai": nilai})
    return out


def grup_sumber():
    """Atribut sumber yang ditulis ke setiap baris baru di semua workbook run ekstensi (dasar penilaian C3 penulis)."""
    grup = {}
    for f in sorted(EXT.glob("rep1/*/*/mapping.csv")):
        for r in read(f):
            k = (r.get("proposed_target_canonical_key") or "").strip()
            if k and r.get("canonical_write") == "True":
                grup.setdefault(k, []).append(r["source_attribute_display"].strip())
    return grup


def butir_baris():
    out = []
    grup = grup_sumber()
    for b in read(LEMBAR, ";"):
        sumber = [b["source_label"].strip()] + grup.get(b["canonical_key"], [])
        out.append({"tugas": "baris_baru", "dataset": "ekstensi_2026-11-17", "id": b["canonical_key"],
                    "label": b["label"].strip(), "domain": b["domain"].strip(), "sumber": list(dict.fromkeys(sumber)),
                    "contoh": b["examples"].strip()})
    return out


def pesan(butir, ref):
    if butir["tugas"] == "pemetaan":
        u = (f"{ref}\n\nSource attribute: {butir['label']}\nStructural context: {butir['konteks'] or '-'}\n"
             f"Sample values: {' || '.join(butir['nilai']) or '(empty)'}")
        return [{"role": "system", "content": PEDOMAN}, {"role": "user", "content": u}]
    u = (f"{ref}\n\nProposed new row: key {butir['id']} | label: {butir['label']} | domain: {butir['domain']}\n"
         f"Grouped source attributes: {' || '.join(butir['sumber'])}\nExample values: {butir['contoh'] or '-'}")
    return [{"role": "system", "content": PEDOMAN_BARIS}, {"role": "user", "content": u}]


def urai(teks):
    m = re.search(r"\{.*\}", teks or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def panggil(client, model, msgs):
    for i in range(80):  # gangguan Gater 14 Des: tunggu sampai pulih (maks ~6 jam), isi permintaan tidak berubah
        try:
            t = time.time()
            r = client.chat.completions.create(model=model, messages=msgs, temperature=0, max_tokens=600)
            teks = r.choices[0].message.content
            usage = r.usage.model_dump() if getattr(r, "usage", None) else {}
            return teks, round(time.time() - t, 2), usage, None
        except Exception as e:  # noqa: BLE001 - batas laju/galat sementara gateway dicoba ulang
            err = f"{type(e).__name__}: {str(e)[:300]}"
            if i == 79:
                return None, None, {}, err
            time.sleep(min(300, 30 * (i + 1)))


def main():
    from openai import OpenAI

    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--models", required=True)
    ap.add_argument("--tugas", default="pemetaan,baris_baru")
    a = ap.parse_args()
    key = sys.stdin.readline().strip()
    client = OpenAI(base_url=os.environ["PANEL_BASE_URL"], api_key=key, max_retries=0, timeout=120)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    schema = CanonicalSchema.from_template()
    ref = referensi(schema)
    butir = []
    if "pemetaan" in a.tugas:
        butir += butir_pemetaan()
    if "baris_baru" in a.tugas:
        butir += butir_baris()
    (out / "butir.json").write_text(json.dumps(butir, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "prompt_pemetaan.txt").write_text(PEDOMAN + "\n\n" + ref, encoding="utf-8")
    (out / "prompt_baris_baru.txt").write_text(PEDOMAN_BARIS + "\n\n" + ref, encoding="utf-8")
    fj = out / "jawaban.jsonl"
    selesai = set()
    if fj.exists():
        for line in fj.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("jawaban") is not None:
                selesai.add((r["tugas"], r["dataset"], r["id"], r["model"]))
    models = [m.strip() for m in a.models.split(",") if m.strip()]
    with open(fj, "a", encoding="utf-8") as f:
        for model in models:
            for b in butir:
                k = (b["tugas"], b["dataset"], b["id"], model)
                if k in selesai:
                    continue
                teks, detik, usage, err = panggil(client, model, pesan(b, ref))
                rec = {"tugas": b["tugas"], "dataset": b["dataset"], "id": b["id"], "label": b["label"], "model": model,
                       "jawaban": urai(teks), "teks": teks, "detik": detik, "usage": usage, "galat": err,
                       "waktu": time.strftime("%Y-%m-%dT%H:%M:%S")}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
            print(f"{time.strftime('%F %T')} model {model} selesai", flush=True)


if __name__ == "__main__":
    main()
