# -*- coding: utf-8 -*-
"""Összegző táblázatok: Result Summary és Complete Test Results."""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product
from typing import Dict, Iterable, List, Optional, Sequence

from . import analysis, paramparse
from .model import fmt_num, fmt_signed
from .table_model import (FAIL_COLOR, MISSING_COLOR, PASS_COLOR, TBD_COLOR,
                          Cell, Table, cell, line, text_cell)

SUMMARY_PRESETS = {
    "Worst-case Summary": {"rows": ["HW config"], "cols": ["Band"], "cell_type": "text"},
    "AN-stílus (mód+oldal × port)": {
        "rows": ["DUT mode", "Test config"], "cols": ["Port"], "cell_type": "text"},
    "Sáv+port × mód": {"rows": ["Port", "Band"], "cols": ["DUT mode"], "cell_type": "text"},
    "Sáv × mód": {"rows": ["Band"], "cols": ["DUT mode"], "cell_type": "text"},
    "Sáv × HW config": {"rows": ["Band"], "cols": ["HW config"], "cell_type": "text"},
    "Csak worst-case": {"rows": [], "cols": [], "cell_type": "text"},
}


@dataclass
class SummaryOpts:
    rows: List[str] = field(default_factory=lambda: ["HW config"])
    cols: List[str] = field(default_factory=lambda: ["Band"])
    cell_type: str = "text"          # text / number / detector
    passonly: bool = False
    head_refs: str = "none"          # none / fail / pass / both
    show_ref: bool = True
    test: str = ""                   # üres = minden teszt külön táblában
    title: str = ""


@dataclass
class CompleteOpts:
    groups: List[str] = field(default_factory=list)
    comment_mode: str = "auto"       # auto/worst/band/band_det/deviation/none
    numeric: bool = False
    show_ref: bool = True
    chapter_column: bool = True
    show_range: bool = True
    show_n: bool = True
    show_worst: bool = True
    bold_worst: bool = True
    no_comment_pass: bool = False
    flag_consistency: bool = True
    only_fail: bool = False
    refs_fail_only: bool = False
    include_immunity: bool = True


# ---------------------------------------------------------------------------
# Közös segédek
# ---------------------------------------------------------------------------

def _dim_value(m, dim):
    # type: (object, str) -> str
    if dim == "Test":
        return m.test_name
    if dim == "Chapter":
        return m.chapter_no or m.chapter_title or ""
    return analysis.field_value(m, dim)


def _values_for_dim(measurements, dim):
    # type: (Iterable[object], str) -> List[str]
    if dim == "Band":
        values = set()
        for m in measurements:
            for band in m.bands:
                values.add(band.name)
        return sorted(values)
    return analysis.collect_values(measurements, dim)


def _combos(dimensions, measurements):
    # type: (Sequence[str], Iterable[object]) -> List[tuple]
    measurements = list(measurements)
    if not dimensions:
        return [()]
    value_lists = [_values_for_dim(measurements, dim) for dim in dimensions]
    if any(not values for values in value_lists):
        return []
    return [tuple(combo) for combo in product(*value_lists)]


def _measurement_matches(m, dimensions, combo):
    # type: (object, Sequence[str], tuple) -> bool
    for dim, value in zip(dimensions, combo):
        if dim == "Band":
            if value not in [b.name for b in m.bands]:
                return False
        elif value not in analysis.values_of(m, dim):
            return False
    return True


def _records(measurements, dimensions, combo):
    # type: (Iterable[object], Sequence[str], tuple) -> List[dict]
    bands_wanted = set(value for dim, value in zip(dimensions, combo) if dim == "Band")
    out = []
    for m in measurements:
        if not _measurement_matches(m, dimensions, combo):
            continue
        for band in m.bands:
            if bands_wanted and band.name not in bands_wanted:
                continue
            for det, dev in band.per_detector.items():
                out.append({"measurement": m, "band": band, "det": det, "dev": dev})
    return out


def _range_text(measurements):
    # type: (Iterable[object]) -> str
    values = []
    for m in measurements:
        value = m.params.get("Frequency range", "")
        if value and value not in values:
            values.append(value)
    return ", ".join(values[:3])


def immunity_label(item):
    # type: (object) -> str
    """Immunitás megjegyzés: csak konfiguráció és moduláció."""
    parts = []
    if getattr(item, "config", ""):
        parts.append(item.config)
    if getattr(item, "modulation", ""):
        parts.append(item.modulation)
    return " / ".join(parts)


def _immunity_ranges(chapter):
    # type: (object) -> List[str]
    found = []
    texts = [chapter.title]
    for item in chapter.items:
        texts.append(item.title)
        texts.append(item.text or "")
    for text in texts:
        for match in paramparse._FREQ_RE.finditer(text or ""):
            _lo, _hi, disp = paramparse.parse_freq_range(match.group(0))
            if disp and disp not in found:
                found.append(disp)
    return found


