# -*- coding: utf-8 -*-
"""Teljesítményteszt: nagy szintetikus riport betöltése."""
from __future__ import annotations

import os
import shutil
import tempfile
import time
import unittest

from emc_analyzer import analysis, tables
from emc_analyzer.docx_parser import parse_docx
from make_sample_docx import DocBuilder, _chart


def build_large(path, count=120):
    b = DocBuilder()
    b.heading("Conducted Emissions", 1)
    image = _chart()
    for index in range(count):
        mode = "Mode%d" % (index % 3 + 1)
        b.heading("AN, 30 \u2013 120 MHz, IGN, [QP] \u2013 PROJECT_%d, %s, Original"
                  % (index, mode), 2)
        b.para("Folder name: 260101_%04d_SBBP_AN_FFT_P%d_30-120MHz_120kHz_QPAV_"
               "IGN_%s_Original" % (1200 + (index % 1200), index, mode))
        b.kv_table(["Artificial Network", "Connector", "Receiver"],
                   ["NNMB-8124", "IGN", "ESRP"])
        b.kv_table(["Frequency", "Bandwidth", "Step size", "Measuring time"],
                   ["30 \u2013 120 MHz", "120kHz", "30 kHz", "1000 ms / FFT"])
        b.image(image, "png")
        b.table([
            ["Band/ Test No.", "Frequency range [MHz]",
             "120 kHz AV margin/deviation", "120 kHz QP margin/deviation", "Result"],
            ["FM", "30 - 75", "%s dB" % ("1.2" if index % 5 == 0 else "8.0"),
             "4.0 dB", "PASS"],
            ["MW", "75 - 120", "-2.0 dB", "3.0 dB", "PASS"],
        ], header=True)
    b.save(path)
    return path


class PerformanceTests(unittest.TestCase):
    def test_large_report(self):
        tmp = tempfile.mkdtemp(prefix="emc_perf_")
        try:
            path = os.path.join(tmp, "large.docx")
            build_large(path, 120)
            self.assertLess(os.path.getsize(path), 20 * 1024 * 1024)
            started = time.perf_counter()
            result = parse_docx(path)
            elapsed = time.perf_counter() - started
            self.assertEqual(len(result.measurements), 120)
            self.assertLess(elapsed, 20.0,
                            "A 120 méréses betöltés túl lassú: %.1f s" % elapsed)
            started = time.perf_counter()
            values = analysis.band_worst_map(result.measurements)
            summary = tables.build_summary(result.measurements,
                                           tables.SummaryOpts(rows=["HW config"],
                                                              cols=["Band"]))
            self.assertTrue(values)
            self.assertTrue(summary)
            self.assertLess(time.perf_counter() - started, 20.0)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
