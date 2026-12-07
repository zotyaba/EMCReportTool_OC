# -*- coding: utf-8 -*-
"""Hibatűrési tesztek: furcsa/hibás bemenetek."""
from __future__ import annotations

import os
import shutil
import tempfile
import unittest

from emc_analyzer import analysis
from emc_analyzer.docx_parser import DocxError, parse_docx
from emc_analyzer.model import fmt_signed
from make_sample_docx import DocBuilder


def kv(b, headers, values):
    b.kv_table(headers, values)


class RobustnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="emc_rob_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def path(self, name):
        return os.path.join(self.tmp, name)

    def test_empty_document(self):
        b = DocBuilder()
        b.heading("Empty", 1)
        b.para("Semmi.")
        path = self.path("empty.docx")
        b.save(path)
        result = parse_docx(path)
        self.assertEqual(result.measurements, [])
        self.assertEqual(result.chapters, [])

    def test_not_a_zip(self):
        path = self.path("bad.docx")
        with open(path, "wb") as handle:
            handle.write(b"this is not a zip")
        with self.assertRaises(DocxError):
            parse_docx(path)

    def test_zip_without_document(self):
        import zipfile
        path = self.path("nodoc.docx")
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("hello.txt", "x")
        with self.assertRaises(DocxError):
            parse_docx(path)

    def test_result_table_without_rows(self):
        b = DocBuilder()
        b.heading("AN, 30 \u2013 120 MHz, IGN, [QP]", 2)
        b.para("Folder name: 260101_1200_SBBP_AN_FFT_P_30-120MHz_120kHz_"
               "QPAV_IGN_Mode1_Original")
        b.table([["Band/ Test No.", "Frequency range [MHz]",
                  "120 kHz QP margin/deviation", "Result"]], header=True)
        path = self.path("empty_table.docx")
        b.save(path)
        result = parse_docx(path)
        self.assertEqual(len(result.measurements), 1)
        self.assertEqual(result.measurements[0].bands, [])
        self.assertTrue(any("nincs adatsora" in w for w in result.warnings))

    def test_all_values_empty(self):
        b = DocBuilder()
        b.heading("AN, 30 \u2013 120 MHz, IGN, [QP]", 2)
        b.para("Folder name: 260101_1200_SBBP_AN_FFT_P_30-120MHz_120kHz_"
               "QPAV_IGN_Mode1_Original")
        b.table([["Band/ Test No.", "Frequency range [MHz]",
                  "120 kHz QP margin/deviation", "Result"],
                 ["FM", "30 - 120", "", "PASS"]], header=True)
        path = self.path("empty_values.docx")
        b.save(path)
        result = parse_docx(path)
        self.assertEqual(len(result.measurements), 1)
        self.assertEqual(result.measurements[0].bands, [])
        self.assertTrue(any("nincs értelmezhető" in w for w in result.warnings))

    def test_one_detector_and_negative_zero(self):
        b = DocBuilder()
        b.heading("AN, 30 \u2013 120 MHz, IGN, [AV]", 2)
        b.para("Folder name: 260101_1200_SBBP_AN_FFT_P_30-120MHz_120kHz_"
               "AV_IGN_Mode1_Original")
        b.table([["Band/ Test No.", "Frequency range [MHz]",
                  "120 kHz AV margin/deviation", "Result"],
                 ["FM", "30 - 120", "-0.0 dB", "PASS"]], header=True)
        path = self.path("zero.docx")
        b.save(path)
        result = parse_docx(path)
        band = result.measurements[0].bands[0]
        self.assertAlmostEqual(band.per_detector["AV"], 0.0)
        self.assertEqual(fmt_signed(band.per_detector["AV"]), "0.0")

    def test_very_long_heading(self):
        b = DocBuilder()
        long_text = "AN, 30 \u2013 120 MHz, IGN, [QP] \u2013 " + ("X" * 400)
        b.heading(long_text, 2)
        b.para("Folder name: 260101_1200_SBBP_AN_FFT_P_30-120MHz_120kHz_"
               "QPAV_IGN_Mode1_Original")
        b.table([["Band/ Test No.", "Frequency range [MHz]",
                  "120 kHz QP margin/deviation", "Result"],
                 ["FM", "30 - 120", "1.0 dB", "PASS"]], header=True)
        path = self.path("long.docx")
        b.save(path)
        result = parse_docx(path)
        self.assertEqual(len(result.measurements), 1)
        self.assertGreater(len(result.measurements[0].heading_title), 300)

    def test_merged_cells_do_not_crash(self):
        b = DocBuilder()
        b.heading("AN, 30 \u2013 120 MHz, IGN, [QP]", 2)
        b.para("Folder name: 260101_1200_SBBP_AN_FFT_P_30-120MHz_120kHz_"
               "QPAV_IGN_Mode1_Original")
        b.table([[{"text": "Setup", "span": 2}], ["Cable", "5 m"]], header=True)
        b.table([["Band/ Test No.", "Frequency range [MHz]",
                  "120 kHz QP margin/deviation", "Result"],
                 ["FM", "30 - 120", "1.0 dB", "PASS"]], header=True)
        path = self.path("merged.docx")
        b.save(path)
        result = parse_docx(path)
        self.assertEqual(len(result.measurements), 1)
        self.assertEqual(len(result.measurements[0].bands), 1)

    def test_analysis_empty(self):
        self.assertEqual(analysis.average_deviation([]), None)
        self.assertEqual(analysis.band_values([]), [])
        self.assertEqual(analysis.ranking([], ["Test"]), [])
        self.assertEqual(analysis.worst_best_rows([], ["Test"]), [])

    def test_loader_continues_after_bad_file(self):
        from emc_analyzer.loader import load_files
        good = os.path.join(self.tmp, "good.docx")
        b = DocBuilder()
        b.heading("AN, 30 \u2013 120 MHz, IGN, [AV]", 2)
        b.para("Folder name: 260101_1200_SBBP_AN_FFT_P_30-120MHz_120kHz_"
               "AV_IGN_Mode1_Original")
        b.table([["Band/ Test No.", "Frequency range [MHz]",
                  "120 kHz AV margin/deviation", "Result"],
                 ["FM", "30 - 120", "-2.0 dB", "PASS"]], header=True)
        b.save(good)
        with open(os.path.join(self.tmp, "bad.docx"), "wb") as handle:
            handle.write(b"BM not a zip")
        report = load_files([self.tmp])
        self.assertEqual(len(report.measurements), 1)
        self.assertEqual(len(report.file_warnings), 1)


if __name__ == "__main__":
    unittest.main()