# ---------------------------------------------------------------------------
# Result Summary
# ---------------------------------------------------------------------------

def build_summary(measurements, opts=None):
    # type: (Iterable[object], Optional[SummaryOpts]) -> List[Table]
    opts = opts or SummaryOpts()
    measurements = list(measurements)
    if opts.test and opts.test not in ("All test", "Minden teszt"):
        tests = [opts.test]
    else:
        tests = sorted(set(m.test_name for m in measurements))
    tables = []
    for test in tests:
        subset = [m for m in measurements if m.test_name == test]
        if not subset and opts.test:
            subset = []
        if not subset:
            continue
        table = _summary_table(subset, test, opts)
        tables.append(table)
    return tables


def _summary_table(measurements, test, opts):
    # type: (List[object], str, SummaryOpts) -> Table
    row_dims = list(opts.rows)
    col_dims = list(opts.cols)
    row_combos = _combos(row_dims, measurements)
    empty_rows = bool(row_dims and not row_combos)
    if not row_combos:
        row_combos = [()]
    col_combos = _combos(col_dims, measurements)
    empty_cols = bool(col_dims and not col_combos)
    if not col_combos:
        col_combos = [()]
    level_count = max(1, len(col_dims))
    header_rows = []
    for level in range(level_count):
        row = []
        if level == 0:
            if row_dims:
                for dim in row_dims:
                    row.append(cell(dim, bold=True, rowspan=level_count))
            else:
                row.append(cell("Csoport", bold=True, rowspan=level_count))
        if col_dims:
            if empty_cols:
                row.append(cell("No result", bold=True))
            else:
                groups = []
                for combo in col_combos:
                    prefix = combo[:level + 1]
                    if groups and groups[-1][0] == prefix:
                        groups[-1][1] += 1
                    else:
                        groups.append([prefix, 1])
                for prefix, span in groups:
                    row.append(cell(prefix[-1], bold=True, colspan=span))
        else:
            row.append(cell("Worst-case", bold=True))
        header_rows.append(row)

    body_rows = []
    expected_dets = set()
    for m in measurements:
        for band in m.bands:
            expected_dets.update(band.per_detector.keys())
    expected_dets = sorted(expected_dets)
    for row_combo in row_combos:
        row = []
        if row_dims:
            if row_combo:
                for value in row_combo:
                    row.append(cell(value))
            else:
                row.append(cell("Összes"))
        else:
            row.append(cell("Összes"))
        if empty_cols:
            row.append(cell("No result", MISSING_COLOR))
        else:
            for col_combo in col_combos:
                dims = row_dims + col_dims
                combo = tuple(row_combo) + tuple(col_combo)
                records = _records(measurements, dims, combo)
                row.append(_summary_cell(records, opts, expected_dets))
        body_rows.append(row)

    title = opts.title or ("Result Summary \u2013 %s" % test)
    return Table(header_rows=header_rows, body_rows=body_rows, title=title,
                 meta={"test": test})


def _summary_cell(records, opts, expected_dets=None):
    # type: (List[dict], SummaryOpts, Optional[Sequence[str]]) -> Cell
    expected_dets = list(expected_dets or [])
    if not records:
        return cell("No result", MISSING_COLOR)
    worst = max(records, key=lambda r: r["dev"])
    m = worst["measurement"]
    ref = m.heading_no if opts.show_ref else ""
    anchor = m.anchor
    failed = worst["dev"] > 1e-9
    head_ref = ""
    if opts.head_refs == "both" or (opts.head_refs == "fail" and failed) or \
            (opts.head_refs == "pass" and not failed):
        head_ref = ref
    if opts.cell_type == "number":
        by_band = {}
        for record in records:
            name = record["band"].name
            by_band[name] = max(record["dev"], by_band.get(name, record["dev"]))
        lines = []
        for name in sorted(by_band):
            value = by_band[name]
            color = FAIL_COLOR if value > 1e-9 else PASS_COLOR
            text = fmt_signed(value) if len(by_band) > 1 else fmt_signed(value)
            if len(by_band) > 1:
                text = "%s: %s" % (name, text)
            lines.append(line(text, color, False, ref, anchor))
        number = list(by_band.values())[0] if len(by_band) == 1 else None
        return Cell(lines=lines, number=number)
    if opts.cell_type == "detector":
        by_det = {}
        for record in records:
            det = record["det"]
            by_det[det] = max(record["dev"], by_det.get(det, record["dev"]))
        lines = []
        for det in sorted(by_det):
            value = by_det[det]
            color = FAIL_COLOR if value > 1e-9 else PASS_COLOR
            lines.append(line("%s: %s dB" % (det, fmt_signed(value)), color,
                              False, ref, anchor))
        return Cell(lines=lines)
    result = text_cell(worst["dev"], worst["det"], worst["band"].name, ref, anchor,
                       opts.passonly, None, head_ref)
    present = set(record["det"] for record in records)
    if not (opts.passonly and not failed):
        for det in expected_dets:
            if det not in present:
                result.lines.append(line("No %s result" % det, MISSING_COLOR))
    return result


