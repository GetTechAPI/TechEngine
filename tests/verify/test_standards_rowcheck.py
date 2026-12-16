"""Row check for ``standard`` records: one field list per kind, the same bar."""

from __future__ import annotations

import json
from typing import Any

from app.verify import promote, rowcheck, standards
from app.verify.rowcheck import CONFIRM, CONTRADICT, INSUFFICIENT, NOTFOUND, Page, PageRef, Table

URL = "https://en.wikipedia.org/w/index.php?title={}&oldid=100"


def rec(kind: str, name: str, aliases: list[str] | None = None, **specs: Any) -> dict[str, Any]:
    return {
        "slug": "x", "name": name, "kind": kind, "aliases": aliases or [], "specs": specs,
        "verified": False, "source_urls": [URL.format("Article")],
    }


def page(*tables: Table) -> Page:
    return Page(PageRef("Article", 100), 100, tables)


def table(labels: list[str], *rows: list[str], headings: tuple[str, ...] = ()) -> Table:
    return Table(headings, tuple(labels), tuple(tuple(r) for r in rows))


def html_page(html: str) -> Page:
    return Page(PageRef("Article", 100), 100, tuple(rowcheck.tables_from_html(html)))


# --- motherboard_form_factor -------------------------------------------------------------

BOARDS = table(
    ["Form factor", "Originated", "Date", "Max. size width × depth", "Notes"],
    ["ATX", "Intel", "1995", "305 × 244 mm (12 × 9.6 in)", "Most popular."],
    ["AT (Advanced Technology)", "IBM", "1984", "305 × 279–330 mm (12 × 11–13 in)", ""],
    ["Mini-ATX", "Intel", "1995 or 1996", "284 × 208 mm (11.2 × 8.2 in)", ""],
    ["Mini-ATX", "AOpen", "2005", "150 × 150 mm (5.9 × 5.9 in)", ""],
    ["Neo-ITX", "VIA", "2012", "170 × 85 × 35 mm (6.69 × 3.33 × 1.38 in)", ""],
    ["LPX", "Western Digital", "?", "229 × 279–330 mm (9 × 11–13 in)", ""],
    ["microATX", "Intel", "1996", "244 × 244 mm (9.6 × 9.6 in)", ""],
)
BOARD_SIZES = table(
    ["Form factor", "Originated", "Date", "Max. size width × depth", "Slots", "Notes"],
    ["microATX", "Intel", "1997", "9.6 × 9.6 in (244 × 244 mm)", "4", ""],
)
MB = "motherboard_form_factor"


def test_board_confirms_on_size_year_and_originator() -> None:
    record = rec(MB, "ATX", width_mm=305, depth_mm=244, year=1995, originator="Intel")
    decision = standards.check_record(record, page(BOARDS))
    assert decision.decision == CONFIRM
    assert decision.agreements == ("dimensions", "originator", "year")


def test_board_width_and_depth_are_one_field() -> None:
    # Size alone is one counted field, whatever it holds.
    record = rec(MB, "ATX", width_mm=305, depth_mm=244)
    assert standards.check_record(record, page(BOARDS)).decision == INSUFFICIENT


def test_board_size_conflict_and_range() -> None:
    wrong = rec(MB, "ATX", width_mm=305, depth_mm=250, year=1995, originator="Intel")
    decision = standards.check_record(wrong, page(BOARDS))
    assert decision.decision == CONTRADICT
    assert decision.conflicts[0][0] == "dimensions"
    # '279–330' covers any depth inside it.
    at = rec(MB, "AT (Advanced Technology)", width_mm=305, depth_mm=300, year=1984,
             originator="IBM")
    assert standards.check_record(at, page(BOARDS)).decision == CONFIRM
    # A third figure is the height: 'Neo-ITX' is 170 wide and 85 deep.
    neo = rec(MB, "Neo-ITX", width_mm=170, depth_mm=85, year=2012, originator="VIA")
    assert standards.check_record(neo, page(BOARDS)).decision == CONFIRM


