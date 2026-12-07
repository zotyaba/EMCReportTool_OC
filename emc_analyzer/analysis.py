# -*- coding: utf-8 -*-
"""Elemzés: szűrés, sáv-érték, worst/best, rangsor, ambient."""
from __future__ import annotations

from collections import Counter
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

MULTI_FIELDS = ("Test config", "Detector(s)")

DEFAULT_FILTER_FIELDS = [
    "HW config", "DUT mode", "Test config", "Port", "Polarization", "RBW",
    "Detector(s)", "Frequency range", "Setup", "HW", "Receiver",
    "Antenna", "Artificial Network", "Probe", "Attenuation",
    "Adat-ellenőrzés", "Chapter", "File", "Date",
]


def is_ambient(m):
    # type: (object) -> bool
    """Ambient (noise) mérés: DUT mód vagy a heading/mappanév alapján."""
    mode = (m.params.get("DUT mode", "") or "").lower()
    if "ambient" in mode or "noise" in mode:
        return True
    text = ((m.heading_text or "") + " " + (m.folder_name or "")).lower()
    return "ambient" in text or "noise" in text


def active_measurements(measurements, use_ambient=False):
    # type: (Iterable[object], bool) -> List[object]
    return [m for m in measurements if use_ambient or not is_ambient(m)]


def values_of(m, field):
    # type: (object, str) -> List[str]
    """Egy mérés adott dimenziója értékeinek listája (többértékes is)."""
    if field == "Test":
        return [m.test_name] if m.test_name else []
    if field == "Date":
        return [m.date_text] if m.date_text else []
    if field == "File":
        return [m.file_name] if m.file_name else []
    if field == "Chapter":
        return [m.chapter_no] if m.chapter_no else []
    value = (m.params.get(field, "") or "").strip()
    if not value:
        return []
    if field in MULTI_FIELDS:
        return [v.strip() for v in value.split(",") if v.strip()]
    return [value]


def field_value(m, field):
    # type: (object, str) -> str
    vals = values_of(m, field)
    return ", ".join(vals)


def match(m, selected, skip=None):
    # type: (object, Dict[str, set], Optional[str]) -> bool
    """A mérés megfelel-e a kiválasztott szűrőknek (ÉS dimenziónként, VAGY értékenként)."""
    for field, wanted in selected.items():
        if not wanted or field == skip:
            continue
        have = set(values_of(m, field))
        if not have:
            return False
        if not (have & set(wanted)):
            return False
    return True


def apply_filters(measurements, selected, use_ambient=False):
    # type: (Iterable[object], Dict[str, set], bool) -> List[object]
    return [m for m in measurements
            if (use_ambient or not is_ambient(m)) and match(m, selected)]


def collect_values(measurements, field, use_ambient=False):
    # type: (Iterable[object], str, bool) -> List[str]
    seen = set()
    for m in measurements:
        if is_ambient(m) and not use_ambient:
            continue
        for value in values_of(m, field):
            seen.add(value)
    return sorted(seen)


def cascading_counts(measurements, selected, field, use_ambient=False):
    # type: (Iterable[object], Dict[str, set], str, bool) -> List[Tuple[str, int]]
    """Értékek és találatszámok a többi szűrő figyelembevételével."""
    counts = Counter()
    for m in measurements:
        if is_ambient(m) and not use_ambient:
            continue
        if match(m, selected, skip=field):
            for value in values_of(m, field):
                counts[value] += 1
    return sorted(counts.items(), key=lambda item: item[0].lower())


def available_filter_fields(measurements):
    # type: (Iterable[object]) -> List[str]
    excluded = {"Step size", "Limit detector", "Limit-detektor"}
    present = set()
    for m in measurements:
        for key in m.params:
            if key not in excluded:
                present.add(key)
    fields = []
    for field in DEFAULT_FILTER_FIELDS:
        if field in present or field in ("Date", "File"):
            fields.append(field)
    for key in sorted(present):
        if key not in fields and not key.startswith("_") and key not in excluded:
            fields.append(key)
    return fields


# ---------------------------------------------------------------------------
# Sáv-értékek
# ---------------------------------------------------------------------------

def band_worst_map(measurements):
    # type: (Iterable[object]) -> Dict[Tuple[str, str], dict]
    """(Teszt, sáv) -> a legrosszabb érték az összes detektor/mérés közül."""
    out = {}  # type: Dict[Tuple[str, str], dict]
    for m in measurements:
        for band in m.bands:
            det, dev = band.worst()
            if dev is None:
                continue
            key = (m.test_name, band.name)
            current = out.get(key)
            if current is None or dev > current["dev"]:
                out[key] = {
                    "test": m.test_name,
                    "band": band.name,
                    "dev": dev,
                    "det": det,
                    "measurement": m,
                    "f_low": band.f_low,
                    "f_high": band.f_high,
                }
    return out


def band_values(measurements):
    # type: (Iterable[object]) -> List[dict]
    """Sáv-értékek listája, a legrosszabbtól a legjobbig rendezve."""
    values = list(band_worst_map(measurements).values())
    return sorted(values, key=lambda v: v["dev"], reverse=True)


def average_deviation(measurements):
    # type: (Iterable[object]) -> Optional[float]
    """A sáv-értékek számtani átlaga (alacsonyabb = jobb)."""
    values = band_worst_map(measurements)
    if not values:
        return None
    return sum(v["dev"] for v in values.values()) / float(len(values))


