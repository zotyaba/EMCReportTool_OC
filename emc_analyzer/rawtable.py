# -*- coding: utf-8 -*-
"""Nyers m?r?si adatok t?bl?zata (export)."""
from __future__ import annotations

from typing import Iterable

from .model import fmt_num
from .table_model import FAIL_COLOR, PASS_COLOR, Cell, Table, cell, line

RAW_COLUMNS = [
    "Heading", "Test", "Date", "DUT mode", "HW config", "Test config", "Port",
    "Polarization", "RBW", "Frequency range", "Band", "Detector", "Dev (dB)",
    "Verdict", "Adat-ellenőrzés", "File", "Folder name",
]


def measurements_table(measurements):
    # type: (Iterable[object]) -> Table
    header = [cell(name, bold=True) for name in RAW_COLUMNS]
    body = []
    for m in measurements:
        for band in m.bands:
            for det, dev in band.per_detector.items():
                values = [
                    m.heading_no, m.test_name, m.date_text,
                    m.params.get("DUT mode", ""), m.params.get("HW config", ""),
                    m.params.get("Test config", ""), m.params.get("Port", ""),
                    m.params.get("Polarization", ""), m.params.get("RBW", ""),
                    m.params.get("Frequency range", ""), band.name, det,
                ]
                row = [cell(v) for v in values]
                color = FAIL_COLOR if dev > 1e-9 else PASS_COLOR
                row.append(Cell(lines=[line("%s" % fmt_num(dev, 2), color)],
                                number=dev, align="right"))
                row.append(cell(band.verdict, color))
                row.append(cell(m.params.get("Adat-ellenőrzés", "OK")))
                row.append(cell(m.file_name))
                row.append(cell(m.folder_name))
                body.append(row)
    return Table(header_rows=[header], body_rows=body, title="Nyers mérési adatok")
