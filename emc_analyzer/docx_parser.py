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
from .model import BandResult, ChapterItem, ChapterResult, Measurement, ParseResult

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
    level = style.get("level") or outline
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


def _table_params(rows):
    # type: (List[List[str]]) -> Dict[str, str]
    """Fejléc -> érték párok (vízszintes és kulcs-érték táblára is)."""
    out = {}
    if not rows:
        return out
    header = [c.strip() for c in rows[0]]
    if len(header) == 2 and len(rows) >= 2 and all(len(r) >= 2 for r in rows):
        for row in rows:
            if len(row) >= 2 and row[0].strip() and row[1].strip():
                out[row[0].strip()] = row[1].strip()
        return out
    values = [c.strip() for c in rows[1]] if len(rows) > 1 else []
    for i, key in enumerate(header):
        if not key:
            continue
        if i < len(values) and values[i]:
            out[key] = values[i]
    return out


def _is_result_table(rows):
    # type: (List[List[str]]) -> bool
    if not rows:
        return False
    header = " ".join(rows[0]).lower()
    first = (rows[0][0] if rows[0] else "").strip().lower()
    return ("band" in first or "margin/deviation" in header or
            "margin / deviation" in header)


def _parse_dev(cell):
    # type: (str) -> Optional[float]
    if not cell:
        return None
    low = cell.lower()
    if "no " in low and "result" in low:
        return None
    if "tbd" in low:
        return None
    match = re.search(r"[-+]?\d+(?:[.,]\d+)?", cell)
    if not match:
        return None
    try:
        return -float(match.group(0).replace(",", "."))
    except ValueError:
        return None


def _parse_bands(rows, warnings):
    # type: (List[List[str]], List[str]) -> Tuple[List[BandResult], Dict[str, str]]
    """Eredménytábla -> sávok (a dev már a mi előjelünkkel)."""
    bands = []  # type: List[BandResult]
    meta = {}
    if len(rows) < 2:
        warnings.append("Az eredménytáblának nincs adatsora.")
        return bands, meta
    headers = rows[0]
    band_idx = 0
    freq_idx = None
    result_idx = None
    det_cols = []
    for i, header in enumerate(headers):
        low = header.lower()
        if "band" in low:
            band_idx = i
        elif "frequency" in low:
            freq_idx = i
        elif "result" in low:
            result_idx = i
        else:
            dets = paramparse.detectors_from_result_header(header)
            if dets:
                det_cols.append((i, dets[0], paramparse.extract_rbw_from_header(header)))
    if not det_cols:
        for i, header in enumerate(headers):
            det = paramparse.canon_detector(header.strip())
            if det in ("QP", "PK", "AV", "RMS"):
                det_cols.append((i, det, ""))
    rbws = [rbw for _, _, rbw in det_cols if rbw]
    if rbws:
        meta["RBW"] = rbws[0]
    used_detectors = set()
    last_name = ""
    for row_idx, row in enumerate(rows[1:], start=1):
        if not row or not any(c.strip() for c in row):
            continue
        name = row[band_idx].strip() if band_idx < len(row) else ""
        if not name:
            name = last_name
        if not name:
            continue
        if name.lower().startswith("band"):
            continue
        last_name = name
        low = high = None
        if freq_idx is not None and freq_idx < len(row):
            low, high, _ = paramparse.parse_freq_range(row[freq_idx])
        band = BandResult(name=name, f_low=low, f_high=high, row_index=row_idx)
        for idx, det, _rbw in det_cols:
            if idx < len(row):
                value = _parse_dev(row[idx])
                if value is not None:
                    band.per_detector[det] = value
                    used_detectors.add(det)
        if result_idx is not None and result_idx < len(row):
            band.raw_verdict = row[result_idx].strip()
            up = band.raw_verdict.upper()
            if "FAIL" in up:
                band.verdict = "FAIL"
            elif "PASS" in up:
                band.verdict = "PASS"
        if not band.verdict:
            band.verdict = "FAIL" if any(v > 0 for v in band.per_detector.values()) else "PASS"
        if band.per_detector:
            bands.append(band)
        elif name:
            warnings.append("A(z) '%s' sávban nincs értelmezhető mérési érték." % name)
    meta["detectors"] = [det for _, det, _ in det_cols if det in used_detectors]
    return bands, meta


# ---------------------------------------------------------------------------
# Blokk feldolgozás
# ---------------------------------------------------------------------------

