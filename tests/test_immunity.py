# -*- coding: utf-8 -*-
"""Immunitás-heurisztika tesztek."""
from __future__ import annotations

import os
import shutil
import tempfile
import unittest

from emc_analyzer.docx_parser import parse_docx
from emc_analyzer.tables import CompleteOpts, build_complete, immunity_label
from make_sample_docx import DocBuilder, make_sample_batch


class ImmunityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="emc_imm_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _build(self, passes=True):
        b = DocBuilder()
        b.heading("Immunity", 1, ["_Toc500"])
        b.heading("RI112 BCI, CW, AM", 2)
        b.para("PASSED" if passes else "FAILED")
        b.heading("RI114 Antenna immunity, AM 80%", 2)
        b.para("PASSED")
        path = os.path.join(self.tmp, "immunity.docx")
        b.save(path)
        return path

    def test_failed_chapter(self):
        result = parse_docx(self._build(passes=False))
        self.assertEqual(len(result.chapters), 1)
        chapter = result.chapters[0]
        self.assertEqual(chapter.verdict, "FAIL")
        self.assertEqual(len(chapter.items), 1)
        self.assertIn("BCI", chapter.items[0].config)
        self.assertEqual(chapter.items[0].modulation, "CW / AM")

    def test_passed_chapter(self):
        result = parse_docx(self._build(passes=True))
        self.assertEqual(len(result.chapters), 1)
        self.assertEqual(result.chapters[0].verdict, "PASS")
        self.assertEqual(result.chapters[0].items, [])

    def test_summary_skipped(self):
        b = DocBuilder()
        b.heading("Summary", 1)
        b.para("PASS")
        path = os.path.join(self.tmp, "summary.docx")
        b.save(path)
        result = parse_docx(path)
        self.assertEqual(result.chapters, [])

    def test_chapter_with_measurement_skipped(self):
        b = DocBuilder()
        b.heading("Immunity", 1)
        b.heading("AN, 30 \u2013 120 MHz, IGN, [AV]", 2)
        b.para("Folder name: 260101_1200_SBBP_AN_FFT_P_30-120MHz_120kHz_"
               "AV_IGN_Mode1_Original")
        b.table([["Band/ Test No.", "Frequency range [MHz]",
                  "120 kHz AV margin/deviation", "Result"],
                 ["FM", "30 - 120", "-2.0 dB", "PASS"]], header=True)
        b.heading("RI112 BCI, CW, AM", 2)
        b.para("FAILED")
        path = os.path.join(self.tmp, "mixed.docx")
        b.save(path)
        result = parse_docx(path)
        self.assertEqual(len(result.measurements), 1)
        self.assertEqual(result.chapters, [])

    def test_complete_includes_immunity(self):
        result = parse_docx(self._build(passes=False))
        table = build_complete([], result.chapters, CompleteOpts())
        self.assertEqual(len(table.body_rows), 1)
        row = table.body_rows[0]
        self.assertIn("FAILED", row[2].text())
        self.assertIn("RI112 BCI", row[3].text())
        table_no = build_complete([], result.chapters,
                                  CompleteOpts(include_immunity=False))
        self.assertEqual(table_no.body_rows, [])

    def test_label(self):
        result = parse_docx(self._build(passes=False))
        item = result.chapters[0].items[0]
        self.assertIn("RI112 BCI", immunity_label(item))
        self.assertIn("CW", immunity_label(item))


if __name__ == "__main__":
    unittest.main()