def test_board_two_years_are_not_counted() -> None:
    mini = rec(MB, "Mini-ATX", width_mm=284, depth_mm=208, year=1995, originator="Intel")
    decision = standards.check_record(mini, page(BOARDS))
    assert decision.decision == CONFIRM
    assert decision.agreements == ("dimensions", "originator")  # not 'year'
    # The AOpen board of the same name confirms on its own row.
    aopen = rec(MB, "Mini-ATX", width_mm=150, depth_mm=150, year=2005, originator="AOpen")
    assert standards.check_record(aopen, page(BOARDS)).agreements == (
        "dimensions", "originator", "year")


def test_board_originator_alone_is_insufficient() -> None:
    lpx = rec(MB, "LPX", originator="Western Digital")
    assert standards.check_record(lpx, page(BOARDS)).decision == INSUFFICIENT


def test_board_a_clean_table_wins_over_a_conflicting_one() -> None:
    micro = rec(MB, "microATX", width_mm=244, depth_mm=244, year=1996, originator="Intel")
    decision = standards.check_record(micro, page(BOARDS, BOARD_SIZES))
    assert (decision.decision, decision.rows_matched) == (CONFIRM, 2)


def test_board_not_found() -> None:
    record = rec(MB, "WTX", width_mm=356, depth_mm=425, year=1998, originator="Intel")
    assert standards.check_record(record, page(BOARDS)).decision == NOTFOUND


# --- psu_form_factor -------------------------------------------------------------

PSUS = table(
    ["PSU standard", "Width (mm)", "Height (mm)", "Depth (mm)", "Volume (l)"],
    ["ATX12V / BTX", "150", "86", "140", "1.806"],
    ["LPX / PS/2", "150", "86", "140", "1.806"],
    ["SFX12V", "125", "63.5", "100", "0.793"],
    ["CFX12V", "101.6+48.4", "86", "0 96", "0.838+0.399"],
)
PSU = "psu_form_factor"


def test_psu_dimensions_are_one_field() -> None:
    sfx = rec(PSU, "SFX12V", width_mm=125, height_mm=63.5, depth_mm=100)
    decision = standards.check_record(sfx, page(PSUS))
    assert (decision.decision, decision.agreements) == (INSUFFICIENT, ("dimensions",))
    lpx = rec(PSU, "LPX / PS/2", width_mm=150, height_mm=86, depth_mm=140)
    assert standards.check_record(lpx, page(PSUS)).agreements == ("dimensions",)
    # A sort key in front of a cell ('0 96') does not hide the value.
    cfx = rec(PSU, "CFX12V", height_mm=86, depth_mm=96)
    assert standards.check_record(cfx, page(PSUS)).agreements == ("dimensions",)


def test_psu_one_wrong_dimension_is_a_conflict() -> None:
    sfx = rec(PSU, "SFX12V", width_mm=125, height_mm=63.5, depth_mm=130)
    decision = standards.check_record(sfx, page(PSUS))
    assert decision.decision == CONTRADICT
    assert decision.conflicts == (("dimensions", "depth_mm=130", "100"),)


# --- pcie_generation -------------------------------------------------------------------

PCIE_HTML = """
<table class="wikitable">
<tr><th rowspan="2">Version</th><th rowspan="2">Year</th><th rowspan="2" colspan="2">Line code</th>
<th rowspan="2">Transfer rate (per lane)</th><th colspan="3">Throughput (GB/s)</th></tr>
<tr><th>x1</th><th>x4</th><th>x16</th></tr>
<tr><td>3.0</td><td>2010</td><td>NRZ</td><td>128b/130b</td><td>8 GT/s</td>
<td>0.985</td><td>3.938</td><td>15.754</td></tr>
<tr><td>6.0</td><td>2022</td><td>PAM-4 FEC</td><td>1b/1b 242B/256B FLIT</td><td>64 GT/s</td>
<td>7.563</td><td>30.25</td><td>121</td></tr>
</table>
"""
PCIE = "pcie_generation"


