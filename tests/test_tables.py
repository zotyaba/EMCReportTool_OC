# -*- coding: utf-8 -*-
"""Táblázat-motor tesztek."""
from __future__ import annotations

import os
import tempfile
import unittest

from emc_analyzer.model import BandResult, ChapterItem, ChapterResult, Measurement
from emc_analyzer.table_model import FAIL_COLOR, PASS_COLOR, render_html, write_csv
from emc_analyzer.tables import (CompleteOpts, SUMMARY_PRESETS, SummaryOpts,
                                 build_complete, build_summary, immunity_label,
                                 measurements_table)


def mk(test="AN", hw="Original", mode="Mode4", band="FM",
       dets=None, verdict=None, issues=False):
    dets = dets or {"QP": -4.0}
    m = Measurement(
        params={"Test": test, "HW config": hw, "DUT mode": mode,
                "Frequency range": "30 \u2013 120 MHz",
                "Adat-ellenőrzés": "ELTÉRÉS" if issues else "OK"},
        bands=[BandResult(name=band, f_low=30.0, f_high=120.0,
                          per_detector=dict(dets), verdict=verdict or
                          ("FAIL" if any(v > 0 for v in dets.values()) else "PASS"))],
        file_name="a.docx",
    )
    m.heading_no = "3.1"
    m.anchor = "_Toc31"
    m.chapter_no = "3"
    m.chapter_anchor = "_Toc3"
    if issues:
        from emc_analyzer.model import Issue
        m.issues = [Issue(weight="erős", field="Frekvencia")]
    return m


class SummaryTests(unittest.TestCase):
    def setUp(self):
        self.ms = [
            mk(hw="Original", dets={"QP": 4.0, "AV": -2.0}),
            mk(hw="MOD_8", dets={"QP": -3.0}),
        ]

    def test_table_shape(self):
        tables = build_summary(self.ms, SummaryOpts(rows=[], cols=["HW config"]))
        self.assertEqual(len(tables), 1)
        table = tables[0]
        self.assertEqual(len(table.header_rows), 1)
        self.assertEqual(len(table.body_rows), 1)
        header_texts = [c.text() for c in table.header_rows[0]]
        self.assertEqual(header_texts, ["Csoport", "MOD_8", "Original"])
        cells = table.body_rows[0]
        self.assertEqual(cells[0].text(), "Összes")
        self.assertIn("PASS", cells[1].text())
        self.assertIn("FAILED", cells[2].text())

    def test_passonly(self):
        tables = build_summary(self.ms, SummaryOpts(rows=[], cols=["HW config"],
                                                    passonly=True))
        cells = tables[0].body_rows[0]
        mod_cell = cells[1]
        orig_cell = cells[2]
        self.assertEqual(mod_cell.text(), "PASS")
        self.assertIn("dB", orig_cell.text())

    def test_head_refs(self):
        tables = build_summary(self.ms, SummaryOpts(rows=[], cols=["HW config"],
                                                    head_refs="fail"))
        cells = tables[0].body_rows[0]
        fail_lines = [ln for ln in cells[2].lines if ln["text"] == "FAILED"]
        self.assertEqual(fail_lines[0]["ref"], "3.1")
        pass_lines = [ln for ln in cells[1].lines if ln["text"] == "PASS"]
        self.assertEqual(pass_lines[0]["ref"], "")

    def test_number_cell(self):
        tables = build_summary(self.ms, SummaryOpts(rows=[], cols=["HW config"],
                                                    cell_type="number"))
        orig = tables[0].body_rows[0][2]
        self.assertAlmostEqual(orig.number, 4.0)
        self.assertIn("+4.0", orig.lines[0]["text"])

    def test_detector_cell(self):
        tables = build_summary(self.ms, SummaryOpts(rows=[], cols=["HW config"],
                                                    cell_type="detector"))
        table = tables[0]
        header = [c.text() for c in table.header_rows[0]]
        self.assertIn("Detector", header)
        detector_rows = {}
        for row in table.body_rows:
            detector_rows[row[1].text()] = row
        self.assertIn("AV", detector_rows)
        self.assertIn("QP", detector_rows)
        self.assertIn("4.0", detector_rows["QP"][3].text())
        self.assertIn("2.0", detector_rows["AV"][3].text())

    def test_multilevel_header(self):
        ms = [mk(hw="Original", mode="Mode4"), mk(hw="MOD_8", mode="Mode2")]
        tables = build_summary(ms, SummaryOpts(rows=["Test"], cols=["HW config", "DUT mode"]))
        table = tables[0]
        self.assertEqual(len(table.header_rows), 2)
        flat = [c.text() for row in table.header_rows for c in row]
        self.assertIn("Test", flat)
        self.assertIn("MOD_8", flat)
        self.assertIn("Original", flat)
        self.assertIn("Mode2", flat)
        self.assertIn("Mode4", flat)

    def test_presets_build(self):
        for name, preset in SUMMARY_PRESETS.items():
            opts = SummaryOpts(rows=list(preset["rows"]), cols=list(preset["cols"]),
                               cell_type=preset["cell_type"])
            tables = build_summary(self.ms, opts)
            self.assertTrue(tables, name)
            self.assertTrue(tables[0].body_rows, name)

    def test_html_output(self):
        tables = build_summary(self.ms, SummaryOpts(rows=[], cols=["HW config"]))
        html = render_html(tables)
        self.assertIn("<table class=\"emc\">", html)
        self.assertIn('class="f"', html)
        self.assertIn('class="p"', html)
        self.assertIn('href="#_Toc31"', html)

    def test_csv(self):
        tables = build_summary(self.ms, SummaryOpts(rows=[], cols=["HW config"]))
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "out.csv")
            write_csv(path, tables)
            with open(path, "r", encoding="utf-8-sig") as handle:
                text = handle.read()
            self.assertIn("Original", text)
            self.assertIn("FAILED", text)
        finally:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)


