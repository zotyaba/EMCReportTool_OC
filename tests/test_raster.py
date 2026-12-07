# -*- coding: utf-8 -*-
"""PNG-író és táblázat-render tesztek."""
from __future__ import annotations

import os
import shutil
import struct
import tempfile
import unittest
import zlib

from emc_analyzer import raster


class PngTests(unittest.TestCase):
    def test_roundtrip_and_chunks(self):
        canvas = raster.Canvas(40, 20, (255, 255, 255))
        canvas.fill_rect(2, 2, 10, 5, (255, 0, 0))
        canvas.text(2, 10, "Árvíztűrő", (0, 0, 0), 1)
        data = canvas.to_png()
        self.assertEqual(data[:8], raster.PNG_SIG)
        # chunk CRC ellenőrzés
        pos = 8
        tags = []
        while pos < len(data):
            length = struct.unpack(">I", data[pos:pos + 4])[0]
            tag = data[pos + 4:pos + 8]
            payload = data[pos + 8:pos + 8 + length]
            crc = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0]
            self.assertEqual(crc, zlib.crc32(tag + payload) & 0xFFFFFFFF)
            tags.append(tag)
            pos += 12 + length
        self.assertEqual(tags, [b"IHDR", b"IDAT", b"IEND"])
        width, height, rows = raster.decode_png(data)
        self.assertEqual((width, height), (40, 20))
        self.assertEqual(rows[3][2 * 4:2 * 4 + 3], bytearray((255, 0, 0)))
        self.assertEqual(raster.png_size(data), (40, 20))

    def test_accent_changes_pixels(self):
        plain = raster.Canvas(30, 20)
        plain.text(2, 2, "a")
        accented = raster.Canvas(30, 20)
        accented.text(2, 2, "á")
        self.assertNotEqual(bytes(plain.rows[3]), bytes(accented.rows[3]))

    def test_table_render(self):
        header = [[{"text": "Band", "bold": True}, {"text": "Result", "bold": True}]]
        body = [[{"text": "FM"}, {"text": "FAIL", "color": "#E00000"}],
                [{"text": "MW"}, {"text": "PASS", "color": "#00B050"}]]
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "table.png")
            data = raster.render_table_png(header, body, path=path,
                                           title="Result Summary", scale=2)
            self.assertTrue(os.path.exists(path))
            with open(path, "rb") as handle:
                self.assertEqual(handle.read(), data)
            width, height, _rows = raster.decode_png(data)
            self.assertGreater(width, 100)
            self.assertGreater(height, 40)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_to_dib(self):
        canvas = raster.Canvas(10, 5, (10, 20, 30))
        data = canvas.to_png()
        dib = raster.png_to_dib(data)
        header = struct.unpack("<IiiHHIIiiII", dib[:40])
        self.assertEqual(header[0], 40)
        self.assertEqual(header[1], 10)
        self.assertEqual(header[2], 5)
        self.assertEqual(len(dib), 40 + 10 * 5 * 4)

    def test_chart(self):
        data = raster.render_chart_png()
        width, height, _rows = raster.decode_png(data)
        self.assertEqual((width, height), (560, 300))


if __name__ == "__main__":
    unittest.main()
