"""Replay offline cek satuan D31 pada run atribut yang sudah ada (revisi reviewer v29, R1.5). Tanpa LLM.

Untuk setiap mapping AUTO_ACCEPT di mapping.csv, nilai sumber atribut itu dibaca ulang dengan parser produksi
(prepare_legacy_runtime_source, pengaturan sama dengan harness_vps.RUNS) lalu diperiksa dengan
src.agents.schema_matching.unit_check.check_attribute_units terhadap baris tujuan. Mapping yang tertandai akan menjadi
REVIEW pada kode D31. Dilaporkan per kode, bersama status gold mapping-nya (benar / salah / tanpa gold).

Jalankan dari folder data_evaluasi dengan interpreter repo (butuh model embedding untuk deteksi anchor):
  HF_HUB_OFFLINE=1 ../.venv/Scripts/python -I skrip/revisi_replay_cek_satuan.py \
      --out hasil_eksperimen/revisi_reviewer_2026-12-14/cek_satuan
"""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import konversi_ui as ku  # noqa: E402
from src.agents.schema_matching.anchor import detect_anchor  # noqa: E402
from src.agents.schema_matching.unit_check import check_attribute_units  # noqa: E402
from src.ingestion.runtime_source import group_attribute_contributions_by_variety, prepare_legacy_runtime_source  # noqa: E402
from src.schema.canonical import CanonicalSchema  # noqa: E402

