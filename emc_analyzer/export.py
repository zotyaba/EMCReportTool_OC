# -*- coding: utf-8 -*-
"""Saját .xlsx író (OOXML, zipfile + XML) és CSV export."""
from __future__ import annotations

import re
import zipfile
from xml.sax.saxutils import escape
from typing import Iterable, List, Optional, Sequence, Tuple

from .table_model import FAIL_COLOR, MISSING_COLOR, PASS_COLOR, TBD_COLOR, Table

_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG = "http://schemas.openxmlformats.org/package/2006/relationships"


def _esc(text):
    # type: (str) -> str
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", "" if text is None else str(text))
    return escape(text)


def col_letter(index):
    # type: (int) -> str
    """1-alapú oszlopindex -> Excel betűjel."""
    out = ""
    while index > 0:
        index, rem = divmod(index - 1, 26)
        out = chr(65 + rem) + out
    return out


def _style_for(cell_obj, header=False):
    # type: (object, bool) -> int
    if header:
        return 1
    color = (cell_obj.color or "").upper()
    bold = bool(cell_obj.bold)
    if color in (PASS_COLOR.upper(), "#00B046", "#00A046"):
        return 7 if bold else 2
    if color in (FAIL_COLOR.upper(), "#FF0000"):
        return 8 if bold else 3
    if color == MISSING_COLOR.upper():
        return 4
    if color == TBD_COLOR.upper():
        return 5
    return 6 if bold else 2


def _col_widths(grid, max_width=60):
    # type: (List[List[object]], int) -> List[int]
    ncols = max((len(row) for row in grid), default=1)
    widths = []
    for col in range(ncols):
        longest = 8
        for row in grid:
            if col < len(row) and row[col] is not None:
                text = row[col].text()
                for part in text.split("\n"):
                    longest = max(longest, len(part))
        widths.append(max(8, min(max_width, longest + 2)))
    return widths


def _sheet_xml(table):
    # type: (Table) -> str
    grid, merges = table.grid()
    widths = table.col_widths or _col_widths(grid)
    parts = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
             '<worksheet xmlns="%s" xmlns:r="%s">' % (_NS, _RNS)]
    if table.header_rows:
        parts.append('<sheetViews><sheetView workbookViewId="0">'
                     '<pane ySplit="%d" topLeftCell="A%d" activePane="bottomLeft" '
                     'state="frozen"/></sheetView></sheetViews>'
                     % (len(table.header_rows), len(table.header_rows) + 1))
    parts.append('<sheetFormatPr defaultRowHeight="15"/>')
    parts.append("<cols>")
    for idx, width in enumerate(widths, start=1):
        parts.append('<col min="%d" max="%d" width="%d" customWidth="1"/>'
                     % (idx, idx, width))
    parts.append("</cols><sheetData>")
    for r, row in enumerate(grid, start=1):
        cells = []
        for c, cell_obj in enumerate(row, start=1):
            if cell_obj is None:
                continue
            ref = "%s%d" % (col_letter(c), r)
            style = _style_for(cell_obj, header=(r <= len(table.header_rows)))
            if cell_obj.number is not None:
                value = repr(float(cell_obj.number))
                cells.append('<c r="%s" s="%d"><v>%s</v></c>' % (ref, style, value))
            else:
                text = cell_obj.text()
                if not text:
                    cells.append('<c r="%s" s="%d"/>' % (ref, style))
                else:
                    cells.append('<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">'
                                 '%s</t></is></c>' % (ref, style, _esc(text)))
        parts.append('<row r="%d">%s</row>' % (r, "".join(cells)))
    parts.append("</sheetData>")
    if merges:
        parts.append('<mergeCells count="%d">' % len(merges))
        for r1, c1, r2, c2 in merges:
            parts.append('<mergeCell ref="%s%d:%s%d"/>' %
                         (col_letter(c1 + 1), r1 + 1, col_letter(c2 + 1), r2 + 1))
        parts.append("</mergeCells>")
    parts.append("</worksheet>")
    return "".join(parts)


