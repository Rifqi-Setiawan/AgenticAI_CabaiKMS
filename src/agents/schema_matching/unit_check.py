"""Deterministic unit and magnitude check before a mapped attribute is written (D31).

The normalizer never converts units, because converting without knowing what the recorder meant can corrupt data.
Instead, an AUTO_ACCEPT mapping whose source units disagree with the target row goes to curator review:

  UNIT_LABEL_CONFLICT  the source header's unit contradicts its own meaning ("Bobot 1000 biji (cm)", "luas daun (cm)")
  UNIT_INCOMPATIBLE    a source unit has a different dimension than the target row (mass into a length row)
  UNIT_DIFFERENT       same dimension, different unit than the row's (mm into a cm row); not converted automatically
  VALUE_OUT_OF_RANGE   no unit conflict, but a numeric value lies outside [min/5, max*5] of the row's example values

The row's unit is the most frequent unit among its own numeric example values, so it follows the template (and
acquired rows) without a hardcoded table. Units and dimension keywords come from src/schema/unit_dimensions.yaml.
Switch off with KMS_UNIT_CHECK=0 (used to reproduce runs made before D31).
"""

from __future__ import annotations

import os
import re
from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Iterable

import yaml

from src.agents.schema_matching.normalize import _is_numeric_shaped
from src.schema.canonical import CanonicalRow

ENV_FLAG = "KMS_UNIT_CHECK"
UNITS_PATH = Path(__file__).resolve().parents[2] / "schema" / "unit_dimensions.yaml"
RANGE_FACTOR = 5.0

_BRACKET_RE = re.compile(r"[\(\[]\s*([^\)\]]+?)\s*[\)\]]")
_NUMBER_UNIT_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*([a-zA-Zµμ°²%][a-zA-Zµμ°²^0-9%]*)")
_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?")


def unit_check_enabled() -> bool:
    return os.getenv(ENV_FLAG, "1").strip().lower() not in {"0", "false", "no", "off"}


@lru_cache(maxsize=1)
def _config() -> tuple[dict[str, str], dict[str, tuple[str, ...]]]:
    data = yaml.safe_load(UNITS_PATH.read_text(encoding="utf-8")) or {}
    units = {str(k).lower(): str(v) for k, v in (data.get("units") or {}).items()}
    keywords = {str(dim): tuple(str(w).lower() for w in words) for dim, words in (data.get("label_keywords") or {}).items()}
    return units, keywords


def normalize_unit(token: str) -> str:
    t = token.strip().lower().rstrip(".")
    t = t.replace("²", "2").replace("^2", "2").replace("μ", "u").replace("µ", "u").replace("°", "")
    return {"gr": "g", "gram": "g", "meter": "m", "kilogram": "kg"}.get(t, t)


def dimension_of_unit(unit: str | None) -> str | None:
    if not unit:
        return None
    return _config()[0].get(normalize_unit(unit))


def dimension_of_label(label: str) -> str | None:
    """Dimension implied by the words of a label, or None when no keyword (or several dimensions) match."""
    text = " " + re.sub(r"[^a-z0-9 ]+", " ", (label or "").lower()) + " "
    hits = {dim for dim, words in _config()[1].items() for w in words if f" {w} " in text}
    return hits.pop() if len(hits) == 1 else None


def header_unit(label: str) -> str | None:
    """Known unit written in brackets in a header, e.g. 'Tinggi Tanaman (cm) - fase vegetatif' -> 'cm'."""
    for content in _BRACKET_RE.findall(label or ""):
        first = normalize_unit(re.split(r"[\s/,;]+", content.strip())[0]) if content.strip() else ""
        if dimension_of_unit(first):
            return first
    return None


def value_units(value: str) -> list[str]:
    """Known units directly following a number in a numeric-shaped value ('12,5 - 14 cm' -> ['cm'])."""
    text = str(value or "").strip()
    if not _is_numeric_shaped(text):
        return []
    out = []
    for _, unit in _NUMBER_UNIT_RE.findall(text):
        u = normalize_unit(unit)
        if dimension_of_unit(u):
            out.append(u)
    return out


def magnitudes(value: str) -> list[float]:
    text = str(value or "").strip()
    if not _is_numeric_shaped(text):
        return []
    return [float(n.replace(",", ".")) for n in _NUMBER_RE.findall(text)]


def row_unit(row: CanonicalRow) -> str | None:
    counts = Counter(u for ex in row.contoh_nilai for u in value_units(ex))
    return counts.most_common(1)[0][0] if counts else None


def row_dimension(row: CanonicalRow) -> str | None:
    return dimension_of_unit(row_unit(row)) or dimension_of_label(row.label)


def row_range(row: CanonicalRow) -> tuple[float, float] | None:
    unit = row_unit(row)
    nums = [m for ex in row.contoh_nilai if set(value_units(ex)) <= {unit} for m in magnitudes(ex)]
    if len(nums) < 2:
        return None
    return min(nums), max(nums)


@dataclass(frozen=True)
class UnitCheckResult:
    ok: bool
    code: str | None = None
    reason: str | None = None
    row_unit: str | None = None
    source_units: tuple[str, ...] = field(default_factory=tuple)

    @property
    def summary(self) -> str:
        return "OK" if self.ok else f"{self.code}: {self.reason}"


def check_attribute_units(source_label: str, raw_values: Iterable[str], target_row: CanonicalRow) -> UnitCheckResult:
    values = [str(v) for v in raw_values if v is not None and str(v).strip()]
    r_unit, r_dim = row_unit(target_row), row_dimension(target_row)
    h_unit = header_unit(source_label)
    v_units = [u for v in values for u in value_units(v)]
    src_units = tuple(sorted({u for u in [h_unit, *v_units] if u}))
    base = {"row_unit": r_unit, "source_units": src_units}

    label_dim = dimension_of_label(re.sub(r"[\(\[][^\)\]]*[\)\]]", " ", source_label or ""))
    if h_unit and label_dim and dimension_of_unit(h_unit) != label_dim:
        return UnitCheckResult(False, "UNIT_LABEL_CONFLICT",
                               f"header {source_label!r} bersatuan {h_unit} ({dimension_of_unit(h_unit)}), "
                               f"tetapi labelnya menyiratkan {label_dim}", **base)
    for u in src_units:
        if r_dim and dimension_of_unit(u) != r_dim:
            return UnitCheckResult(False, "UNIT_INCOMPATIBLE",
                                   f"satuan sumber {u} ({dimension_of_unit(u)}) tidak cocok dengan baris "
                                   f"{target_row.canonical_key} ({r_dim})", **base)
    for u in src_units:
        if r_unit and u != r_unit:
            return UnitCheckResult(False, "UNIT_DIFFERENT",
                                   f"satuan sumber {u} berbeda dari satuan baris {target_row.canonical_key} ({r_unit}); "
                                   "tidak dikonversi otomatis", **base)
    rng = row_range(target_row)
    if rng is not None:
        lo, hi = rng
        for v in values:
            if set(value_units(v)) - {r_unit}:
                continue
            for m in magnitudes(v):
                if m > hi * RANGE_FACTOR or (lo > 0 and m < lo / RANGE_FACTOR):
                    return UnitCheckResult(False, "VALUE_OUT_OF_RANGE",
                                           f"nilai {v!r} di luar rentang wajar baris {target_row.canonical_key} "
                                           f"({lo:g}-{hi:g}{' ' + r_unit if r_unit else ''}, faktor {RANGE_FACTOR:g})", **base)
    return UnitCheckResult(True, **base)