def test_pcie_row_is_named_by_version_and_line_code_spans_two_cells() -> None:
    record = rec(PCIE, "PCI Express 3.0", version="3.0", year=2010, line_code="NRZ 128b/130b",
                 transfer_rate_gt_s=8, throughput_x1_gb_s=0.985, throughput_x16_gb_s=15.754)
    decision = standards.check_record(record, html_page(PCIE_HTML))
    assert decision.decision == CONFIRM
    assert decision.agreements == (
        "line_code", "throughput_x16_gb_s", "throughput_x1_gb_s", "transfer_rate_gt_s", "year")
    six = rec(PCIE, "PCI Express 6.0", version="6.0", year=2022,
              line_code="PAM-4 FEC 1b/1b 242B/256B FLIT", throughput_x16_gb_s=121)
    assert standards.check_record(six, html_page(PCIE_HTML)).decision == CONFIRM


def test_pcie_conflicts() -> None:
    record = rec(PCIE, "PCI Express 3.0", version="3.0", year=2010, line_code="NRZ 8b/10b",
                 throughput_x1_gb_s=1.0)
    decision = standards.check_record(record, html_page(PCIE_HTML))
    assert decision.decision == CONTRADICT
    assert {c[0] for c in decision.conflicts} == {"line_code", "throughput_x1_gb_s"}


def test_merge_repeated_columns() -> None:
    merged = standards.merge_repeated_columns(
        table(["Version", "Line code", "Line code", "Year"], ["1.0", "NRZ", "8b/10b", "2003"]))
    assert merged.labels == ("Version", "Line code", "Year")
    assert merged.rows == (("1.0", "NRZ 8b/10b", "2003"),)


# --- memory_speed_grade ------------------------------------------------------------------

DDR3 = table(
    ["Name / Standard", "Name / Type", "Name / Module", "Chip / Clock rate ( MHz )",
     "Bus / Clock rate (MHz)", "Bus / Transfer rate (MT/s)", "Bus / Bandwidth ( MB/s )",
     "Timings / CL-T RCD -T RP", "Timings / CAS latency (ns)"],
    ["DDR3-1600", "G*", "PC3-12800", "200", "800", "1600", "12800", "8-8-8", "10"],
    ["DDR3-1600", "H", "PC3-12800", "200", "800", "1600", "12800", "9-9-9", "11.25"],
)
DDR4 = table(
    ["Standard name", "Memory clock (MHz)", "I/O bus clock (MHz)", "Data rate ( MT/s )",
     "Module name", "Peak trans- fer rate (GB/s)", "Timings CL-tRCD-tRP", "CAS latency (ns)"],
    ["DDR4-2400P* DDR4-2400R", "300", "1200", "2400", "PC4-19200", "19.2",
     "15-15-15 16-16-16", "12.5 13.32"],
    ["DDR4-2666T DDR4-2666U", "333", "1333", "2667", "PC4-21300", "21.3",
     "17-17-17 18-18-18", "12.75 13.50"],
)
DIMM = table(
    ["Chip", "Module", "Memory clock ( MHz )", "I/O bus clock ( MHz )",
     "Transfer rate ( MT/s )", "Voltage ( V )"],
    ["DDR5-6000", "PC5-48000", "3000", "3000", "6000", "1.1"],
)
MEM = "memory_speed_grade"


def test_memory_grade_listed_per_bin() -> None:
    record = rec(MEM, "DDR3-1600", generation="DDR3", module_name="PC3-12800",
                 data_rate_mt_s=1600, memory_clock_mhz=200, peak_transfer_mb_s=12800,
                 timings=["8-8-8", "9-9-9", "10-10-10"])
    decision = standards.check_record(record, page(DDR3))
    assert (decision.decision, decision.rows_matched) == (CONFIRM, 2)
    assert decision.agreements == (
        "data_rate_mt_s", "memory_clock_mhz", "peak_transfer_mb_s", "timings")
    # A timing the record leaves out is a conflict on that row.
    short = {**record, "specs": {**record["specs"], "timings": ["9-9-9"]}}
    assert standards.check_record(short, page(DDR3)).decision == CONFIRM  # the 'H' row
    none = {**record, "specs": {**record["specs"], "timings": ["7-7-7"]}}
    assert standards.check_record(none, page(DDR3)).decision == CONTRADICT


