# -*- coding: utf-8 -*-
"""Hiányzó Word-könyvjelzők (EMC_P...) beszúrása másolatba."""
from __future__ import annotations

import os
import xml.etree.ElementTree as ET
import zipfile

from .docx_numbering import load_numbering, load_styles
from .docx_parser import W, _iter_body_children, _paragraph_info

_NAMESPACES = {
    "w": W.strip("{}"),
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "v": "urn:schemas-microsoft-com:vml",
    "o": "urn:schemas-microsoft-com:office:office",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "w10": "urn:schemas-microsoft-com:office:word",
    "w14": "http://schemas.microsoft.com/office/word/2010/wordml",
    "w15": "http://schemas.microsoft.com/office/word/2012/wordml",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
}


def _register_namespaces():
    for prefix, uri in _NAMESPACES.items():
        try:
            ET.register_namespace(prefix, uri)
        except ValueError:
            pass


def _max_bookmark_id(root):
    # type: (ET.Element) -> int
    highest = 0
    for bookmark in root.iter(W + "bookmarkStart"):
        try:
            highest = max(highest, int(bookmark.get(W + "id", "0")))
        except ValueError:
            pass
    return highest


def add_bookmarks(src_path, out_path=None):
    # type: (str, str) -> str
    """Hiányzó EMC_P<n> könyvjelzők beszúrása másolatba.

    Az eredeti fájl nem módosul. Visszaadja a másolat útvonalát.
    """
    if not out_path:
        base, ext = os.path.splitext(src_path)
        out_path = base + "_konyvjelzos" + ext
    _register_namespaces()
    with zipfile.ZipFile(src_path, "r") as source:
        entries = []
        for info in source.infolist():
            entries.append((info, source.read(info.filename)))
    data = dict((info.filename, content) for info, content in entries)
    if "word/document.xml" not in data:
        raise ValueError("A fájl nem tartalmaz word/document.xml-t.")
    root = ET.fromstring(data["word/document.xml"])
    styles = load_styles(data.get("word/styles.xml", b""))
    numbering = load_numbering(data.get("word/numbering.xml", b""))
    body = root.find(W + "body")
    if body is None:
        raise ValueError("A dokumentumban nincs w:body.")
    next_id = _max_bookmark_id(root) + 1
    added = []
    paragraph_index = 0
    for child in _iter_body_children(body):
        if child.tag != W + "p":
            continue
        paragraph_index += 1
        info = _paragraph_info(child, paragraph_index, styles, numbering, {}, None)
        if info.get("level") is None:
            continue
        if info.get("bookmarks"):
            continue
        name = "EMC_P%d" % paragraph_index
        if len(name) > 40:
            name = name[:40]
        start = ET.Element(W + "bookmarkStart")
        start.set(W + "id", str(next_id))
        start.set(W + "name", name)
        end = ET.Element(W + "bookmarkEnd")
        end.set(W + "id", str(next_id))
        children = list(child)
        position = 1 if children and children[0].tag == W + "pPr" else 0
        child.insert(position, start)
        child.append(end)
        next_id += 1
        added.append(name)
    data["word/document.xml"] = ET.tostring(root, encoding="utf-8",
                                            xml_declaration=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as target:
        for info, _content in entries:
            target.writestr(info, data[info.filename])
    return out_path