# ---------------------------------------------------------------------------
# Complete Test Results
# ---------------------------------------------------------------------------

def _worst_record(records):
    # type: (List[dict]) -> Optional[dict]
    if not records:
        return None
    return max(records, key=lambda r: r["dev"])


def _group_measurements(measurements, dims):
    # type: (Iterable[object], Sequence[str]) -> Dict[tuple, List[object]]
    groups = {}
    for m in measurements:
        key = tuple(_dim_value(m, dim) for dim in dims)
        groups.setdefault(key, []).append(m)
    return groups


def _sort_key(row):
    # type: (dict) -> tuple
    chapter = row.get("chapter", "") or ""
    number = 999
    digits = "".join(ch for ch in chapter if ch.isdigit())
    if digits:
        try:
            number = int(digits)
        except ValueError:
            number = 999
    return (number, row.get("test", ""))


def _complete_comment(records, worst, opts):
    # type: (List[dict], dict, CompleteOpts) -> List[dict]
    if opts.comment_mode == "none":
        return []
    lines = []
    if opts.comment_mode == "worst":
        selected = [worst]
    elif opts.comment_mode == "band":
        by_band = {}
        for record in records:
            name = record["band"].name
            if name not in by_band or record["dev"] > by_band[name]["dev"]:
                by_band[name] = record
        selected = list(by_band.values())
    elif opts.comment_mode == "band_det":
        selected = records
    elif opts.comment_mode == "deviation":
        selected = [r for r in records if r["dev"] > 1e-9]
    else:  # auto
        if worst["dev"] > 1e-9:
            selected = [r for r in records if r["dev"] > 1e-9]
        else:
            selected = [worst]
    for record in selected:
        color = FAIL_COLOR if record["dev"] > 1e-9 else PASS_COLOR
        text = "%s %s: %s dB" % (record["band"].name, record["det"],
                                 fmt_signed(record["dev"]))
        ref = record["measurement"].heading_no
        if not opts.show_ref or (opts.refs_fail_only and record["dev"] <= 1e-9):
            ref = ""
        lines.append(line(text, color, False, ref, record["measurement"].anchor))
    return lines


def build_complete(measurements, chapters=None, opts=None):
    # type: (Iterable[object], Optional[Iterable[object]], Optional[CompleteOpts]) -> Table
    opts = opts or CompleteOpts()
    chapters = list(chapters or [])
    measurements = list(measurements)
    dims = ["Chapter", "Test"] + [d for d in opts.groups if d not in ("Chapter", "Test")]
    groups = _group_measurements(measurements, dims)
    rows = []
    for key, group in groups.items():
        records = []
        for m in group:
            for band in m.bands:
                for det, dev in band.per_detector.items():
                    records.append({"measurement": m, "band": band, "det": det, "dev": dev})
        if not records:
            continue
        worst = _worst_record(records)
        failed = worst["dev"] > 1e-9
        chapter = key[0] if dims[0] == "Chapter" else ""
        test = key[1] if len(key) > 1 else group[0].test_name
        row = {
            "chapter": chapter,
            "test": test,
            "group_values": list(key[2:]),
            "worst": worst,
            "failed": failed,
            "group": group,
            "records": records,
        }
        rows.append(row)

    if opts.include_immunity and chapters:
        for chapter in chapters:
            failed_items = chapter.failed_items()
            failed = chapter.verdict.upper().startswith("FAIL")
            row = {
                "chapter": chapter.number or chapter.title,
                "test": chapter.title,
                "group_values": [""] * max(0, len(dims) - 2),
                "worst": None,
                "failed": failed,
                "group": [],
                "records": [],
                "immunity": chapter,
                "failed_items": failed_items,
            }
            rows.append(row)

    rows.sort(key=_sort_key)

    header = []
    if opts.chapter_column:
        header.append(cell("Chapter", bold=True))
    header.append(cell("Test", bold=True))
    for dim in dims[2:]:
        header.append(cell(dim, bold=True))
    header.append(cell("Result", bold=True))
    header.append(cell("Comment", bold=True))

    body = []
    for row in rows:
        body.append(_complete_row(row, opts, dims))
    return Table(header_rows=[header], body_rows=body,
                 title="Complete Test Results")


