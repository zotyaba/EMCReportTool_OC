# -*- coding: utf-8 -*-
"""Cím, mappanév és táblázat-paraméterek normalizálása.

A modul nem importálhat tkintert (GUI nélkül tesztelhető).
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Dict, List, Optional, Set, Tuple

from .model import canon_detector

# ---------------------------------------------------------------------------
# Alap regexek
# ---------------------------------------------------------------------------

_FREQ_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(GHz|MHz|kHz|Hz)?\s*[\u2013\u2014\-]\s*"
    r"(\d+(?:[.,]\d+)?)\s*(GHz|MHz|kHz|Hz)?",
    re.IGNORECASE)
_DATE_RE = re.compile(r"^\s*(\d{2})(\d{2})(\d{2})_(\d{2})(\d{2})")
_MODE_RE = re.compile(r"\bMode[_ ]?(\d+(?:\.\d+)?)\b", re.IGNORECASE)
_MODE_SHORT_RE = re.compile(r"\bM(\d+(?:p\d+)?)\b")
_MOD_RE = re.compile(r"\bMOD[_ ]?(\d+)\b", re.IGNORECASE)
_RBW_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(k|M|G)?Hz", re.IGNORECASE)
_DET_TOKEN_RE = re.compile(r"^(?:CAVG|QPAV|PKAV|QP|PK|AV|RMS)$", re.IGNORECASE)
_HEADING_NUM_RE = re.compile(r"^\s*\d+(?:\.\d+)*\s+")

TEST_NAMES = [
    "RE_BIC", "RE_BIC_", "RE", "CE", "AN", "CP", "ALSE", "BCI", "ESD",
    "RI", "RADIATED", "CONDUCTED", "EMISSION", "IMMUNITY",
]

# Szűk minta a kábel-/mérési konfigurációra. Szándékosan NEM tartalmazza
# a HWA/RWA hardver-neveket.
_CFG_RE = re.compile(
    r"^(?:"
    r"all[_\- ]?harness|"
    r"bat[a-z0-9_\-]*|"
    r"ign|"
    r"side[_\- ]?[a-z]|"
    r"common|"
    r"50\s*mm|"
    r"veh[_\- ]?conn|"
    r"can|"
    r"ac|dc|"
    r"lin|lisn|amn|"
    r"gnd|pe|"
    r"shielded|unshielded|"
    r"harness|"
    r"table|floor|"
    r"dut[_\- ]?on|dut[_\- ]?off|"
    r"stby|standby|"
    r"acc|kl15|kl30"
    r")$", re.IGNORECASE)

_CFG_CANON = {
    "all_harness": "All_harness",
    "allharness": "All_harness",
    "ign": "IGN",
    "common": "Common",
    "50mm": "50mm",
    "veh_conn": "VEH_Conn",
    "vehconn": "VEH_Conn",
    "can": "CAN",
    "ac": "AC",
    "dc": "DC",
    "stby": "STBY",
    "standby": "STBY",
    "gnd": "GND",
    "pe": "PE",
}

_MOD_KEYWORDS = re.compile(
    r"\b(CW|AM|PM|FM|PULSE|PULSED|1\s*kHz|80\s*%|"
    r"1\s*MHz|BCI|ALSE|ESD|ANTENNA)\b", re.IGNORECASE)

_MOD_ONLY = re.compile(
    r"\b(CW|AM|PM|FM|PULSE|PULSED|1\s*kHz|80\s*%|1\s*MHz)\b",
    re.IGNORECASE)


def _num(text):
    # type: (str) -> float
    return float(text.replace(",", "."))


def trim_num(value):
    # type: (float) -> str
    """Szám rövid formázása (tizedesponttal)."""
    if value is None:
        return ""
    txt = ("%.6f" % value).rstrip("0").rstrip(".")
    return txt if txt not in ("", "-0") else "0"


def _to_mhz(value, unit):
    # type: (float, str) -> float
    """Érték átszámítása MHz-re."""
    unit = (unit or "mhz").lower()
    if unit == "khz":
        return value / 1000.0
    if unit == "ghz":
        return value * 1000.0
    if unit == "hz":
        return value / 1000000.0
    return value


# ---------------------------------------------------------------------------
# Frekvencia
# ---------------------------------------------------------------------------

def parse_freq_range(text, default_unit="MHz"):
    # type: (str, str) -> Tuple[Optional[float], Optional[float], str]
    """Frekvenciatartomány kinyerése MHz-re átszámolva.

    Visszaad: (low_mhz, high_mhz, megjelenítési szöveg). Ha nincs találat,
    (None, None, "").
    """
    if not text:
        return None, None, ""
    match = _FREQ_RE.search(text)
    if not match:
        return None, None, ""
    low = _num(match.group(1))
    high = _num(match.group(3))
    unit_low = (match.group(2) or match.group(4) or default_unit or "MHz").lower()
    unit_high = (match.group(4) or match.group(2) or default_unit or "MHz").lower()
    factor_low = 1.0
    if unit_low == "khz":
        factor_low = 0.001
    elif unit_low == "ghz":
        factor_low = 1000.0
    elif unit_low == "hz":
        factor_low = 0.000001
    factor_high = 1.0
    if unit_high == "khz":
        factor_high = 0.001
    elif unit_high == "ghz":
        factor_high = 1000.0
    elif unit_high == "hz":
        factor_high = 0.000001
    low *= factor_low
    high *= factor_high
    if low > high:
        low, high = high, low
    return low, high, format_freq(low, high)


def format_freq(low, high):
    # type: (float, float) -> str
    """Frekvenciatartomány formázása (lehetőleg MHz-ben)."""
    if low is None or high is None:
        return ""
    if high >= 1000.0 and low >= 1000.0:
        return "%s \u2013 %s GHz" % (trim_num(low / 1000.0), trim_num(high / 1000.0))
    if high < 0.001:
        return "%s \u2013 %s Hz" % (trim_num(low * 1e6), trim_num(high * 1e6))
    if high < 1.0:
        return "%s \u2013 %s kHz" % (trim_num(low * 1000.0), trim_num(high * 1000.0))
    return "%s \u2013 %s MHz" % (trim_num(low), trim_num(high))


def normalize_rbw(text):
    # type: (str) -> str
    """RBW szöveg egységesítése, pl. '120kHz' -> '120 kHz'."""
    if not text:
        return ""
    match = _RBW_RE.search(text)
    if not match:
        return text.strip()
    value = _num(match.group(1))
    unit = match.group(2) or ""
    unit = {"k": "k", "m": "M", "g": "G"}.get(unit.lower(), unit)
    return ("%s %sHz" % (trim_num(value), unit)).strip()


# ---------------------------------------------------------------------------
# Detektorok
# ---------------------------------------------------------------------------

def parse_detector_list(text):
    # type: (str) -> List[str]
    """Detektorok kinyerése szövegből (pl. 'QPAV', '[QP]', 'AV/QP')."""
    if not text:
        return []
    out = []
    # először a szögletes/zárójeles jelölések
    for group in re.findall(r"[\[\(]([^\]\)]+)[\]\)]", text):
        for part in re.split(r"[,/; ]+", group):
            det = canon_detector(part)
            if det and det not in out and re.match(r"^[A-Z]{2,5}$", det):
                out.append(det)
    # majd a tokenek
    for token in re.split(r"[^A-Za-z]+", text.upper()):
        if token in ("QPAV", "PKAV"):
            for det in ("QP", "AV") if token == "QPAV" else ("PK", "AV"):
                if det not in out:
                    out.append(det)
        elif token in ("CAVG", "QP", "PK", "AV", "RMS"):
            det = canon_detector(token)
            if det not in out:
                out.append(det)
    return out


def detectors_from_folder(name):
    # type: (str) -> List[str]
    """Detektorok a mappanévből (QPAV, PKAV, _QP_, _AV_ stb.)."""
    if not name:
        return []
    out = []
    for token in re.split(r"[_]+", name):
        up = token.upper()
        if up in ("QPAV", "PKAV"):
            for det in (("QP", "AV") if up == "QPAV" else ("PK", "AV")):
                if det not in out:
                    out.append(det)
        elif up in ("CAVG", "QP", "PK", "AV", "RMS"):
            det = canon_detector(up)
            if det not in out:
                out.append(det)
    return out


def detectors_from_legend(text):
    # type: (str) -> List[str]
    if not text:
        return []
    out = []
    for match in re.finditer(r"\(([A-Za-z\-]+)\)", text):
        det = canon_detector(match.group(1))
        if det and det not in out and len(det) <= 5:
            out.append(det)
    return out


def detectors_from_result_header(header):
    # type: (str) -> List[str]
    """Eredménytábla fejlécéből detektorok ('120 kHz AV margin/deviation')."""
    if not header:
        return []
    out = []
    for match in re.finditer(r"([A-Za-z][A-Za-z0-9\-]*)\s*(?:margin|deviation)", header, re.I):
        det = canon_detector(match.group(1))
        if det in ("QP", "PK", "AV", "RMS", "CAVG") or len(det) <= 5:
            if det not in out:
                out.append(det)
    return out


# ---------------------------------------------------------------------------
# HW config / Test config
# ---------------------------------------------------------------------------

def normalize_hw_config(value):
    # type: (str) -> str
    """HW config egységesítése: Original / MOD_n / Tuned."""
    if not value:
        return ""
    low = re.sub(r"[\s\-_]+", "", value.lower())
    if low in ("original", "origi", "orichk", "ori", "orig", "originalchk"):
        return "Original"
    if "tuned" in low:
        return "Tuned"
    match = re.match(r"^mod(?:ification)?(\d+(?:\.\d+)?)$", low)
    if match:
        return "MOD_" + match.group(1)
    return value.strip()


def hw_family(value):
    # type: (str) -> str
    """HW config család: Original / Tuned / MODn."""
    if not value:
        return ""
    norm = normalize_hw_config(value)
    if norm in ("Original", "Tuned"):
        return norm
    if norm.startswith("MOD"):
        return "MODn"
    return norm


def is_test_config(value):
    # type: (str) -> bool
    if not value:
        return False
    return bool(_CFG_RE.match(value.strip()))


def normalize_test_config(value):
    # type: (str) -> str
    if not value:
        return ""
    low = value.strip().lower()
    compact = re.sub(r"[\s\-]+", "_", low)
    if compact in _CFG_CANON:
        return _CFG_CANON[compact]
    if compact.startswith("bat"):
        return "BAT" + value.strip()[3:].upper().replace(" ", "_")
    if compact.startswith("side_"):
        return "side_" + compact[-1].upper()
    return value.strip()


# ---------------------------------------------------------------------------
# Cím
# ---------------------------------------------------------------------------

def split_heading(text):
    # type: (str) -> Tuple[str, str]
    """A címsor kettéválasztása a teszt-részre és a projekt-részre.

    A frekvenciatartomány belsejében lévő gondolatjelet nem tekinti
    elválasztónak.
    """
    text = (text or "").strip()
    freq_match = _FREQ_RE.search(text)
    protected = freq_match.span() if freq_match else None
    for match in re.finditer(r"\s+[\u2013\u2014]\s+", text):
        if protected and protected[0] <= match.start() < protected[1]:
            continue
        return text[:match.start()].strip(), text[match.end():].strip()
    # tartalék: " - " elválasztó
    for match in re.finditer(r"\s+-\s+", text):
        if protected and protected[0] <= match.start() < protected[1]:
            continue
        return text[:match.start()].strip(), text[match.end():].strip()
    return text, ""


def clean_heading(text):
    # type: (str) -> Tuple[str, str]
    """Visszaad: (szöveg szám nélkül, szövegben talált szám)."""
    text = (text or "").strip()
    match = _HEADING_NUM_RE.match(text)
    if match:
        return text[match.end():].strip(), match.group(0).strip()
    return text, ""


def parse_heading(text):
    # type: (str) -> Dict[str, object]
    """Címsorból nyert paraméterek."""
    raw = (text or "").strip()
    body, manual_no = clean_heading(raw)
    left, right = split_heading(body)
    left_parts = [p.strip() for p in left.split(",") if p.strip()]
    right_parts = [p.strip() for p in right.split(",") if p.strip()]

    params = {}
    detectors = []
    test_config = []
    extras = []
    test = ""
    if left_parts:
        test = left_parts[0].strip().rstrip(":")
        test = test.replace(" ", "_") if test.upper().startswith("RE ") else test
    params["Test"] = test

    low = high = None
    freq_text = ""
    for part in left_parts[1:]:
        flow, fhigh, fdisp = parse_freq_range(part)
        if flow is not None and not freq_text:
            low, high, freq_text = flow, fhigh, fdisp
            continue
        if re.match(r"^[\[\(].*[\]\)]$", part):
            for det in parse_detector_list(part):
                if det not in detectors:
                    detectors.append(det)
            continue
        upper = part.upper()
        if upper in ("HORIZONTAL", "VERTICAL"):
            params["Polarization"] = part.title()
            continue
        if re.match(r"^\d+(?:[.,]\d+)?\s*mm$", part, re.I):
            params["Setup"] = part
            continue
        if is_test_config(part):
            canon = normalize_test_config(part)
            if canon not in test_config:
                test_config.append(canon)
            if re.match(r"^(ign|bat|all[_\- ]?harness|veh|can|common)", part, re.I):
                params.setdefault("Port", canon)
            continue
        extras.append(part)

    if freq_text:
        params["Frequency range"] = freq_text
    if detectors:
        params["Detector(s)"] = ", ".join(detectors)

    if right_parts:
        params["Project"] = right_parts[0]
        for part in right_parts[1:]:
            mode_match = _MODE_RE.search(part) or _MODE_SHORT_RE.search(part)
            if mode_match and "DUT mode" not in params:
                if part.upper().startswith("M") and not part.upper().startswith("MODE"):
                    params["DUT mode"] = "Mode" + part[1:].replace("p", ".")
                else:
                    params["DUT mode"] = "Mode" + mode_match.group(1)
                continue
            if re.search(r"origi|orichk|tuned|^mod", part, re.I):
                params["HW config"] = normalize_hw_config(part)
                continue
            if re.search(r"\b(HWA|RWA)\b", part, re.I):
                params["HW"] = part
                continue
            if is_test_config(part):
                canon = normalize_test_config(part)
                if canon not in test_config:
                    test_config.append(canon)
                continue
            extras.append(part)

    if test_config:
        params["Test config"] = ", ".join(test_config)
    if extras:
        params["Heading extra"] = ", ".join(extras)
    if manual_no:
        params["_manual_no"] = manual_no
    return params


# ---------------------------------------------------------------------------
# Mappanév
# ---------------------------------------------------------------------------

def parse_date(name):
    # type: (str) -> Optional[datetime]
    """A mappanév eleji yymmdd_HHMM dátumból datetime."""
    if not name:
        return None
    match = _DATE_RE.match(name)
    if not match:
        return None
    yy, mm, dd, hh, mi = [int(g) for g in match.groups()]
    try:
        return datetime(2000 + yy, mm, dd, hh, mi)
    except ValueError:
        return None


def parse_folder(name):
    # type: (str) -> Dict[str, str]
    """Mappan?vb?l nyert param?terek (normaliz?lva, regex-alapon)."""
    out = {}
    if not name:
        return out
    clean = re.sub(r"\s+", " ", name).strip()
    date = parse_date(clean)
    if date:
        out["Date"] = date.strftime("%Y-%m-%d %H:%M")

    # Frekvenciatartom?ny (pl. 0.15-30MHz, 150kHz-30MHz)
    freq_span = None
    freq_match = re.search(
        r"(\d+(?:[.,]\d+)?)\s*(GHz|MHz|kHz)?\s*-\s*"
        r"(\d+(?:[.,]\d+)?)\s*(GHz|MHz|kHz)", clean, re.I)
    if freq_match:
        low = _num(freq_match.group(1))
        high = _num(freq_match.group(3))
        unit_low = (freq_match.group(2) or freq_match.group(4)).lower()
        unit_high = freq_match.group(4).lower()
        low = _to_mhz(low, unit_low)
        high = _to_mhz(high, unit_high)
        if low > high:
            low, high = high, low
        out["Frequency range"] = format_freq(low, high)
        freq_span = freq_match.span()

    # RBW (a frekvenciatartom?nyon k?v?l)
    for match in re.finditer(r"(\d+(?:[.,]\d+)?)\s*(kHz|MHz)(?![a-zA-Z])", clean, re.I):
        if freq_span and not (match.end() <= freq_span[0] or match.start() >= freq_span[1]):
            continue
        out["RBW"] = normalize_rbw(match.group(0))
        break

    # Detektorok
    dets = []
    for match in re.finditer(r"(?<![A-Za-z0-9])(QPAV|PKAV|CAVG|RMS|QP|PK|AV)(?![A-Za-z0-9])", clean, re.I):
        for det in parse_detector_list(match.group(1)):
            if det not in dets:
                dets.append(det)
    if dets:
        out["Detector(s)"] = ", ".join(dets)

    # DUT m?d
    mode_match = re.search(r"(?<![A-Za-z0-9])(Mode_?\d+(?:[.,]\d+)?)(?![A-Za-z0-9])", clean, re.I)
    if mode_match:
        value = re.sub(r"(?i)^mode[_]?", "", mode_match.group(1)).replace(",", ".")
        out["DUT mode"] = "Mode" + value
    else:
        short = re.search(r"(?<![A-Za-z0-9])(M\d+(?:p\d+)?)(?![A-Za-z0-9])", clean)
        if short:
            out["DUT mode"] = "Mode" + short.group(1)[1:].replace("p", ".")

    # HW config
    hw_match = re.search(
        r"(?<![A-Za-z0-9])(Original|Origi|Ori_Chk|OriChk|Tuned[A-Za-z0-9_]*|MOD_?\d+)(?![A-Za-z0-9])",
        clean, re.I)
    if hw_match:
        out["HW config"] = normalize_hw_config(hw_match.group(1))

    # Teszt
    test_match = re.search(r"(?<![A-Za-z0-9])(RE_BIC|ALSE|BCI|ESD|AN|CP|RE|CE)(?![A-Za-z0-9])", clean, re.I)
    if test_match:
        out["Test"] = test_match.group(1).upper()

    # Test config (BAT-_A, side_B, Common, IGN, ...)
    cfg_tokens = []
    for match in re.finditer(
            r"(?<![A-Za-z0-9])(All_harness|BAT[-_]+[A-Za-z0-9]+|BAT[A-Za-z0-9]+|side_[A-Za-z]|"
            r"Common|IGN|VEH_Conn|CAN|AC|DC|STBY|Standby)(?![A-Za-z0-9])", clean, re.I):
        canon = normalize_test_config(match.group(1))
        if canon not in cfg_tokens:
            cfg_tokens.append(canon)
    if cfg_tokens:
        out["Test config"] = ", ".join(cfg_tokens)
        out["Port"] = cfg_tokens[0]

    # Setup (50mm, 5A)
    setup = re.search(r"(?<![A-Za-z0-9])(\d+mm|\d+A)(?![A-Za-z0-9])", clean, re.I)
    if setup:
        out["Setup"] = setup.group(1)

    # Polariz?ci?
    pol = re.search(r"(?<![A-Za-z0-9])(Horizontal|Vertical)(?![A-Za-z0-9])", clean, re.I)
    if pol:
        out["Polarization"] = pol.group(1).title()

    # HW nevek
    upper = clean.upper()
    if "HWA" in upper and "RWA" in upper:
        out["HW"] = "HWA + RWA"
    elif "HWA" in upper:
        out["HW"] = "HWA"
    elif "RWA" in upper:
        out["HW"] = "RWA"

    # Projekt
    project = re.search(r"(?<![A-Za-z0-9])(R\d+[A-Z]?\d*[A-Z]*)(?![A-Za-z0-9])", clean, re.I)
    if project:
        out["Project"] = project.group(1)
    return out


def extract_rbw_from_header(header):
    # type: (str) -> str
    if not header:
        return ""
    match = _RBW_RE.search(header)
    return normalize_rbw(match.group(0)) if match else ""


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