INPUTS = Path("inputs")
H = Path("hasil_eksperimen/hasil_harness")
# (dataset, berkas, sheet, format, header_rows, folder harness, subfolder jenis)
RUNS = [
    ("R02", "input_cabai_kms.xlsx", "Data Varietas", "row-oriented", 1, "2026-11-07_bge-m3", "atribut"),
    ("N07", "E07_kementan_deskripsi_ext.xlsx", "Deskripsi Varietas", "row-oriented", 1, "2026-11-07_bge-m3", "atribut"),
    ("N08", "E08_zenodo_capsicum_en_variety.xlsx", "Observed85_readable", "row-oriented", 1, "2026-11-07_bge-m3", "atribut_n08var"),
    ("N09", "dataset_cabai_deskripsi_varietas.xlsx", "transposed", "transposed", None, "2026-11-07_bge-m3", "atribut"),
    ("P01", "P01_pvt_hasil_pemuliaan_24.xlsx", "Deskripsi Varietas", "row-oriented", 1, "2026-11-07_P01", "atribut"),
    ("P01", "P01_pvt_hasil_pemuliaan_24.xlsx", "Deskripsi Varietas", "row-oriented", 1, "2026-12-13_P01", "atribut"),
    ("P01", "P01_pvt_hasil_pemuliaan_24.xlsx", "Deskripsi Varietas", "row-oriented", 1, "2026-12-14_P01", "atribut"),
    ("B01", "B01_brin_morfologi_capsicum.xlsx", "Karakter Morfologi", "transposed", None, "2026-12-13_B01", "atribut"),
    ("B01", "B01_brin_morfologi_capsicum.xlsx", "Karakter Morfologi", "transposed", None, "2026-12-14_B01", "atribut"),
]
GOLD = {"P01": "gold/gold_P01_P02_pvt.csv", "B01": "gold/gold_B01_brin.csv"}
GOLD_LAIN = "gold/final/gold_semua_dataset_final.csv"


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def gold_for(ds):
    g = [x for x in read(GOLD.get(ds, GOLD_LAIN)) if x["dataset_id"] == ds]
    exact = {x["source_attribute_display"].strip(): x for x in g}
    fuzzy = {}
    for x in g:
        fuzzy.setdefault(ku.norm(x["source_attribute_display"]), []).append(x)

    def find(disp):
        r = exact.get(disp.strip())
        if r is None:
            c = fuzzy.get(ku.norm(disp), [])
            r = c[0] if len(c) == 1 else None
        return r
    return find


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    schema = CanonicalSchema.from_template()
    parsed = {}
    rows, ringkas = [], Counter()
    for ds, berkas, sheet, fmt, hdr, folder, jenis in RUNS:
        if (ds, berkas) not in parsed:
            b = prepare_legacy_runtime_source(INPUTS / berkas, sheet, source_format=fmt, header_rows=hdr,
                                              anchor_detector=detect_anchor)
            attrs = {}
            for attr in b.schema_attributes:
                grouped = group_attribute_contributions_by_variety(attr, b.position_to_variety)
                attrs[attr.display_name.strip()] = (attr, [c.raw_value for cs in grouped.values() for c in cs])
            parsed[(ds, berkas)] = attrs
        attrs = parsed[(ds, berkas)]
        find = gold_for(ds)
        for mp in sorted((H / folder).glob(f"rep*/{jenis}/{ds}/mapping.csv")):
            rep = mp.parts[-4]
            meta = json.loads((mp.parent / "meta.json").read_text(encoding="utf-8"))
            if meta.get("status") != "ok":
                continue
            for r in read(mp):
                if r.get("acceptance_status") != "AUTO_ACCEPT":
                    continue
                key = (r.get("proposed_target_canonical_key") or "").strip()
                row = schema.row_by_key(key)
                hit = attrs.get(r["source_attribute_display"].strip())
                if row is None or hit is None:
                    ringkas[(ds, folder, rep, "tidak_dapat_dicek")] += 1
                    continue
                attr, values = hit
                res = check_attribute_units(attr.display_name, values, row)
                g = find(r["source_attribute_display"])
                gs = "tanpa_gold" if g is None or g["gold_status"] not in ("ONE_TO_ONE", "NO_MATCH") else (
                    "mapping_benar" if g["gold_status"] == "ONE_TO_ONE" and g["gold_canonical_keys"] == key else "mapping_salah")
                ringkas[(ds, folder, rep, "auto")] += 1
                if not res.ok:
                    ringkas[(ds, folder, rep, res.code)] += 1
                    rows.append({"dataset": ds, "run": folder, "rep": rep, "atribut": r["source_attribute_display"],
                                 "baris": key, "kode": res.code, "alasan": res.reason, "gold": gs,
                                 "contoh_nilai": " | ".join(str(v) for v in values[:3])})
    with open(out / "tertandai.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["dataset", "run", "rep", "atribut", "baris", "kode", "alasan", "gold", "contoh_nilai"])
        w.writeheader()
        w.writerows(rows)
    md = ["# Replay offline cek satuan D31 pada run yang ada", "",
          "Dihasilkan oleh `skrip/revisi_replay_cek_satuan.py`. Hanya mapping AUTO_ACCEPT yang diperiksa (yang lain tidak "
          "ditulis). Gold: benar = mapping sesuai gold; salah = mapping tidak sesuai gold (termasuk NO_MATCH yang ditulis).", "",
          "| Dataset | Run | Rep | AUTO_ACCEPT | Tertandai | Rincian kode |", "|---|---|---|---|---|---|"]
    keys = sorted({k[:3] for k in ringkas})
    for k in keys:
        kode = {c: n for (d, f, r, c), n in ringkas.items() if (d, f, r) == k and c not in ("auto", "tidak_dapat_dicek")}
        md.append(f"| {k[0]} | {k[1]} | {k[2]} | {ringkas[(*k, 'auto')]} | {sum(kode.values())} | "
                  f"{', '.join(f'{c} {n}' for c, n in sorted(kode.items())) or '-'} |")
    md += ["", "## Mapping tertandai (unik per dataset dan atribut)", "", "| Dataset | Atribut | Baris | Kode | Gold | Contoh nilai |",
           "|---|---|---|---|---|---|"]
    seen = set()
    for x in rows:
        k = (x["dataset"], x["atribut"], x["baris"], x["kode"])
        if k in seen:
            continue
        seen.add(k)
        md.append(f"| {x['dataset']} | {x['atribut']} | {x['baris']} | {x['kode']} | {x['gold']} | {x['contoh_nilai']} |")
    (out / "LAPORAN.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
