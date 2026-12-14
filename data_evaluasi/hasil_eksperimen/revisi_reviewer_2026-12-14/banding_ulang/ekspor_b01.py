"""Tambah B01 ke sumber.json run P01 (dev S01-S03 + R02-N09 + P01 tetap), parser sama dengan ekspor_p01.py.

  python ekspor_b01.py <root repo> <sumber.json P01> <folder keluaran>
"""
import csv, json, sys
from pathlib import Path
ROOT = Path(sys.argv[1])
sys.path.insert(0, str(ROOT))
from src.agents.schema_matching.source_parsing import load_row_oriented_columns, load_transposed_rows
gold = [g for g in csv.DictReader(open(ROOT / "data_evaluasi/gold/gold_B01_brin.csv", encoding="utf-8-sig"))
        if g["dataset_id"] == "B01" and g["gold_status"] in ("ONE_TO_ONE", "NO_MATCH")]
src = Path(sys.argv[2])
sumber = json.loads(src.read_text(encoding="utf-8"))
g0 = gold[0]; p = ROOT / "data_evaluasi" / "inputs" / g0["source_file_name"]
parsed = load_transposed_rows(p, g0["source_sheet"])[0] if g0["source_format"] == "transposed" else load_row_oriented_columns(p, g0["source_sheet"])
attrs = {a.display_name.strip(): a for a in parsed}
rows, miss = [], []
for g in gold:
    a = attrs.get(g["source_attribute_display"].strip())
    if a is None: miss.append(g["source_attribute_display"]); continue
    rows.append({"id": g["mapping_item_id"], "display": g["source_attribute_display"].strip(),
                 "values": ["" if v is None else str(v) for v in a.row_values],
                 "gold_status": g["gold_status"], "gold_key": g["gold_canonical_keys"].strip()})
sumber["B01"] = rows
out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
(out / "sumber.json").write_text(json.dumps(sumber, ensure_ascii=False, indent=1), encoding="utf-8")
(out / "target.json").write_text((src.parent / "target.json").read_text(encoding="utf-8"), encoding="utf-8")
print(json.dumps({"B01": len(rows), "T": sum(r["gold_status"] == "ONE_TO_ONE" for r in rows), "miss": miss,
                  "set": sorted(sumber)}, ensure_ascii=False))