def test_memory_grade_named_by_its_bins_or_module() -> None:
    record = rec(MEM, "DDR4-2666", generation="DDR4", module_name="PC4-21300",
                 data_rate_mt_s=2666, memory_clock_mhz=333, peak_transfer_mb_s=21300,
                 timings=["17-17-17", "18-18-18"])
    decision = standards.check_record(record, page(DDR4))
    assert decision.decision == CONFIRM  # 2666 is the table's 2667, within 1%
    # Without a module name the bins name the row ('DDR4-2666T DDR4-2666U').
    bare = {**record, "specs": {k: v for k, v in record["specs"].items() if k != "module_name"}}
    assert standards.check_record(bare, page(DDR4)).decision == CONFIRM
    assert standards._cell_names("DDR4-2400P* DDR4-2400R", MEM) >= {"ddr42400"}
    # A cell of mixed grades names none of them.
    assert "ddr42400" not in standards._cell_names("DDR4-2400P DDR4-2666T", MEM)


def test_memory_peak_rate_in_gb_s_and_bus_clock_not_read() -> None:
    record = rec(MEM, "DDR4-2400", module_name="PC4-19200", memory_clock_mhz=1200,
                 peak_transfer_mb_s=19200)
    decision = standards.check_record(record, page(DDR4))
    # 1200 is the I/O bus clock, not the memory clock.
    assert decision.decision == CONTRADICT
    assert decision.conflicts[0][0] == "memory_clock_mhz"


def test_ddr5_in_the_dimm_table() -> None:
    record = rec(MEM, "DDR5-6000", generation="DDR5", module_name="PC5-48000",
                 data_rate_mt_s=6000, memory_clock_mhz=3000)
    decision = standards.check_record(record, page(DIMM))
    assert (decision.decision, decision.agreements) == (
        CONFIRM, ("data_rate_mt_s", "memory_clock_mhz"))


# --- m2_key -------------------------------------------------------------------------

M2 = table(
    ["Key ID", "Notched pins", "Provided interfaces", "Dimensions", "Uses"],
    ["A (Socket 1)", "8–15", "2 × PCIe ×1, USB 2.0, I C and DP ×4", "2230", "Wi-Fi"],
    ["B (Socket 2)", "12–19", "SATA , PCIe ×2, USB 2.0 and 3.0, I C and SMBus", "2280", "SSD"],
    ["C", "16–23", "Reserved for future use", "Reserved for future use", ""],
    ["M (Socket 3)", "59–66", "SATA, PCIe ×4, and SMBus", "2280", "SSD"],
    ["B+M (Socket 2)", "12–19 and 59–66", "SATA, PCIe ×2, and SMBus", "2280", "SSD"],
)
M2K = "m2_key"


def test_m2_key_named_by_its_letter() -> None:
    b = rec(M2K, "M.2 key B", ["Socket 2"], key_id="B", notched_pins="12–19",
            interfaces=["SATA", "PCIe ×2", "USB 2.0 and 3.0", "I2C and SMBus"])
    decision = standards.check_record(b, page(M2))
    # 'Socket 2' also names the B+M row; the key letter decides first.
    assert (decision.decision, decision.rows_matched) == (CONFIRM, 1)
    assert decision.agreements == ("interfaces", "notched_pins")
    bm = rec(M2K, "M.2 key B+M", ["Socket 2"], key_id="B+M", notched_pins="12–19 and 59–66",
             interfaces=["SATA", "PCIe ×2", "SMBus"])
    assert standards.check_record(bm, page(M2)).decision == CONFIRM
    a = rec(M2K, "M.2 key A", ["Socket 1"], key_id="A", notched_pins="8–15",
            interfaces=["2 × PCIe ×1", "USB 2.0", "I2C and DP ×4"])
    assert standards.check_record(a, page(M2)).decision == CONFIRM


def test_m2_interfaces_must_be_the_same_list() -> None:
    # B+M's interfaces are a part of B's: not the same list.
    wrong = rec(M2K, "M.2 key B", key_id="B", notched_pins="12–19",
                interfaces=["SATA", "PCIe ×2", "SMBus"])
    decision = standards.check_record(wrong, page(M2))
    assert decision.decision == CONTRADICT
    assert decision.conflicts[0][0] == "interfaces"


