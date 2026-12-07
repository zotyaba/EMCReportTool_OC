# -*- coding: utf-8 -*-
"""Fájlok és mappák betöltése, folyamatjelzéssel."""
from __future__ import annotations

import os
from typing import Iterable, List, Optional

from .docx_parser import DocxError, parse_docx
from .model import LoadReport


def is_supported(path):
    # type: (str) -> bool
    """Jelenleg a .docx támogatott; a bővítés helye kiterjesztés-alapú."""
    return path.lower().endswith(".docx")


def collect_docx(paths):
    # type: (Iterable[str]) -> List[str]
    """Fájlok és mappák (rekurzív) összegyűjtése, duplikátum nélkül."""
    found = []
    for path in paths:
        if not path:
            continue
        if os.path.isdir(path):
            for root, _dirs, files in os.walk(path):
                for name in files:
                    if is_supported(name) and not name.startswith("~$"):
                        found.append(os.path.abspath(os.path.join(root, name)))
        elif is_supported(path) and os.path.isfile(path):
            found.append(os.path.abspath(path))
    seen = set()
    out = []
    for path in sorted(found):
        if path not in seen:
            seen.add(path)
            out.append(path)
    return out


def load_files(paths, progress=None):
    # type: (Iterable[str], object) -> LoadReport
    """Fájlok betöltése; hiba esetén a többi fájl betöltődik."""
    report = LoadReport()
    files = collect_docx(paths)
    report.files = list(files)
    total = max(1, len(files))

    def report_progress(frac, message):
        if progress is not None:
            try:
                progress(frac, message)
            except Exception:
                pass

    for index, path in enumerate(files):
        base = index / float(total)
        span = 1.0 / float(total)

        def inner(frac, message, base=base, span=span, path=path):
            report_progress(base + span * max(0.0, min(1.0, frac)),
                            "%s: %s" % (os.path.basename(path), message))

        try:
            result = parse_docx(path, progress=inner)
        except DocxError as exc:
            report.file_warnings.append((path, str(exc)))
            report_progress(base + span, "Hiba: %s" % os.path.basename(path))
            continue
        except Exception as exc:  # váratlan hiba se állítsa le a betöltést
            report.file_warnings.append(
                (path, "Váratlan feldolgozási hiba: %s: %s" % (type(exc).__name__, exc)))
            report_progress(base + span, "Hiba: %s" % os.path.basename(path))
            continue
        for measurement in result.measurements:
            measurement.file_name = os.path.basename(path)
            measurement.file_path = os.path.abspath(path)
        for chapter in result.chapters:
            chapter.file_path = os.path.abspath(path)
        report.measurements.extend(result.measurements)
        report.chapters.extend(result.chapters)
        report.warnings.extend(result.warnings)
    report_progress(1.0, "Betöltés kész: %d mérés, %d fájl" %
                    (len(report.measurements), len(files)))
    return report


def load_one(path, progress=None):
    # type: (str, object) -> LoadReport
    return load_files([path], progress=progress)
