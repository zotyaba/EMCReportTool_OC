# -*- coding: utf-8 -*-
"""Nem emisszi?s (immunit?s) fejezetek heurisztikus felismer?se."""
from __future__ import annotations

import re
from typing import List

from . import paramparse
from .model import ChapterItem, ChapterResult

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


def immunity_chapters(blocks, measurement_blocks):
    # type: (List[dict], set) -> List[ChapterResult]
    chapters = []
    starts = [i for i, b in enumerate(blocks) if b["heading"]["level"] == 1]
    for pos, start in enumerate(starts):
        end = starts[pos + 1] if pos + 1 < len(starts) else len(blocks)
        if any(index in measurement_blocks for index in range(start, end)):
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

