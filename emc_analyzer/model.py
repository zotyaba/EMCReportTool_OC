# -*- coding: utf-8 -*-
"""Adatmodell az EMC riportokhoz.

A belső eltérés-előjel: dev = mért szint - limit.
  dev < 0  -> a limit alatt -> PASS (margin)
  dev > 0  -> túllépés       -> FAIL (deviation)
A riportban látott margin-előjelet a parser fordítja meg.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple


# Detektor-nevek egységesítése (CAVG = AV).
DETECTOR_CANON = {
    "CAVG": "AV",
    "C-AVG": "AV",
    "CISPR-AVG": "AV",
    "AVG": "AV",
    "AVERAGE": "AV",
    "QP": "QP",
    "QUASI-PEAK": "QP",
    "PK": "PK",
    "PEAK": "PK",
    "RMS": "RMS",
    "RMS-AV": "RMS",
}


def canon_detector(name):
    # type: (str) -> str
    """Detektor nevének kanonikus alakja."""
    if not name:
        return ""
    key = name.strip().upper().replace(" ", "-")
    if key in DETECTOR_CANON:
        return DETECTOR_CANON[key]
    for k, v in DETECTOR_CANON.items():
        if k in key:
            return v
    return key


@dataclass
class BandResult:
    """Egy limit-sáv eredménye egy mérésen belül."""
    name: str
    f_low: Optional[float] = None       # MHz
    f_high: Optional[float] = None      # MHz
    per_detector: Dict[str, float] = field(default_factory=dict)  # dev (mért-limit)
    verdict: str = ""                   # PASS / FAIL / FAILED / ""
    raw_verdict: str = ""
    row_index: int = 0

    def worst(self):
        # type: () -> Tuple[Optional[str], Optional[float]]
        """A sáv legrosszabb (legnagyobb) eltérése detektorostól."""
        if not self.per_detector:
            return None, None
        det = max(self.per_detector, key=lambda d: self.per_detector[d])
        return det, self.per_detector[det]

    def best(self):
        # type: () -> Tuple[Optional[str], Optional[float]]
        if not self.per_detector:
            return None, None
        det = min(self.per_detector, key=lambda d: self.per_detector[d])
        return det, self.per_detector[det]

    def is_fail(self):
        # type: () -> bool
        if self.verdict.upper().startswith("FAIL"):
            return True
        return any(v > 0 for v in self.per_detector.values())

    @property
    def freq_text(self):
        # type: () -> str
        if self.f_low is None or self.f_high is None:
            return ""
        return "%s - %s MHz" % (fmt_num(self.f_low), fmt_num(self.f_high))


@dataclass
class Issue:
    """Adat-ellenőrzési eltérés."""
    weight: str = "gyenge"          # "erős" / "gyenge"
    field: str = ""
    heading_val: str = ""
    folder_val: str = ""
    param_val: str = ""
    result_val: str = ""
    note: str = ""

    def values_text(self):
        # type: () -> str
        parts = []
        for label, val in (("heading", self.heading_val),
                           ("mappanév", self.folder_val),
                           ("paramétertábla", self.param_val),
                           ("eredménytábla", self.result_val)):
            if val:
                parts.append("%s: %s" % (label, val))
        return "; ".join(parts)


@dataclass
class ChapterItem:
    """Egy nem emissziós (immunitás) alkalom az eredménye."""
    number: str = ""
    title: str = ""
    anchor: str = ""
    verdict: str = ""
    config: str = ""
    modulation: str = ""
    text: str = ""


@dataclass
class ChapterResult:
    """Nem emissziós fejezet összesített eredménye (heurisztika)."""
    number: str = ""
    title: str = ""
    anchor: str = ""
    verdict: str = ""       # PASS / FAIL
    items: List[ChapterItem] = field(default_factory=list)
    text: str = ""
    file_path: str = ""

    def failed_items(self):
        # type: () -> List[ChapterItem]
        return [it for it in self.items if it.verdict.upper().startswith("FAIL")]


@dataclass
class Measurement:
    """Egy mérésblokk a riportból."""
    file_path: str = ""
    file_name: str = ""
    heading_text: str = ""
    heading_title: str = ""
    heading_no: str = ""
    chapter_no: str = ""
    chapter_title: str = ""
    anchor: str = ""
    chapter_anchor: str = ""
    folder_name: str = ""
    date: Optional[datetime] = None
    date_text: str = ""
    params: Dict[str, str] = field(default_factory=dict)
    heading_params: Dict[str, str] = field(default_factory=dict)
    folder_params: Dict[str, str] = field(default_factory=dict)
    table_params: Dict[str, str] = field(default_factory=dict)
    result_detectors: List[str] = field(default_factory=list)
    result_rbw: str = ""
    bands: List[BandResult] = field(default_factory=list)
    image: Optional[bytes] = None
    image_ext: str = ""
    issues: List[Issue] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    detectors: List[str] = field(default_factory=list)
    legend: str = ""
    paragraph_index: int = 0

    # ---- azonosítás -------------------------------------------------
    @property
    def mkey(self):
        # type: () -> Tuple[str, str, str]
        return (self.file_path, self.folder_name, self.heading_text)

    @property
    def test_name(self):
        # type: () -> str
        return self.params.get("Test", "") or "?"

    @property
    def has_issues(self):
        # type: () -> bool
        return bool(self.issues)

    @property
    def check_status(self):
        # type: () -> str
        return self.params.get("Adat-ellenőrzés", "OK")

    # ---- értékek ----------------------------------------------------
    def dev_items(self):
        # type: () -> List[Tuple[BandResult, str, float]]
        out = []
        for band in self.bands:
            for det, val in band.per_detector.items():
                out.append((band, det, val))
        return out

    def worst(self):
        # type: () -> Optional[Tuple[BandResult, str, float]]
        items = self.dev_items()
        if not items:
            return None
        return max(items, key=lambda it: it[2])

    def best(self):
        # type: () -> Optional[Tuple[BandResult, str, float]]
        items = self.dev_items()
        if not items:
            return None
        return min(items, key=lambda it: it[2])

    def worst_dev(self):
        # type: () -> Optional[float]
        w = self.worst()
        return None if w is None else w[2]

    def band_values(self):
        # type: () -> Dict[str, float]
        """Sávonként a legrosszabb (legnagyobb) eltérés."""
        out = {}
        for band in self.bands:
            _, val = band.worst()
            if val is not None:
                out[band.name] = val
        return out

    def fail_bands(self):
        # type: () -> int
        return sum(1 for b in self.bands if b.is_fail())

    def summary_row(self):
        # type: () -> Dict[str, str]
        d = dict(self.params)
        d["Date"] = self.date_text
        d["File"] = self.file_name
        d["Heading"] = self.heading_no
        return d


@dataclass
class ParseResult:
    """Egy .docx feldolgozásának eredménye."""
    file_path: str = ""
    measurements: List[Measurement] = field(default_factory=list)
    chapters: List[ChapterResult] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class LoadReport:
    """Több fájl betöltésének összegzése."""
    measurements: List[Measurement] = field(default_factory=list)
    chapters: List[ChapterResult] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    file_warnings: List[Tuple[str, str]] = field(default_factory=list)  # (fájl, hiba)
    files: List[str] = field(default_factory=list)

    def all_issues(self):
        # type: () -> List[Tuple[Measurement, Issue]]
        out = []
        for m in self.measurements:
            for iss in m.issues:
                out.append((m, iss))
        return out


def fmt_num(value, decimals=1):
    # type: (float, int) -> str
    """Szám formázása tizedesponttal, rövidített végződésekkel."""
    if value is None:
        return ""
    if abs(value) < 10 ** (-(decimals + 2)):
        value = 0.0
    txt = ("%." + str(decimals) + "f") % value
    if "." in txt:
        txt = txt.rstrip("0").rstrip(".")
    if txt == "-0":
        txt = "0"
    return txt


def fmt_signed(value, decimals=1):
    # type: (float, int) -> str
    if value is None:
        return ""
    if abs(value) < 10 ** (-(decimals + 2)):
        value = 0.0
    txt = ("%." + str(decimals) + "f") % value
    if txt.startswith("-0") and float(txt) == 0:
        txt = txt[1:]
    if value > 0 and not txt.startswith("+"):
        txt = "+" + txt
    return txt
