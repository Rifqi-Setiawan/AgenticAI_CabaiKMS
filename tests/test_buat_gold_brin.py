"""Tes gold usulan B01 (data BRIN): aturan lengkap, kunci sah, identitas butir cocok dengan berkas, dan alur terapkan."""

import csv
import importlib.util
import os
import sys
from pathlib import Path

import openpyxl
import pytest

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "data_evaluasi"
B01 = EV / "inputs" / "B01_brin_morfologi_capsicum.xlsx"

pytestmark = pytest.mark.skipif(not B01.exists(), reason="workbook B01 belum dibuat")


@pytest.fixture()
def mod(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("buat_gold_brin", EV / "skrip" / "buat_gold_brin.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    monkeypatch.chdir(EV)
    m.B01 = B01
    m.USULAN = tmp_path / "usulan.csv"
    m.LEMBAR = tmp_path / "lembar.xlsx"
    m.FINAL = tmp_path / "final.csv"
    m.KUNCI_SEL = tmp_path / "kunci.csv"
    return m


def _baca(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def test_usulan_lengkap_dan_sah(mod):
    mod.usulan()
    rows = _baca(mod.USULAN)
    _, atribut = mod._baca_b01()
    assert [r["source_attribute_display"] for r in rows] == [a for a, _ in atribut]
    assert len({r["mapping_item_id"] for r in rows}) == len(rows)
    assert all(r["source_file_sha256"] == mod._sha(B01) for r in rows)
    by = {r["source_attribute_display"]: r for r in rows}
    assert by["Spesies"]["gold_status"] == "NO_MATCH"
    assert by["Tinggi Tanaman (cm) - fase vegetatif"]["gold_status"] == "NO_MATCH"
    assert by["Tinggi Tanaman (cm) - fase generatif"]["gold_canonical_keys"] == "tinggi_tanaman"
    assert by["Diameter buah masak (mm)"]["gold_status"] == "NO_MATCH"
    assert by["Panjang tangkai bunga (mm)"]["gold_canonical_keys"] == "panjang_gagang_bunga"
    assert by["Panjang kelopak buah (mm) (1)"]["gold_canonical_keys"] == "panjang_kelopak_buah_muda"
    assert by["Panjang kelopak buah (mm) (2)"]["gold_canonical_keys"] == "panjang_kelopak_buah_masak"
    assert by["Kedudukan daun"]["gold_status"] == "NO_MATCH"
    assert all(r["standar_rujukan"] for r in rows)


def test_id_sama_dengan_identitas_sistem(mod):
    from src.schema.gold_mapping import build_mapping_item_id
    mod.usulan()
    r = _baca(mod.USULAN)[3]
    assert r["mapping_item_id"] == build_mapping_item_id(
        source_file_sha256=mod._sha(B01), source_sheet="Karakter Morfologi", source_format="transposed",
        identity_kind="source_attribute_display", identity_value=r["source_attribute_display"])


def test_validasi_menolak_kunci_salah(mod):
    with pytest.raises(SystemExit):
        mod._validasi([{"gold_status": "ONE_TO_ONE", "gold_canonical_keys": "bukan_kunci",
                        "ambiguous_candidate_canonical_keys": "", "source_attribute_display": "x"}])


def test_terapkan_dari_lembar(mod):
    mod.usulan()
    wb = openpyxl.load_workbook(mod.LEMBAR)
    ws = wb["Verifikasi"]
    head = [c.value for c in ws[1]]
    ci = {h: i + 1 for i, h in enumerate(head)}
    for r in range(2, ws.max_row + 1):
        ws.cell(r, ci["keputusan"], "SETUJU")
        ws.cell(r, ci["reviewer_id"], "uji")
    lab = ws.cell(2, ci["source_attribute_display"]).value
    ws.cell(2, ci["keputusan"], "UBAH")
    ws.cell(2, ci["gold_status_final"], "NO_MATCH")
    wb.save(mod.LEMBAR)
    mod.terapkan()
    final = {r["source_attribute_display"]: r for r in _baca(mod.FINAL)}
    assert len(final) == 68
    assert final[lab]["gold_status"] == "NO_MATCH" and final[lab]["annotation_source"] == "terverifikasi_v1"
    kunci = _baca(mod.KUNCI_SEL)
    assert kunci and all(k["dataset"] == "B01" for k in kunci)
    assert {"canonical_key": "tinggi_tanaman", "varietas": "Kerinci"}.items() <= next(
        k for k in kunci if k["canonical_key"] == "tinggi_tanaman" and k["varietas"] == "Kerinci").items()


def test_terapkan_menolak_lembar_kosong(mod):
    mod.usulan()
    with pytest.raises(SystemExit):
        mod.terapkan()