def _styles_xml():
    # type: () -> str
    def font(color=None, bold=False):
        parts = []
        if bold:
            parts.append("<b/>")
        parts.append('<sz val="10"/>')
        if color:
            parts.append('<color rgb="FF%s"/>' % color.lstrip("#").upper())
        parts.append('<name val="Calibri"/>')
        return "<font>%s</font>" % "".join(parts)

    fonts = [
        font(), font("FFFFFF", True), font("00B050"), font("E00000"),
        font("898989"), font("E36C0A"), font(None, True),
        font("00B050", True), font("E00000", True),
    ]
    borders = (
        '<border><left/><right/><top/><bottom/><diagonal/></border>'
        '<border><left style="thin"><color rgb="FFA0A0A0"/></left>'
        '<right style="thin"><color rgb="FFA0A0A0"/></right>'
        '<top style="thin"><color rgb="FFA0A0A0"/></top>'
        '<bottom style="thin"><color rgb="FFA0A0A0"/></bottom>'
        '<diagonal/></border>')
    xfs = [
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>',
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" '
        'applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
        '<alignment wrapText="1" vertical="center"/></xf>',
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" '
        'applyBorder="1" applyAlignment="1"><alignment wrapText="1" '
        'vertical="top"/></xf>',
        '<xf numFmtId="0" fontId="3" fillId="0" borderId="1" xfId="0" '
        'applyFont="1" applyBorder="1" applyAlignment="1"><alignment '
        'wrapText="1" vertical="top"/></xf>',
        '<xf numFmtId="0" fontId="4" fillId="0" borderId="1" xfId="0" '
        'applyFont="1" applyBorder="1" applyAlignment="1"><alignment '
        'wrapText="1" vertical="top"/></xf>',
        '<xf numFmtId="0" fontId="5" fillId="0" borderId="1" xfId="0" '
        'applyFont="1" applyBorder="1" applyAlignment="1"><alignment '
        'wrapText="1" vertical="top"/></xf>',
        '<xf numFmtId="0" fontId="6" fillId="0" borderId="1" xfId="0" '
        'applyFont="1" applyBorder="1" applyAlignment="1"><alignment '
        'wrapText="1" vertical="top"/></xf>',
        '<xf numFmtId="0" fontId="7" fillId="0" borderId="1" xfId="0" '
        'applyFont="1" applyBorder="1" applyAlignment="1"><alignment '
        'wrapText="1" vertical="top"/></xf>',
        '<xf numFmtId="0" fontId="8" fillId="0" borderId="1" xfId="0" '
        'applyFont="1" applyBorder="1" applyAlignment="1"><alignment '
        'wrapText="1" vertical="top"/></xf>',
    ]
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="%s">'
        '<fonts count="%d">%s</fonts>'
        '<fills count="3"><fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF00A0F5"/>'
        '<bgColor indexed="64"/></patternFill></fill></fills>'
        '<borders count="2">%s</borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" '
        'borderId="0"/></cellStyleXfs>'
        '<cellXfs count="%d">%s</cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" '
        'builtinId="0"/></cellStyles></styleSheet>'
        % (_NS, len(fonts), "".join(fonts), borders, len(xfs), "".join(xfs)))


def _sanitize_name(name, used):
    # type: (str, set) -> str
    clean = re.sub(r"[\[\]:*?/\\]", "_", name or "Sheet")
    clean = clean.strip() or "Sheet"
    clean = clean[:31]
    base = clean
    index = 2
    while clean.lower() in used:
        suffix = " (%d)" % index
        clean = base[:31 - len(suffix)] + suffix
        index += 1
    used.add(clean.lower())
    return clean


def write_xlsx(path, sheets):
    # type: (str, Sequence[Tuple[str, Table]]) -> str
    """Táblázatok írása több munkalappal."""
    used = set()
    prepared = []
    for item in sheets:
        if isinstance(item, Table):
            name, table = item.title or "Sheet", item
        else:
            name, table = item
        prepared.append((_sanitize_name(name, used), table))
    if not prepared:
        prepared = [("Sheet1", Table())]

    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
    ]
    for index in range(1, len(prepared) + 1):
        content_types.append(
            '<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % index)
    content_types.append("</Types>")

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="%s">'
        '<Relationship Id="rId1" Type="%s/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>' % (_PKG, _RNS))

    sheet_entries = []
    workbook_rels = []
    for index, (name, _table) in enumerate(prepared, start=1):
        sheet_entries.append('<sheet name="%s" sheetId="%d" r:id="rId%d"/>'
                             % (_esc(name), index, index))
        workbook_rels.append(
            '<Relationship Id="rId%d" Type="%s/worksheet" Target="worksheets/sheet%d.xml"/>'
            % (index, _RNS, index))
    style_rid = len(prepared) + 1
    workbook_rels.append(
        '<Relationship Id="rId%d" Type="%s/styles" Target="styles.xml"/>'
        % (style_rid, _RNS))
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="%s" xmlns:r="%s"><sheets>%s</sheets></workbook>'
        % (_NS, _RNS, "".join(sheet_entries)))
    workbook_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="%s">%s</Relationships>'
        % (_PKG, "".join(workbook_rels)))

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "".join(content_types))
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook)
        zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels_xml)
        zf.writestr("xl/styles.xml", _styles_xml())
        for index, (_name, table) in enumerate(prepared, start=1):
            zf.writestr("xl/worksheets/sheet%d.xml" % index, _sheet_xml(table))
    return path


def export_tables(path, tables):
    # type: (str, Iterable[Table]) -> str
    tables = list(tables)
    sheets = []
    used = set()
    for index, table in enumerate(tables, start=1):
        name = table.title or ("Sheet%d" % index)
        name = re.sub(r"[\[\]:*?/\\]", "_", name)[:31] or ("Sheet%d" % index)
        base = name
        n = 2
        while name.lower() in used:
            name = base[:28] + " (%d)" % n
            n += 1
        used.add(name.lower())
        sheets.append((name, table))
    return write_xlsx(path, sheets)


def export_measurements_xlsx(path, measurements):
    # type: (str, Iterable[object]) -> str
    from .tables import measurements_table
    table = measurements_table(measurements)
    return write_xlsx(path, [("Raw data", table)])
