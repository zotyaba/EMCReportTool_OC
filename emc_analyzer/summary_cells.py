# -*- coding: utf-8 -*-
"""Result Summary cell?k (sz?veg, sz?m, detektor)."""
from __future__ import annotations

from typing import List, Optional, Sequence

from .model import fmt_signed
from .table_model import (FAIL_COLOR, MISSING_COLOR, PASS_COLOR, Cell, cell,
                          line, text_cell)

def _summary_detector_cell(records):
    # type: (List[dict]) -> Cell
    if not records:
        return cell("No result", MISSING_COLOR)
    by_band = {}
    for record in records:
        name = record["band"].name
        by_band[name] = max(record["dev"], by_band.get(name, record["dev"]))
    lines = []
    for name in sorted(by_band):
        value = by_band[name]
        color = FAIL_COLOR if value > 1e-9 else PASS_COLOR
        text = fmt_signed(value)
        if len(by_band) > 1:
            text = "%s: %s" % (name, text)
        lines.append(line(text, color))
    number = list(by_band.values())[0] if len(by_band) == 1 else None
    return Cell(lines=lines, number=number)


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

