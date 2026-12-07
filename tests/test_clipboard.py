# -*- coding: utf-8 -*-
"""CF_HTML offset- és szövegkonverzió tesztek."""
from __future__ import annotations

import unittest

from emc_analyzer.clipboard import build_cf_html, html_to_text


class CfHtmlTests(unittest.TestCase):
    def test_offsets(self):
        fragment = "<table><tr><td>PASS</td></tr></table>"
        data = build_cf_html(fragment, title="Teszt")
        split_at = data.index(b"<html>")
        header = data[:split_at]
        body = data[split_at:]
        values = {}
        for line in header.decode("ascii").split("\r\n"):
            if ":" in line:
                key, value = line.split(":", 1)
                if key == "Version":
                    continue
                values[key] = int(value)
        self.assertIn("StartHTML", values)
        self.assertEqual(data[values["StartHTML"]:values["StartHTML"] + 6], b"<html>")
        self.assertEqual(data[values["StartFragment"]:values["StartFragment"] + 5],
                         b"<tabl")
        self.assertEqual(data[values["EndFragment"] - 8:values["EndFragment"]],
                         b"</table>")
        self.assertEqual(values["EndHTML"], len(data))
        self.assertLess(values["StartHTML"], values["StartFragment"])
        self.assertLess(values["StartFragment"], values["EndFragment"])

    def test_unicode_fragment(self):
        fragment = "<p>Árvíztűrő tükörfúrógép</p>"
        data = build_cf_html(fragment)
        self.assertIn("Árvíztűrő".encode("utf-8"), data)

    def test_html_to_text(self):
        text = html_to_text("<p>Ez <b>félkövér</b>.</p><br>Új sor")
        self.assertIn("félkövér", text)
        self.assertIn("Új sor", text)
        self.assertNotIn("<b>", text)


if __name__ == "__main__":
    unittest.main()
