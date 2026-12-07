# -*- coding: utf-8 -*-
"""Parser-tesztek a szintetikus riporton."""
from __future__ import annotations

import os
import shutil
import tempfile
import unittest

from emc_analyzer.analysis import is_ambient
from emc_analyzer.docx_parser import parse_docx, pick_bookmark
from emc_analyzer.loader import load_files
from make_sample_docx import make_sample_batch


class ParserSampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="emc_test_")
        cls.files = make_sample_batch(cls.tmp)
        cls.result = parse_docx(cls.files[0])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def find(self, part):
        for m in self.result.measurements:
            if part in m.heading_title:
                return m
        self.fail("Nincs ilyen mérés: %s" % part)

    def test_measurement_count(self):
        self.assertEqual(len(self.result.measurements), 7)
        self.assertEqual(len(self.result.chapters), 1)

    def test_example1_values(self):
        m = self.find("AN, 30")
        self.assertEqual(m.heading_no, "3.1")
        self.assertEqual(m.anchor, "_Toc9002")  # _Toc előnyt élvez _Ref-fel szemben
        self.assertEqual(len(m.bands), 2)
        sa1 = m.bands[0]
        self.assertEqual(sa1.name, "SA1/ FM 1")
        self.assertAlmostEqual(sa1.per_detector["QP"], 4.67)
        self.assertEqual(sa1.verdict, "FAIL")
        g3 = m.bands[1]
        self.assertAlmostEqual(g3.per_detector["QP"], -1.12)  # tizedesvessző
        self.assertEqual(m.params["RBW"], "120 kHz")
        self.assertEqual(m.image_ext, "png")
        self.assertTrue(m.image)
        self.assertEqual(m.date_text, "2026-07-28 08:35")

    def test_example2_missing_bookmark(self):
        m = self.find("RE_BIC, 30")
        self.assertTrue(m.anchor.startswith("EMC_P"))
        self.assertEqual(len(m.bands), 3)
        self.assertAlmostEqual(m.bands[1].f_high, 400.0)
        self.assertEqual(m.params["Polarization"], "Horizontal")

    def test_example3_ref_bookmark(self):
        m = self.find("CP,")
        self.assertEqual(m.anchor, "_Ref9003")
        self.assertEqual(len(m.bands), 3)
        am = [b for b in m.bands if b.name == "AM"][0]
        self.assertAlmostEqual(am.per_detector["QP"], 3.15)
        self.assertEqual(am.verdict, "FAIL")
        # eredmény-előjel: FAIL és minden érték a limit felett -> nincs sign issue
        self.assertFalse(any(i.field == "Eredmény-előjel" for i in m.issues))

    def test_ambient(self):
        m = self.find("Ambient noise")
        self.assertTrue(is_ambient(m))

    def test_intentional_frequency_mode_hw(self):
        m = self.find("0.1 \u2013 30 MHz, IGN")
        fields = [i.field for i in m.issues]
        self.assertIn("Frekvencia", fields)
        self.assertIn("DUT mód", fields)
        self.assertIn("HW config", fields)
        self.assertIn("Eredmény-előjel", fields)

    def test_bat_port(self):
        m = self.find("BAT-_A")
        self.assertEqual(m.params["Port"], "BAT-_A")
        self.assertEqual(m.params["DUT mode"], "Mode3")
        self.assertAlmostEqual(m.bands[0].per_detector["AV"], 7.36)

    def test_rbw_and_detector_mismatch(self):
        m = self.find("30 \u2013 241 MHz")
        self.assertTrue(any(i.field == "RBW" for i in m.issues))
        self.assertTrue(any(i.field == "Detektor" for i in m.issues))
        self.assertEqual(m.image_ext, "emf")

    def test_broken_block_warning(self):
        self.assertTrue(any("nincs eredménytábla" in w for w in self.result.warnings))
        self.assertFalse(any("Vertical" in m.heading_title for m in self.result.measurements))

    def test_immunity_chapter(self):
        chapter = self.result.chapters[0]
        self.assertEqual(chapter.number, "5")
        self.assertEqual(chapter.title, "Immunity")
        self.assertEqual(chapter.verdict, "FAIL")
        self.assertEqual(len(chapter.items), 1)
        item = chapter.items[0]
        self.assertIn("BCI", item.config)
        self.assertEqual(item.modulation, "CW / AM")

    def test_status_set(self):
        for m in self.result.measurements:
            self.assertIn(m.params.get("Adat-ellenőrzés"),
                          ("OK", "ELTÉRÉS", "Figyelmeztetés"))

    def test_progress_called(self):
        calls = []
        parse_docx(self.files[0], progress=lambda frac, msg: calls.append(frac))
        self.assertTrue(calls)
        self.assertEqual(calls[-1], 1.0)


class BookmarkTests(unittest.TestCase):
    def test_preference(self):
        self.assertEqual(pick_bookmark(["_Ref1", "_Toc2", "_Hlk3"], "EMC_P1"), "_Toc2")
        self.assertEqual(pick_bookmark(["_Ref1", "_Hlk3"], "EMC_P1"), "_Ref1")
        self.assertEqual(pick_bookmark(["_Hlk3", "_GoBack"], "EMC_P1"), "EMC_P1")
        self.assertEqual(pick_bookmark([], "EMC_P1"), "EMC_P1")


class LoaderTests(unittest.TestCase):
    def test_folder_and_bad_file(self):
        tmp = tempfile.mkdtemp(prefix="emc_load_")
        try:
            make_sample_batch(tmp)
            bad = os.path.join(tmp, "bad.docx")
            with open(bad, "wb") as handle:
                handle.write(b"not a zip")
            report = load_files([tmp])
            self.assertEqual(len(report.files), 4)
            self.assertEqual(len(report.measurements), 7 + 1 + 1)
            self.assertEqual(len(report.file_warnings), 1)
            for m in report.measurements:
                self.assertTrue(m.file_name.endswith(".docx"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
