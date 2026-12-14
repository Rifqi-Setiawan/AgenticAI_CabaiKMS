"""D31 write gate: unit/magnitude check and approve-before-use for acquired rows (revisi reviewer v29, R1.3, R1.5)."""

from __future__ import annotations

from pathlib import Path

import openpyxl
import pytest

from src.agents.schema_matching import acquisition, review_queue, unit_check
from src.agents.schema_matching.acquisition import AcquisitionItem, AcquisitionPlan
from src.schema.canonical import CanonicalRow, CanonicalSchema
from src.schema.contracts import NULL_ROW, SchemaMapping
from src.schema.dynamic import ExtensionRow

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "samples" / "data_input.xlsx"


@pytest.fixture(autouse=True)
def _reset_known_rows():
    from src.schema import dynamic

    yield
    dynamic._KNOWN_EXTRA_IDS.clear()


def _row(key="panjang_buah_masak"):
    return CanonicalSchema.from_template().row_by_key(key)


# ----------------------------------------------------------------------------- unit_check (pure)
def test_row_unit_and_range_follow_the_template_examples():
    row = _row("panjang_buah_masak")
    assert unit_check.row_unit(row) == "cm"
    assert unit_check.row_dimension(row) == "panjang"
    lo, hi = unit_check.row_range(row)
    assert 0 < lo < hi
    assert unit_check.row_unit(_row("luas_daun")) == "cm2"
    assert unit_check.row_unit(_row("warna_daun")) is None  # categorical row: no unit, no range


def test_same_dimension_different_unit_goes_to_review_without_conversion():
    res = unit_check.check_attribute_units("Panjang kelopak buah (mm)", ["5.2", "6.1"], _row("panjang_kelopak_buah_masak"))
    assert not res.ok and res.code == "UNIT_DIFFERENT"


def test_header_unit_that_contradicts_its_label_is_flagged():
    res = unit_check.check_attribute_units("Bobot 1000 biji (cm)", ["4.5"], _row("panjang_buah_masak"))
    assert not res.ok and res.code == "UNIT_LABEL_CONFLICT"
    res = unit_check.check_attribute_units("luas daun (cm) - fase generatif", ["40.2"], _row("luas_daun"))
    assert not res.ok and res.code == "UNIT_LABEL_CONFLICT"


def test_value_unit_of_another_dimension_is_incompatible():
    res = unit_check.check_attribute_units("Ukuran buah", ["12 g", "14 g"], _row("panjang_buah_masak"))
    assert not res.ok and res.code == "UNIT_INCOMPATIBLE"


def test_unitless_value_far_outside_the_row_range_is_flagged():
    res = unit_check.check_attribute_units("Panjang buah", ["150"], _row("panjang_buah_masak"))
    assert not res.ok and res.code == "VALUE_OUT_OF_RANGE"


def test_matching_units_and_categorical_values_pass():
    assert unit_check.check_attribute_units("Tinggi Tanaman (cm)", ["22.8", "60 - 89 cm"], _row("tinggi_tanaman")).ok
    assert unit_check.check_attribute_units("Warna daun", ["green group 137 A"], _row("warna_daun")).ok
    assert unit_check.check_attribute_units("Bentuk buah", ["memanjang"], _row("bentuk_buah")).ok


def test_unit_check_can_be_switched_off(monkeypatch):
    monkeypatch.setenv("KMS_UNIT_CHECK", "0")
    assert not unit_check.unit_check_enabled()
    monkeypatch.delenv("KMS_UNIT_CHECK")
    assert unit_check.unit_check_enabled()


def test_acquired_row_examples_define_its_unit():
    row = CanonicalRow(id="r_61", canonical_key="diameter_buah", label="diameter buah", domain="buah",
                       contoh_nilai=("14,00-14,93 mm", "12 mm"))
    assert unit_check.row_unit(row) == "mm"
    assert not unit_check.check_attribute_units("Fruit diameter (cm)", ["1.4"], row).ok


# ----------------------------------------------------------------------------- pipeline
def _workbook(tmp_path) -> Path:
    path = tmp_path / "ukur.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Data"
    ws.append(["Variety", "Panjang buah (mm)", "Panjang buah (cm)"])
    ws.append(["Lado", 120, 12])
    ws.append(["Kopay", 95, 9.5])
    wb.save(path)
    return path


def _rerank_to(key: str, confidence: float = 0.9):
    def rerank(profile, retrieved, state, schema=None, **kwargs):
        row = (schema or CanonicalSchema.from_template()).row_by_key(key)
        return SchemaMapping(source_attribute=profile.attribute_name, source_context=profile.structural_context,
                             source_format="row-oriented", target_canonical_row=row.id, confidence=confidence,
                             reasoning="uji", normalization_required=False), {}
    return rerank


