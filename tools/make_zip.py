# -*- coding: utf-8 -*-
"""Átadható zip elkészítése (dist/emc_analyzer.zip)."""
from __future__ import annotations

import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")


def collect():
    files = ["run.bat", "README_HU.md", "docs/SPEC.md", "CHANGELOG.md",
             "FINAL_REPORT.md", "DECISIONS.md", "ENV_NOTES.md"]
    package = os.path.join(ROOT, "emc_analyzer")
    for name in sorted(os.listdir(package)):
        if name.endswith(".py"):
            files.append(os.path.join("emc_analyzer", name))
    return [path for path in files
            if os.path.exists(os.path.join(ROOT, path))]


def main():
    os.makedirs(DIST, exist_ok=True)
    target = os.path.join(DIST, "emc_analyzer.zip")
    files = collect()
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
        for relative in files:
            zf.write(os.path.join(ROOT, relative), relative)
    readme = (
        "\ufeffEMC Test Report Analyzer - kicsomagolasi utmutato\n"
        "=====================================================\n\n"
        "1. Csomagolja ki ezt a zipet egy irhato mappaba (pl. C:\\EMCReportTool).\n"
        "2. Windowson kattintson a run.bat fajlra.\n"
        "3. Ha a Python nincs a PATH-ban, telepitse a Python 3.8+ verziot,\n"
        "   vagy hasznalja a kulon letoltheto hordozhato csomagot.\n\n"
        "A program nem telepit semmit, csak a Python standard konyvtarat hasznalja.\n"
        "A reszletes utmutato: README_HU.md\n"
    )
    with open(os.path.join(DIST, "kicsomagol.txt"), "w", encoding="utf-8") as handle:
        handle.write(readme)
    with zipfile.ZipFile(target) as zf:
        bad = zf.testzip()
        if bad:
            raise SystemExit("Hibas zip bejegyzes: %s" % bad)
        names = set(zf.namelist())
        if "run.bat" not in names or "emc_analyzer/__main__.py" not in names:
            raise SystemExit("A zip nem tartalmazza a szukseges fajlokat.")
    print(target)
    print("Fajlok: %d, meret: %d byte" % (len(files), os.path.getsize(target)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
