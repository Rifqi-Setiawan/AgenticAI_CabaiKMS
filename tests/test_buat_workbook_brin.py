"""Workbook evaluasi B01 (data morfologi BRIN): penyesuaian data dan keterbacaan oleh parser sistem."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

from src.agents.schema_matching.source_parsing import load_transposed_rows
from src.ingestion.runtime_source import prepare_legacy_runtime_source

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "data_evaluasi"
SUMBER = EV / "inputs" / "sumber_brin" / "Data morfologi Capsicum spp untuk sharing ke Univ Telkom, Bandung.xlsx"

pytestmark = pytest.mark.skipif(not SUMBER.exists(), reason="berkas sumber BRIN tidak ada")


def _modul():
    spec = importlib.util.spec_from_file_location("buat_workbook_brin", EV / "skrip" / "buat_workbook_brin.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclass perlu modulnya terdaftar
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def hasil():
    mod = _modul()
    return mod, *mod.bangun(SUMBER)


def _kar(karakter, label):
    return next(k for k in karakter if k.label == label)


def test_varietas_kode_galur_dikeluarkan(hasil):
    mod, varietas, _, _, rincian = hasil
    assert len(varietas) == 13
    assert not set(varietas) & mod.DIKELUARKAN_D19
    assert {"Kerinci", "Tangguh 77", "Andalas"} <= set(varietas)
    assert all(r["nilai_keluaran"] is None for r in rincian if r["cara"] == "dikeluarkan_D19")


def test_rata_rata_ulangan_dan_sel_rusak_tidak_dipakai(hasil):
    _, _, _, karakter, _ = hasil
    # Kerinci tinggi tanaman vegetatif: 23, 22, 23.4
    assert _kar(karakter, "Tinggi Tanaman (cm) - fase vegetatif").nilai["Kerinci"] == pytest.approx(22.8)
    # Genie ulangan 3 (O12 = 19.0) tidak dipakai: rata-rata 3.98 dan 4.18
    assert _kar(karakter, "Diameter batang (mm) - fase generatif").nilai["Genie"] == pytest.approx(4.08)
    # Big top AH14 tersimpan sebagai teks '3.97' tetap dihitung
    assert _kar(karakter, "panjang daun (cm) - fase generatif").nilai["Big top"] == pytest.approx(3.35)


def test_kode_skor_diterjemahkan_dengan_sheet_kode(hasil):
    _, _, _, karakter, _ = hasil
    assert _kar(karakter, "Warna hipokotil").nilai["Kerinci"] == "Ungu (Purple)"
    assert _kar(karakter, "Bulu halus hipokotil").nilai["Red kriss"] == "Tidak ada (Glabrous)"


def test_label_kembar_dibedakan_dan_label_lain_apa_adanya(hasil):
    _, _, _, karakter, _ = hasil
    labels = [k.label for k in karakter]
    assert len({l.casefold() for l in labels}) == len(labels)
    assert "Panjang kelopak buah (mm) (1)" in labels and "Panjang kelopak buah (mm) (2)" in labels
    assert "Warna gagang bunga" in labels and "jumlah bunga/ketiak" in labels


def test_sel_kosong_tetap_kosong(hasil):
    _, _, _, karakter, _ = hasil
    buah = _kar(karakter, "Panjang Buah muda (mm)")
    assert set(buah.nilai) == {"Kerinci", "Bara", "Purbaya"}
    assert "Andalas" not in _kar(karakter, "Posisi bunga").nilai


def test_keluaran_terbaca_parser_sistem(hasil, tmp_path):
    mod, varietas, spesies, karakter, rincian = hasil
    out = tmp_path / "B01.xlsx"
    mod.tulis(varietas, spesies, karakter, rincian, out, tmp_path / "rincian.csv")
    bundle = prepare_legacy_runtime_source(out, mod.SHEET_KELUARAN, source_format="transposed")
    assert bundle.variety_names == varietas
    assert len(bundle.schema_attributes) == len(karakter) + 1  # + baris Spesies


def test_berkas_asli_ditolak_parser_transposed():
    with pytest.raises(ValueError, match="Karakter"):
        load_transposed_rows(SUMBER, "Karakter kuantitatif")