def _offline_retrieval(monkeypatch, pr, key: str | None):
    """No embedding model in these tests: retrieval returns the reranker's target as the only candidate."""
    from src.agents.schema_matching.retrieval import RetrievalHit

    def retrieve(profile, *, k, schema, **kwargs):
        if key is None:
            return []
        row = schema.row_by_key(key)
        return [RetrievalHit(row_id=row.id, label=row.label, domain=row.domain, distance=0.1, canonical_key=key)]

    monkeypatch.setattr(pr, "build_exact_index", lambda schema, **kwargs: None)
    monkeypatch.setattr(pr, "_retrieve_with_header_fallback", retrieve)


def _run(pr, path, tmp_path, **kwargs):
    return pr._run_tabular_stage_impl(path, source_format="row-oriented", sheet_name="Data", header_rows=1,
                                      retrieval_backend="exact", review_queue_path=tmp_path / "queue.jsonl", **kwargs)


def test_pipeline_holds_a_millimetre_column_mapped_to_a_centimetre_row(monkeypatch, tmp_path):
    from src.ui import pipeline_runner as pr

    monkeypatch.delenv("KMS_DYNAMIC_SCHEMA", raising=False)
    monkeypatch.setattr(pr, "safe_rerank", _rerank_to("panjang_buah_masak"))
    _offline_retrieval(monkeypatch, pr, "panjang_buah_masak")
    result = _run(pr, _workbook(tmp_path), tmp_path)
    df = result.mapping_df.set_index("source_attribute_display")
    assert df.loc["Panjang buah (mm)", "acceptance_status"] == "REVIEW"
    assert df.loc["Panjang buah (mm)", "acceptance_reason"].startswith("UNIT_DIFFERENT")
    assert not bool(df.loc["Panjang buah (mm)", "canonical_write"])
    assert df.loc["Panjang buah (cm)", "acceptance_status"] == "AUTO_ACCEPT"
    assert bool(df.loc["Panjang buah (cm)", "canonical_write"])
    pending = review_queue.list_pending(tmp_path / "queue.jsonl", run_id=result.run_id)
    assert [p.proposed_canonical_key for p in pending] == ["panjang_buah_masak"]


def test_pipeline_without_unit_check_writes_both_columns(monkeypatch, tmp_path):
    from src.ui import pipeline_runner as pr

    monkeypatch.setenv("KMS_UNIT_CHECK", "0")
    monkeypatch.setattr(pr, "safe_rerank", _rerank_to("panjang_buah_masak"))
    _offline_retrieval(monkeypatch, pr, "panjang_buah_masak")
    result = _run(pr, _workbook(tmp_path), tmp_path)
    assert set(result.mapping_df["acceptance_status"]) == {"AUTO_ACCEPT"}


def _ext(status: str) -> tuple[ExtensionRow, ...]:
    return (ExtensionRow(canonical_key="ukuran_buah_uji", label="ukuran buah uji", domain="buah", seq=1,
                         contoh_nilai=("120 mm",), status=status),)


def test_mapping_to_a_provisional_acquired_row_waits_for_approval(monkeypatch, tmp_path):
    from src.ui import pipeline_runner as pr

    monkeypatch.setenv("KMS_UNIT_CHECK", "0")
    monkeypatch.setattr(pr, "safe_rerank", _rerank_to("ukuran_buah_uji"))
    _offline_retrieval(monkeypatch, pr, "ukuran_buah_uji")
    result = _run(pr, _workbook(tmp_path), tmp_path, extension_rows=_ext("provisional"))
    assert set(result.mapping_df["acceptance_status"]) == {"REVIEW"}
    assert all(r.startswith("ACQUIRED_ROW_PENDING_APPROVAL") for r in result.mapping_df["acceptance_reason"])


def test_mapping_to_an_approved_acquired_row_is_written(monkeypatch, tmp_path):
    from src.ui import pipeline_runner as pr

    monkeypatch.setenv("KMS_UNIT_CHECK", "0")
    monkeypatch.setattr(pr, "safe_rerank", _rerank_to("ukuran_buah_uji"))
    _offline_retrieval(monkeypatch, pr, "ukuran_buah_uji")
    result = _run(pr, _workbook(tmp_path), tmp_path, extension_rows=_ext("approved"))
    assert set(result.mapping_df["acceptance_status"]) == {"AUTO_ACCEPT"}


