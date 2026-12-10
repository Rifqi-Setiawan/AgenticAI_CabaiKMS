"""Analisis tambahan F2 (tanpa LLM): pengalihan butir template ke baris akuisisi, duplikat template, biaya panggilan.

Jalankan dari data_evaluasi repo: ../.venv-kms/bin/python -B skor_tambahan.py <skor_f2d.py dir> <adaptif_rep1> <beku_rep1> <beku_P01_rep1> <out_dir>
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import skor_f2d as s  # noqa: E402

adp, froz, frozp, out = sys.argv[2:6]
out = Path(out)
gold = s.read(s.HERE / "gold/final/gold_semua_dataset_final.csv")
gold += [g for g in s.read(s.HERE / "gold/gold_P01_P02_pvt.csv") if g["dataset_id"] == "P01"]
L = []
P = L.append

P("# Analisis tambahan F2\n")
P("## Pengalihan: butir ONE_TO_ONE yang benar di mode beku tetapi tidak benar di mode adaptif\n")
P("| Workbook | Atribut | Kunci gold | Beku | Adaptif | Status akuisisi |\n|---|---|---|---|---|---|")
dup = collections.defaultdict(collections.Counter)
summ = {}
for ds in s.ORDER:
    a = s.load(s.mpath(adp, ds), ds, gold)
    f = {r["disp"]: r for r in s.load(s.mpath(frozp if ds == "P01" else froz, ds), ds, gold)}
    m_f = s.f1(list(f.values()), False)
    m_a = s.f1(a, True)
    summ[ds] = {"beku": m_f, "adaptif_template": m_a}
    for r in a:
        if r["prop"] and r["prop"] not in s.TKEYS and r["gold"] == "ONE_TO_ONE":
            dup[r["prop"]][r["gkey"]] += 1
        if r["gold"] != "ONE_TO_ONE":
            continue
        fr = f.get(r["disp"])
        if fr and fr["prop"] == r["gkey"] and r["prop"] != r["gkey"]:
            P(f"| {ds} | {r['disp']} | {r['gkey']} | {fr['prop']} | {r['prop'] or 'NULL'} | {r['acq'] or '-'} |")

P("\n## Ringkasan metrik beku vs adaptif (template saja)\n")
P("| Workbook | P beku | R beku | NULL recall beku | P adaptif | R adaptif | NULL recall adaptif |\n|---|---|---|---|---|---|---|")
for ds, v in summ.items():
    b, a = v["beku"], v["adaptif_template"]
    g = lambda m, k: next((m[x] for x in m if x.lower().startswith(k)), None)
    P(f"| {ds} | {json.dumps({k: b[k] for k in b if not isinstance(b[k], (list, dict))})} | | | {json.dumps({k: a[k] for k in a if not isinstance(a[k], (list, dict))})} | | |")

P("\n## Baris akuisisi yang menampung butir gold ONE_TO_ONE (calon duplikat baris template)\n")
P("| Baris akuisisi | Kunci template gold (jumlah butir) |\n|---|---|")
for k, c in sorted(dup.items(), key=lambda x: -sum(x[1].values())):
    P(f"| `{k}` | {', '.join(f'{g} ({n})' for g, n in c.most_common())} |")

P("\n## Panggilan LLM per workbook (provider_trace)\n")
P("| Workbook | Panggilan | Sukses | Median latensi (s) | Total latensi (s) | Pembanding beku |\n|---|---|---|---|---|---|")
for ds in s.ORDER:
    def tr(root):
        p = s.mpath(root, ds).parent / "trace.json"
        return json.loads(p.read_text(encoding="utf-8")).get("provider_trace", []) if p.exists() else []
    a = tr(adp)
    b = tr(frozp if ds == "P01" else froz)
    lat = sorted(x.get("latency_ms") or 0 for x in a)
    med = lat[len(lat) // 2] / 1000 if lat else 0
    P(f"| {ds} | {len(a)} | {sum(1 for x in a if x.get('success'))} | {med:.1f} | {sum(lat)/1000:.0f} | {len(b)} |")
roles = collections.Counter()
for ds in s.ORDER:
    p = s.mpath(adp, ds).parent / "trace.json"
    for x in json.loads(p.read_text(encoding="utf-8")).get("provider_trace", []):
        roles[(x.get("role"), x.get("stage") or x.get("node") or x.get("purpose"))] += 1
P(f"\nPeran panggilan: {dict(roles)}")
(out / "skor_tambahan.md").write_text("\n".join(L), encoding="utf-8")
print("\n".join(L))
