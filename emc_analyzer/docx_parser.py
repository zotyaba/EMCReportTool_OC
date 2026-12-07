# -*- coding: utf-8 -*-
"""Word .docx riport feldolgozása (zipfile + xml.etree).

A modul nem importálhat tkintert. Egy mérésblokk: címsor, Folder name,
paramétertáblák, jelmagyarázat, grafikon, eredménytábla.
"""
from __future__ import annotations

import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
from typing import Dict, List, Optional, Tuple

from . import paramparse
from .docx_numbering import load_numbering, load_styles
from .model import ParseResult

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
V = "{urn:schemas-microsoft-com:vml}"
REL_NS = "{http://schemas.openxmlformats.org/package/2006/relationships}"


class DocxError(Exception):
    """Nem olvasható vagy nem Word dokumentum."""


# ---------------------------------------------------------------------------
# XML segédek
# ---------------------------------------------------------------------------

def _text(elem):
    # type: (ET.Element) -> str
    """Bekezdés/cella szövege a dokumentum sorrendjében."""
    parts = []
    for node in elem.iter():
        if node.tag == W + "t":
            parts.append(node.text or "")
        elif node.tag == W + "tab":
            parts.append("\t")
        elif node.tag in (W + "br", W + "cr"):
            parts.append(" ")
    return re.sub(r"[ \t]+", " ", "".join(parts)).strip()


def _cell_text(tc):
    # type: (ET.Element) -> str
    parts = []
    for p in tc.findall(W + "p"):
        txt = _text(p)
        if txt:
            parts.append(txt)
    if not parts:
        for p in tc.findall(".//" + W + "p"):
            txt = _text(p)
            if txt:
                parts.append(txt)
    return " ".join(parts).strip()


def _attr(elem, name):
    # type: (Optional[ET.Element], str) -> str
    if elem is None:
        return ""
    return elem.get(W + name) or ""


def _bookmarks(p):
    # type: (ET.Element) -> List[str]
    out = []
    for bm in p.findall(".//" + W + "bookmarkStart"):
        name = bm.get(W + "name", "")
        if name:
            out.append(name)
    return out


def pick_bookmark(names, fallback):
    # type: (List[str], str) -> str
    """Előny: _Toc, majd _Ref; _Hlk/_GoBack kihagyva; nincs szülőre esés."""
    clean = [n for n in names if not n.startswith(("_Hlk", "_GoBack"))]
    for prefix in ("_Toc", "_Ref"):
        group = sorted(n for n in clean if n.startswith(prefix))
        if group:
            return group[0]
    others = sorted(n for n in clean if not n.startswith(("_Toc", "_Ref")))
    return others[0] if others else fallback


def _paragraph_images(p):
    # type: (ET.Element) -> List[Tuple[str, str]]
    out = []
    for blip in p.findall(".//" + A + "blip"):
        rid = blip.get(R + "embed", "")
        if rid:
            out.append((rid, ""))
    for img in p.findall(".//" + V + "imagedata"):
        rid = img.get(R + "id", "")
        if rid:
            out.append((rid, ""))
    return out


def _table_rows(tbl):
    # type: (ET.Element) -> List[List[str]]
    rows = []
    for tr in tbl.findall(W + "tr"):
        cells = []
        for tc in tr.findall(W + "tc"):
            text = _cell_text(tc)
            cells.append(text)
            span_el = tc.find(W + "tcPr/" + W + "gridSpan")
            if span_el is not None:
                try:
                    span = int(span_el.get(W + "val", "1"))
                except ValueError:
                    span = 1
                cells.extend([""] * max(0, span - 1))
        rows.append(cells)
    return rows


def _iter_body_children(body):
    # type: (ET.Element) -> List[ET.Element]
    out = []
    for child in list(body):
        if child.tag in (W + "p", W + "tbl"):
            out.append(child)
        elif child.tag == W + "sdt":
            content = child.find(W + "sdtContent")
            if content is not None:
                for sub in list(content):
                    if sub.tag in (W + "p", W + "tbl"):
                        out.append(sub)
    return out


def _load_rels(zf):
    # type: (zipfile.ZipFile) -> Dict[str, str]
    rels = {}
    name = "word/_rels/document.xml.rels"
    try:
        data = zf.read(name)
    except KeyError:
        return rels
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return rels
    for rel in root.findall(REL_NS + "Relationship"):
        rid = rel.get("Id", "")
        target = rel.get("Target", "")
        mode = rel.get("TargetMode", "")
        if rid and target and mode.lower() != "external":
            rels[rid] = target
    return rels


# ---------------------------------------------------------------------------
# Bekezdés-információ
# ---------------------------------------------------------------------------