def test_old_behaviour_is_available_for_reproduction(monkeypatch, tmp_path):
    from src.ui import pipeline_runner as pr

    monkeypatch.setenv("KMS_UNIT_CHECK", "0")
    monkeypatch.setenv("KMS_ACQUIRED_ROWS_REQUIRE_APPROVAL", "0")
    monkeypatch.setattr(pr, "safe_rerank", _rerank_to("ukuran_buah_uji"))
    _offline_retrieval(monkeypatch, pr, "ukuran_buah_uji")
    result = _run(pr, _workbook(tmp_path), tmp_path, extension_rows=_ext("provisional"))
    assert set(result.mapping_df["acceptance_status"]) == {"AUTO_ACCEPT"}


class _Store:
    def __init__(self):
        self.rows = {}

    def __call__(self, payload):
        key = payload["label"].strip().lower()
        if key in self.rows:
            return {"created": False, "duplicate_of": self.rows[key]["canonical_key"], "row": None}
        row = {"seq": len(self.rows) + 1, "canonical_key": "_".join(key.split()), "label": payload["label"],
               "domain": payload["domain"], "examples": payload["examples"], "aliases": [], "status": "provisional"}
        self.rows[key] = row
        return {"created": True, "duplicate_of": None, "row": row}


def _null_rerank(profile, retrieved, state, **kwargs):
    return SchemaMapping(source_attribute=profile.attribute_name, source_context=profile.structural_context,
                         source_format="row-oriented", target_canonical_row=NULL_ROW, confidence=0.1,
                         reasoning="uji", normalization_required=False), {}


def test_new_row_values_wait_for_the_curator_and_are_replayed_after_approval(monkeypatch, tmp_path):
    from src.ui import pipeline_runner as pr
    from src.ui.review_replay import apply_review_corrections

    monkeypatch.setenv("KMS_DYNAMIC_SCHEMA", "true")
    monkeypatch.setenv("KMS_UNIT_CHECK", "0")
    monkeypatch.setattr(pr, "_make_acquire_call", lambda: _Store())
    monkeypatch.setattr(pr, "safe_rerank", _null_rerank)
    _offline_retrieval(monkeypatch, pr, None)
    monkeypatch.setattr(acquisition, "plan", lambda cands, llm_call=None, catalog=(): AcquisitionPlan(items=[
        AcquisitionItem(index=c.index, is_characteristic=True, canonical_label=f"Atribut Uji {c.index}", domain="buah",
                        group=c.index, same_as_existing=acquisition.NULL_REF) for c in cands]))
    queue = tmp_path / "queue.jsonl"
    result = _run(pr, _workbook(tmp_path), tmp_path)
    df = result.mapping_df
    acquired = df[df["acquisition_status"] == "NEW_ROW"]
    assert len(acquired) == 2
    assert set(acquired["acceptance_status"]) == {"REVIEW"} and not acquired["canonical_write"].any()
    base_n = len(CanonicalSchema.from_template().rows)
    assert result.canonical_df.shape[0] == base_n + 2
    held = result.canonical_df.iloc[base_n:, 2:]
    assert (held.isna() | (held == "")).all(axis=None)  # rows exist, values still held

    pending = review_queue.list_pending(queue, run_id=result.run_id)
    assert {p.schema_version for p in pending} == {result.schema_version}  # re-bound to the extended schema
    for item in pending:
        if item.proposed_canonical_key:
            review_queue.approve(item.item_id, resolved_by="kurator", queue_path=queue, expected_run_id=result.run_id)
        else:
            review_queue.mark_no_match(item.item_id, resolved_by="kurator", queue_path=queue, expected_run_id=result.run_id)
    replayed = apply_review_corrections(result, queue_path=queue)
    after = replayed.canonical_df.iloc[base_n:, 2:]
    assert (after.notna() & (after != "")).any(axis=None)


# ----------------------------------------------------------------------------- token usage in provider_trace
def test_usage_record_reads_the_raw_completion_and_ignores_missing_usage():
    from types import SimpleNamespace

    from src.llm.providers import _usage_record

    class Parsed:  # stand-in for an Instructor-parsed model
        pass

    parsed = Parsed()
    parsed._raw_response = SimpleNamespace(usage=SimpleNamespace(
        prompt_tokens=1200, completion_tokens=300, total_tokens=1500,
        completion_tokens_details=SimpleNamespace(reasoning_tokens=180)))
    assert _usage_record(parsed) == {"usage": {"prompt_tokens": 1200, "completion_tokens": 300, "total_tokens": 1500,
                                               "reasoning_tokens": 180}}
    assert _usage_record(Parsed()) == {}
    assert _usage_record(None) == {}
