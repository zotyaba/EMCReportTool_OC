# -*- coding: utf-8 -*-
"""paramparse egységtesztek."""
from __future__ import annotations

import unittest

from emc_analyzer import paramparse


class FreqTests(unittest.TestCase):
    def test_range_with_unit(self):
        low, high, disp = paramparse.parse_freq_range("30 \u2013 120 MHz")
        self.assertAlmostEqual(low, 30.0)
        self.assertAlmostEqual(high, 120.0)
        self.assertIn("MHz", disp)

    def test_khz_start_unit(self):
        low, high, _ = paramparse.parse_freq_range("150 kHz \u2013 30 MHz")
        self.assertAlmostEqual(low, 0.15)
        self.assertAlmostEqual(high, 30.0)

    def test_decimal_comma(self):
        low, high, _ = paramparse.parse_freq_range("0,15-30MHz")
        self.assertAlmostEqual(low, 0.15)
        self.assertAlmostEqual(high, 30.0)

    def test_plain_band(self):
        low, high, _ = paramparse.parse_freq_range("75 - 90")
        self.assertEqual((low, high), (75.0, 90.0))

    def test_format(self):
        self.assertEqual(paramparse.format_freq(0.15, 30.0), "0.15 \u2013 30 MHz")

    def test_rbw_normalize(self):
        self.assertEqual(paramparse.normalize_rbw("120kHz"), "120 kHz")
        self.assertEqual(paramparse.normalize_rbw("9 kHz"), "9 kHz")


class ConfigTests(unittest.TestCase):
    def test_hw_config(self):
        for raw in ("Original", "Origi", "Ori_Chk", "OriChk", "origi"):
            self.assertEqual(paramparse.normalize_hw_config(raw), "Original")
        self.assertEqual(paramparse.normalize_hw_config("MOD_8"), "MOD_8")
        self.assertEqual(paramparse.normalize_hw_config("MOD1"), "MOD_1")
        self.assertEqual(paramparse.normalize_hw_config("Tuned_v2"), "Tuned")
        self.assertEqual(paramparse.hw_family("Original"), "Original")
        self.assertEqual(paramparse.hw_family("Tuned"), "Tuned")
        self.assertEqual(paramparse.hw_family("MOD_8"), "MODn")

    def test_test_config(self):
        self.assertTrue(paramparse.is_test_config("All_harness"))
        self.assertTrue(paramparse.is_test_config("BAT_A"))
        self.assertTrue(paramparse.is_test_config("BAT-_A"))
        self.assertTrue(paramparse.is_test_config("side_B"))
        self.assertTrue(paramparse.is_test_config("50mm"))
        self.assertTrue(paramparse.is_test_config("VEH_conn"))
        self.assertFalse(paramparse.is_test_config("HWA+RWA"))
        self.assertFalse(paramparse.is_test_config("HWA"))
        self.assertFalse(paramparse.is_test_config("RWA"))

    def test_normalize_test_config(self):
        self.assertEqual(paramparse.normalize_test_config("VEH_conn"), "VEH_Conn")
        self.assertEqual(paramparse.normalize_test_config("VehiConn"), "VEH_Conn")
        self.assertEqual(paramparse.normalize_test_config("side_b"), "side_B")
        self.assertEqual(paramparse.normalize_test_config("BAT-_A"), "BAT-_A")


