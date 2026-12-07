# -*- coding: utf-8 -*-
"""Táblázat-adatmodell és HTML/CSV render (GUI nélkül)."""
from __future__ import annotations

import csv
import html
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .model import fmt_signed

PASS_COLOR = "#00B050"
FAIL_COLOR = "#E00000"
MISSING_COLOR = "#898989"
TBD_COLOR = "#E36C0A"
HEADER_BG = "#00A0F5"

_COLOR_CLASS = {
    "#00B050": "p", "#00B046": "p", "#00A046": "p",
    "#E00000": "f", "#FF0000": "f",
    "#898989": "g", "#E36C0A": "o",
}


def line(text, color=None, bold=False, ref="", anchor="", whole_link=False):
    # type: (str, Optional[str], bool, str, str, bool) -> dict
    return {"text": "" if text is None else str(text), "color": color or "",
            "bold": bool(bold), "ref": ref or "", "anchor": anchor or "",
            "whole_link": bool(whole_link)}


@dataclass
class Cell:
    """Egy táblázatcella; több színes/hivatkozott sort tartalmazhat."""
    lines: List[dict] = field(default_factory=list)
    colspan: int = 1
    rowspan: int = 1
    align: str = "left"
    bg: str = ""
    number: Optional[float] = None

    def text(self):
        # type: () -> str
        parts = []
        for item in self.lines:
            value = item["text"]
            if item.get("ref") and not item.get("whole_link"):
                value += " [%s]" % item["ref"]
            parts.append(value)
        return "\n".join(parts)

    @property
    def color(self):
        # type: () -> str
        for item in self.lines:
            if item.get("color"):
                return item["color"]
        return ""

    @property
    def bold(self):
        # type: () -> bool
        return any(item.get("bold") for item in self.lines)

    def as_raster(self):
        # type: () -> dict
        out = {"lines": [], "bg": self.bg, "color": self.color or "#000000"}
        for item in self.lines:
            text = item["text"]
            if item.get("ref") and not item.get("whole_link"):
                text += " [%s]" % item["ref"]
            out["lines"].append({"text": text, "color": item.get("color") or "#000000",
                                 "bold": item.get("bold", False)})
        return out


def cell(text="", color=None, bold=False, ref="", anchor="", colspan=1,
         rowspan=1, bg="", align="left", lines=None, number=None):
    # type: (str, Optional[str], bool, str, str, int, int, str, str, Optional[list], Optional[float]) -> Cell
    return Cell(lines=list(lines) if lines is not None else [line(text, color, bold, ref, anchor)],
                colspan=max(1, colspan), rowspan=max(1, rowspan), align=align,
                bg=bg, number=number)


@dataclass
class Table:
    header_rows: List[List[Cell]] = field(default_factory=list)
    body_rows: List[List[Cell]] = field(default_factory=list)
    title: str = ""
    col_widths: List[int] = field(default_factory=list)
    meta: Dict[str, str] = field(default_factory=dict)

    @property
    def ncols(self):
        # type: () -> int
        count = 0
        for row in self.header_rows + self.body_rows:
            width = sum(max(1, c.colspan) for c in row)
            count = max(count, width)
        return max(1, count)

    def grid(self):
        # type: () -> tuple
        """Kiterjesztett rács és egyesítési tartományok.

        Visszaad: (sorok listája Cell/None értékekkel, merge lista
        (r1, c1, r2, c2) 0-alapú koordinátákkal).
        """
        rows = list(self.header_rows) + list(self.body_rows)
        ncols = self.ncols
        grid = [[None for _ in range(ncols)] for _ in rows]
        merges = []
        occupied = set()
        for r, row in enumerate(rows):
            c = 0
            for cell_obj in row:
                while (r, c) in occupied:
                    c += 1
                colspan = max(1, cell_obj.colspan)
                rowspan = max(1, cell_obj.rowspan)
                grid[r][c] = cell_obj
                for dr in range(rowspan):
                    for dc in range(colspan):
                        rr, cc = r + dr, c + dc
                        if rr < len(rows) and cc < ncols:
                            occupied.add((rr, cc))
                if colspan > 1 or rowspan > 1:
                    merges.append((r, c, r + rowspan - 1, c + colspan - 1))
                c += colspan
        return grid, merges

    def matrix(self):
        # type: () -> List[List[str]]
        grid, _merges = self.grid()
        return [["" if c is None else c.text() for c in row] for row in grid]

    def raster_args(self):
        # type: () -> tuple
        grid, _merges = self.grid()
        header_count = len(self.header_rows)
        header = [["" if c is None else c.as_raster() for c in row]
                  for row in grid[:header_count]]
        body = [["" if c is None else c.as_raster() for c in row]
                for row in grid[header_count:]]
        return header, body