class CompleteTests(unittest.TestCase):
    def setUp(self):
        self.ms = [
            mk(hw="Original", dets={"QP": -4.0}),
            mk(hw="Original", dets={"QP": 2.0, "AV": -1.0}, issues=True),
        ]

    def test_auto_comment_and_result(self):
        table = build_complete(self.ms, [], CompleteOpts(groups=["HW config"]))
        self.assertEqual(len(table.header_rows), 1)
        row = table.body_rows[0]
        self.assertEqual(row[0].text(), "3")       # chapter
        self.assertIn("FAILED", row[3].text())     # result
        self.assertIn("QP", row[4].text())
        self.assertIn("+2.0", row[4].text())
        self.assertIn("Adat-ellenőrzés", row[4].text())

    def test_numeric_report_sign(self):
        ms = [mk(dets={"QP": -4.0})]
        table = build_complete(ms, [], CompleteOpts(numeric=True, include_immunity=False))
        result = table.body_rows[0][2]
        self.assertIn("+4.0", result.text())       # riport-előjel: margin pozitív

    def test_only_fail_hides_pass_comment(self):
        ms = [mk(dets={"QP": -4.0})]
        table = build_complete(ms, [], CompleteOpts(only_fail=True))
        self.assertEqual(table.body_rows[0][3].text(), "")

    def test_refs_fail_only(self):
        ms = [mk(dets={"QP": -4.0})]
        table = build_complete(ms, [], CompleteOpts(refs_fail_only=True))
        self.assertEqual(table.body_rows[0][2].lines[0]["ref"], "")

    def test_comment_modes(self):
        for mode in ("auto", "worst", "band", "band_det", "deviation", "none"):
            table = build_complete(self.ms, [], CompleteOpts(comment_mode=mode))
            self.assertTrue(table.body_rows, mode)

    def test_immunity_row(self):
        chapter = ChapterResult(
            number="5", title="Immunity", anchor="_Toc5", verdict="FAIL",
            items=[ChapterItem(number="5.1", title="RI112 BCI, CW, AM",
                               anchor="_Toc51", verdict="FAIL",
                               config="RI112 BCI", modulation="CW / AM")])
        table = build_complete([], [chapter], CompleteOpts())
        self.assertEqual(len(table.body_rows), 1)
        row = table.body_rows[0]
        self.assertEqual(row[0].text(), "5")
        self.assertIn("Immunity", row[1].text())
        self.assertIn("FAILED", row[2].text())
        self.assertIn("RI112 BCI", row[3].text())
        self.assertIn("CW / AM", row[3].text())
        self.assertEqual(row[3].lines[0]["ref"], "5.1")

    def test_immunity_label(self):
        item = ChapterItem(config="RI112 BCI", modulation="CW / AM")
        self.assertEqual(immunity_label(item), "RI112 BCI / CW / AM")

    def test_raw_table(self):
        table = measurements_table(self.ms)
        self.assertEqual(len(table.body_rows), 3)  # 1 + 2 detektor
        self.assertEqual(len(table.header_rows[0]), 17)


if __name__ == "__main__":
    unittest.main()