def _read_image(rid, rels, zf):
    # type: (str, Dict[str, str], zipfile.ZipFile) -> Tuple[Optional[bytes], str]
    target = rels.get(rid, "")
    if not target:
        return None, ""
    if target.startswith("/"):
        name = target.lstrip("/")
    else:
        name = posixpath.normpath(posixpath.join("word", target))
    try:
        data = zf.read(name)
    except (KeyError, OSError):
        return None, ""
    ext = posixpath.splitext(name)[1].lower().lstrip(".")
    return data, ext


def _normalize_table_params(raw):
    # type: (Dict[str, str]) -> Dict[str, str]
    out = {}
    for key, value in raw.items():
        key_clean = re.sub(r"\s+", " ", key.strip())
        alias = _PARAM_ALIASES.get(key_clean.lower())
        if alias:
            key_clean = alias
        if key_clean == "Frequency range":
            _lo, _hi, disp = paramparse.parse_freq_range(value)
            value = disp or value
        elif key_clean == "RBW":
            value = paramparse.normalize_rbw(value)
        out[key_clean] = value
    return out


def _merge_params(folder_params, table_params, heading_params):
    # type: (Dict[str, str], Dict[str, str], Dict[str, str]) -> Dict[str, str]
    merged = {}
    merged.update(folder_params)
    merged.update(table_params)
    merged.update(heading_params)
    merged.pop("_manual_no", None)
    return merged


def _parse_block(block, file_path, zf, rels, warnings):
    # type: (dict, str, zipfile.ZipFile, Dict[str, str], List[str]) -> Optional[Measurement]
    heading = block["heading"]
    content = block["content"]
    texts = []
    tables = []
    images = []
    for item in content:
        if item["kind"] == "p":
            if item["text"]:
                texts.append(item["text"])
            for img in item["images"]:
                images.append(img)
        elif item["kind"] == "tbl":
            tables.append(item["rows"])

    folder_name = ""
    legend = ""
    for text in texts:
        match = re.search(r"folder\s*name\s*:\s*(.+)", text, re.I)
        if match and not folder_name:
            folder_name = match.group(1).strip()
        if re.match(r"^(green|black|blue|red)\s*:", text, re.I):
            legend = (legend + " " + text).strip()

    result_rows = None
    param_tables = []
    for rows in tables:
        if _is_result_table(rows):
            if result_rows is None:
                result_rows = rows
        else:
            param_tables.append(rows)

    heading_params = paramparse.parse_heading(heading["heading_title"] or heading["text"])
    folder_params = paramparse.parse_folder(folder_name)
    table_params = {}
    for rows in param_tables:
        table_params.update(_normalize_table_params(_table_params(rows)))

    bands = []
    result_meta = {}
    if result_rows is not None:
        bands, result_meta = _parse_bands(result_rows, warnings)
    else:
        if folder_name:
            warnings.append("A mérésblokkban nincs eredménytábla (Band/ Test No.).")
        return None

    if not bands and not folder_name:
        return None

    params = _merge_params(folder_params, table_params, heading_params)
    if result_meta.get("RBW") and not params.get("RBW"):
        params["RBW"] = result_meta["RBW"]
    detectors = []
    for source in (result_rows[0] if result_rows else [],
                   [heading.get("heading_title", "")],
                   [folder_name], [legend]):
        for cell in source:
            for det in paramparse.detectors_from_result_header(cell) if cell else []:
                if det not in detectors:
                    detectors.append(det)
    for det in paramparse.parse_detector_list(heading.get("heading_title", "")):
        if det not in detectors:
            detectors.append(det)
    for det in paramparse.detectors_from_folder(folder_name):
        if det not in detectors:
            detectors.append(det)
    for det in paramparse.detectors_from_legend(legend):
        if det not in detectors:
            detectors.append(det)
    if detectors:
        params["Detector(s)"] = ", ".join(detectors)

    image = None
    image_ext = ""
    for rid, _ext in images:
        data, ext = _read_image(rid, rels, zf)
        if data:
            image, image_ext = data, ext
            break

    date = paramparse.parse_date(folder_name)
    m = Measurement(
        file_path=file_path,
        heading_text=heading["text"],
        heading_title=heading["heading_title"],
        heading_no=heading["heading_no"],
        anchor=heading["anchor"],
        paragraph_index=heading["index"],
        folder_name=folder_name,
        date=date,
        date_text=date.strftime("%Y-%m-%d %H:%M") if date else "",
        params=params,
        heading_params=heading_params,
        folder_params=folder_params,
        table_params=table_params,
        result_detectors=list(result_meta.get("detectors", [])),
        result_rbw=result_meta.get("RBW", ""),
        bands=bands,
        image=image,
        image_ext=image_ext,
        warnings=[],
        detectors=detectors,
        legend=legend,
    )
    chapter = block.get("chapter")
    if chapter:
        m.chapter_no = (chapter["heading_no"].split(".")[0]
                        if chapter["heading_no"] else "")
        m.chapter_title = chapter["heading_title"]
        m.chapter_anchor = chapter["anchor"]
    if not m.chapter_no and m.heading_no:
        m.chapter_no = m.heading_no.split(".")[0]
    if m.chapter_no:
        params["Chapter"] = m.chapter_no

    from .consistency import check_measurement
    check_measurement(m)
    return m