def _span_attrs(cell_obj):
    # type: (Cell) -> str
    attrs = ""
    if cell_obj.colspan > 1:
        attrs += ' colspan="%d"' % cell_obj.colspan
    if cell_obj.rowspan > 1:
        attrs += ' rowspan="%d"' % cell_obj.rowspan
    if cell_obj.align and cell_obj.align != "left":
        attrs += ' style="text-align:%s"' % cell_obj.align
    return attrs


def _line_html(item):
    # type: (dict) -> str
    text = html.escape(item.get("text", ""))
    ref = item.get("ref", "")
    anchor = item.get("anchor", "")
    if ref and item.get("whole_link"):
        if anchor:
            return '<a class="r" href="#%s">%s</a>' % (html.escape(anchor), text)
        return text
    if ref:
        if anchor:
            text += ' [<a class="r" href="#%s">%s</a>]' % (
                html.escape(anchor), html.escape(ref))
        else:
            text += " [%s]" % html.escape(ref)
    return text


def _cell_html(cell_obj, header=False):
    # type: (Cell, bool) -> str
    if header:
        content = "<br>".join(_line_html(item) for item in cell_obj.lines)
        return "<td class=\"h\"%s>%s</td>" % (_span_attrs(cell_obj), content)
    groups = []
    for item in cell_obj.lines:
        cls = "b" if item.get("bold") else ""
        color_cls = _COLOR_CLASS.get((item.get("color") or "").upper(), "")
        if color_cls:
            cls = (cls + " " + color_cls).strip()
        style = ""
        if item.get("color") and not color_cls:
            style = ' style="color:%s"' % html.escape(item["color"])
        text = _line_html(item)
        if groups and groups[-1][0] == cls and groups[-1][1] == style:
            groups[-1][2].append(text)
        else:
            groups.append([cls, style, [text]])
    parts = []
    for cls, style, texts in groups:
        attr = (' class="%s"' % cls if cls else "") + style
        parts.append("<span%s>%s</span>" % (attr, "<br>".join(texts)))
    return "<td%s>%s</td>" % (_span_attrs(cell_obj), "".join(parts))


def render_html(tables, fragment=False, title=""):
    # type: (object, bool, str) -> str
    """Tömör HTML a táblázatokból (Word vágólaphoz is)."""
    if isinstance(tables, Table):
        tables = [tables]
    style = (
        "table.emc{border-collapse:collapse;font-family:Calibri,Arial,sans-serif;"
        "font-size:10pt;margin:4pt 0}"
        "table.emc td{border:1px solid #a0a0a0;padding:2px 4px;vertical-align:top}"
        "table.emc td.h{background:#00A0F5;color:#ffffff;font-weight:bold}"
        "table.emc td.h a.r{color:#ffffff}"
        ".p{color:#00B050}.f{color:#E00000}.g{color:#898989}.o{color:#E36C0A}"
        ".b{font-weight:bold}a.r{color:#0563C1;text-decoration:none}"
        "h3{font-family:Calibri,Arial,sans-serif;font-size:12pt;margin:8pt 0 2pt 0}")
    parts = []
    for table in tables:
        if table.title:
            parts.append("<h3>%s</h3>" % html.escape(table.title))
        parts.append('<table class="emc">')
        if table.header_rows:
            parts.append("<thead>")
            for row in table.header_rows:
                parts.append("<tr>%s</tr>" % "".join(_cell_html(c, True) for c in row))
            parts.append("</thead>")
        parts.append("<tbody>")
        for row in table.body_rows:
            parts.append("<tr>%s</tr>" % "".join(_cell_html(c, False) for c in row))
        parts.append("</tbody></table>")
    body = "".join(parts)
    if fragment:
        return body
    head_title = html.escape(title or (tables[0].title if tables else "EMC"))
    return ("<html><head><meta charset=\"utf-8\"><title>%s</title><style>%s</style>"
            "</head><body>%s</body></html>" % (head_title, style, body))


def write_csv(path, table_or_tables, delimiter=","):
    # type: (str, object, str) -> str
    tables = [table_or_tables] if isinstance(table_or_tables, Table) else list(table_or_tables)
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=delimiter)
        for index, table in enumerate(tables):
            if index:
                writer.writerow([])
            if table.title:
                writer.writerow([table.title])
            for row in table.matrix():
                writer.writerow(row)
    return path


def text_cell(dev, det, band, ref="", anchor="", passonly=False, verdict=None,
              head_ref="", number=None):
    # type: (float, str, str, str, str, bool, Optional[str], str, Optional[float]) -> Cell
    """Szöveges eredménycella: PASS/FAILED fejsor + előjeles margin/deviation."""
    failed = dev > 1e-9
    verdict = verdict or ("FAILED" if failed else "PASS")
    color = FAIL_COLOR if failed else PASS_COLOR
    lines = [line(verdict, color, True, head_ref, anchor)]
    if not (passonly and not failed):
        value = "%s dB %s %s%s" % (
            fmt_signed(dev), det or "", "deviation" if failed else "margin",
            " [in %s]" % band if band else "")
        lines.append(line(value, color, False, ref, anchor))
    return Cell(lines=lines, number=number)
