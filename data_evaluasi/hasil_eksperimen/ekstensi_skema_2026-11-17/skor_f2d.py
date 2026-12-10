"""Skor F2 ulang (17 Nov 2026): mode adaptif (skema dinamis) vs mode beku, terhadap gold terverifikasi. Tanpa LLM.

Jalankan dari folder data_evaluasi repo dengan interpreter repo:
  ../.venv-kms/bin/python -B <skrip> <adaptif_rep1> <beku_bge-m3_rep1> <beku_P01_rep1> <rows_final.json> <out_dir>
"""
import collections
import csv
import json
import sys
from pathlib import Path

HERE = Path.cwd()
sys.path.insert(0, str(HERE / "skrip"))
sys.path.insert(0, str(HERE.parent))
import hitung_metrik as hm  # noqa: E402
import konversi_ui as ku  # noqa: E402
from src.schema.canonical import CanonicalSchema  # noqa: E402

ORDER = ["R02", "N07", "N08", "N09", "P01"]
TKEYS = {r.canonical_key for r in CanonicalSchema.from_template().rows}


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def mpath(root, ds):
    return Path(root) / ("atribut_n08var" if ds == "N08" else "atribut") / ds / "mapping.csv"


def load(f, ds, gold):
    exact = {(g["dataset_id"], g["source_attribute_display"].strip()): g for g in gold}
    fuzzy = {}
    for g in gold:
        fuzzy.setdefault((g["dataset_id"], ku.norm(g["source_attribute_display"])), []).append(g)
    out = []
    for r in read(f):
        disp = r["source_attribute_display"].strip()
        g = exact.get((ds, disp))
        if g is None:
            c = fuzzy.get((ds, ku.norm(disp)), [])
            g = c[0] if len(c) == 1 else None
        out.append({
            "disp": disp, "gold": g["gold_status"] if g else "TANPA_GOLD", "gkey": g["gold_canonical_keys"] if g else "",
            "gid": g["mapping_item_id"] if g else None,
            "prop": (r.get("proposed_target_canonical_key") or "").strip(),
            "status": (r.get("acceptance_status") or "").strip(),
            "acq": (r.get("acquisition_status") or "").strip(),
            "write": (r.get("canonical_write") or "").strip().lower() in ("true", "1"),
        })
    return out


def f1(rows, template_only):
    items = []
    for r in rows:
        if r["gold"] not in ("ONE_TO_ONE", "NO_MATCH"):
            continue
        p = r["prop"]
        if template_only and p not in TKEYS:
            p = ""
        items.append({"gold_status": r["gold"], "gold_key": r["gkey"], "pred_key": p})
    return hm.attr_metrics(items)


