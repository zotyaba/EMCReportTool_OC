# -*- coding: utf-8 -*-
"""Adat-ellenőrzés: heading / mappanév / paramétertábla / eredménytábla.

Csak ELTÉRÉST jelez, hiányt nem. A heading a mérvadó.
"""
from __future__ import annotations

import re

from . import paramparse
from .model import Issue

_EROS = "erős"
_GYENGE = "gyenge"


def _add(issues, weight, field, heading_val="", folder_val="", param_val="",
         result_val="", note=""):
    # type: (list, str, str, str, str, str, str, str) -> None
    key = (weight, field, heading_val, folder_val, param_val, result_val)
    for existing in issues:
        if (existing.weight, existing.field, existing.heading_val,
                existing.folder_val, existing.param_val, existing.result_val) == key:
            return
    issues.append(Issue(weight=weight, field=field, heading_val=heading_val,
                        folder_val=folder_val, param_val=param_val,
                        result_val=result_val, note=note))


def _freq(text):
    low, high, _disp = paramparse.parse_freq_range(text)
    if low is None or high is None:
        return None
    return (low, high)


def _freq_equal(a, b, tol=0.001):
    if a is None or b is None:
        return True
    return abs(a[0] - b[0]) <= tol and abs(a[1] - b[1]) <= tol


def _rbw_hz(text):
    if not text:
        return None
    match = re.search(r"([\d.,]+)\s*([kMG]?)Hz", text, re.I)
    if not match:
        return None
    try:
        value = float(match.group(1).replace(",", "."))
    except ValueError:
        return None
    unit = match.group(2).upper()
    factor = {"K": 1e3, "M": 1e6, "G": 1e9, "": 1.0}.get(unit, 1.0)
    return value * factor


def _rbw_equal(a, b):
    if not a or not b:
        return True
    ha, hb = _rbw_hz(a), _rbw_hz(b)
    if ha is not None and hb is not None:
        return abs(ha - hb) <= max(1.0, 0.001 * max(ha, hb))
    return _norm(a) == _norm(b)


def _norm(text):
    return re.sub(r"[\s_\-]+", "", (text or "").lower())


def _det_set(values):
    return set(paramparse.canon_detector(v) for v in values if v)


def _mode_norm(text):
    low = (text or "").strip().lower()
    low = re.sub(r"^mode[_ ]?", "mode", low)
    return re.sub(r"[\s_]+", "", low)


def _test_norm(text):
    return re.sub(r"[\s_\-]+", "_", (text or "").strip().upper()).strip("_")


def _hw_tokens(text):
    return set(t for t in re.split(r"[^A-Za-z0-9]+", (text or "").upper()) if t)


