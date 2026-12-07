# -*- coding: utf-8 -*-
"""XLSX-író tesztek (saját zip + XML ellenőrzés)."""
from __future__ import annotations

import os
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

from emc_analyzer.model import BandResult, Measurement
from emc_analyzer.export import export_measurements_xlsx, export_tables, write_xlsx
from emc_analyzer.table_model import Table, cell
from emc_analyzer.tables import measurements_table

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def make_table():
    return Table(
        header_rows=[[cell("Band", bold=True), cell("Result", bold=True)]],
        body_rows=[[cell("FM"), cell("FAILED", "#E00000", True)],
                   [cell("MW"), cell("PASS", "#00B050")]],
        title="Teszt tábla",
    )


class XlsxTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="emc_xlsx_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_structure_and_values(self):
        path = os.path.join(self.tmp, "out.xlsx")
        write_xlsx(path, [("Summary", make_table())])
        self.assertTrue(os.path.exists(path))
        with zipfile.ZipFile(path) as zf:
            names = set(zf.namelist())
            for required in ("[Content_Types].xml", "_rels/.rels",
                             "xl/workbook.xml", "xl/_rels/workbook.xml.rels",
                             "xl/styles.xml", "xl/worksheets/sheet1.xml"):
                self.assertIn(required, names)
            for name in names:
                if name.endswith(".xml") or name.endswith(".rels"):
                    ET.fromstring(zf.read(name))  # érvényes XML
            sheet = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
            values = []
            for c in sheet.iter(NS + "c"):
                node = c.find(NS + "is/" + NS + "t")
                if node is not None:
                    values.append(node.text or "")
            self.assertIn("Band", values)
            self.assertIn("FAILED", values)
            styles = ET.fromstring(zf.read("xl/styles.xml"))
            self.assertGreaterEqual(len(styles.findall(".//" + NS + "cellXfs/" + NS + "xf")), 5)
            workbook = ET.fromstring(zf.read("xl/workbook.xml"))
            sheets = workbook.findall(".//" + NS + "sheet")
            self.assertEqual(sheets[0].get("name"), "Summary")

    def test_header_style_and_merges(self):
        table = Table(
            header_rows=[[cell("Összevont", colspan=2, bold=True)]],
            body_rows=[[cell("A"), cell("B")]],
        )
        path = os.path.join(self.tmp, "merge.xlsx")
        write_xlsx(path, [("M", table)])
        with zipfile.ZipFile(path) as zf:
            sheet = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
            first = sheet.find(".//" + NS + "c")
            self.assertEqual(first.get("s"), "1")
            merges = sheet.findall(".//" + NS + "mergeCell")
            self.assertEqual(len(merges), 1)
            self.assertEqual(merges[0].get("ref"), "A1:B1")

    def test_multi_sheet_unique_names(self):
        path = os.path.join(self.tmp, "multi.xlsx")
        tables = [make_table(), make_table(), make_table()]
        export_tables(path, tables)
        with zipfile.ZipFile(path) as zf:
            workbook = ET.fromstring(zf.read("xl/workbook.xml"))
            names = [s.get("name") for s in workbook.findall(".//" + NS + "sheet")]
            self.assertEqual(len(names), 3)
            self.assertEqual(len(set(names)), 3)
            self.assertIn("xl/worksheets/sheet3.xml", zf.namelist())

    def test_measurements_export(self):
        m = Measurement(
            params={"Test": "AN", "Adat-ellenőrzés": "OK"},
            bands=[BandResult(name="FM", per_detector={"QP": 2.5}, verdict="FAIL")],
            file_name="a.docx", folder_name="folder")
        m.heading_no = "3.1"
        m.date_text = "2026-01-01 10:00"
        path = os.path.join(self.tmp, "raw.xlsx")
        export_measurements_xlsx(path, [m])
        with zipfile.ZipFile(path) as zf:
            sheet = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
            numeric = [c for c in sheet.iter(NS + "c") if c.find(NS + "v") is not None]
            self.assertTrue(numeric)
            self.assertAlmostEqual(float(numeric[0].find(NS + "v").text), 2.5)

    def test_csv_from_raw(self):
        from emc_analyzer.table_model import write_csv
        m = Measurement(params={"Test": "AN"}, bands=[
            BandResult(name="FM", per_detector={"QP": -1.0}, verdict="PASS")])
        m.heading_no = "1.1"
        path = os.path.join(self.tmp, "raw.csv")
        write_csv(path, measurements_table([m]))
        with open(path, "r", encoding="utf-8-sig") as handle:
            text = handle.read()
        self.assertIn("Heading", text)
        self.assertIn("PASS", text)


if __name__ == "__main__":
    unittest.main()
