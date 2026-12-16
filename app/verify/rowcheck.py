"""Tier 2 — compare a record with the Wikipedia table row it cites.

Most hardware records cite the list article they were taken from (``List of AMD
K5 processors``, ``CPU socket``). That the article is alive says nothing about a
record's values, and a label search on Wikidata finds no entity for a single SKU.
This check reads the cited article once, finds the row whose name cell is the
record's name, and compares the fields both sides carry.

* the name must match exactly after normalization (``+`` kept as ``plus``, the
  maker prefix and the category's class word folded on both sides)
* a confirm needs :data:`MIN_AGREEMENTS` agreeing fields and no conflict
* any conflicting field on every matching row is a ``contradict`` — the record
  must not be promoted, and the conflict is logged for correction
* a row that matches by name but carries too few comparable fields is
  ``insufficient``, never a confirm

A confirm means "the record states what the cited revision states". The revision
id is stored with the decision so the evidence can be re-read later.

Network access goes through an injected fetcher; the comparison is pure.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlencode, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup, Tag

from app.ingest.normalize import parse_date
from app.ingest.sources.wikitable import enclosing_headings, parse_table_header_block

from .common import STATE_DIR

CACHE_PATH = STATE_DIR / "rowcheck_cache.jsonl"
USER_AGENT = "TechEngine/0.1 (https://github.com/GetTechAPI/TechEngine; source verification)"
API = "https://{lang}.wikipedia.org/w/api.php"
# Editions whose articles can be read; the device labels below cover these.
LANGUAGES = ("en", "ja", "ko")

CONFIRM = "confirm"
CONTRADICT = "contradict"
INSUFFICIENT = "insufficient"
NOTFOUND = "notfound"
NOPAGE = "nopage"  # the citation is not an English Wikipedia article we can read

MIN_AGREEMENTS = 2

_NORM_RE = re.compile(r"[^a-z0-9]+")
_FOOTNOTE_RE = re.compile(r"\[[^\]]*\]")
_PAREN_RE = re.compile(r"\(([^)]*)\)")
_NUMBER_RE = re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)*)")
_YEAR_RE = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d|s)")
# 'LGA 1150 / Socket H3' names one row twice; '946B/947' is one spelling.
_ALT_NAME_RE = re.compile(r"\s+/\s*|\s*/\s+")
_CODE_RE = re.compile(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z0-9+-]{3,}$")


def normalize_name(text: str) -> str:
    """Lowercase alphanumerics, with ``+`` kept: 'AM2+' and 'AM2' must differ."""
    return _NORM_RE.sub("", text.lower().replace("+", " plus "))


def _word_key(text: str) -> str:
    """The same words in any order: 'Ryzen 3 PRO 1200' is 'Ryzen 3 1200 PRO'."""
    words = sorted(w for w in _NORM_RE.split(text.lower().replace("+", " plus ")) if w)
    return "words:" + " ".join(words) if len(words) > 1 else ""


_TITLE_NOISE = frozenset({
    "list", "of", "comparison", "processors", "processor", "microprocessors",
    "microprocessor", "chipsets", "chipset", "series", "cpu", "cpus", "and",
    "graphics", "processing", "units", "unit", "system", "systems", "on", "chip", "chips",
    "devices", "device", "products", "product", "smartphones", "phones", "computers",
    "netbooks", "laptops", "tablets", "mobility",
})


def title_family(title: str, makers: Iterable[str] = ()) -> str:
    """The product family an article is about: 'List of AMD Opteron processors'
    -> 'Opteron'. Its tables then name rows by the model alone ('140')."""
    drop = _TITLE_NOISE | {m.lower() for m in makers}
    words = _PAREN_RE.sub(" ", title.replace("_", " ")).split()
    return " ".join(w for w in words if w.lower() not in drop)


# --- which article a record cites ------------------------------------------------


@dataclass(frozen=True)
class PageRef:
    title: str
    oldid: int | None = None  # a pinned revision, when the citation carries one
    lang: str = "en"

    @property
    def key(self) -> str:
        key = f"{self.title}@{self.oldid}" if self.oldid else self.title
        return key if self.lang == "en" else f"{self.lang}:{key}"


def page_ref(url: Any) -> PageRef | None:
    """The article (and pinned revision) a readable Wikipedia URL points at."""
    if not isinstance(url, str):
        return None
    try:
        parsed = urlparse(url)
    except ValueError:
        return None
    lang, _, site = parsed.netloc.lower().partition(".")
    if (parsed.scheme not in {"http", "https"} or site != "wikipedia.org"
            or lang not in LANGUAGES):
        return None
    if parsed.path.startswith("/wiki/"):
        title = unquote(parsed.path[len("/wiki/"):])
        return PageRef(title.replace(" ", "_"), lang=lang) if title else None
    if parsed.path == "/w/index.php":
        query = parse_qs(parsed.query)
        title = (query.get("title") or [""])[0]
        oldid = (query.get("oldid") or [""])[0]
        if title:
            return PageRef(
                title.replace(" ", "_"), int(oldid) if oldid.isdigit() else None, lang
            )
    return None


# --- the article's tables --------------------------------------------------------


@dataclass(frozen=True)
class Table:
    headings: tuple[str, ...]  # innermost section first
    labels: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    infobox: bool = False  # one row: the article's subject, named in column 0


@dataclass(frozen=True)
class Page:
    ref: PageRef
    revid: int
    tables: tuple[Table, ...]


def _clean(text: str) -> str:
    return " ".join(_FOOTNOTE_RE.sub("", text.replace("\xa0", " ")).split())


def tables_from_html(html: str) -> list[Table]:
    soup = BeautifulSoup(html, "html.parser")
    out: list[Table] = []
    for table in soup.select("table.wikitable"):
        if not isinstance(table, Tag):
            continue
        headings = tuple(enclosing_headings(table))
        labels, body = parse_table_header_block(table)
        if not labels or not body:
            continue
        out.append(_upright(Table(
            headings,
            tuple(_clean(label) for label in labels),
            tuple(tuple(_clean(cell) for cell in row) for row in body),
        )))
    for box in soup.select("table.infobox"):
        boxed = infobox_table(box) if isinstance(box, Tag) else None
        if boxed is not None:
            out.append(boxed)
    return out


_MODEL_HEAD_RE = re.compile(
    r"^(機種名?|型名|型番|モデル名?|모델명?|기종|model( name)?)$", re.IGNORECASE
)
_SAME_AS_LEFT = frozenset({"同左", "〃", "상동"})


def _upright(table: Table) -> Table:
    """A table with one model per column ('機種名 | SL-C750 | SL-C760') turned so
    that each model is a row. '同左' repeats the cell to its left."""
    labels = table.labels
    if (len(labels) < 2 or not _MODEL_HEAD_RE.match(labels[0])
            or not all(_CODE_RE.match(label) for label in labels[1:])):
        return table
    rows = []
    for col in range(1, len(labels)):
        cells = [labels[col]]
        for row in table.rows:
            at = col
            while at > 1 and at < len(row) and row[at] in _SAME_AS_LEFT:
                at -= 1
            cells.append(row[at] if at < len(row) else "")
        rows.append(tuple(cells))
    return Table(table.headings, (labels[0], *(row[0] if row else "" for row in table.rows)),
                 tuple(rows))


def infobox_table(box: Tag) -> Table | None:
    """An article's infobox as a one-row table: its title, then label -> value."""
    for junk in box.select("sup, style, script"):
        junk.decompose()
    title = box.select_one("caption, .infobox-above, .infobox-title, .fn")
    labels = ["Name"]
    cells = [_clean(title.get_text(" ", strip=True)) if title else ""]
    for row in box.select("tr"):
        head, value = row.find("th"), row.find("td")
        if isinstance(head, Tag) and isinstance(value, Tag):
            labels.append(_clean(head.get_text(" ", strip=True)))
            cells.append(_clean(value.get_text(" ", strip=True)))
    if len(labels) < 3:
        return None
    return Table((), tuple(labels), (tuple(cells),), infobox=True)