def test_m2_reserved_key_has_one_field() -> None:
    c = rec(M2K, "M.2 key C", key_id="C", notched_pins="16–23")
    decision = standards.check_record(c, page(M2))
    assert (decision.decision, decision.agreements) == (INSUFFICIENT, ("notched_pins",))


def test_alias_names_a_row_only_when_nothing_stronger_does() -> None:
    # Without a key letter, the name 'M.2 key B' names no row and 'Socket 2'
    # names two: B's row agrees, B+M's conflicts, so B's confirms.
    b = rec(M2K, "M.2 key B", ["Socket 2"], notched_pins="12–19",
            interfaces=["SATA", "PCIe ×2", "USB 2.0 and 3.0", "I2C and SMBus"])
    decision = standards.check_record(b, page(M2))
    assert (decision.decision, decision.rows_matched) == (CONFIRM, 2)


# --- psu_efficiency ---------------------------------------------------------------------

EFF_115 = table(
    ["80 PLUS Certification / % of Rated Load", "115V Internal Non-Redundant / 10%",
     "115V Internal Non-Redundant / 20%", "115V Internal Non-Redundant / 50%",
     "115V Internal Non-Redundant / 100%", "115V Industrial / 25%", "115V Industrial / 50%"],
    ["80 Plus", "N.D.", "80%", "80%", "80% PFC ≥ 0.90", "N.D.", "N.D."],
    ["80 Plus Gold", "N.D.", "87%", "90% PFC ≥ 0.90", "87%", "87% PFC ≥ 0.90", "90%"],
)
EFF_230 = table(
    ["80 PLUS Certification", "230V Internal Redundant / 5%", "230V Internal Redundant / 10%",
     "230V Internal Redundant / 20%", "230V Internal Redundant / 50%",
     "230V Internal Redundant / 100%"],
    ["80 Plus Ruby", "90% PFC ≥ 0.90", "91% PFC ≥ 0.90", "95% PFC ≥ 0.96",
     "96.5% PFC ≥ 0.96", "92% PFC ≥ 0.96"],
)
EFF = "psu_efficiency"


def test_efficiency_each_figure_is_a_field() -> None:
    gold = rec(EFF, "80 Plus Gold (115 V internal non-redundant)", level="Gold",
               voltage="115V Internal Non-Redundant",
               efficiency_pct={"20": 87, "50": 90, "100": 87},
               power_factor="≥ 0.90 at 50% load")
    decision = standards.check_record(gold, page(EFF_115, EFF_230))
    assert decision.decision == CONFIRM
    assert decision.agreements == (
        "efficiency_pct.100", "efficiency_pct.20", "efficiency_pct.50", "power_factor")
    # The base level is named '80 Plus' on its own.
    base = rec(EFF, "80 Plus (115 V internal non-redundant)", level="80 Plus",
               voltage="115V Internal Non-Redundant",
               efficiency_pct={"20": 80, "50": 80, "100": 80},
               power_factor="≥ 0.90 at 100% load")
    assert standards.check_record(base, page(EFF_115)).decision == CONFIRM


def test_efficiency_columns_are_chosen_by_voltage() -> None:
    industrial = rec(EFF, "80 Plus Gold (115 V industrial)", level="Gold",
                     voltage="115V Industrial", efficiency_pct={"25": 87, "50": 90},
                     power_factor="≥ 0.90 at 25% load")
    assert standards.check_record(industrial, page(EFF_115)).agreements == (
        "efficiency_pct.25", "efficiency_pct.50", "power_factor")


def test_efficiency_conflicts() -> None:
    gold = rec(EFF, "80 Plus Gold", level="Gold", voltage="115V Internal Non-Redundant",
               efficiency_pct={"20": 88, "50": 90, "100": 87},
               power_factor="≥ 0.95 at 50% load")
    decision = standards.check_record(gold, page(EFF_115))
    assert decision.decision == CONTRADICT
    assert {c[0] for c in decision.conflicts} == {"efficiency_pct.20", "power_factor"}
    # A power factor the article puts at another load is a conflict too.
    moved = {**gold, "specs": {**gold["specs"], "efficiency_pct": {"50": 90, "100": 87},
                               "power_factor": "≥ 0.90 at 100% load"}}
    assert standards.check_record(moved, page(EFF_115)).conflicts[0][0] == "power_factor"