def _paragraph_info(p, index, styles, numbering, rels, zf):
    # type: (ET.Element, int, Dict[str, dict], object, Dict[str, str], zipfile.ZipFile) -> dict
    text = _text(p)
    ppr = p.find(W + "pPr")
    style_id = ""
    outline = None
    num_id = None
    ilvl = None
    if ppr is not None:
        style_el = ppr.find(W + "pStyle")
        if style_el is not None:
            style_id = style_el.get(W + "val", "")
        outline_el = ppr.find(W + "outlineLvl")
        if outline_el is not None:
            try:
                outline = int(outline_el.get(W + "val", "0")) + 1
            except ValueError:
                outline = None
        numpr = ppr.find(W + "numPr")
        if numpr is not None:
            num_id = _attr(numpr.find(W + "numId"), "val") or None
            ilvl = _attr(numpr.find(W + "ilvl"), "val") or None

    style = styles.get(style_id, {})
    level = style.get("level")
    if level is None and style_id:
        match = re.match(r"^(?:Heading|Cmsor)([1-9])$", style_id, re.I)
        if match:
            level = int(match.group(1))
    if level is None:
        level = outline
    if num_id is None and style.get("num_id"):
        num_id = style.get("num_id")
        ilvl = style.get("ilvl")
    if num_id in ("0", 0):
        num_id = None
    if ilvl is None:
        ilvl = "0"
    if level is None and num_id:
        try:
            pstyle = numbering.level_for_num(num_id, int(ilvl))
        except ValueError:
            pstyle = None
        if pstyle:
            level = styles.get(pstyle, {}).get("level")

    heading_no = ""
    heading_title = text
    if level is not None:
        number = ""
        if num_id:
            try:
                number = numbering.next_number(num_id, int(ilvl))
            except ValueError:
                number = ""
        body, manual_no = paramparse.clean_heading(text)
        heading_no = number or manual_no
        heading_title = body

    fallback = "EMC_P%d" % index
    anchor = pick_bookmark(_bookmarks(p), fallback) if level is not None else fallback
    images = _paragraph_images(p)
    return {
        "kind": "p",
        "index": index,
        "text": text,
        "style_id": style_id,
        "level": level,
        "num_id": num_id,
        "ilvl": ilvl,
        "heading_no": heading_no,
        "heading_title": heading_title,
        "anchor": anchor if level is not None else "",
        "bookmarks": _bookmarks(p),
        "images": images,
        "elem": p,
    }


# ---------------------------------------------------------------------------
# Táblázatok
# ---------------------------------------------------------------------------

_PARAM_ALIASES = {
    "bandwidth": "RBW",
    "frequency": "Frequency range",
    "frequency range": "Frequency range",
    "frequenz": "Frequency range",
    "dut mode": "DUT mode",
    "mode": "DUT mode",
    "detector": "Detector(s)",
    "detectors": "Detector(s)",
}


def parse_docx(path, progress=None):
    # type: (str, object) -> ParseResult
    """Egy .docx feldolgozása. progress(fraction, message) opcionális."""
    from .docx_immunity import immunity_chapters
    from .docx_tables import parse_block

    result = ParseResult(file_path=path)

    def report(frac, msg):
        if progress is not None:
            try:
                progress(frac, msg)
            except Exception:
                pass

    report(0.0, "Megnyitás: %s" % path)
    try:
        zf = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as exc:
        raise DocxError("A fájl nem nyitható meg .docx-ként: %s" % exc)
    try:
        try:
            document = zf.read("word/document.xml")
        except KeyError:
            raise DocxError("A fájl nem tartalmaz word/document.xml-t.")
        try:
            root = ET.fromstring(document)
        except ET.ParseError as exc:
            raise DocxError("A word/document.xml nem érvényes XML: %s" % exc)
        body = root.find(W + "body")
        if body is None:
            raise DocxError("A dokumentumban nincs w:body.")
        styles = {}
        try:
            styles = load_styles(zf.read("word/styles.xml"))
        except KeyError:
            pass
        numbering = load_numbering(_safe_read(zf, "word/numbering.xml"))
        rels = _load_rels(zf)
        items = _scan_items(body, styles, numbering, rels, zf)
        blocks = _group_blocks(items)
        report(0.2, "Mérésblokkok feldolgozása")
        measurement_blocks = set()
        total = max(1, len(blocks))
        for i, block in enumerate(blocks):
            if block["heading"]["level"] is None:
                continue
            try:
                measurement = parse_block(block, path, zf, rels, result.warnings)
            except Exception as exc:  # hibatűrés: egy blokk ne állítsa le a többit
                result.warnings.append(
                    "Mérésblokk feldolgozási hiba (%s): %s" % (block["heading"]["text"][:60], exc))
                measurement = None
            if measurement is not None:
                result.measurements.append(measurement)
                measurement_blocks.add(i)
            if progress is not None and i % 10 == 0:
                report(0.2 + 0.7 * (i / total),
                       "Feldolgozás: %d/%d blokk" % (i + 1, total))
        result.chapters = immunity_chapters(blocks, measurement_blocks)
        for chapter in result.chapters:
            chapter.file_path = path
        report(1.0, "Kész: %d mérés" % len(result.measurements))
    finally:
        zf.close()
    return result


def _safe_read(zf, name):
    # type: (zipfile.ZipFile, str) -> bytes
    try:
        return zf.read(name)
    except KeyError:
        return b""


def _scan_items(body, styles, numbering, rels, zf):
    # type: (ET.Element, Dict[str, dict], object, Dict[str, str], zipfile.ZipFile) -> List[dict]
    items = []
    paragraph_index = 0
    for child in _iter_body_children(body):
        if child.tag == W + "p":
            paragraph_index += 1
            info = _paragraph_info(child, paragraph_index, styles, numbering, rels, zf)
            info["elem"] = None
            items.append(info)
        else:
            items.append({"kind": "tbl", "rows": _table_rows(child)})
    return items


def _group_blocks(items):
    # type: (List[dict]) -> List[dict]
    blocks = []
    current = None
    chapter = None
    for item in items:
        if item["kind"] == "p" and item["level"] is not None:
            if item["level"] == 1:
                chapter = item
            current = {"heading": item, "content": [], "chapter": chapter}
            blocks.append(current)
        elif current is not None:
            current["content"].append(item)
    return blocks
