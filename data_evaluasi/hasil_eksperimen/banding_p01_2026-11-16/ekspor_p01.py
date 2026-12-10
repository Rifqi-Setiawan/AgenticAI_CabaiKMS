"""Tambah P01 ke sumber.json D27 (dev S01-S03 + uji lama tetap), parser sama dengan ekspor_tabel_banding.py."""
import csv, json, sys
from pathlib import Path
ROOT = Path("/srv/hermes-control/services/agentic-ai-cabai-kms")
sys.path.insert(0, str(ROOT))
from src.agents.schema_matching.source_parsing import load_row_oriented_columns, load_transposed_rows
gold = [g for g in csv.DictReader(open(sys.argv[1], encoding="utf-8-sig"))
        if g["dataset_id"] == "P01" and g["gold_status"] in ("ONE_TO_ONE", "NO_MATCH")]
sumber = json.loads(Path("/tmp/banding_skema/sumber.json").read_text(encoding="utf-8"))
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
sumber["P01"] = rows
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
(out / "sumber.json").write_text(json.dumps(sumber, ensure_ascii=False, indent=1), encoding="utf-8")
(out / "target.json").write_text(Path("/tmp/banding_skema/target.json").read_text(encoding="utf-8"), encoding="utf-8")
print(json.dumps({"P01": len(rows), "T": sum(r["gold_status"]=="ONE_TO_ONE" for r in rows), "miss": miss}, ensure_ascii=False))