# --- field comparison ------------------------------------------------------------

AGREE, CONFLICT, NA = "agree", "conflict", "na"
_LOOSE = "loose"  # agrees, but not precisely enough to count
Compare = Callable[[Any, str, str], str]


def _numbers(text: str) -> list[float]:
    out = []
    for raw in _NUMBER_RE.findall(text):
        try:
            out.append(float(raw.replace(",", "")))
        except ValueError:
            continue
    return out


def _close(a: float, b: float, *, rounded: bool = True) -> bool:
    """``a`` (cited) is ``b`` (record), allowing a record rounded to a whole number."""
    if rounded and float(b).is_integer() and not float(a).is_integer() and abs(a - b) <= 0.5:
        return True
    return abs(a - b) <= max(0.005, 0.01 * abs(b))


_RANGE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*[–—-]\s*(\d+(?:\.\d+)?)")


def _in_range(cell: str, value: float, scale: float) -> bool:
    """'25–45 W' covers a record that states 35."""
    return any(
        float(lo) * scale <= value <= float(hi) * scale for lo, hi in _RANGE_RE.findall(cell)
    )


def _unknown(cell: str) -> bool:
    return not cell or cell.strip(" ?-–—") == "" or cell.lower() in {"n/a", "unknown", "tba"}


_CJK_DATE_RE = re.compile(
    r"((?:19|20)\d{2})\s*[年년]\s*(\d{1,2})\s*[月월](?:\s*(\d{1,2})\s*[日일])?"
)


def _cjk_dates(cell: str) -> list[tuple[int, int, int | None]]:
    """'2013年6月1日' and '2010년 5월' as (year, month, day or None)."""
    return [
        (int(y), int(m), int(d) if d else None) for y, m, d in _CJK_DATE_RE.findall(cell)
    ]


def cmp_release(value: Any, cell: str, _label: str) -> str:
    """A full date must match to the day; otherwise the year must be named.

    A record date on the first of a month is a month (or, in January, a year)
    written out, so it is compared at that precision only."""
    if not isinstance(value, str) or len(value) < 4 or not value[:4].isdigit():
        return NA
    years = {int(y) for y in _YEAR_RE.findall(cell)}
    if not years:
        return NA
    stated = _cjk_dates(cell)
    if stated and len(value) >= 7 and value[5:7] != "01":
        # A month the record claims must be a month the article states.
        if not any((y, m) == (int(value[:4]), int(value[5:7])) for y, m, _d in stated):
            return CONFLICT
        days = [d for y, m, d in stated if (y, m) == (int(value[:4]), int(value[5:7])) and d]
        if len(value) >= 10 and not value[:10].endswith("-01") and days:
            return AGREE if int(value[8:10]) in days else CONFLICT
        return AGREE
    if len(value) >= 10 and len(years) == 1 and not value[:10].endswith("-01"):
        exact = parse_date(cell)
        if exact is not None and exact.day != 1:
            return AGREE if exact.isoformat() == value[:10] else CONFLICT
    return AGREE if int(value[:4]) in years else CONFLICT


def cmp_int(value: Any, cell: str, _label: str) -> str:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return NA
    nums = _numbers(cell)
    if not nums:
        return NA
    return AGREE if any(n == float(value) for n in nums) else CONFLICT


_LENGTH_RE = re.compile(r"\d\s*mm\b", re.IGNORECASE)