def main():
    adp, froz, froz_p01, rows_final, out = sys.argv[1:6]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    gold = read("gold/final/gold_semua_dataset_final.csv") + [g for g in read("gold/gold_P01_P02_pvt.csv") if g["dataset_id"] == "P01"]
    md = ["# F2 ulang: skema kanonik dinamis pada data dan sistem sekarang (satu sekuens)\n",
          f"Urutan {' -> '.join(ORDER)}; database evaluasi kosong di awal. Mode beku pembanding: run paper "
          "(2026-11-07_bge-m3 rep1, 2026-11-07_P01 rep1). Template = 60 baris kanonik.\n"]
    res = {"per_workbook": {}, "merges": [], "new_row_on_target": [], "template_writes_wrong": [], "reuse": [], "p01_misses": []}

    md.append("## M1 hasil akuisisi per kandidat\n")
    md.append("| Workbook | Atribut | Kandidat | NEW_ROW | MERGED_TO baris baru | MERGED_TO template | NOT_CHARACTERISTIC | FAILED | Lain |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    md4 = ["## M4 pemetaan template: beku vs adaptif (butir ONE_TO_ONE + NO_MATCH)\n",
           "Adaptif (template saja): prediksi ke baris akuisisi dianggap NULL. Adaptif (ketat): prediksi ke baris akuisisi "
           "dihitung sebagai prediksi, sehingga NO_MATCH yang diakuisisi menjadi salah positif terhadap gold.\n",
           "| Workbook | F1 beku | F1 adaptif (template saja) | F1 adaptif (ketat) | P / R adaptif (template saja) | NULL recall adaptif (template saja) |",
           "|---|---|---|---|---|---|"]
    tot = collections.Counter()
    for ds in ORDER:
        fa = mpath(adp, ds)
        if not fa.exists():
            md.append(f"| {ds} | (tidak ada keluaran) | | | | | | | |")
            continue
        A = load(fa, ds, gold)
        F = load(mpath(froz_p01 if ds == "P01" else froz, ds), ds, gold)
        c = collections.Counter()
        for r in A:
            if not r["acq"]:
                continue
            c["kandidat"] += 1
            s = r["acq"].split(":")[0]
            if s == "MERGED_TO":
                key = r["acq"].split(":", 1)[1]
                tipe = "template" if key in TKEYS else "baris_baru"
                c["MERGED_" + tipe] += 1
                if tipe == "template":
                    benar = r["gold"] == "ONE_TO_ONE" and r["gkey"] == key
                    nilai = "benar" if benar else ("ambigu/komposit" if r["gold"] in ("AMBIGUOUS", "COMPOSITE") else "salah")
                else:
                    nilai = ("salah: seharusnya baris template " + r["gkey"]) if r["gold"] == "ONE_TO_ONE" else "perlu penilaian manusia"
                res["merges"].append({"ds": ds, "atribut": r["disp"], "ke": key, "tipe": tipe, "gold": r["gold"], "gold_key": r["gkey"], "nilai": nilai})
            elif s in ("NEW_ROW", "NOT_CHARACTERISTIC", "FAILED"):
                c[s] += 1
                if s == "NEW_ROW" and r["gold"] == "ONE_TO_ONE":
                    res["new_row_on_target"].append({"ds": ds, "atribut": r["disp"], "baris_baru": r["prop"], "gold_key": r["gkey"]})
            else:
                c["lain"] += 1
        for r in A:  # pemakaian ulang: dipetakan matcher (bukan jalur akuisisi) ke baris akuisisi
            if not r["acq"] and r["prop"] and r["prop"] not in TKEYS:
                res["reuse"].append({"ds": ds, "atribut": r["disp"], "ke": r["prop"], "gold": r["gold"]})
        for r in A:  # tulisan ke baris template yang salah menurut gold
            if r["status"] == "AUTO_ACCEPT" and r["prop"] in TKEYS and r["gold"] in ("ONE_TO_ONE", "NO_MATCH") and r["prop"] != r["gkey"]:
                res["template_writes_wrong"].append({"ds": ds, "atribut": r["disp"], "ke": r["prop"], "gold": r["gold"],
                                                     "gold_key": r["gkey"], "jalur": "akuisisi" if r["acq"] else "matcher"})
        if ds == "P01":
            fmap = {r["gid"]: r for r in F if r["gid"]}
            for r in A:
                fr = fmap.get(r["gid"])
                if r["gold"] == "ONE_TO_ONE" and fr and fr["prop"] != r["gkey"]:
                    res["p01_misses"].append({"atribut": r["disp"], "gold_key": r["gkey"], "beku": fr["prop"] or "NULL",
                                              "adaptif": r["prop"] or "NULL", "akuisisi": r["acq"] or "-"})
        tot.update(c)
        md.append(f"| {ds} | {len(A)} | {c['kandidat']} | {c['NEW_ROW']} | {c['MERGED_baris_baru']} | {c['MERGED_template']} | "
                  f"{c['NOT_CHARACTERISTIC']} | {c['FAILED']} | {c['lain']} |")
        mf, mt, ms = f1(F, False), f1(A, True), f1(A, False)
        md4.append(f"| {ds} | {mf['f1']:.3f} | {mt['f1']:.3f} | {ms['f1']:.3f} | {mt['precision']:.3f} / {mt['recall']:.3f} | "
                   f"{mt['recall_atribut_baru']:.3f} |")
        res["per_workbook"][ds] = {"m1": dict(c), "f1_beku": mf, "f1_adaptif_template": mt, "f1_adaptif_ketat": ms, "n_atribut": len(A)}
    md.append(f"| **Total** | | {tot['kandidat']} | {tot['NEW_ROW']} | {tot['MERGED_baris_baru']} | {tot['MERGED_template']} | "
              f"{tot['NOT_CHARACTERISTIC']} | {tot['FAILED']} | {tot['lain']} |\n")
    md += md4 + [""]

    md.append("## M2 merge ke baris yang sudah ada\n")
    mt = [m for m in res["merges"] if m["tipe"] == "template"]
    mb = [m for m in res["merges"] if m["tipe"] == "baris_baru"]
    cnt = collections.Counter(m["nilai"] for m in mt)
    md.append(f"- Ke baris **template**: {len(mt)} merge; benar {cnt['benar']}, salah {cnt['salah']}, ambigu/komposit {cnt['ambigu/komposit']} (menurut gold).")
    md.append(f"- Ke **baris baru** (sinonim): {len(mb)} merge; {sum(1 for m in mb if m['nilai'].startswith('salah'))} seharusnya ke baris template menurut gold, sisanya perlu penilaian manusia.\n")
    md.append("| Workbook | Atribut | Digabung ke | Jenis | Gold | Kunci gold | Penilaian |")
    md.append("|---|---|---|---|---|---|---|")
    for m in res["merges"]:
        md.append(f"| {m['ds']} | {m['atribut']} | `{m['ke']}` | {m['tipe']} | {m['gold']} | {m['gold_key']} | {m['nilai']} |")
    md.append("")
    md.append(f"## Baris baru untuk atribut yang punya baris template (gold ONE_TO_ONE): {len(res['new_row_on_target'])}\n")
    for x in res["new_row_on_target"]:
        md.append(f"- {x['ds']}: {x['atribut']} -> baris baru `{x['baris_baru']}`, seharusnya `{x['gold_key']}`")
    md.append("")
    md.append(f"## Tulisan otomatis ke baris template yang salah menurut gold: {len(res['template_writes_wrong'])}\n")
    for x in res["template_writes_wrong"]:
        md.append(f"- {x['ds']} ({x['jalur']}): {x['atribut']} -> `{x['ke']}`; gold {x['gold']} {x['gold_key']}")
    md.append("")
    md.append(f"## M5 pemakaian ulang baris akuisisi oleh matcher: {len(res['reuse'])} atribut\n")
    per = collections.Counter(x["ds"] for x in res["reuse"])
    md.append("Per workbook: " + ", ".join(f"{d} {per[d]}" for d in ORDER) + "\n")
    for x in res["reuse"]:
        md.append(f"- {x['ds']}: {x['atribut']} -> `{x['ke']}` (gold {x['gold']})")
    md.append("")
    md.append(f"## M7 butir P01 yang terlewat di mode beku: {len(res['p01_misses'])}\n")
    md.append("| Atribut | Kunci gold | Beku | Adaptif | Status akuisisi |")
    md.append("|---|---|---|---|---|")
    for x in res["p01_misses"]:
        md.append(f"| {x['atribut']} | {x['gold_key']} | {x['beku']} | {x['adaptif']} | {x['akuisisi']} |")
    md.append("")

    rows = json.loads(Path(rows_final).read_text())["rows"]
    md.append(f"## Baris akuisisi akhir: {len(rows)}\n")
    with open(out / "lembar_penilaian_baris_baru.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["canonical_key", "label", "domain", "status", "aliases", "examples", "source_label",
                    "jenis (tanaman/lingkungan/agronomi/bukan_karakter)", "label_tepat (Y/N)", "grup_benar (Y/N)",
                    "seharusnya_gabung_ke (kunci atau kosong)", "penilai", "catatan"])
        for r in rows:
            w.writerow([r.get("canonical_key"), r.get("label"), r.get("domain"), r.get("status"),
                        " | ".join(r.get("aliases") or []), " | ".join(map(str, r.get("examples") or [])),
                        r.get("source_label"), "", "", "", "", "", ""])
            md.append(f"- `{r.get('canonical_key')}` | {r.get('label')} | {r.get('domain')} | alias: {', '.join(r.get('aliases') or []) or '-'}")
    (out / "skor_f2d.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (out / "skor_f2d.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(md[:60]))


if __name__ == "__main__":
    main()
