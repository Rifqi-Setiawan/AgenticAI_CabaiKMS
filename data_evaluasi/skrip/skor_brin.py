"""Skor run BRIN (B01) dan run ulang P01 (Gemini 3.8 Flash, penalaran medium), 13 Des 2026.

Pencocokan butir, varian (S1 exact-name, S2 retrieval top-1, S4 sistem penuh), metrik inti dan beban review sama dengan
skor_atribut_e2e.py; akurasi isi sel memakai akurasi_sel.py (mode ketat = varietas dicocokkan lewat judul kolom).

Jalankan dari folder data_evaluasi:
  python skrip/skor_brin.py --b01 hasil_eksperimen/hasil_harness/2026-12-13_B01 \
      --p01-lama hasil_eksperimen/hasil_harness/2026-11-07_P01 --p01-baru hasil_eksperimen/hasil_harness/2026-12-13_P01 \
      --out hasil_eksperimen/brin_2026-12-13
"""
import argparse
import csv
import json
import re
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import akurasi_sel as asl  # noqa: E402
import skor_atribut_e2e as se  # noqa: E402

GOLD_B01 = "gold/gold_B01_brin.csv"
GOLD_P01 = "gold/gold_P01_P02_pvt.csv"
VARIAN = ("S1", "S2", "S4")


def items(gold, root, ds, rep):
    se.sumber = lambda a, b, r: [(ds, Path(a) / f"rep{r}" / "atribut" / ds / "mapping.csv")]
    return list(se.butir([g for g in gold if g["dataset_id"] == ds], root, root, rep).values())


def ringkas(its):
    out = {v: se.metrik(its, v) for v in VARIAN}
    out["ci_f1_S4"] = se.ci(its, "S4")
    out["beban"] = se.beban(its)
    return out


def sel_b01(gold, root, rep):
    asl.SUMBER = {"B01": ("B01_brin_morfologi_capsicum.xlsx", "Karakter Morfologi", "trans", None, None)}
    asl.SRC = Path("inputs")
    kunci = asl.bangun_kunci(gold)["B01"]
    res, _ = asl.nilai("B01", kunci, asl.baca_keluaran(Path(root) / f"rep{rep}" / "atribut" / "B01" / "hasil_asli.xlsx",
                                                      asl.kunci_baris()))
    return res


def galat_llm(root, rep, ds, gold):
    """Atribut yang panggilan LLM-nya gagal (mis. kredit habis, galat gateway setelah ulang habis).

    -> (semua atribut gagal, atribut gagal yang termasuk butir dinilai). Rep/run tidak sah bila daftar kedua tidak kosong;
    kegagalan pada butir AMBIGUOUS/COMPOSITE tidak memengaruhi skor dan hanya dicatat.
    """
    p = Path(root) / f"rep{rep}" / "atribut" / ds / "trace.json"
    if not p.exists():
        return [], []
    gagal = [m.group(1) for e in json.loads(p.read_text(encoding="utf-8"))["error_trace"]
             if ("provider_request_error" in str(e) or "provider_retry_exhausted" in str(e))
             for m in [re.search(r"atribut='(.*?)'", str(e))] if m]
    dinilai = {g["source_attribute_display"].strip() for g in gold
               if g["dataset_id"] == ds and g["gold_status"] in ("ONE_TO_ONE", "NO_MATCH")}
    return gagal, [x for x in gagal if x.strip() in dinilai]


def model_run(root, rep, ds):
    """Model dan tingkat penalaran dari provider_trace. Gateway OpenAI-compatible (9Router, Gater) dianggap setara."""
    p = Path(root) / f"rep{rep}" / "atribut" / ds / "trace.json"
    if not p.exists():
        return "-"
    out = set()
    for t in json.loads(p.read_text(encoding="utf-8")).get("provider_trace") or []:
        m = (t.get("model_id") or "").removeprefix("ag/")
        effort = t.get("reasoning_effort")
        for e in ("low", "medium", "high"):
            if m.endswith("-" + e):
                m, effort = m[: -len(e) - 1], effort or e
        out.add(f"{m} (penalaran {effort or 'bawaan'})")
    return ", ".join(sorted(out)) or "-"