def _cmp_unit(
    units: dict[str, float], label_units: dict[str, float], *, rounded: bool = True,
    decimal_comma: bool = False, multiplied: bool = False,
) -> Compare:
    """Numbers followed by a unit (or under a label naming one), scaled to the
    record's unit. A bare number with no unit anywhere is not comparable.
    ``rounded=False`` for a field whose whole numbers are exact: a 4.0-inch
    screen is not a 3.7-inch one. ``decimal_comma=True`` for a field whose values
    never reach a thousand: '15,6"' is 15.6, as articles on European models write.
    ``multiplied=True`` for a field a cell may state per unit: '4×5 MiB' is 20 MiB
    as well as 5."""
    # '4/6/8 GB' and '4 or 6 GB' give every value in that unit.
    unit_re = re.compile(
        r"((?:\d+(?:[.,]\d+)*\s*(?:/|\bor\b)\s*)*\d+(?:[.,]\d+)*)\s*("
        + "|".join(sorted(units, key=len, reverse=True)) + r")(?![A-Za-z])",
        re.IGNORECASE,
    )

    times_re = re.compile(
        r"(?<![\d.,])(\d{1,2})\s*[x×]\s*(\d+(?:[.,]\d+)*)\s*("
        + "|".join(sorted(units, key=len, reverse=True)) + r")(?![A-Za-z])",
        re.IGNORECASE,
    )

    def number(raw: str) -> float:
        if decimal_comma and re.fullmatch(r"\d{1,2},\d{1,2}", raw):
            return float(raw.replace(",", "."))
        return float(raw.replace(",", ""))

    def compare(value: Any, cell: str, label: str) -> str:
        if isinstance(value, bool) or not isinstance(value, int | float):
            return NA
        hits = unit_re.findall(cell)
        found = [
            number(num) * units[unit.lower()]
            for nums, unit in hits for num in re.split(r"\s*(?:/|\bor\b)\s*", nums)
        ]
        scale = units[hits[-1][1].lower()] if hits else None
        if multiplied:
            found += [
                float(times) * number(each) * units[unit.lower()]
                for times, each, unit in times_re.findall(cell)
            ]
        if not found:
            if _LENGTH_RE.search(cell):
                # '8.9 × 10 596 mm' under a merged header is a die, not this field.
                return NA
            # 'TDP ( W )' names its unit like 'TDP (W)'.
            named = re.sub(r"\(\s*([^()]*?)\s*\)", r"(\1)", label.lower())
            scale = next((s for u, s in label_units.items() if u in named), None)
            if scale is None:
                return NA
            found = [n * scale for n in _numbers(cell)]
        if not found:
            return NA
        if any(_close(n, float(value), rounded=rounded) for n in found):
            return AGREE
        return AGREE if scale and _in_range(cell, float(value), scale) else CONFLICT

    return compare


cmp_ghz = _cmp_unit({"ghz": 1.0, "mhz": 0.001}, {"ghz": 1.0, "mhz": 0.001})
cmp_watt = _cmp_unit({"w": 1.0}, {"(w)": 1.0, "watt": 1.0})
cmp_nm = _cmp_unit({"nm": 1.0, "μm": 1000.0, "µm": 1000.0}, {"nm": 1.0})
cmp_cache_mb = _cmp_unit(
    {"mb": 1.0, "mib": 1.0, "kb": 1 / 1024, "kib": 1 / 1024}, {"(mb)": 1.0, "(mib)": 1.0},
    multiplied=True,
)


cmp_memory_gb = _cmp_unit(
    {"gb": 1.0, "gib": 1.0, "tb": 1024.0, "mb": 1 / 1024, "mib": 1 / 1024},
    {"(gb)": 1.0, "(gib)": 1.0, "(mb)": 1 / 1024, "(mib)": 1 / 1024},
)
cmp_mhz = _cmp_unit({"mhz": 1.0, "ghz": 1000.0}, {"mhz": 1.0, "ghz": 1000.0})


cmp_gram = _cmp_unit({"g": 1.0, "kg": 1000.0}, {"(g)": 1.0, "(kg)": 1000.0, "grams": 1.0})
cmp_inch = _cmp_unit(
    {"inches": 1.0, "-inch": 1.0, "inch": 1.0, "in": 1.0, '"': 1.0, "″": 1.0, "”": 1.0,
     "インチ": 1.0, "인치": 1.0},
    # 'Screen / "' is the size column of a table with a two-level header.
    {"(in)": 1.0, "(in.)": 1.0, "inch": 1.0, "(″)": 1.0, '/ "': 1.0, '(")': 1.0, "/ ″": 1.0},
    rounded=False, decimal_comma=True,
)
cmp_mah = _cmp_unit({"mah": 1.0}, {"mah": 1.0})
cmp_storage_gb = _cmp_unit({"gb": 1.0, "tb": 1024.0, "mb": 1 / 1024}, {"(gb)": 1.0})

_SIZES_RE = re.compile(
    r"((?:\d+(?:\.\d+)?\s*(?:GB|TB|MB)?\s*(?:,\s*(?:or|and)\b|/|,|\bor\b|\band\b)\s*)*"
    r"\d+(?:\.\d+)?)\s*(GB|TB|MB)(?![A-Za-z])", re.IGNORECASE,
)
_SIZE_RE_ONE = re.compile(r"(\d+(?:\.\d+)?)\s*(GB|TB|MB)?", re.IGNORECASE)
# What follows is a card slot or working memory, not the built-in storage.
_NOT_BUILT_IN_RE = re.compile(
    r"(expand|up to|micro ?sd|memory card|card slot|\bRAM\b).*", re.IGNORECASE | re.DOTALL
)
_GB = {"gb": 1.0, "tb": 1024.0, "mb": 1 / 1024}


def cmp_storage_options(value: Any, cell: str, _label: str) -> str:
    """The storage sizes a model is sold with, against the sizes a cell lists.

    Only the same set, stated as one list, agrees. A record that lists some of
    the cited sizes, or more than them, is neither confirmed nor contradicted:
    one of them may be a variant, or the article may be behind."""
    if not isinstance(value, list) or not value or not all(
        isinstance(v, (int, float)) and not isinstance(v, bool) for v in value
    ):
        return NA
    lists = _SIZES_RE.findall(_NOT_BUILT_IN_RE.sub("", cell))
    if len(lists) != 1:
        # 'Pixel 7: 128 or 256 GB Pixel 7 Pro: 128, 256 or 512 GB' lists the sizes
        # of two models; read together they are the sizes of neither.
        return NA
    cited: list[float] = []
    for sizes, unit in lists:
        for number, own in _SIZE_RE_ONE.findall(sizes):
            size = float(number) * _GB[(own or unit).lower()]
            if not any(_close(size, seen, rounded=False) for seen in cited):
                cited.append(size)
    ours = sorted({float(v) for v in value})
    if len(cited) != len(ours):
        return NA
    return AGREE if all(
        _close(theirs, mine, rounded=False)
        for theirs, mine in zip(sorted(cited), ours, strict=True)
    ) else NA

