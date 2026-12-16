"""Tier 2 for ``standard`` records: compare a record with the row of the pinned
revision it cites.

A standard record (``standard/<kind>/<slug>.json``) holds its numbers in ``specs``
and cites one revision of a Wikipedia article whose comparison table lists the
standard. The rules are the row check's (``app.verify.rowcheck``):

* the row is the one whose name cell is the record's designation (``key_id``,
  ``version``, ``module_name``, ``level``), else its name, else an alias. The
  first of these that names a row decides; a later, looser one is not tried.
  A name or designation is never a counted field.
* each ``kind`` has its own field list; a confirm needs
  :data:`~app.verify.rowcheck.MIN_AGREEMENTS` agreeing fields and no conflict.
* width, height and depth count as one field, ``dimensions``, as for devices.
* ``psu_efficiency`` is a grid (level across rows, voltage and load across
  columns) with its own reader; each efficiency figure is a field, and so is
  the power-factor requirement.

Infoboxes are not read: a standard is a row of a comparison table, never the
subject of an article.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from .rowcheck import (
    _ALT_NAME_RE,
    _PAREN_RE,
    AGREE,
    CONFLICT,
    NA,
    NOTFOUND,
    Decision,
    Page,
    RowMatch,
    Table,
    _clean,
    _close,
    _numbers,
    _unknown,
    decide_rows,
    normalize_name,
)

CATEGORY = "standard"
_LOOSE = "loose"  # agrees, but the cell states several values: not counted

# Spec keys that name the row. They are matched, never counted.
DESIGNATIONS = ("key_id", "version", "module_name", "level")


def _value(rec: dict[str, Any], key: str) -> Any:
    """A spec value, nested under ``specs`` or (as the validator allows) flat."""
    specs = rec.get("specs")
    if isinstance(specs, dict) and key in specs:
        return specs[key]
    return rec.get(key)


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


# --- comparisons (values: the record's keys for one field -> cell -> verdict) -----

Compare = Callable[[dict[str, Any], str, str], str]


def cmp_number(values: dict[str, Any], cell: str, label: str) -> str:
    """One number: equal to a number the cell states (1% for a rounded figure)."""
    (value,) = values.values()
    ours = _number(value)
    found = _numbers(cell)
    if ours is None or not found:
        return NA
    return AGREE if any(_close(n, ours, rounded=False) for n in found) else CONFLICT


def _scaled(scale_of: Callable[[str], float]) -> Compare:
    """A number whose unit is named by the column label (``GB/s`` against MB/s)."""
    def compare(values: dict[str, Any], cell: str, label: str) -> str:
        (value,) = values.values()
        ours = _number(value)
        found = [n * scale_of(label) for n in _numbers(cell)]
        if ours is None or not found:
            return NA
        return AGREE if any(_close(n, ours, rounded=False) for n in found) else CONFLICT
    return compare


cmp_mb_s = _scaled(lambda label: 1000.0 if "gb/s" in label.lower().replace(" ", "") else 1.0)

_YEAR_RE = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d)")


def cmp_year(values: dict[str, Any], cell: str, label: str) -> str:
    """'1995' agrees with 1995; '1995 or 1996' states two years and is not counted."""
    (value,) = values.values()
    ours = _number(value)
    years = {int(y) for y in _YEAR_RE.findall(cell)}
    if ours is None or not years:
        return NA
    if int(ours) not in years:
        return CONFLICT
    return _LOOSE if len(years) > 1 else AGREE


def cmp_same_text(values: dict[str, Any], cell: str, label: str) -> str:
    """The same words: 'NRZ 128b/130b' is 'NRZ | 128b/130b', '8–15' is '8–15'."""
    (value,) = values.values()
    if not isinstance(value, str) or not normalize_name(value) or not normalize_name(cell):
        return NA
    return AGREE if normalize_name(value) == normalize_name(cell) else CONFLICT


def cmp_originator(values: dict[str, Any], cell: str, label: str) -> str:
    """The same originator. A cell naming more makers than the record ('Supermicro /
    Asus' for 'Supermicro') agrees too loosely to count."""
    (value,) = values.values()
    want, have = normalize_name(str(value or "")), normalize_name(cell)
    if not isinstance(value, str) or not want or not have:
        return NA
    if want == have:
        return AGREE
    return _LOOSE if want in have else CONFLICT


# The table reader drops the subscript of 'I²C' and writes 'I C'.
_I2C_RE = re.compile(r"i\s*2?\s*c\b", re.IGNORECASE)


def _plain(text: str) -> str:
    return normalize_name(_I2C_RE.sub("ic", text))


def cmp_items(values: dict[str, Any], cell: str, label: str) -> str:
    """A list ('SATA', 'PCIe ×2', 'SMBus') against a cell that lists the same
    items and nothing else ('SATA, PCIe ×2, and SMBus')."""
    (value,) = values.values()
    if not isinstance(value, list) or not value or not all(isinstance(v, str) for v in value):
        return NA
    have = _plain(cell)
    if not have:
        return NA
    for item in sorted((_plain(v) for v in value), key=len, reverse=True):
        if not item or item not in have:
            return CONFLICT
        have = have.replace(item, " ", 1)
    rest = [w for w in have.split() if w not in {"and"}]
    return AGREE if not rest else CONFLICT


_TIMING_RE = re.compile(r"\b\d{1,2}-\d{1,2}-\d{1,2}\b")


def cmp_timings(values: dict[str, Any], cell: str, label: str) -> str:
    """Every timing the cell states is one the record lists. A table with one bin
    per row ('DDR3-1600 | H | … | 9-9-9') states one of them; a table with all
    bins in one cell states them all."""
    (value,) = values.values()
    if not isinstance(value, list) or not value:
        return NA
    stated = set(_TIMING_RE.findall(cell))
    if not stated:
        return NA
    return AGREE if stated <= {str(v) for v in value} else CONFLICT


_RANGE_NUM = r"(\d+(?:\.\d+)?)(?:\s*[–—-]\s*(\d+(?:\.\d+)?))?"
# Width × depth, and a height where the cell gives one ('170 × 85 × 35 mm').
_BOARD_RE = re.compile(
    r"(?<![\d.])" + _RANGE_NUM + r"\s*[×x]\s*" + _RANGE_NUM
    + r"(?:\s*[×x]\s*\d+(?:\.\d+)?)?\s*mm", re.IGNORECASE,
)


def _fits(value: float, lo: str, hi: str) -> bool:
    if hi:
        return float(lo) <= value <= float(hi)
    return abs(float(lo) - value) <= (0.5 if float(lo).is_integer() else 0.05)


def cmp_board_size(values: dict[str, Any], cell: str, label: str) -> str:
    """'305 × 244 mm (12 × 9.6 in)' or '12 × 9.6 in (305 × 244 mm)': width, then
    depth, in millimeters; a range ('279–330') covers any value inside it, and a
    third figure ('170 × 85 × 35 mm') is the height, which no record holds."""
    width, depth = _number(values.get("width_mm")), _number(values.get("depth_mm"))
    pairs = _BOARD_RE.findall(cell)
    if (width is None and depth is None) or not pairs:
        return NA
    return AGREE if any(
        (width is None or _fits(width, w_lo, w_hi)) and (depth is None or _fits(depth, d_lo, d_hi))
        for w_lo, w_hi, d_lo, d_hi in pairs
    ) else CONFLICT


# --- the field list of each kind --------------------------------------------------


@dataclass(frozen=True)
class Field:
    name: str  # what counts: 'dimensions' for width, height and depth together
    keys: tuple[str, ...]  # the spec keys this column holds
    label: re.Pattern[str]
    compare: Compare
    reject: re.Pattern[str] | None = None


def _f(name: str, keys: str, label: str, compare: Compare, reject: str | None = None) -> Field:
    return Field(
        name, tuple(keys.split()), re.compile(label, re.IGNORECASE), compare,
        re.compile(reject, re.IGNORECASE) if reject else None,
    )


FIELDS: dict[str, tuple[Field, ...]] = {
    "motherboard_form_factor": (
        _f("dimensions", "width_mm depth_mm", r"size|dimension", cmp_board_size),
        _f("year", "year", r"^date$|^year", cmp_year),
        _f("originator", "originator", r"originat", cmp_originator),
    ),
    "psu_form_factor": (
        _f("dimensions", "width_mm", r"^width", cmp_number),
        _f("dimensions", "height_mm", r"^height", cmp_number),
        _f("dimensions", "depth_mm", r"^depth", cmp_number),
    ),
    "pcie_generation": (
        _f("year", "year", r"^year", cmp_year),
        _f("line_code", "line_code", r"line code", cmp_same_text),
        _f("transfer_rate_gt_s", "transfer_rate_gt_s", r"transfer rate", cmp_number),
        _f("throughput_x1_gb_s", "throughput_x1_gb_s", r"throughput.*/\s*x1$", cmp_number),
        _f("throughput_x16_gb_s", "throughput_x16_gb_s", r"throughput.*/\s*x16$", cmp_number),
    ),
    "memory_speed_grade": (
        _f("data_rate_mt_s", "data_rate_mt_s", r"transfer rate|data rate", cmp_number),
        _f("memory_clock_mhz", "memory_clock_mhz", r"memory clock|^chip / clock",
           cmp_number, r"bus|i/o"),
        _f("peak_transfer_mb_s", "peak_transfer_mb_s", r"bandwidth|peak", cmp_mb_s),
        _f("timings", "timings", r"timings|cl-t", cmp_timings, r"latency \(ns\)|cas latency"),
    ),
    "m2_key": (
        _f("notched_pins", "notched_pins", r"notched", cmp_same_text),
        _f("interfaces", "interfaces", r"interface", cmp_items),
    ),
}

# Columns that name the row. Unlike other categories there is no fallback to the
# first column: a table with none of these is not about the kind.
NAME_LABELS: dict[str, re.Pattern[str]] = {
    "motherboard_form_factor": re.compile(r"^form factor$", re.IGNORECASE),
    "psu_form_factor": re.compile(r"psu standard", re.IGNORECASE),
    "pcie_generation": re.compile(r"^version$", re.IGNORECASE),
    "memory_speed_grade": re.compile(r"standard|^chip$|module", re.IGNORECASE),
    "m2_key": re.compile(r"^key id$", re.IGNORECASE),
}

KINDS = (*FIELDS, "psu_efficiency")


# --- naming --------------------------------------------------------------------------

# 'DDR4-2400P* DDR4-2400R DDR4-2400T': one grade, listed by its JEDEC bins.
_BIN_RE = re.compile(r"^(DDR\d?-\d+)[A-Z]{1,2}\*?$")


def _cell_names(cell: str, kind: str) -> set[str]:
    """Normalized spellings a name cell answers to: the cell, the part before a
    parenthesis ('B (Socket 2)' is 'B'), the note in it ('Socket 2'), each side
    of ' / ' ('LPX / PS/2'), and for memory a grade listed by its bins."""
    cell = _clean(cell)
    names = {cell, _PAREN_RE.sub(" ", cell), *(_PAREN_RE.findall(cell))}
    names.update(part for part in _ALT_NAME_RE.split(cell))
    if kind == "memory_speed_grade":
        grades = {m.group(1) for w in cell.split() if (m := _BIN_RE.match(w))}
        if len(grades) == 1 and all(_BIN_RE.match(w) for w in cell.split()):
            names |= grades
    return {normalize_name(n) for n in names if normalize_name(n)}


def _record_names(rec: dict[str, Any]) -> list[set[str]]:
    """The record's spellings, strongest first: designations, name, aliases."""
    designations = {
        normalize_name(str(v)) for k in DESIGNATIONS
        if isinstance(v := _value(rec, k), str | int | float) and not isinstance(v, bool)
    }
    name = {normalize_name(str(rec.get("name") or ""))}
    aliases = {normalize_name(a) for a in rec.get("aliases") or [] if isinstance(a, str)}
    return [{n for n in group if n} for group in (designations, name, aliases)]


def merge_repeated_columns(table: Table) -> Table:
    """Join neighbouring columns under one label ('Line code | Line code' is one
    header over two cells): 'NRZ' and '128b/130b' are read as 'NRZ 128b/130b'."""
    keep: list[list[int]] = []
    for i, label in enumerate(table.labels):
        if keep and table.labels[keep[-1][0]] == label and label:
            keep[-1].append(i)
        else:
            keep.append([i])
    if len(keep) == len(table.labels):
        return table
    rows = tuple(
        tuple(" ".join(row[i] for i in group if i < len(row)) for group in keep)
        for row in table.rows
    )
    return Table(table.headings, tuple(table.labels[g[0]] for g in keep), rows, table.infobox)


# --- comparing a row ------------------------------------------------------------------


def _combine(verdicts: list[str]) -> str:
    """One field from its columns: any conflict stands; otherwise it agrees when
    every column that says something agrees."""
    said = [v for v in verdicts if v != NA]
    if not said:
        return NA
    if CONFLICT in said:
        return CONFLICT
    return AGREE if all(v == AGREE for v in said) else _LOOSE


def _row_match(
    index: int, table: Table, results: dict[str, list[tuple[str, str, str]]]
) -> RowMatch:
    """``results``: field -> [(verdict, record value, cell)] from its columns."""
    agreements, conflicts = [], []
    for name, found in sorted(results.items()):
        verdict = _combine([v for v, _ours, _cell in found])
        if verdict == AGREE:
            agreements.append(name)
        elif verdict == CONFLICT:
            ours = "; ".join(o for v, o, _c in found if v == CONFLICT)
            cells = "; ".join(c for v, _o, c in found if v == CONFLICT)
            conflicts.append((name, ours, cells))
    return RowMatch(index, table.headings, tuple(agreements), tuple(conflicts))


def match_rows(rec: dict[str, Any], page: Page) -> list[RowMatch]:
    kind = str(rec.get("kind") or "")
    if kind == "psu_efficiency":
        return efficiency_rows(rec, page)
    fields, name_re = FIELDS.get(kind), NAME_LABELS.get(kind)
    if not fields or name_re is None:
        return []
    tables = [
        (i, merge_repeated_columns(t)) for i, t in enumerate(page.tables) if not t.infobox
    ]
    for wanted in _record_names(rec):
        if not wanted:
            continue
        out: list[RowMatch] = []
        for index, table in tables:
            name_cols = [i for i, label in enumerate(table.labels) if name_re.search(label)]
            if not name_cols:
                continue
            for row in table.rows:
                if not any(
                    wanted & _cell_names(row[i], kind) for i in name_cols if i < len(row)
                ):
                    continue
                results: dict[str, list[tuple[str, str, str]]] = {}
                for col, label in enumerate(table.labels):
                    if col in name_cols or col >= len(row) or _unknown(row[col]):
                        continue
                    spec = next((
                        f for f in fields
                        if f.label.search(label) and not (f.reject and f.reject.search(label))
                    ), None)
                    if spec is None:
                        continue
                    values = {k: _value(rec, k) for k in spec.keys if _value(rec, k) is not None}
                    if not values:
                        continue
                    verdict = spec.compare(values, row[col], label)
                    shown = ", ".join(f"{k}={v}" for k, v in values.items())
                    results.setdefault(spec.name, []).append((verdict, shown, row[col]))
                out.append(_row_match(index, table, results))
        if out:
            return out  # a stronger spelling found rows: looser ones are not tried
    return []


# --- psu_efficiency: level down, voltage and load across ---------------------------------

_LOAD_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%\s*$")
_PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")
_PFC_RE = re.compile(r"PFC\s*[≥>]=?\s*(\d+(?:\.\d+)?)", re.IGNORECASE)
_PF_CLAUSE_RE = re.compile(r"[≥>]=?\s*(\d+(?:\.\d+)?)\s*at\s*([\d%,\s]+?)\s*load", re.IGNORECASE)


def _not_defined(cell: str) -> bool:
    return _unknown(cell) or normalize_name(cell) in {"nd", "na"}


def power_factor_clauses(text: str) -> list[tuple[float, int]]:
    """'≥ 0.90 at 5%, 10% load; ≥ 0.96 at 20% load' as [(0.90, 5), (0.90, 10), (0.96, 20)]."""
    out = []
    for value, loads in _PF_CLAUSE_RE.findall(text):
        out += [(float(value), int(load)) for load in re.findall(r"\d+", loads)]
    return out


def _level_names(rec: dict[str, Any]) -> set[str]:
    level = _value(rec, "level")
    if not isinstance(level, str) or not level.strip():
        return set()
    full = level if normalize_name(level).startswith("80plus") else f"80 Plus {level}"
    return {normalize_name(full)}


def efficiency_rows(rec: dict[str, Any], page: Page) -> list[RowMatch]:
    """Rows of the 80 Plus grid: the level names the row, the record's voltage
    names a group of columns, one per load ('115V Internal Non-Redundant / 20%')."""
    voltage = normalize_name(str(_value(rec, "voltage") or ""))
    levels = _level_names(rec)
    figures = _value(rec, "efficiency_pct")
    clauses = power_factor_clauses(str(_value(rec, "power_factor") or ""))
    if not voltage or not levels or not isinstance(figures, dict):
        return []
    out: list[RowMatch] = []
    for index, table in enumerate(page.tables):
        if table.infobox or not table.labels or "80plus" not in normalize_name(table.labels[0]):
            continue
        group: dict[int, int] = {}  # load -> column
        for at, label in enumerate(table.labels):
            head, sep, tail = label.rpartition(" / ")
            stated_load = _LOAD_RE.search(tail) if sep else None
            if stated_load and normalize_name(head) == voltage:
                group[int(float(stated_load.group(1)))] = at
        if not group:
            continue
        for row in table.rows:
            if not row or normalize_name(row[0]) not in levels:
                continue
            results: dict[str, list[tuple[str, str, str]]] = {}
            for load_text, value in figures.items():
                col = group.get(int(load_text)) if str(load_text).isdigit() else None
                ours = _number(value)
                if col is None or col >= len(row) or ours is None or _not_defined(row[col]):
                    continue
                stated = [float(p) for p in _PERCENT_RE.findall(row[col])]
                if not stated:
                    continue
                verdict = AGREE if _close(stated[0], ours, rounded=False) else CONFLICT
                results[f"efficiency_pct.{load_text}"] = [(verdict, f"{value}%", row[col])]
            if clauses:
                found = []
                stated_anywhere = any(
                    _PFC_RE.search(row[c]) for c in group.values() if c < len(row)
                )
                for required, load in clauses:
                    where = group.get(load)
                    cell = row[where] if where is not None and where < len(row) else ""
                    pfc = _PFC_RE.search(cell)
                    if pfc:
                        verdict = AGREE if float(pfc.group(1)) == required else CONFLICT
                    else:
                        verdict = CONFLICT if stated_anywhere else NA
                    found.append((verdict, f"≥ {required} at {load}%", cell or "-"))
                results["power_factor"] = found
            out.append(_row_match(index, table, results))
    return out


def check_record(rec: dict[str, Any], page: Page) -> Decision:
    rows = match_rows(rec, page)
    if not rows:
        return Decision(NOTFOUND)
    return decide_rows(rows)


def counted_fields(kind: str) -> list[str]:
    """The fields a record of ``kind`` can confirm (docs and tests)."""
    if kind == "psu_efficiency":
        return ["efficiency_pct.<load>", "power_factor"]
    return list(dict.fromkeys(f.name for f in FIELDS.get(kind, ())))


def kinds() -> Iterable[str]:
    return KINDS
