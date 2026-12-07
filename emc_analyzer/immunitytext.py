# -*- coding: utf-8 -*-
"""Immunit?s-sz?vegek feldolgoz?sa."""
from __future__ import annotations

import re

_MOD_KEYWORDS = re.compile(
    r"\b(CW|AM|PM|FM|PULSE|PULSED|1\s*kHz|80\s*%|"
    r"1\s*MHz|BCI|ALSE|ESD|ANTENNA)\b", re.IGNORECASE)

_MOD_ONLY = re.compile(
    r"\b(CW|AM|PM|FM|PULSE|PULSED|1\s*kHz|80\s*%|1\s*MHz)\b",
    re.IGNORECASE)



def immunity_modulation(text):
    # type: (str) -> str
    """Immunitás-móduláció kinyerése (CW / AM / PM / 1 kHz / 80%)."""
    if not text:
        return ""
    seen = []
    for match in _MOD_ONLY.finditer(text):
        value = re.sub(r"\s+", " ", match.group(1)).upper()
        if value not in seen:
            seen.append(value)
    return " / ".join(seen)


def immunity_config(text):
    # type: (str) -> str
    """Immunitás-konfiguráció (a móduláció és a tesztkód nélkül)."""
    if not text:
        return ""
    working = re.sub(r"^\s*\d+(?:\.\d+)*\s*", "", text)
    working = _MOD_ONLY.sub("", working)
    parts = [p.strip(" ,;:-") for p in re.split(r"[,;]", working) if p.strip(" ,;:-")]
    return " / ".join(parts[:3])


def is_immunity_title(text):
    # type: (str) -> bool
    if not text:
        return False
    low = text.lower()
    keys = ("bci", "alse", "esd", "immunity", "immunit", "ri11", "ri12",
            "conducted immunity", "radiated immunity", "antenna")
    return any(k in low for k in keys)


def is_summary_title(text):
    # type: (str) -> bool
    low = (text or "").lower()
    return any(k in low for k in ("summary", "overview", "tartalom", "table of contents",
                                  "összefoglal", "osszefoglal"))