_THOUSANDS_RE = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
_PIXELS_RE = re.compile(r"(\d{3,5})\s*[x×]\s*(\d{3,5})", re.IGNORECASE)


def cmp_resolution(value: Any, cell: str, _label: str) -> str:
    """'1024x600' against '1024 × 600', in either orientation."""
    ours = _PIXELS_RE.search(value) if isinstance(value, str) else None
    # '1,136×640' is written with a thousands comma.
    theirs = {frozenset(pair) for pair in _PIXELS_RE.findall(_THOUSANDS_RE.sub("", cell))}
    if not ours or not theirs:
        return NA
    return AGREE if frozenset(ours.groups()) in theirs else CONFLICT


_SIZE_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:mm)?\s*[x×]\s*(\d+(?:\.\d+)?)\s*(?:mm)?\s*[x×]\s*(\d+(?:\.\d+)?)\s*mm",
    re.IGNORECASE,
)


def cmp_dimensions(value: Any, cell: str, _label: str) -> str:
    """Height, width and depth in millimetres against '112 × 50 × 13.9 mm', in any order."""
    if not isinstance(value, dict):
        return NA
    ours = [value.get(k) for k in ("height_mm", "width_mm", "depth_mm")]
    if not all(isinstance(v, int | float) and not isinstance(v, bool) for v in ours):
        return NA
    theirs = [sorted(float(n) for n in found) for found in _SIZE_RE.findall(cell)]
    if not theirs:
        return NA
    mine = sorted(float(v) for v in ours if v is not None)
    # A cited whole number may be a rounded one: 89.92 mm is '90 mm'.
    same = any(
        all(abs(a - b) <= (0.5 if b.is_integer() else 0.05) for a, b in zip(mine, t, strict=True))
        for t in theirs
    )
    return AGREE if same else CONFLICT


def cmp_price(value: Any, cell: str, _label: str) -> str:
    if "$" not in cell and "usd" not in _label.lower():
        return NA
    return cmp_int(value, cell.replace("$", " "), _label)


