# -*- coding: utf-8 -*-
"""Képkonvertálás tesztek (BMP fallback, GDI+ Windows-on)."""
from __future__ import annotations

import struct
import sys
import unittest

from emc_analyzer import imgconv, raster


def make_bmp(width=2, height=2):
    """Egyszerű 24 bites, alulról felfelé tárolt BMP."""
    stride = ((width * 24 + 31) // 32) * 4
    pixels = bytearray()
    colors_top = [(255, 0, 0), (0, 255, 0)]
    colors_bottom = [(0, 0, 255), (255, 255, 255)]
    for row in (colors_bottom, colors_top):  # bottom-up
        line = bytearray()
        for r, g, b in row:
            line.extend((b, g, r))
        line.extend(b"\x00" * (stride - len(line)))
        pixels.extend(line)
    size = 54 + len(pixels)
    header = b"BM" + struct.pack("<IHHI", size, 0, 0, 54)
    info = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 24, 0,
                       len(pixels), 2835, 2835, 0, 0)
    return header + info + bytes(pixels)


class ImageConversionTests(unittest.TestCase):
    def test_bmp_fallback(self):
        png = imgconv._bmp_to_png(make_bmp())
        width, height, rows = raster.decode_png(png)
        self.assertEqual((width, height), (2, 2))
        self.assertEqual(rows[0][0:3], bytearray((255, 0, 0)))
        self.assertEqual(rows[1][0:3], bytearray((0, 0, 255)))

    def test_to_png_bmp(self):
        png = imgconv.to_png(make_bmp(), "bmp")
        self.assertEqual(raster.png_size(png), (2, 2))

    @unittest.skipUnless(sys.platform == "win32", "GDI+ csak Windows")
    def test_gdiplus_bmp(self):
        try:
            png = imgconv._gdiplus_to_png(make_bmp(), "bmp")
        except imgconv.ConversionError as exc:
            self.skipTest("GDI+ nem elérhető: %s" % exc)
        self.assertEqual(raster.png_size(png), (2, 2))

    @unittest.skipUnless(sys.platform == "win32", "GDI+ csak Windows")
    def test_bad_emf_is_graceful(self):
        with self.assertRaises(imgconv.ConversionError):
            imgconv.to_png(b"\x01\x00\x00\x00 EMF" + b"\x00" * 40, "emf")


if __name__ == "__main__":
    unittest.main()