# ---------------------------------------------------------------------------
# Immunitás fejezetek (heurisztika)
# ---------------------------------------------------------------------------

_VERDICT_RE = re.compile(r"\b(PASSED|PASS|FAILED|FAIL)\b", re.I)


def _verdicts_in(text):
    # type: (str) -> set
    out = set()
    for match in _VERDICT_RE.finditer(text or ""):
        word = match.group(1).upper()
        out.add("FAIL" if word.startswith("FAIL") else "PASS")
    return out


def _chapter_text(blocks, start, end):
    # type: (List[dict], int, int) -> str
    parts = []
    for block in blocks[start:end]:
        parts.append(block["heading"]["text"])
        for item in block["content"]:
            if item["kind"] == "p":
                parts.append(item["text"])
            elif item["kind"] == "tbl":
                for row in item["rows"]:
                    parts.extend(row)
    return " ".join(p for p in parts if p)


def _immunity_chapters(blocks, measurement_blocks):
    # type: (List[dict], set) -> List[ChapterResult]
    chapters = []
    starts = [i for i, b in enumerate(blocks) if b["heading"]["level"] == 1]
    for pos, start in enumerate(starts):
        end = starts[pos + 1] if pos + 1 < len(starts) else len(blocks)
        if start in measurement_blocks:
            continue
        heading = blocks[start]["heading"]
        title = heading["heading_title"]
        if paramparse.is_summary_title(title):
            continue
        if not (paramparse.is_immunity_title(title) or
                re.search(r"\b(?:RI|BCI|ESD|ALSE|CS|RS)\d+\b", title, re.I)):
            continue
        text = _chapter_text(blocks, start, end)
        if not _verdicts_in(text):
            continue
        failed = False
        items = []
        for block in blocks[start + 1:end]:
            sub = block["heading"]
            if sub["level"] is None:
                continue
            sub_text = _chapter_text([block], 0, 1)
            verdicts = _verdicts_in(sub_text)
            if "FAIL" in verdicts:
                failed = True
                items.append(ChapterItem(
                    number=sub["heading_no"],
                    title=sub["heading_title"],
                    anchor=sub["anchor"],
                    verdict="FAIL",
                    config=paramparse.immunity_config(sub["heading_title"]),
                    modulation=paramparse.immunity_modulation(sub["heading_title"]),
                    text=sub_text[:500],
                ))
        if "FAIL" in _verdicts_in(heading["text"]):
            failed = True
        if failed and not items:
            items.append(ChapterItem(
                number=heading["heading_no"], title=title,
                anchor=heading["anchor"], verdict="FAIL",
                config=paramparse.immunity_config(title),
                modulation=paramparse.immunity_modulation(title),
                text=text[:500]))
        chapters.append(ChapterResult(
            number=heading["heading_no"], title=title,
            anchor=heading["anchor"],
            verdict="FAIL" if failed else "PASS",
            items=items, text=text[:1000]))
    return chapters


# ---------------------------------------------------------------------------
# Fő belépési pont
# ---------------------------------------------------------------------------

def parse_docx(path, progress=None):
    # type: (str, object) -> ParseResult
    """Egy .docx feldolgozása. progress(fraction, message) opcionális."""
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
                measurement = _parse_block(block, path, zf, rels, result.warnings)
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
        result.chapters = _immunity_chapters(blocks, measurement_blocks)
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