def cmp_text(value: Any, cell: str, _label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        return NA
    want, have = normalize_name(value), normalize_name(cell)
    if not want or not have:
        return NA
    # Intel writes a package as 'FCLGA1700'; the tables say 'LGA 1700'.
    bare = want[2:] if want.startswith("fc") and len(want) > 5 else want
    return AGREE if want in have or bare in have else CONFLICT


_SOCKET_WORD_RE = re.compile(r"\bsocket\b", re.IGNORECASE)
_REVISION_V_RE = re.compile(r"(?<=\d)[\s-]*v(?=\d)", re.IGNORECASE)


def cmp_socket(value: Any, cell: str, _label: str) -> str:
    """A socket name whatever its spelling: 'Socket C32' is 'C32', and
    'LGA2011-v3' is 'LGA 2011-3'."""
    if not isinstance(value, str):
        return NA

    def plain(text: str) -> str:
        return _REVISION_V_RE.sub("-", _SOCKET_WORD_RE.sub(" ", text))

    want, have = normalize_name(plain(value)), normalize_name(plain(cell))
    if not want or not have:
        return NA
    # Intel writes a package as 'FCLGA1700'; the tables say 'LGA 1700'.
    names = {want, want[2:] if want.startswith("fc") and len(want) > 5 else want}
    # 'AM3' is not 'AM3+', and 'LGA 115' is not 'LGA 1155'.
    return AGREE if any(
        re.search(re.escape(name) + r"(?!plus|\d)", have) for name in names
    ) else CONFLICT


@dataclass(frozen=True)
class FieldSpec:
    name: str  # record field
    label: re.Pattern[str]  # column labels that carry it
    compare: Compare
    reject: re.Pattern[str] | None = None  # labels that only look like it
    soft: bool = False  # free text: may agree, a mismatch proves nothing
    weak: bool = False  # true of nearly every row ('Android'): recorded, not counted


def _spec(
    name: str, label: str, compare: Compare, reject: str | None = None, *,
    soft: bool = False, weak: bool = False,
) -> FieldSpec:
    return FieldSpec(
        name, re.compile(label, re.IGNORECASE), compare,
        re.compile(reject, re.IGNORECASE) if reject else None, soft or weak, weak,
    )


def weak_fields(category: str) -> frozenset[str]:
    return frozenset(spec.name for spec in FIELDS.get(category, ()) if spec.weak)


def _field(rec: dict[str, Any], path: str) -> Any:
    cur: Any = rec
    for part in path.split("."):
        cur = cur.get(part) if isinstance(cur, dict) else None
    return cur


_RELEASE = _spec(
    "release_date", r"release|launch|introduc|\bdate\b|\byear\b", cmp_release,
    r"price|discontinu|end of|eol",
)

_DEVICE_RELEASE = _spec(
    "release_date",
    r"release|launch|introduc|announc|availab|\bdate\b|\byear\b|発売|출시|발매",
    cmp_release, r"price|discontinu|end of|eol|os |android|update|終了|종료",
)
_DEVICE = (
    _DEVICE_RELEASE,
    _spec("weight_g", r"weight|\bmass\b|重量|質量|무게|질량", cmp_gram),
    _spec("battery_mah", r"battery|バッテリー|電池|배터리", cmp_mah),
    _spec("display.resolution",
          r"resolution|pixels|display|screen|解像度|ディスプレイ|画面|해상도|디스플레이|화면",
          cmp_resolution),
    _spec("display.size_inch",
          r"display|screen|\bsize\b|ディスプレイ|画面|サイズ|디스플레이|화면|크기",
          cmp_inch, r"resolution|解像度|해상도"),
    _spec("dimensions", r"dimension|\bsize\b|寸法|サイズ|크기", cmp_dimensions,
          r"display|screen|ディスプレイ|画面|디스플레이|화면"),
    _spec("storage_gb", r"storage|\bhdd\b|\bssd\b|hard d", cmp_storage_gb),
    _spec("storage_options_gb", r"storage|internal memory|\bflash\b|\brom\b",
          cmp_storage_options, r"remov|expan|extern|card"),
    _spec("ram_gb", r"\bram\b|memory", cmp_memory_gb, r"storage|flash|\brom\b|card|expan"),
    _spec("os", r"\bos\b|operating system|platform", cmp_text, weak=True),
    _spec("cpu_name", r"\bcpu\b|processor", cmp_text, soft=True),
)

# Order matters: a column goes to the first spec whose label matches.
FIELDS: dict[str, tuple[FieldSpec, ...]] = {
    "laptop": _DEVICE, "pda": _DEVICE, "watch": _DEVICE, "tablet": _DEVICE,
    "smartphone": _DEVICE,
    "socket": (
        _RELEASE,
        _spec("package_type", r"^package", cmp_text),
        _spec("pin_count", r"pin count|\bpins\b|contacts", cmp_int),
    ),
    "cpu": (
        _spec("msrp_usd", r"price", cmp_price),
        _RELEASE,
        _spec("tdp_w", r"\btdp\b|thermal design", cmp_watt),
        _spec("socket", r"socket", cmp_socket),
        _spec("l3_cache_mb", r"\bl3\b", cmp_cache_mb),
        _spec("boost_clock_ghz", r"turbo|boost", cmp_ghz),
        _spec("base_clock_ghz", r"frequency|clock", cmp_ghz,
              r"fsb|bus|gpu|graphics|memory|multi|turbo|boost"),
        _spec("threads", r"^threads", cmp_int),
        _spec("cores", r"^cores", cmp_int, r"thread"),
    ),
    "gpu": (
        _spec("msrp_usd", r"price", cmp_price),
        _RELEASE,
        _spec("tdp_w", r"\btdp\b|thermal design|\bpower\b", cmp_watt),
        _spec("memory_bus_bit", r"bus width", cmp_int),
        _spec("memory_type", r"memory.*type|bus type|ram type", cmp_text, soft=True),
        _spec("memory_gb", r"memory.*size|size \((mib|gib|mb|gb)\)", cmp_memory_gb),
        _spec("base_clock_mhz", r"core.*(clock|mhz)|clock.*core", cmp_mhz,
              r"memory|boost|turbo|shader"),
    ),
    "soc": (
        _RELEASE,
        _spec("process_nm", r"\bfab|\bprocess\b|\bnode\b|technology|lithograph", cmp_nm),
        _spec("gpu_name", r"\bgpu\b|graphics", cmp_text, soft=True),
    ),
    "chipset": (
        _RELEASE,
        _spec("process_nm", r"\bfab|\bprocess\b|\bnm\b|lithograph", cmp_nm),
        _spec("tdp_w", r"\btdp\b|power", cmp_watt),
        _spec("max_memory_gb", r"max.*(memory|ram)|(memory|ram).*max", cmp_memory_gb),
    ),
}

# Standards have one field list per kind (``app.verify.standards``).
STANDARD = "standard"
# Every category the row check reads.
CHECKED: tuple[str, ...] = (*FIELDS, STANDARD)

# Columns that name the row. The first column is the fallback.
NAME_LABELS: dict[str, re.Pattern[str]] = {
    "socket": re.compile(r"socket name|^socket$|\bname\b", re.IGNORECASE),
    "cpu": re.compile(r"model|\bname\b|processor", re.IGNORECASE),
    "chipset": re.compile(r"chipset|model|\bname\b|code ?name", re.IGNORECASE),
    "gpu": re.compile(r"model|\bname\b", re.IGNORECASE),
    "soc": re.compile(r"model|\bname\b|^soc|part number|product", re.IGNORECASE),
    **{
        cat: re.compile(r"model|\bname\b|device|product|phone|handset", re.IGNORECASE)
        for cat in ("laptop", "pda", "watch", "tablet", "smartphone")
    },
}

# 'Integrated GPU / Model' and 'Socket / Model' name something else in the row.
_NOT_NAME_RE = re.compile(r"gpu|graphics|socket /|chipset /|southbridge|modem", re.IGNORECASE)
# In a device table the processor and system columns have 'model' cells too.
_NOT_DEVICE_NAME_RE = re.compile(r"cpu|processor|\bos\b|chipset|\bsoc\b", re.IGNORECASE)
# A chip's code name ('Bonaire') is shared by several models. A chipset or a
# device ('HTC Alpine') goes by its own.
_CODE_NAME_RE = re.compile(r"code ?name", re.IGNORECASE)
_SHARED_CODE_NAMES = frozenset({"cpu", "gpu", "soc"})
_DEVICES = frozenset({"laptop", "pda", "watch", "tablet", "smartphone"})

# A Japanese handset article is titled with its carrier: 'SoftBank 007SH'.
CARRIERS = frozenset({"vodafone", "softbank", "docomo", "willcom", "emobile"})

# A leading word both sides may or may not write: 'Socket AM4' vs 'AM4'.
CLASS_WORDS: dict[str, tuple[str, ...]] = {"socket": ("socket",), "chipset": ("chipset",)}

# Categories whose ``series`` is the section the row sits under. Agreement places
# the record in the right table; it is never a conflict, sections get renamed.
SECTION_FIELD: dict[str, str] = {"chipset": "series"}


# A parenthesis that only states a configuration of the same model.
_CONFIG_RE = re.compile(r"^\s*[\d./+ ]*(GB|TB|MB|RAM|ROM)\b[\w ./+]*$", re.IGNORECASE)


# Words a variant name adds to its model: market, radio, SIM and edition.
_VARIANT_WORDS = frozenset("""
    td-lte lte lte-a 5g 4g 3g cdma hspa wi-fi wifi dual sim ds ss global edition standard
    premium version ram uw emea latam apac mea cn in jp us usa na ca ru id mx kz th pk my bd
    vn ph sg sa hk np tr au eu tw ae eg br cz it pl kh china india /
""".split())
_VARIANT_SIZE_RE = re.compile(r"^\d+(gb|tb|mb)$")
_VARIANT_CODE_RE = re.compile(r"^(?=.*[a-z])(?=.*\d)[a-z0-9+/-]{4,}$")


def variant_of(name: str, subject: str, makers: Iterable[str] = ()) -> bool:
    """Whether ``name`` is the model ``subject`` with nothing added but a market,
    radio, memory size or model code: 'Galaxy S22 Ultra 5G Global Dual SIM TD-LTE
    256GB SM-S908B/DS' is the Galaxy S22 Ultra; 'iPhone 13 Pro Max' is not the
    iPhone 13 Pro."""
    lead = {w for m in makers for w in m.lower().split("-")}

    def words(text: str) -> list[str]:
        out = re.sub(r"[()]", " ", _clean(text)).lower().split()
        while out and out[0] in lead:
            out = out[1:]
        return out

    ours, theirs = words(name), words(subject)
    if not theirs or len(ours) <= len(theirs) or ours[:len(theirs)] != theirs:
        return False
    return all(
        w in _VARIANT_WORDS or _VARIANT_SIZE_RE.match(w) or _VARIANT_CODE_RE.match(w)
        for w in ours[len(theirs):]
    )


_MONTH_RE = re.compile(
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b", re.IGNORECASE
)
_STATED_UNITS = {
    "weight_g": "kg|g",
    "battery_mah": "mah",
    "display.size_inch": 'inches|-inch|inch|in|"|″|”|インチ|인치',
    "ram_gb": "GB|GiB|MB",
}
_STATED_RE = {
    name: re.compile(
        r"((?:\d+(?:[.,]\d+)*\s*(?:/|\bor\b)\s*)*\d+(?:[.,]\d+)*)\s*(?:" + units
        + r")(?![A-Za-z])", re.IGNORECASE,
    )
    for name, units in _STATED_UNITS.items()
}


def several_stated(field_name: str, cell: str) -> bool:
    """Whether an infobox cell states more than one value for a field, as the
    infobox of an article about several variants does. Agreement with one of
    them does not say which variant the record is."""
    if field_name in _STATED_RE:
        values = {
            num for nums in _STATED_RE[field_name].findall(cell)
            for num in re.split(r"\s*(?:/|\bor\b)\s*", nums)
        }
        return len(values) > 1
    if field_name == "display.resolution":
        return len({frozenset(p) for p in _PIXELS_RE.findall(_THOUSANDS_RE.sub("", cell))}) > 1
    if field_name == "dimensions":
        return len({tuple(sorted(t)) for t in _SIZE_RE.findall(cell)}) > 1
    if field_name == "release_date":
        months = {m.lower() for m in _MONTH_RE.findall(cell)} | {
            str(m) for _y, m, _d in _cjk_dates(cell)
        }
        return len(set(_YEAR_RE.findall(cell))) > 1 or len(months) > 1
    return False


_ISO_MONTH_RE = re.compile(r"\b\d{4}-(\d{2})-\d{2}\b")
_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")


def year_only(value: Any, cell: str) -> bool:
    """Whether a record date agrees with a cited date on the year alone.

    A record dated 'YYYY-01-01' stands for a year. When the cell goes on to
    name a month other than January, the two agree on the year and on nothing
    else, which is too little to count as an agreeing field."""
    if not isinstance(value, str) or value[5:10] not in ("", "01", "01-01"):
        return False
    months = {_MONTHS.index(m[:3].lower()) + 1 for m in _MONTH_RE.findall(cell)}
    months |= {m for _y, m, _d in _cjk_dates(cell)}
    months |= {int(m) for m in _ISO_MONTH_RE.findall(cell)}
    return bool(months) and 1 not in months


def subject_keys(text: str, category: str, makers: Iterable[str] = ()) -> set[str]:
    """Spellings under which a record may be the subject of an article.

    'Honor 8X (4 GB RAM)' is the Honor 8X; 'MacBook Air (11-inch, Mid 2011)' is
    one model of many and is not the subject of the MacBook Air article."""
    text = _clean(text)
    notes = _PAREN_RE.findall(text)
    bare = _PAREN_RE.sub(" ", text) if notes and all(_CONFIG_RE.match(n) for n in notes) else text
    return name_keys(bare, category, makers, variants=False) | name_keys(
        text, category, makers, variants=False)


def name_keys(
    text: str, category: str, makers: Iterable[str] = (), *, variants: bool = True
) -> set[str]:
    """Normalized spellings under which ``text`` may be matched exactly."""
    text = _clean(text)
    return _keys(_spellings(text) if variants else {text}, category, makers)


def _spellings(text: str) -> set[str]:
    variants = {text, _PAREN_RE.sub(" ", text)}
    variants.update(m.strip() for m in _PAREN_RE.findall(text))
    variants.update(part.strip() for part in _ALT_NAME_RE.split(text))
    return variants


def _keys(variants: set[str], category: str, makers: Iterable[str]) -> set[str]:
    keys: set[str] = set()
    for variant in variants:
        words = variant.split()
        classes = set(CLASS_WORDS.get(category, ()))
        # 'texas-instruments' leads a name as two words.
        lead = {w for m in makers for w in m.lower().split("-")} | classes
        if category in _DEVICES:
            lead |= CARRIERS
        keys.update((normalize_name(variant), _word_key(variant)))
        while words and (words[0].lower() in lead or words[-1].lower() in classes):
            words = words[1:] if words[0].lower() in lead else words[:-1]
            keys.update((normalize_name(" ".join(words)), _word_key(" ".join(words))))
    return {k for k in keys if k}


# Categories whose name cell may list several part codes: 'RK3368 PX5'.
CODE_LISTS = frozenset({"soc"})


def part_codes(cell: str) -> list[str]:
    """Each part code when a cell is nothing but part codes."""
    words = _clean(_PAREN_RE.sub(" ", cell)).replace("/", " ").split()
    return words if len(words) > 1 and all(_CODE_RE.match(w) for w in words) else []


def row_names(cells: list[str], family: str) -> list[str]:
    """Spellings a row answers to: each name cell, the name cells read together
    ('Core i7' + '4860EQ'), and either one under the article's family."""
    cells = [c for c in cells if c]
    names = list(cells)
    for end in range(2, len(cells) + 1):
        names.append(" ".join(dict.fromkeys(cells[:end])))
    if family:
        names.extend(f"{family} {name}" for name in list(names))
    return names


@dataclass(frozen=True)
class RowMatch:
    table: int
    headings: tuple[str, ...]
    agreements: tuple[str, ...]
    conflicts: tuple[tuple[str, str, str], ...]  # (field, record value, cell)
    # False for an infobox the record fits only through the article's title.
    named: bool = True


@dataclass(frozen=True)
class Decision:
    decision: str
    rows_matched: int = 0
    agreements: tuple[str, ...] = ()
    conflicts: tuple[tuple[str, str, str], ...] = ()
    headings: tuple[str, ...] = ()
    comparable: frozenset[str] = field(default_factory=frozenset)


def _columns(table: Table, category: str) -> tuple[list[int], dict[int, list[FieldSpec]]]:
    if table.infobox:
        # One cell may state several fields ('Display: 6.1 in, 2532 × 1170').
        return [0], {
            i: specs for i, label in enumerate(table.labels) if i and (specs := [
                spec for spec in FIELDS.get(category, ())
                if spec.label.search(label) and not (spec.reject and spec.reject.search(label))
            ])
        }
    name_re = NAME_LABELS.get(category)
    names = [
        i for i, label in enumerate(table.labels)
        if name_re and name_re.search(label) and not _NOT_NAME_RE.search(label)
        and not (category in _SHARED_CODE_NAMES and _CODE_NAME_RE.search(label))
        and not (category in _DEVICES and _NOT_DEVICE_NAME_RE.search(label))
    ]
    fields: dict[int, list[FieldSpec]] = {}
    for i, label in enumerate(table.labels):
        if i in names:
            continue
        for spec in FIELDS.get(category, ()):
            if spec.label.search(label) and not (spec.reject and spec.reject.search(label)):
                fields.setdefault(i, []).append(spec)
                # A device table states size and resolution in one 'Display' cell.
                if category not in _DEVICES:
                    break
    return names or [0], fields


def match_rows(rec: dict[str, Any], category: str, page: Page) -> list[RowMatch]:
    makers = [m for m in (rec.get("manufacturer"), rec.get("brand")) if isinstance(m, str)]
    wanted: set[str] = set()
    subject: set[str] = set()
    for name in [rec.get("name"), *(rec.get("aliases") or [])]:
        if isinstance(name, str):
            wanted |= name_keys(name, category, makers)
            subject |= subject_keys(name, category, makers)
    if category in _DEVICES:
        # A family article lists its models by code alone: 'MPC-206' for the
        # 'Casio Cassiopeia FIVA MPC-206' that cites it.
        tail = str(rec.get("name") or "").split()[-1:]
        wanted |= {normalize_name(w) for w in tail if len(w) >= 6 and _CODE_RE.match(w)}
    models = {
        normalize_name(m) for m in rec.get("model_numbers") or []
        if isinstance(m, str) and len(normalize_name(m)) >= 4
    }
    out: list[RowMatch] = []
    family = title_family(page.ref.title, makers)
    for t_idx, table in enumerate(page.tables):
        name_cols, field_cols = _columns(table, category)
        for row in table.rows:
            names = row_names([row[i] for i in name_cols if i < len(row)], family)
            named = True
            if table.infobox:
                named = bool(
                    any(subject & name_keys(name, category, makers) for name in names)
                    or models & {normalize_name(w) for w in re.split(r"[\s／/]+", row[0])}
                    or variant_of(str(rec.get("name") or ""), row[0], makers)
                )
                # The subject of an article is also named by the article's title.
                names.append(_PAREN_RE.sub(" ", page.ref.title.replace("_", " ")))
                # ... and by a model number in the infobox title ('W 리액션 SK-S100'),
                # where the article goes by a marketing name the record does not carry.
                if models & {normalize_name(w) for w in re.split(r"[\s／/]+", row[0])}:
                    names.append(str(rec.get("name")))
            if category in CODE_LISTS:
                names += [c for i in name_cols if i < len(row) for c in part_codes(row[i])]
            ours = subject if table.infobox else wanted
            if not any(ours & name_keys(name, category, makers) for name in names) and not (
                table.infobox and category in _DEVICES and any(
                    variant_of(str(rec.get("name") or ""), about, makers)
                    for about in (page.ref.title.replace("_", " "), row[0])
                )
            ):
                continue
            results: dict[str, tuple[str, str]] = {}
            for i, spec in ((i, spec) for i, specs in field_cols.items() for spec in specs):
                if i >= len(row) or _unknown(row[i]):
                    continue
                verdict = spec.compare(_field(rec, spec.name), row[i], table.labels[i])
                if spec.soft and verdict == CONFLICT:
                    continue
                # Agreement too loose to count (one of several stated values, or
                # the year alone) is still not a disagreement.
                if verdict == AGREE and (
                    (table.infobox and several_stated(spec.name, row[i]))
                    or (spec.name == "release_date"
                        and year_only(_field(rec, spec.name), row[i]))
                ):
                    verdict = _LOOSE
                # Two columns for one field (base and max frequency): one agreeing
                # column is enough, a conflict stands only if none agrees, even loosely.
                held = results.get(spec.name, ("", ""))[0]
                if verdict != NA and held != AGREE and not (
                    held == _LOOSE and verdict == CONFLICT
                ):
                    results[spec.name] = (verdict, row[i])
            section = rec.get(SECTION_FIELD.get(category, ""))
            if isinstance(section, str) and normalize_name(section) in {
                normalize_name(h) for h in table.headings
            }:
                results[SECTION_FIELD[category]] = (AGREE, section)
            out.append(RowMatch(
                t_idx, table.headings,
                tuple(sorted(f for f, (v, _c) in results.items() if v == AGREE)),
                tuple(sorted(
                    (f, str(_field(rec, f)), cell)
                    for f, (v, cell) in results.items() if v == CONFLICT
                )),
                named,
            ))
    return out


def check_record(rec: dict[str, Any], category: str, page: Page) -> Decision:
    if category == STANDARD:
        from . import standards  # its own field lists and readers, same bar

        return standards.check_record(rec, page)
    rows = match_rows(rec, category, page)
    if not rows:
        return Decision(NOTFOUND)
    # An article about several models has an infobox for each, and its title
    # fits them all. Where one of them names the record, that is the one.
    if any(r.named and page.tables[r.table].infobox for r in rows):
        rows = [r for r in rows if r.named]
    return decide_rows(rows, weak_fields(category))


def decide_rows(rows: list[RowMatch], weak: frozenset[str] = frozenset()) -> Decision:
    """The verdict over every row that names the record: a clean row with
    :data:`MIN_AGREEMENTS` counted fields confirms; conflicts on every row
    contradict; anything else is insufficient."""
    clean = [r for r in rows if not r.conflicts]

    def strength(row: RowMatch) -> int:
        return len(set(row.agreements) - weak)

    best = max(clean, key=strength, default=None)
    if best is not None and strength(best) >= MIN_AGREEMENTS:
        return Decision(CONFIRM, len(rows), best.agreements, (), best.headings)
    if best is None:
        # Every row with this name disagrees with the record somewhere.
        worst = min(rows, key=lambda r: (len(r.conflicts), -len(r.agreements)))
        return Decision(CONTRADICT, len(rows), worst.agreements, worst.conflicts, worst.headings)
    return Decision(INSUFFICIENT, len(rows), best.agreements, (), best.headings)


# --- fetching --------------------------------------------------------------------


def fetch_page(ref: PageRef, *, timeout: float = 30.0) -> Page | None:
    """Rendered HTML and revision id of an article; ``None`` when unreadable."""
    params = {
        "action": "parse", "format": "json", "formatversion": "2",
        "prop": "text|revid", "maxlag": "5",
    }
    if ref.oldid:
        params["oldid"] = str(ref.oldid)
    else:
        params.update(page=ref.title, redirects="1")
    request = Request(
        f"{API.format(lang=ref.lang)}?{urlencode(params)}", headers={"User-Agent": USER_AGENT}
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.load(response)
        parsed = payload["parse"]
        return Page(ref, int(parsed["revid"]), tuple(tables_from_html(parsed["text"])))
    except (OSError, ValueError, KeyError, TypeError):
        return None


class PageStore:
    """Fetches each cited article once per run, politely spaced.

    With ``cache_dir`` the parsed tables of an article are also kept on disk,
    so a later run reads them again without a request while the copy is
    younger than ``max_age`` seconds. A pinned revision never goes stale."""

    def __init__(
        self, fetch: Callable[[PageRef], Page | None] = fetch_page, *,
        min_interval: float = 1.5, sleep: Callable[[float], None] = time.sleep,
        cache_dir: Path | None = None, max_age: float = 7 * 86400.0,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._fetch, self._interval, self._sleep = fetch, min_interval, sleep
        self._dir, self._max_age, self._clock = cache_dir, max_age, clock
        self._pages: dict[str, Page | None] = {}
        self.requests = 0
        self.from_disk = 0

    def _file(self, ref: PageRef) -> Path | None:
        if self._dir is None:
            return None
        return self._dir / (hashlib.sha256(ref.key.encode()).hexdigest()[:24] + ".json")

    def _read(self, ref: PageRef) -> Page | None:
        path = self._file(ref)
        try:
            if path is None or not path.is_file():
                return None
            if not ref.oldid and self._clock() - path.stat().st_mtime > self._max_age:
                return None
            saved = json.loads(path.read_text(encoding="utf-8"))
            if saved["key"] != ref.key:
                return None
            tables = tuple(
                Table(
                    tuple(t["headings"]), tuple(t["labels"]),
                    tuple(tuple(row) for row in t["rows"]), bool(t["infobox"]),
                )
                for t in saved["tables"]
            )
            return Page(ref, int(saved["revid"]), tables)
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def _write(self, ref: PageRef, page: Page) -> None:
        path = self._file(ref)
        if path is None:
            return
        body = {"key": ref.key, "revid": page.revid, "tables": [asdict(t) for t in page.tables]}
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass  # the copy is a convenience; the run goes on without it

    def get(self, ref: PageRef) -> Page | None:
        if ref.key not in self._pages:
            page = self._read(ref)
            if page is not None:
                self.from_disk += 1
            else:
                if self.requests:
                    self._sleep(self._interval)
                self.requests += 1
                page = self._fetch(ref)
                if page is not None:
                    self._write(ref, page)
            self._pages[ref.key] = page
        return self._pages[ref.key]


def check(
    rec: dict[str, Any], category: str, store: PageStore
) -> tuple[Decision, Page | None]:
    """Check a record against every English Wikipedia article it cites."""
    refs = [r for r in (page_ref(u) for u in rec.get("source_urls") or []) if r]
    if not refs:
        return Decision(NOPAGE), None
    best: tuple[Decision, Page | None] | None = None
    rank = {CONFIRM: 4, CONTRADICT: 3, INSUFFICIENT: 2, NOTFOUND: 1}
    for ref in dict.fromkeys(refs):
        page = store.get(ref)
        if page is None:
            continue
        decision = check_record(rec, category, page)
        if best is None or rank[decision.decision] > rank[best[0].decision]:
            best = (decision, page)
    # An unreadable article is not a verdict: nothing is cached for it.
    return best if best is not None else (Decision(NOPAGE), None)
