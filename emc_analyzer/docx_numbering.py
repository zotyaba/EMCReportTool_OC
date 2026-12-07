# -*- coding: utf-8 -*-
"""Word stílusok és automatikus számozás (numbering.xml) feldolgozása."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Tuple

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _val(elem, tag, default=None):
    if elem is None:
        return default
    child = elem.find(W + tag)
    if child is None:
        return default
    return child.get(W + "val", default)


def _heading_level_from_name(name):
    # type: (str) -> Optional[int]
    if not name:
        return None
    match = re.match(r"^(?:heading|c[ií]msor)\s*([1-9])$", name.strip(), re.I)
    if match:
        return int(match.group(1))
    return None


def _heading_level_from_id(style_id):
    # type: (str) -> Optional[int]
    if not style_id:
        return None
    match = re.match(r"^(?:Heading|Cmsor)([1-9])$", style_id, re.I)
    if match:
        return int(match.group(1))
    return None


def _roman(value):
    # type: (int) -> str
    if value <= 0:
        return str(value)
    table = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
             (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
             (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = []
    for number, text in table:
        while value >= number:
            out.append(text)
            value -= number
    return "".join(out)


def _letter(value, upper=False):
    # type: (int, bool) -> str
    if value <= 0:
        return str(value)
    # Excel-szerű sorozat: 1 -> a, 26 -> z, 27 -> aa
    chars = []
    while value > 0:
        value -= 1
        chars.append(chr((ord("A") if upper else ord("a")) + value % 26))
        value //= 26
    return "".join(reversed(chars))


def _fmt_value(value, fmt):
    # type: (int, str) -> str
    if fmt in ("decimal", "decimalZero", ""):
        return str(value)
    if fmt == "upperRoman":
        return _roman(value)
    if fmt == "lowerRoman":
        return _roman(value).lower()
    if fmt == "upperLetter":
        return _letter(value, True)
    if fmt == "lowerLetter":
        return _letter(value)
    if fmt == "none":
        return ""
    return str(value)


def load_styles(data):
    # type: (bytes) -> Dict[str, dict]
    """styleId -> {name, level, num_id, ilvl, outline}."""
    styles = {}  # type: Dict[str, dict]
    if not data:
        return styles
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return styles
    for style in root.findall(W + "style"):
        sid = style.get(W + "styleId", "")
        name = _val(style, "name", "") or ""
        level = _heading_level_from_name(name)
        if level is None:
            level = _heading_level_from_id(sid)
        ppr = style.find(W + "pPr")
        outline = None
        num_id = None
        ilvl = None
        if ppr is not None:
            outline_el = ppr.find(W + "outlineLvl")
            if outline_el is not None:
                try:
                    outline = int(outline_el.get(W + "val", "0")) + 1
                except ValueError:
                    outline = None
            numpr = ppr.find(W + "numPr")
            if numpr is not None:
                num_id = _val(numpr, "numId")
                ilvl = _val(numpr, "ilvl")
        if level is None and outline is not None:
            level = outline
        styles[sid] = {
            "name": name,
            "level": level,
            "num_id": num_id,
            "ilvl": ilvl,
            "outline": outline,
        }
    return styles


class Numbering(object):
    """Többszintű számozás kezelése."""

    def __init__(self):
        self.nums = {}        # numId -> abstractId
        self.abstracts = {}   # abstractId -> {ilvl: dict}
        self.counters = {}    # numId -> {ilvl: int}
        self.style_index = {}  # styleId -> (numId, ilvl)
        self.style_num = {}    # numId -> {ilvl: styleId}

    def load(self, data):
        # type: (bytes) -> None
        if not data:
            return
        try:
            root = ET.fromstring(data)
        except ET.ParseError:
            return
        for abstract in root.findall(W + "abstractNum"):
            aid = abstract.get(W + "abstractNumId", "")
            levels = {}
            for lvl in abstract.findall(W + "lvl"):
                try:
                    ilvl = int(lvl.get(W + "ilvl", "0"))
                except ValueError:
                    ilvl = 0
                start = 1
                start_el = lvl.find(W + "start")
                if start_el is not None:
                    try:
                        start = int(start_el.get(W + "val", "1"))
                    except ValueError:
                        start = 1
                fmt = _val(lvl, "numFmt", "decimal") or "decimal"
                text = _val(lvl, "lvlText", "") or ""
                pstyle = _val(lvl, "pStyle")
                levels[ilvl] = {"start": start, "fmt": fmt, "text": text,
                                "pstyle": pstyle}
            self.abstracts[aid] = levels
        for num in root.findall(W + "num"):
            nid = num.get(W + "numId", "")
            aid = _val(num, "abstractNumId")
            if aid is not None:
                self.nums[nid] = aid
                for ilvl, level in self.abstracts.get(aid, {}).items():
                    pstyle = level.get("pstyle")
                    if pstyle:
                        self.style_index[pstyle] = (nid, ilvl)
                        self.style_num.setdefault(nid, {})[ilvl] = pstyle

    def resolve(self, style_id, num_id=None, ilvl=None):
        # type: (str, Optional[str], Optional[str]) -> Tuple[Optional[str], Optional[int]]
        if num_id and ilvl is not None:
            try:
                return num_id, int(ilvl)
            except ValueError:
                pass
        if style_id in self.style_index:
            return self.style_index[style_id]
        return None, None

    def next_number(self, num_id, ilvl):
        # type: (str, int) -> str
        """A következő szám formázott szövege (pl. '3.10.1')."""
        aid = self.nums.get(num_id)
        if aid is None:
            return ""
        levels = self.abstracts.get(aid, {})
        level = levels.get(ilvl)
        if level is None:
            return ""
        if level["fmt"] in ("none", "bullet"):
            return ""
        counters = self.counters.setdefault(num_id, {})
        if ilvl in counters:
            counters[ilvl] += 1
        else:
            counters[ilvl] = level["start"]
        for key in list(counters.keys()):
            if key > ilvl:
                del counters[key]
        template = level["text"]
        if not template:
            parts = []
            for i in range(ilvl + 1):
                value = counters.get(i)
                if value is None:
                    value = levels.get(i, {}).get("start", 1)
                parts.append(_fmt_value(value, levels.get(i, {}).get("fmt", "decimal")))
            return ".".join(parts)
        out = template
        for i in range(9):
            key = "%%%d" % (i + 1)
            if key in out:
                if i <= ilvl:
                    value = counters.get(i)
                    if value is None:
                        value = levels.get(i, {}).get("start", 1)
                    fmt = levels.get(i, {}).get("fmt", "decimal")
                    out = out.replace(key, _fmt_value(value, fmt))
                else:
                    out = out.replace(key, "")
        return out.strip()

    def level_for_num(self, num_id, ilvl):
        # type: (str, int) -> Optional[str]
        aid = self.nums.get(num_id)
        if aid is None:
            return None
        return self.abstracts.get(aid, {}).get(ilvl, {}).get("pstyle")


def load_numbering(data):
    # type: (bytes) -> Numbering
    numbering = Numbering()
    numbering.load(data)
    return numbering
