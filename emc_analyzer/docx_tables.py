# -*- coding: utf-8 -*-
"""T?bl?zatok ?s m?r?sblokkok feldolgoz?sa a .docx parserhez."""
from __future__ import annotations

import posixpath
import re
import zipfile
from typing import Dict, List, Optional, Tuple

from . import paramparse
from .model import BandResult, Measurement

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


def parse_block(block, file_path, zf, rels, warnings):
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