def worst_overall(measurements):
    # type: (Iterable[object]) -> Optional[dict]
    values = band_values(measurements)
    return values[0] if values else None


def best_overall(measurements):
    # type: (Iterable[object]) -> Optional[dict]
    values = band_values(measurements)
    return values[-1] if values else None


def fail_band_count(measurements):
    # type: (Iterable[object]) -> int
    values = band_worst_map(measurements)
    return sum(1 for v in values.values() if v["dev"] > 0)


# ---------------------------------------------------------------------------
# Worst / Best csoportosítás
# ---------------------------------------------------------------------------

def group_records(measurements, dimensions):
    # type: (Iterable[object], Sequence[str]) -> Dict[tuple, List[dict]]
    """Csoportosított előfordulások (minden sáv/detektor külön rekord)."""
    groups = {}  # type: Dict[tuple, List[dict]]
    for m in measurements:
        base = []
        for dim in dimensions:
            if dim == "Band":
                base.append(None)
            else:
                base.append(field_value(m, dim))
        for band in m.bands:
            if not band.per_detector:
                continue
            key_parts = list(base)
            for i, dim in enumerate(dimensions):
                if dim == "Band":
                    key_parts[i] = band.name
            key = tuple(key_parts)
            records = groups.setdefault(key, [])
            for det, dev in band.per_detector.items():
                records.append({
                    "measurement": m,
                    "band": band,
                    "det": det,
                    "dev": dev,
                    "group": key,
                })
    return groups


def worst_best_rows(measurements, dimensions, worst=True):
    # type: (Iterable[object], Sequence[str], bool) -> List[dict]
    """Csoportonként a legrosszabb (vagy legjobb) egyetlen érték."""
    groups = group_records(measurements, dimensions)
    rows = []
    for key, records in groups.items():
        if not records:
            continue
        best = max(records, key=lambda r: r["dev"]) if worst else min(
            records, key=lambda r: r["dev"])
        row = {
            "group": key,
            "values": list(key),
            "dev": best["dev"],
            "det": best["det"],
            "band": best["band"].name,
            "measurement": best["measurement"],
            "test": best["measurement"].test_name,
            "heading_no": best["measurement"].heading_no,
        }
        for i, dim in enumerate(dimensions):
            row[dim] = key[i]
        rows.append(row)
    rows.sort(key=lambda r: r["dev"], reverse=worst)
    return rows


# ---------------------------------------------------------------------------
# Rangsor
# ---------------------------------------------------------------------------

def ranking(measurements, dimensions):
    # type: (Iterable[object], Sequence[str]) -> List[dict]
    """Kombinációk rangsora lefedettséggel."""
    measurements = list(measurements)
    all_bands = band_worst_map(measurements)
    total_bands = len(all_bands)
    total_meas = len(measurements)
    groups = {}  # type: Dict[tuple, dict]
    for m in measurements:
        key = tuple(field_value(m, dim) for dim in dimensions)
        entry = groups.setdefault(key, {
            "key": key,
            "measurements": set(),
            "bands": {},
            "fail_bands": 0,
            "worst_record": None,
        })
        entry["measurements"].add(id(m))
        for band in m.bands:
            det, dev = band.worst()
            if dev is None:
                continue
            bkey = (m.test_name, band.name)
            entry["bands"][bkey] = max(dev, entry["bands"].get(bkey, dev))
            current = entry["worst_record"]
            if current is None or dev > current[3]:
                entry["worst_record"] = (m, band, det, dev)
    rows = []
    for key, entry in groups.items():
        values = list(entry["bands"].values())
        worst = max(values) if values else None
        avg = (sum(values) / float(len(values))) if values else None
        fail_count = sum(1 for v in values if v > 0)
        coverage_bands = len(entry["bands"])
        record = entry["worst_record"]
        row = {
            "key": key,
            "values": list(key),
            "worst": worst,
            "avg": avg,
            "fail_bands": fail_count,
            "band_count": coverage_bands,
            "measurement_count": len(entry["measurements"]),
            "coverage": (coverage_bands / float(total_bands)) if total_bands else 0.0,
            "coverage_meas": (len(entry["measurements"]) / float(total_meas))
            if total_meas else 0.0,
            "worst_measurement": record[0] if record else None,
            "worst_band": record[1].name if record else "",
            "worst_det": record[2] if record else "",
        }
        for i, dim in enumerate(dimensions):
            row[dim] = key[i]
        rows.append(row)
    return rows


def sort_ranking(rows, criterion):
    # type: (List[dict], str) -> List[dict]
    """Rendezés: 'worst', 'avg' vagy 'fails' szerint (legrosszabb elöl)."""
    if criterion == "avg":
        return sorted(rows, key=lambda r: (r["avg"] is None, r["avg"] or 0))
    if criterion == "fails":
        return sorted(rows, key=lambda r: (-(r["fail_bands"] or 0), -(r["worst"] or 0)))
    return sorted(rows, key=lambda r: (r["worst"] is None, -(r["worst"] or 0)))


def detector_devs(measurements, test=None):
    # type: (Iterable[object], Optional[str]) -> Dict[str, List[float]]
    """Detektoronkénti eltérések (summary detektor-sorokhoz)."""
    out = {}  # type: Dict[str, List[float]]
    for m in measurements:
        if test and m.test_name != test:
            continue
        for band in m.bands:
            for det, dev in band.per_detector.items():
                out.setdefault(det, []).append(dev)
    return out