def meta(root, rep, ds):
    p = Path(root) / f"rep{rep}" / "atribut" / ds / "meta.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def fmt(m):
    return f"{m['precision']:.3f} | {m['recall']:.3f} | {m['f1']:.3f} | {m['recall_atribut_baru']:.3f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--b01", required=True)
    ap.add_argument("--p01-lama")
    ap.add_argument("--p01-baru")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    gb = se.read(GOLD_B01)
    hasil = {"B01": {}, "mentah": {}, "P01": {}}
    md = ["# Run BRIN (B01) dan run ulang P01 (13 Des 2026)", "",
          f"Model B01 (dari provider_trace): {'; '.join(sorted({model_run(a.b01, r, 'B01') for r in se.reps_di(a.b01)} - {'-'}))}. `KMS_DYNAMIC_SCHEMA=0`, tanpa foto, k=8, bge-m3. "
          f"Gold B01: `{GOLD_B01}` (terverifikasi). Gold P01: `{GOLD_P01}`. Dihasilkan oleh `skrip/skor_brin.py`.", ""]

    reps = se.reps_di(a.b01)
    md += ["## B01: pemetaan atribut", "", "| Rep | Varian | P | R | F1 | Recall NULL |", "|---|---|---|---|---|---|"]
    per = {}
    for r in reps:
        m = meta(a.b01, r, "B01")
        if not m or m.get("status") != "ok":
            md.append(f"| {r} | - | {'gagal: ' + str(m.get('galat')) if m else 'tidak sah, dipindah ke _tidak_sah (lihat RIWAYAT_ULANG.txt)'} | | | |")
            continue
        gagal, gagal_dinilai = galat_llm(a.b01, r, "B01", gb)
        if gagal_dinilai:
            hasil["B01"].setdefault("tidak_sah", {})[r] = gagal_dinilai
            md.append(f"| {r} | - | TIDAK SAH: {len(gagal_dinilai)} butir dinilai gagal dipanggil LLM | | | |")
            continue
        if gagal:
            hasil["B01"].setdefault("gagal_tidak_dinilai", {})[r] = gagal
        its = items(gb, a.b01, "B01", r)
        rk = ringkas(its)
        rk["sel"] = sel_b01(gb, a.b01, r)
        rk["detik"] = m["detik"]
        per[r] = rk
        for v in VARIAN:
            md.append(f"| {r} | {v} | {fmt(rk[v])} |")
    hasil["B01"]["per_rep"] = per
    if per:
        f1 = [p["S4"]["f1"] for p in per.values()]
        md += ["", f"F1 S4 rata-rata {st.mean(f1):.3f} (sd {st.pstdev(f1):.3f}, {len(f1)} rep); "
               f"CI 95% bootstrap butir rep{min(per)} {per[min(per)]['ci_f1_S4'][0]:.3f}-{per[min(per)]['ci_f1_S4'][1]:.3f}. "
               f"Butir dinilai: {per[min(per)]['S4']['n_target']} ONE_TO_ONE + {per[min(per)]['S4']['n_tanpa_target']} NO_MATCH.", "",
               "Beban review (S4) per rep: " + "; ".join(f"rep{r} {p['beban']}" for r, p in per.items()), "",
               "## B01: akurasi isi sel (mode ketat)", "", "| Rep | Benar | Salah tulis | Terlewat | Harapan | P | R | F1 | detik |",
               "|---|---|---|---|---|---|---|---|---|"]
        for r, p in per.items():
            k = p["sel"]["ketat"]
            md.append(f"| {r} | {k['benar']} | {k['salah_tulis']} | {k['terlewat']} | {k['harapan']} | {k['precision']:.3f} | "
                      f"{k['recall']:.3f} | {k['f1']:.3f} | {p['detik']} |")
        r1 = items(gb, a.b01, "B01", min(per))
        salah = [i for i in r1 if i["S4"] != (i["gold_key"] if i["gold_status"] == "ONE_TO_ONE" else "")]
        disp = {g["mapping_item_id"]: g["source_attribute_display"] for g in gb}
        md += ["", f"### Butir S4 yang salah (rep{min(per)})", "", "| Atribut | Gold | Prediksi | Metode | Status |", "|---|---|---|---|---|"]
        md += [f"| {disp[i['id']]} | {i['gold_status']} {i['gold_key']} | {i['S4'] or '(kosong)'} | {i['method']} | {i['alasan']} |" for i in salah]
        hasil["B01"]["salah_rep1"] = [{**i, "atribut": disp[i["id"]]} for i in salah]

    md += ["", "## Berkas BRIN mentah (tanpa penyesuaian)", "", "| Run | Sheet | Rep | Status | Galat |", "|---|---|---|---|---|"]
    for ds in ("B01M1", "B01M2"):
        for r in reps:
            m = meta(a.b01, r, ds)
            if m:
                hasil["mentah"][f"{ds}_rep{r}"] = {k: m.get(k) for k in ("status", "galat", "n_mapping", "sheet")}
                md.append(f"| {ds} | {m['sheet']} | {r} | {m['status']} | {(m.get('galat') or '')[:160]} |")

    if a.p01_lama and a.p01_baru:
        gp = se.read(GOLD_P01)
        md += ["", "## P01: run 7 Nov 2026 (angka paper) vs run ulang 13 Des 2026", "", "| Run | Varian | P | R | F1 | Recall NULL |", "|---|---|---|---|---|---|"]
        res = {}
        for lab, root in (("7 Nov", a.p01_lama), ("13 Des", a.p01_baru)):
            md.append(f"| {lab} | model | {model_run(root, 1, 'P01')} | | | |")
            gagal, gagal_dinilai = galat_llm(root, 1, "P01", gp)
            if gagal_dinilai:
                raise SystemExit(f"run P01 {lab} tidak sah: butir dinilai gagal dipanggil LLM: {gagal_dinilai}")
            if gagal:
                md.append(f"| {lab} | catatan | panggilan LLM gagal pada butir yang tidak dinilai: {', '.join(gagal)} | | | |")
                hasil["P01"].setdefault("gagal_tidak_dinilai", {})[lab] = gagal
            its = items(gp, root, "P01", 1)
            res[lab] = {i["id"]: i for i in its}
            rk = ringkas(its)
            hasil["P01"][lab] = rk
            for v in VARIAN:
                md.append(f"| {lab} | {v} | {fmt(rk[v])} |")
        disp = {g["mapping_item_id"]: g["source_attribute_display"] for g in gp}
        beda = [k for k in res["7 Nov"] if k in res["13 Des"] and res["7 Nov"][k]["S4"] != res["13 Des"][k]["S4"]]
        md += ["", f"Butir dengan prediksi S4 berbeda: {len(beda)}.", "", "| Atribut | Gold | 7 Nov | 13 Des |", "|---|---|---|---|"]
        md += [f"| {disp[k]} | {res['7 Nov'][k]['gold_status']} {res['7 Nov'][k]['gold_key']} | {res['7 Nov'][k]['S4'] or '-'} | "
               f"{res['13 Des'][k]['S4'] or '-'} |" for k in beda]
        hasil["P01"]["beda"] = [{"atribut": disp[k], "7 Nov": res["7 Nov"][k]["S4"], "13 Des": res["13 Des"][k]["S4"],
                                 "gold": res["7 Nov"][k]["gold_key"], "status": res["7 Nov"][k]["gold_status"]} for k in beda]

    (out / "skor.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (out / "LAPORAN.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