def _complete_row(row, opts, dims):
    # type: (dict, CompleteOpts, Sequence[str]) -> List[Cell]
    cells = []
    chapter = row["chapter"]
    group = row["group"]
    if opts.chapter_column:
        anchor = ""
        for m in group:
            if m.chapter_anchor:
                anchor = m.chapter_anchor
                break
        if row.get("immunity") is not None:
            anchor = row["immunity"].anchor or anchor
        cells.append(Cell(lines=[line(chapter or "-", bold=True,
                                      ref=chapter or "", anchor=anchor,
                                      whole_link=True)]))

    test_lines = [line(row["test"], bold=True)]
    if row.get("immunity") is not None:
        ranges = _immunity_ranges(row["immunity"])
        if ranges:
            test_lines.append(line(", ".join(ranges)))
        if opts.show_n:
            test_lines.append(line("N=%d" % max(1, len(row.get("failed_items", [])))))
    else:
        if opts.show_range:
            rng = _range_text(group)
            if rng:
                test_lines.append(line(rng))
        if opts.show_n:
            test_lines.append(line("N=%d" % len(group)))
    cells.append(Cell(lines=test_lines))

    for value in row["group_values"]:
        cells.append(cell(value))

    if row.get("immunity") is not None:
        failed = row["failed"]
        color = FAIL_COLOR if failed else PASS_COLOR
        result_lines = [line("FAILED" if failed else "PASS", color, True)]
        cells.append(Cell(lines=result_lines))
        comment_lines = []
        for item in row.get("failed_items", []):
            ref = item.number if opts.show_ref else ""
            comment_lines.append(line(immunity_label(item), FAIL_COLOR, False,
                                      ref, item.anchor))
        cells.append(Cell(lines=comment_lines))
        return cells

    worst = row["worst"]
    failed = row["failed"]
    ref_text = worst["measurement"].heading_no
    ref_anchor = worst["measurement"].anchor
    show_ref = opts.show_ref and (not opts.refs_fail_only or failed)
    ref = ref_text if show_ref else ""
    color = FAIL_COLOR if failed else PASS_COLOR
    result_lines = []
    if opts.numeric:
        result_lines.append(line("%s dB" % fmt_signed(-worst["dev"]), color, True,
                                 ref, ref_anchor))
    else:
        result_lines.append(line("FAILED" if failed else "PASS", color, True,
                                 ref, ref_anchor))
        if opts.show_worst:
            text = "Legrosszabb: %s dB %s [%s]" % (
                fmt_signed(worst["dev"]), worst["det"], worst["band"].name)
            result_lines.append(line(text, color, opts.bold_worst, ref, ref_anchor))
    cells.append(Cell(lines=result_lines))

    comment_lines = []
    if not (opts.only_fail and not failed) and not (opts.no_comment_pass and not failed):
        comment_lines = _complete_comment(row["records"], worst, opts)
        if opts.flag_consistency:
            flagged = any(m.issues for m in group)
            if flagged:
                comment_lines.append(line("Adat-ellenőrzés: ELTÉRÉS",
                                          TBD_COLOR, True))
    cells.append(Cell(lines=comment_lines))
    return cells


# ---------------------------------------------------------------------------
# Nyers adatok
# ---------------------------------------------------------------------------

RAW_COLUMNS = [
    "Heading", "Test", "Date", "DUT mode", "HW config", "Test config", "Port",
    "Polarization", "RBW", "Frequency range", "Band", "Detector", "Dev (dB)",
    "Verdict", "Adat-ellenőrzés", "File", "Folder name",
]


def measurements_table(measurements):
    # type: (Iterable[object]) -> Table
    header = [cell(name, bold=True) for name in RAW_COLUMNS]
    body = []
    for m in measurements:
        for band in m.bands:
            for det, dev in band.per_detector.items():
                values = [
                    m.heading_no, m.test_name, m.date_text,
                    m.params.get("DUT mode", ""), m.params.get("HW config", ""),
                    m.params.get("Test config", ""), m.params.get("Port", ""),
                    m.params.get("Polarization", ""), m.params.get("RBW", ""),
                    m.params.get("Frequency range", ""), band.name, det,
                ]
                row = [cell(v) for v in values]
                color = FAIL_COLOR if dev > 1e-9 else PASS_COLOR
                row.append(Cell(lines=[line("%s" % fmt_num(dev, 2), color)],
                                number=dev, align="right"))
                row.append(cell(band.verdict, color))
                row.append(cell(m.params.get("Adat-ellenőrzés", "OK")))
                row.append(cell(m.file_name))
                row.append(cell(m.folder_name))
                body.append(row)
    return Table(header_rows=[header], body_rows=body, title="Nyers mérési adatok")
