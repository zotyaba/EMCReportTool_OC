# -*- coding: utf-8 -*-
"""Elemzés tesztek: sáv-érték, átlag, szűrés, worst/best, rangsor."""
from __future__ import annotations

import unittest

from emc_analyzer import analysis
from emc_analyzer.model import BandResult, Measurement


def make_m(test="AN", hw="Original", mode="Mode4", cfg="IGN", bands=None,
           name="a.docx", ambient=False):
    params = {"Test": test, "HW config": hw, "DUT mode": mode,
              "Test config": cfg, "Adat-ellenőrzés": "OK"}
    if ambient:
        params["DUT mode"] = "Ambient noise"
    m = Measurement(params=params, bands=bands or [], file_name=name)
    return m


def b(name, det_values, low=30.0, high=100.0, verdict=None):
    return BandResult(name=name, f_low=low, f_high=high,
                      per_detector=dict(det_values),
                      verdict=verdict or ("FAIL" if any(v > 0 for v in det_values.values())
                                          else "PASS"))


class DefinitionTests(unittest.TestCase):
    def test_band_value_is_worst_across_detectors(self):
        m1 = make_m(bands=[b("FM", {"QP": 1.0, "AV": 4.0})])
        values = analysis.band_worst_map([m1])
        self.assertAlmostEqual(values[("AN", "FM")]["dev"], 4.0)
        self.assertEqual(values[("AN", "FM")]["det"], "AV")

    def test_band_value_worst_across_measurements(self):
        m1 = make_m(bands=[b("FM", {"QP": 1.0})])
        m2 = make_m(bands=[b("FM", {"QP": 3.0})], cfg="BAT_A")
        values = analysis.band_worst_map([m1, m2])
        self.assertAlmostEqual(values[("AN", "FM")]["dev"], 3.0)

    def test_average_deviation(self):
        good = make_m(bands=[b("A", {"QP": 3.0}), b("B", {"QP": 5.0}),
                             b("C", {"QP": 6.0})])
        bad = make_m(bands=[b("A", {"QP": 1.0}), b("B", {"QP": 4.0}),
                            b("C", {"QP": 13.0})])
        self.assertAlmostEqual(analysis.average_deviation([good]), 14.0 / 3.0)
        self.assertLess(analysis.average_deviation([good]),
                        analysis.average_deviation([bad]))

    def test_fail_count(self):
        m = make_m(bands=[b("A", {"QP": 1.0}), b("B", {"QP": -1.0})])
        self.assertEqual(analysis.fail_band_count([m]), 1)


class FilterTests(unittest.TestCase):
    def setUp(self):
        self.m1 = make_m(test="AN", hw="Original", bands=[b("FM", {"QP": 1.0})],
                         name="a.docx")
        self.m2 = make_m(test="AN", hw="MOD_8", bands=[b("FM", {"QP": -1.0})],
                         name="b.docx")
        self.m3 = make_m(test="CP", hw="Original", bands=[b("LW", {"QP": 2.0})],
                         name="c.docx")
        self.ambient = make_m(ambient=True, bands=[b("AMB", {"QP": -20.0})],
                              name="d.docx")
        self.all = [self.m1, self.m2, self.m3, self.ambient]

    def test_ambient_excluded_by_default(self):
        active = analysis.active_measurements(self.all)
        self.assertEqual(len(active), 3)
        self.assertEqual(len(analysis.active_measurements(self.all, True)), 4)

    def test_filter(self):
        selected = {"HW config": {"Original"}}
        result = analysis.apply_filters(self.all, selected)
        self.assertEqual(len(result), 2)
        self.assertTrue(all(m.params["HW config"] == "Original" for m in result))

    def test_multi_value_field(self):
        m = make_m(cfg="Common, side_B")
        self.assertEqual(set(analysis.values_of(m, "Test config")),
                         {"Common", "side_B"})
        self.assertTrue(analysis.match(m, {"Test config": {"side_B"}}))

    def test_cascading_counts(self):
        selected = {"HW config": {"Original"}}
        counts = dict(analysis.cascading_counts(self.all, selected, "Test"))
        self.assertEqual(counts["AN"], 1)
        self.assertEqual(counts["CP"], 1)
        self.assertNotIn("Ambient noise", analysis.collect_values(self.all, "DUT mode"))

    def test_no_match(self):
        selected = {"Test": {"RE_BIC"}, "HW config": {"MOD_8"}}
        self.assertEqual(analysis.apply_filters(self.all, selected), [])


class GroupTests(unittest.TestCase):
    def setUp(self):
        self.m1 = make_m(bands=[b("FM", {"QP": 2.0}), b("MW", {"QP": 5.0})])
        self.m2 = make_m(test="CP", bands=[b("LW", {"QP": -3.0})])

    def test_worst_rows(self):
        rows = analysis.worst_best_rows([self.m1, self.m2], ["Test"], worst=True)
        self.assertEqual(len(rows), 2)
        self.assertAlmostEqual(rows[0]["dev"], 5.0)
        self.assertEqual(rows[0]["test"], "AN")

    def test_best_rows(self):
        rows = analysis.worst_best_rows([self.m1, self.m2], ["Test"], worst=False)
        self.assertAlmostEqual(rows[0]["dev"], -3.0)
        self.assertEqual(rows[0]["test"], "CP")

    def test_band_dimension(self):
        rows = analysis.worst_best_rows([self.m1], ["Test", "Band"], worst=True)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["Band"], "MW")

    def test_ranking_coverage(self):
        rows = analysis.ranking([self.m1, self.m2], ["Test"])
        by_test = dict((r["Test"], r) for r in rows)
        self.assertAlmostEqual(by_test["AN"]["worst"], 5.0)
        self.assertEqual(by_test["AN"]["fail_bands"], 2)
        self.assertAlmostEqual(by_test["AN"]["coverage"], 2.0 / 3.0)
        self.assertLess(by_test["CP"]["coverage"], by_test["AN"]["coverage"])

    def test_sort_ranking(self):
        rows = analysis.ranking([self.m1, self.m2], ["Test"])
        worst_sorted = analysis.sort_ranking(rows, "worst")
        self.assertEqual(worst_sorted[0]["Test"], "AN")
        avg_sorted = analysis.sort_ranking(rows, "avg")
        self.assertEqual(avg_sorted[0]["Test"], "CP")


if __name__ == "__main__":
    unittest.main()
