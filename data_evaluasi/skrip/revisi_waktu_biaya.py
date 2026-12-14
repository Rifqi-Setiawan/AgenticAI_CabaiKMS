"""Waktu proses dan jumlah panggilan LLM per workbook dari run yang sudah ada (revisi reviewer v29, R1.8). Tanpa LLM.

Sumber: meta.json (detik dinding run harness) dan trace.json (provider_trace: satu entri per panggilan LLM, dengan
latency_ms) setiap run atribut sah, ditambah beban review (AUTO_ACCEPT vs REVIEW) dari mapping.csv.
Token tidak tercatat pada run lama; biaya dihitung terpisah setelah pencatatan usage ditambahkan (langkah kode).
Waktu manual diisi dari `waktu_manual.csv` bila ada (diukur user dengan stopwatch, lihat PROGRESS_REVISI_V29.md).

Jalankan dari folder data_evaluasi:
  python -I skrip/revisi_waktu_biaya.py --out hasil_eksperimen/revisi_reviewer_2026-12-14/waktu_biaya
"""
import argparse
import csv
import json
import statistics as st
import sys
from pathlib import Path

H = Path("hasil_eksperimen/hasil_harness")
RUNS = [  # (workbook, folder harness, subfolder jenis)
    ("R02", "2026-11-07_bge-m3", "atribut"), ("N07", "2026-11-07_bge-m3", "atribut"),
    ("N08", "2026-11-07_bge-m3", "atribut_n08var"), ("N09", "2026-11-07_bge-m3", "atribut"),
    ("P01", "2026-11-07_P01", "atribut"), ("P01", "2026-12-13_P01", "atribut"), ("B01", "2026-12-13_B01", "atribut"),
]
EXTRA_GLOB = "2026-12-1[4-9]_*"


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    runs = list(RUNS)
    for p in sorted(H.glob(EXTRA_GLOB)):
        for ds in ("P01", "B01"):
            if list(p.glob(f"rep*/atribut/{ds}/meta.json")):
                runs.append((ds, p.name, "atribut"))
    rows = []
    for ds, folder, jenis in runs:
        for d in sorted((H / folder).glob(f"rep*/{jenis}/{ds}")):
            m, t = d / "meta.json", d / "trace.json"
            if not m.exists() or not t.exists():
                continue
            meta = json.loads(m.read_text(encoding="utf-8"))
            if meta.get("status") != "ok":
                continue
            tr = json.loads(t.read_text(encoding="utf-8"))
            calls = [c for c in tr.get("provider_trace") or [] if c.get("role") in (None, "text")]
            lat = [c.get("latency_ms") or 0 for c in calls]
            usage = [c.get("usage") for c in calls if c.get("usage")]
            mp = read(d / "mapping.csv") if (d / "mapping.csv").exists() else []
            auto = sum(r.get("acceptance_status") == "AUTO_ACCEPT" for r in mp)
            rows.append({"workbook": ds, "run": folder, "rep": d.parts[-3], "atribut": len(mp), "detik": meta["detik"],
                         "panggilan_llm": len(calls), "latensi_llm_total_s": round(sum(lat) / 1000, 1),
                         "latensi_llm_median_s": round(st.median(lat) / 1000, 1) if lat else 0,
                         "auto_accept": auto, "review": len(mp) - auto,
                         "token_prompt": sum(u.get("prompt_tokens", 0) for u in usage) if usage else "",
                         "token_completion": sum(u.get("completion_tokens", 0) for u in usage) if usage else ""})
    manual = {}
    mf = out / "waktu_manual.csv"
    if mf.exists():
        for r in read(mf):
            manual.setdefault(r["workbook"], []).append(r)
    md = ["# Waktu dan panggilan LLM per workbook (run atribut sah)", "",
          "Dihasilkan oleh `skrip/revisi_waktu_biaya.py`. Detik = waktu dinding harness (parsing, retrieval, LLM, "
          "penulisan); panggilan LLM = entri provider_trace teks; review = atribut yang tidak ditulis otomatis.", "",
          "| Workbook | Run | Rep | Atribut | Detik | Detik/atribut | Panggilan LLM | Latensi LLM total (s) | Median (s) | "
          "Auto | Review | Token prompt | Token completion |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['workbook']} | {r['run']} | {r['rep']} | {r['atribut']} | {r['detik']:.0f} | "
                  f"{r['detik'] / max(r['atribut'], 1):.1f} | {r['panggilan_llm']} | {r['latensi_llm_total_s']} | "
                  f"{r['latensi_llm_median_s']} | {r['auto_accept']} | {r['review']} | {r['token_prompt']} | {r['token_completion']} |")
    if manual:
        md += ["", "## Waktu manual (stopwatch, satu operator = penulis)", "", "| Workbook | Tugas | Menit | Catatan |",
               "|---|---|---|---|"]
        for ds, rs in manual.items():
            md += [f"| {ds} | {r['tugas']} | {r['menit']} | {r.get('catatan', '')} |" for r in rs]
    with open(out / "waktu_per_run.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (out / "LAPORAN.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