def test_efficiency_not_defined_and_several_power_factors() -> None:
    # 'N.D.' says nothing; one figure alone is not enough.
    gold = rec(EFF, "80 Plus Gold", level="Gold", voltage="115V Internal Non-Redundant",
               efficiency_pct={"10": 80, "20": 87})
    decision = standards.check_record(gold, page(EFF_115))
    assert (decision.decision, decision.agreements) == (INSUFFICIENT, ("efficiency_pct.20",))
    ruby = rec(EFF, "80 Plus Ruby (230 V internal redundant)", level="Ruby",
               voltage="230V Internal Redundant",
               efficiency_pct={"5": 90, "10": 91, "20": 95, "50": 96.5, "100": 92},
               power_factor="≥ 0.90 at 5%, 10% load; ≥ 0.96 at 20%, 50%, 100% load")
    assert "power_factor" in standards.check_record(ruby, page(EFF_230)).agreements
    assert standards.power_factor_clauses("≥ 0.90 at 5%, 10% load; ≥ 0.96 at 20% load") == [
        (0.90, 5), (0.90, 10), (0.96, 20)]


def test_efficiency_level_or_voltage_not_found() -> None:
    ruby = rec(EFF, "80 Plus Ruby", level="Ruby", voltage="480V Internal Redundant",
               efficiency_pct={"20": 95})
    assert standards.check_record(ruby, page(EFF_115, EFF_230)).decision == NOTFOUND
    diamond = rec(EFF, "80 Plus Diamond", level="Diamond", voltage="115V Industrial",
                  efficiency_pct={"25": 95})
    assert standards.check_record(diamond, page(EFF_115)).decision == NOTFOUND


# --- through the row check and promotion ------------------------------------------------


def test_names_and_designations_are_never_counted() -> None:
    for kind in standards.FIELDS:
        names = {f.name for f in standards.FIELDS[kind]} | {
            k for f in standards.FIELDS[kind] for k in f.keys}
        assert not names & {"name", *standards.DESIGNATIONS}, kind
    assert "standard" in rowcheck.CHECKED
    assert standards.counted_fields(PSU) == ["dimensions"]


def test_infoboxes_are_not_read() -> None:
    box = Table((), ("Name", "Year", "Width (mm)"), (("ATX", "1995", "305"),), infobox=True)
    record = rec(MB, "ATX", width_mm=305, year=1995)
    assert standards.check_record(record, page(box)).decision == NOTFOUND


def test_row_check_dispatches_standards_without_network() -> None:
    record = rec(MB, "ATX", width_mm=305, depth_mm=244, year=1995, originator="Intel")
    record["source_urls"] = [URL.format("Motherboard_form_factor")]
    fetched: list[PageRef] = []

    def fetch(ref: PageRef) -> Page:
        fetched.append(ref)
        return Page(ref, 100, (BOARDS,))

    store = rowcheck.PageStore(fetch, min_interval=0, sleep=lambda _s: None)
    decision, pg = rowcheck.check(record, "standard", store)
    assert decision.decision == CONFIRM
    assert pg is not None and pg.revid == 100
    assert fetched == [PageRef("Motherboard_form_factor", 100)]


def test_a_confirmed_standard_goes_through_the_existing_promotion() -> None:
    decision = promote.decide(
        band="yellow", source_urls=[URL.format("ATX")], url_cache={},
        crossref_decision=None, rowcheck_decision=CONFIRM,
    )
    assert decision == promote.PromotionDecision(True, "row-confirm")
    blocked = promote.decide(
        band="green", source_urls=[], url_cache={}, crossref_decision=None,
        rowcheck_decision=CONTRADICT,
    )
    assert blocked.promote is False
    raw = json.dumps(rec(MB, "ATX", year=1995), indent=2, ensure_ascii=False) + "\n"
    flipped = promote.flip_verified_text(raw)
    assert flipped is not None and json.loads(flipped)["verified"] is True
