# -*- coding: utf-8 -*-
"""Adat-ellenőrzés tesztek."""
from __future__ import annotations

import unittest

from emc_analyzer import paramparse
from emc_analyzer.consistency import check_measurement
from emc_analyzer.model import BandResult, Measurement


def make_measurement(heading, folder, table, bands, result_dets=(), result_rbw=""):
    m = Measurement(
        heading_text=heading,
        heading_title=heading,
        folder_name=folder,
        heading_params=paramparse.parse_heading(heading),
        folder_params=paramparse.parse_folder(folder),
        table_params=table,
        result_detectors=list(result_dets),
        result_rbw=result_rbw,
        bands=bands,
    )
    check_measurement(m)
    return m


def band(name, det, dev, verdict=None, low=None, high=None):
    return BandResult(name=name, f_low=low, f_high=high,
                      per_detector={det: dev},
                      verdict=verdict or ("FAIL" if dev > 0 else "PASS"))


BASE_HEADING = ("AN, 30 \u2013 120 MHz, IGN, [QP] \u2013 R13D21L PROJECT B0, "
                "Mode4, Original")
BASE_FOLDER = ("260728_0835_SBBP_AN_FFT_R13D21L_PROJECT_B0_30-120MHz_120kHz_"
               "QPAV_IGN_Mode4_Original")
BASE_TABLE = {"Frequency range": "30 \u2013 120 MHz", "RBW": "120 kHz"}


class ConsistencyTests(unittest.TestCase):
    def test_clean_measurement(self):
        m = make_measurement(BASE_HEADING, BASE_FOLDER, BASE_TABLE,
                             [band("FM", "QP", -4.0)], ["QP", "AV"], "120 kHz")
        # heading QP, folder QP+AV, eredmény QP+AV -> heading vs többi eltér
        fields = [i.field for i in m.issues]
        self.assertIn("Detektor", fields)
        self.assertNotIn("Frekvencia", fields)
        self.assertNotIn("RBW", fields)

    def test_frequency_mismatch_strong(self):
        m = make_measurement(BASE_HEADING,
                             BASE_FOLDER.replace("30-120MHz", "30-245MHz"),
                             BASE_TABLE, [], ["QP"], "120 kHz")
        issue = [i for i in m.issues if i.field == "Frekvencia"][0]
        self.assertEqual(issue.weight, "erős")
        self.assertEqual(m.params["Adat-ellenőrzés"], "ELTÉRÉS")

    def test_rbw_mismatch(self):
        m = make_measurement(BASE_HEADING, BASE_FOLDER.replace("120kHz", "9kHz"),
                             BASE_TABLE, [], ["QP"], "120 kHz")
        self.assertTrue(any(i.field == "RBW" and i.weight == "erős" for i in m.issues))

    def test_cavg_equals_av(self):
        heading = BASE_HEADING.replace("[QP]", "[CAVG]")
        folder = BASE_FOLDER.replace("QPAV", "CAVG")
        m = make_measurement(heading, folder, BASE_TABLE, [],
                             ["AV"], "120 kHz")
        self.assertFalse(any(i.field == "Detektor" for i in m.issues))

    def test_missing_is_not_issue(self):
        heading = BASE_HEADING.replace(", [QP]", "")
        m = make_measurement(heading, BASE_FOLDER, BASE_TABLE, [],
                             ["QP", "AV"], "120 kHz")
        self.assertFalse(any(i.field == "Detektor" for i in m.issues))

    def test_mode_hw_strong(self):
        m = make_measurement(BASE_HEADING,
                             BASE_FOLDER.replace("Mode4", "Mode2").replace(
                                 "Original", "Tuned"),
                             BASE_TABLE, [], ["QP"], "120 kHz")
        fields = [i.field for i in m.issues]
        self.assertIn("DUT mód", fields)
        self.assertIn("HW config", fields)

    def test_test_and_port(self):
        m = make_measurement(BASE_HEADING,
                             BASE_FOLDER.replace("_AN_", "_CP_").replace("IGN", "BAT_A"),
                             BASE_TABLE, [], ["QP"], "120 kHz")
        fields = [i.field for i in m.issues]
        self.assertIn("Teszt", fields)
        self.assertIn("Port/Polarizáció", fields)

    def test_weak_setup_and_config(self):
        heading = ("CP, 0.15 \u2013 30 MHz, Common, 50mm, [QP/AV] \u2013 R12 PROJECT D2, "
                   "Mode1, Original")
        folder = ("260826_1544_SBBP_CP_FFT_R12_PROJECT_D2_0.15-30MHz_9kHz_"
                  "QPAV_Common_side_B_5A_Mode1_Original")
        table = {"Frequency range": "0.15 \u2013 30 MHz", "RBW": "9 kHz"}
        m = make_measurement(heading, folder, table, [], ["AV", "QP"], "9 kHz")
        fields = [i.field for i in m.issues]
        self.assertIn("Setup", fields)
        self.assertIn("Test config", fields)
        self.assertEqual(m.params["Adat-ellenőrzés"], "Figyelmeztetés")

    def test_sign_mismatch(self):
        m = make_measurement(BASE_HEADING, BASE_FOLDER, BASE_TABLE,
                             [band("FM", "QP", 2.0, "PASS")], ["QP"], "120 kHz")
        self.assertTrue(any(i.field == "Eredmény-előjel" and i.weight == "erős"
                            for i in m.issues))

    def test_band_outside_measured_range_weak(self):
        m = make_measurement(BASE_HEADING, BASE_FOLDER, BASE_TABLE,
                             [band("M2", "QP", -4.0, "PASS", 75.0, 400.0)],
                             ["QP"], "120 kHz")
        issue = [i for i in m.issues if i.field == "Sáv-tartomány"]
        self.assertEqual(issue[0].weight, "gyenge")

    def test_ok_status(self):
        heading = ("AN, 30 \u2013 120 MHz, IGN, [AV] \u2013 R13D21L PROJECT B0, "
                   "Mode4, Original")
        folder = ("260728_0835_SBBP_AN_FFT_R13D21L_PROJECT_B0_30-120MHz_120kHz_"
                  "AV_IGN_Mode4_Original")
        m = make_measurement(heading, folder, BASE_TABLE,
                             [band("FM", "AV", -4.0), band("FM2", "AV", -5.0)],
                             ["AV"], "120 kHz")
        self.assertEqual(m.params["Adat-ellenőrzés"], "OK")


if __name__ == "__main__":
    unittest.main()
