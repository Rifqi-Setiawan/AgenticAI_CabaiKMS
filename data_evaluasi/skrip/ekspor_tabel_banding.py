"""Ekspor tabel sumber dan target untuk pembanding pemetaan skema eksternal (D27: Valentine, Magneto).

Sumber = atribut setiap workbook yang dinilai (gold terverifikasi, butir ONE_TO_ONE dan NO_MATCH), dengan SEMUA nilai
mentahnya dari parser sistem (parser yang sama dengan pipeline). Target = 60 baris template kanonik: label, domain, dan
contoh nilai. Alias (alt_labels) TIDAK diekspor ke target utama karena disusun saat pengembangan; varian dengan alias
diekspor terpisah sebagai pembanding tambahan.

Jalankan dari root repo dengan .venv-kms:
  python data_evaluasi/skrip/ekspor_tabel_banding.py --out <folder>
"""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.agents.schema_matching.source_parsing import load_row_oriented_columns, load_transposed_rows  # noqa: E402
from src.schema.canonical import CanonicalSchema  # noqa: E402

EV = ROOT / "data_evaluasi"
GOLD = EV / "gold" / "final" / "gold_semua_dataset_final.csv"
DINILAI = ("R02", "N07", "N08", "N09", "S01", "S02", "S03")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    gold = list(csv.DictReader(open(GOLD, encoding="utf-8-sig", newline="")))
    per_berkas = defaultdict(list)
    for g in gold:
        if g["dataset_id"] in DINILAI and g["gold_status"] in ("ONE_TO_ONE", "NO_MATCH"):
            per_berkas[(g["dataset_id"], g["source_file_name"], g["source_sheet"], g["source_format"])].append(g)
    sumber, tak_cocok = {}, []
    for (ds, fn, sheet, fmt), gs in sorted(per_berkas.items()):
        p = EV / "inputs" / fn
        parsed = load_transposed_rows(p, sheet)[0] if fmt == "transposed" else load_row_oriented_columns(p, sheet)
        attrs = {a.display_name.strip(): a for a in parsed}
        rows = []
        for g in gs:
            a = attrs.get(g["source_attribute_display"].strip())
            if a is None:
                tak_cocok.append((ds, g["source_attribute_display"]))
                continue
            rows.append({"id": g["mapping_item_id"], "display": g["source_attribute_display"].strip(),
                         "values": ["" if v is None else str(v) for v in a.row_values],
                         "gold_status": g["gold_status"], "gold_key": g["gold_canonical_keys"].strip()})
        sumber[ds] = rows
    schema = CanonicalSchema.from_template()
    target = [{"key": r.canonical_key, "label": r.label, "domain": r.domain,
               "examples": [str(x) for x in (r.contoh_nilai or ())], "alt_labels": [str(x) for x in (r.alt_labels or ())]}
              for r in schema.rows]
    (out / "sumber.json").write_text(json.dumps(sumber, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "target.json").write_text(json.dumps(target, ensure_ascii=False, indent=1), encoding="utf-8")
    ringkas = {ds: {"n": len(r), "ONE_TO_ONE": sum(x["gold_status"] == "ONE_TO_ONE" for x in r),
                    "NO_MATCH": sum(x["gold_status"] == "NO_MATCH" for x in r)} for ds, r in sumber.items()}
    print(json.dumps({"butir": ringkas, "tak_cocok": tak_cocok, "target": len(target)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