def check_measurement(m):
    # type: (object) -> list
    """Kitölti a Measurement.issues listát és az Adat-ellenőrzés paramétert."""
    heading = m.heading_params or paramparse.parse_heading(
        m.heading_title or m.heading_text)
    folder = m.folder_params or paramparse.parse_folder(m.folder_name)
    table = m.table_params or {}
    issues = []

    # --- frekvencia -------------------------------------------------
    h_freq = _freq(heading.get("Frequency range", ""))
    f_freq = _freq(folder.get("Frequency range", ""))
    t_freq = _freq(table.get("Frequency range", ""))
    if h_freq and f_freq and not _freq_equal(h_freq, f_freq):
        _add(issues, _EROS, "Frekvencia",
             heading_val=heading.get("Frequency range", ""),
             folder_val=folder.get("Frequency range", ""))
    if h_freq and t_freq and not _freq_equal(h_freq, t_freq):
        _add(issues, _EROS, "Frekvencia",
             heading_val=heading.get("Frequency range", ""),
             param_val=table.get("Frequency range", ""))
    if not h_freq and f_freq and t_freq and not _freq_equal(f_freq, t_freq):
        _add(issues, _EROS, "Frekvencia", folder_val=folder.get("Frequency range", ""),
             param_val=table.get("Frequency range", ""))

    # --- RBW --------------------------------------------------------
    h_rbw = heading.get("RBW", "")
    f_rbw = folder.get("RBW", "")
    t_rbw = table.get("RBW", "")
    r_rbw = m.result_rbw
    if h_rbw and f_rbw and not _rbw_equal(h_rbw, f_rbw):
        _add(issues, _EROS, "RBW", heading_val=h_rbw, folder_val=f_rbw)
    if t_rbw and f_rbw and not _rbw_equal(t_rbw, f_rbw):
        _add(issues, _EROS, "RBW", param_val=t_rbw, folder_val=f_rbw)
    if t_rbw and r_rbw and not _rbw_equal(t_rbw, r_rbw):
        _add(issues, _EROS, "RBW", param_val=t_rbw, result_val=r_rbw)
    if f_rbw and r_rbw and not _rbw_equal(f_rbw, r_rbw):
        _add(issues, _EROS, "RBW", folder_val=f_rbw, result_val=r_rbw)

    # --- detektorok -------------------------------------------------
    h_dets = _det_set(paramparse.parse_detector_list(m.heading_title or m.heading_text))
    f_dets = _det_set(paramparse.detectors_from_folder(m.folder_name))
    r_dets = _det_set(m.result_detectors)
    if h_dets and f_dets and h_dets != f_dets:
        _add(issues, _EROS, "Detektor",
             heading_val=", ".join(sorted(h_dets)),
             folder_val=", ".join(sorted(f_dets)))
    if h_dets and r_dets and h_dets != r_dets:
        _add(issues, _EROS, "Detektor",
             heading_val=", ".join(sorted(h_dets)),
             result_val=", ".join(sorted(r_dets)))
    if f_dets and r_dets and f_dets != r_dets:
        _add(issues, _EROS, "Detektor",
             folder_val=", ".join(sorted(f_dets)),
             result_val=", ".join(sorted(r_dets)))

    # --- teszt, mód, HW config -------------------------------------
    h_test = heading.get("Test", "")
    f_test = folder.get("Test", "")
    if h_test and f_test and _test_norm(h_test) != _test_norm(f_test):
        _add(issues, _EROS, "Teszt", heading_val=h_test, folder_val=f_test)

    h_mode = heading.get("DUT mode", "")
    f_mode = folder.get("DUT mode", "")
    if h_mode and f_mode and _mode_norm(h_mode) != _mode_norm(f_mode):
        _add(issues, _EROS, "DUT mód", heading_val=h_mode, folder_val=f_mode)

    h_hw = heading.get("HW config", "")
    f_hw = folder.get("HW config", "")
    if h_hw and f_hw:
        h_family = paramparse.hw_family(h_hw)
        f_family = paramparse.hw_family(f_hw)
        if h_family != f_family:
            _add(issues, _EROS, "HW config", heading_val=h_hw, folder_val=f_hw)

    # --- port / polarizáció ----------------------------------------
    h_port = heading.get("Port", "")
    f_port = folder.get("Port", "")
    if h_port and f_port and _norm(h_port) != _norm(f_port):
        _add(issues, _EROS, "Port/Polarizáció", heading_val=h_port, folder_val=f_port)
    h_pol = heading.get("Polarization", "")
    f_pol = folder.get("Polarization", "")
    if h_pol and f_pol and _norm(h_pol) != _norm(f_pol):
        _add(issues, _EROS, "Port/Polarizáció", heading_val=h_pol, folder_val=f_pol)

    # --- gyenge: setup, test config, HW ---------------------------
    h_setup = heading.get("Setup", "")
    f_setup = folder.get("Setup", "")
    if h_setup and f_setup and _norm(h_setup) != _norm(f_setup):
        _add(issues, _GYENGE, "Setup", heading_val=h_setup, folder_val=f_setup)

    h_cfg = heading.get("Test config", "")
    f_cfg = folder.get("Test config", "")
    if h_cfg and f_cfg:
        h_set = set(normalize for normalize in
                    (paramparse.normalize_test_config(x.strip()) for x in h_cfg.split(",")) if normalize)
        f_set = set(normalize for normalize in
                    (paramparse.normalize_test_config(x.strip()) for x in f_cfg.split(",")) if normalize)
        if h_set and f_set and h_set != f_set:
            _add(issues, _GYENGE, "Test config", heading_val=h_cfg, folder_val=f_cfg)

    h_hw_name = heading.get("HW", "")
    f_hw_name = folder.get("HW", "")
    if h_hw_name and f_hw_name and _hw_tokens(h_hw_name) != _hw_tokens(f_hw_name):
        _add(issues, _GYENGE, "HW", heading_val=h_hw_name, folder_val=f_hw_name)

    h_extra = heading.get("Heading extra", "")
    if h_extra and m.folder_name:
        tokens = [t for t in re.split(r"[^A-Za-z0-9]+", h_extra) if len(t) >= 3]
        if tokens and not any(t.lower() in m.folder_name.lower() for t in tokens):
            _add(issues, _GYENGE, "Heading extra", heading_val=h_extra,
                 folder_val=m.folder_name)

    # --- eredmény-előjel -------------------------------------------
    for band in m.bands:
        if not band.per_detector:
            continue
        up = (band.verdict or "").upper()
        if up.startswith("PASS") and any(v > 1e-9 for v in band.per_detector.values()):
            worst_det = max(band.per_detector, key=lambda d: band.per_detector[d])
            _add(issues, _EROS, "Eredmény-előjel",
                 result_val="PASS, de %s = %+.2f dB (túllépés)" %
                            (worst_det, band.per_detector[worst_det]),
                 note="A(z) '%s' sáv." % band.name)
        elif up.startswith("FAIL") and all(v < -1e-9 for v in band.per_detector.values()):
            _add(issues, _EROS, "Eredmény-előjel",
                 result_val="FAIL, de minden érték a limit alatt",
                 note="A(z) '%s' sáv." % band.name)

    # --- sáv a mért tartományon kívül ------------------------------
    measured = h_freq or t_freq or f_freq
    if measured:
        span = max(0.001, measured[1] - measured[0])
        tol = max(0.01, 0.01 * span)
        for band in m.bands:
            if band.f_low is None or band.f_high is None:
                continue
            if band.f_low < measured[0] - tol or band.f_high > measured[1] + tol:
                _add(issues, _GYENGE, "Sáv-tartomány",
                     result_val="%s (%s)" % (band.name, band.freq_text),
                     param_val=paramparse.format_freq(measured[0], measured[1]),
                     note="A sáv a mért frekvenciatartományon kívül esik.")

    m.issues = issues
    strong = any(i.weight == _EROS for i in issues)
    weak = any(i.weight == _GYENGE for i in issues)
    if strong:
        status = "ELTÉRÉS"
    elif weak:
        status = "Figyelmeztetés"
    else:
        status = "OK"
    m.params["Adat-ellenőrzés"] = status
    return issues