class HeadingTests(unittest.TestCase):
    def test_an_heading(self):
        params = paramparse.parse_heading(
            "AN, 30 \u2013 120 MHz, IGN, [QP] \u2013 R13D21L PROJECTNAME B0, Mode4, MOD_8")
        self.assertEqual(params["Test"], "AN")
        self.assertEqual(params["Detectors"] if "Detectors" in params else params["Detector(s)"], "QP")
        self.assertEqual(params["Frequency range"], "30 \u2013 120 MHz")
        self.assertEqual(params["Port"], "IGN")
        self.assertEqual(params["DUT mode"], "Mode4")
        self.assertEqual(params["HW config"], "MOD_8")

    def test_cp_heading(self):
        params = paramparse.parse_heading(
            "CP, 0.15 \u2013 30 MHz, Common, side_B, 50mm, [QP] \u2013 R12 PROJECT D2, "
            "Mode1, Original")
        self.assertEqual(params["Test"], "CP")
        self.assertEqual(params["Setup"], "50mm")
        self.assertEqual(params["Port"], "Common")
        self.assertIn("side_B", params["Test config"])
        self.assertEqual(params["HW config"], "Original")

    def test_split_heading_protects_freq(self):
        left, right = paramparse.split_heading(
            "AN, 30 \u2013 120 MHz, IGN, [QP] \u2013 R13D21L B0, Mode4")
        self.assertIn("120 MHz", left)
        self.assertIn("R13D21L", right)

    def test_manual_number(self):
        body, num = paramparse.clean_heading("3.10.1 AN, 30 \u2013 120 MHz")
        self.assertEqual(num, "3.10.1")
        self.assertEqual(body, "AN, 30 \u2013 120 MHz")


class FolderTests(unittest.TestCase):
    def test_example1(self):
        params = paramparse.parse_folder(
            "260728_0835_SBBP_AN_FFT_R13D21L_PROJECTNAME_B0_30-120MHz_120kHz_"
            "QPAV_IGN_Mode4_MOD_8")
        self.assertEqual(params["Date"], "2026-07-28 08:35")
        self.assertEqual(params["Frequency range"], "30 \u2013 120 MHz")
        self.assertEqual(params["RBW"], "120 kHz")
        self.assertEqual(params["Detector(s)"], "QP, AV")
        self.assertEqual(params["DUT mode"], "Mode4")
        self.assertEqual(params["HW config"], "MOD_8")
        self.assertEqual(params["Test"], "AN")
        self.assertEqual(params["Port"], "IGN")

    def test_bat_and_setup(self):
        params = paramparse.parse_folder(
            "261014_1150_SBBP_AN_FFT_SbW_PROJECT_B0_30-120MHz_PKAV_BAT-_A_M3_5A_HWA")
        self.assertEqual(params["Port"], "BAT-_A")
        self.assertEqual(params["Test config"], "BAT-_A")
        self.assertEqual(params["DUT mode"], "Mode3")
        self.assertEqual(params["Setup"], "5A")
        self.assertEqual(params["HW"], "HWA")

    def test_mode_underscore(self):
        params = paramparse.parse_folder(
            "260713_1553_SBBP_RE_BIC_FFT_R13D21L_ PROJECTNAME _B0_30-245MHz_"
            "120kHz_PKAV_Horizontal_Mode_2")
        self.assertEqual(params["DUT mode"], "Mode2")
        self.assertEqual(params["Polarization"], "Horizontal")
        self.assertEqual(params["Test"], "RE_BIC")

    def test_m1p2(self):
        params = paramparse.parse_folder(
            "261015_1823_SBBP_RE_BIC_FFT_SbW_ PROJECT _B0_30-241MHz_120kHz_QP_"
            "Horizontal_M1p2_STBY_HWA_and_RWA")
        self.assertEqual(params["DUT mode"], "Mode1.2")
        self.assertEqual(params["HW"], "HWA + RWA")
        self.assertEqual(params["Test config"], "STBY")

    def test_date_only(self):
        self.assertIsNone(paramparse.parse_date("nem datum"))


class ImmunityTests(unittest.TestCase):
    def test_parts(self):
        self.assertEqual(paramparse.immunity_modulation("RI112 BCI, CW, AM"), "CW / AM")
        self.assertEqual(paramparse.immunity_config("RI112 BCI, CW, AM"), "RI112 BCI")
        self.assertTrue(paramparse.is_immunity_title("Antenna immunity"))
        self.assertTrue(paramparse.is_summary_title("Summary"))


if __name__ == "__main__":
    unittest.main()
