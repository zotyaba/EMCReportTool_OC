# -*- coding: utf-8 -*-
"""HW config / Test config normaliz?l?s."""
from __future__ import annotations

import re

_CFG_RE = re.compile(
    r"^(?:"
    r"all[_\- ]?harness|"
    r"bat[a-z0-9_\-]*|"
    r"ign|"
    r"side[_\- ]?[a-z]|"
    r"common|"
    r"50\s*mm|"
    r"veh(?:i)?[_\- ]?conn|"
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
    "vehiconn": "VEH_Conn",
    "can": "CAN",
    "ac": "AC",
    "dc": "DC",
    "stby": "STBY",
    "standby": "STBY",
    "gnd": "GND",
    "pe": "PE",
}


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

