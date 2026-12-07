# -*- coding: utf-8 -*-
"""Saját PNG-író, bittérkép-rajzoló és táblázat-render (csak stdlib).

Nem importálhat tkintert.
"""
from __future__ import annotations

import struct
import zlib
from typing import Iterable, List, Optional, Sequence, Tuple

from .raster_font import glyph_data

PNG_SIG = b"\x89PNG\r\n\x1a\n"
CHAR_W = 6
LINE_H = 10


def _chunk(tag, data):
    # type: (bytes, bytes) -> bytes
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def encode_png(width, height, rows):
    # type: (int, int, Sequence[bytes]) -> bytes
    """RGBA sorokból PNG bájtok."""
    raw = b"".join(b"\x00" + bytes(row) for row in rows)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (PNG_SIG + _chunk(b"IHDR", ihdr) +
            _chunk(b"IDAT", zlib.compress(raw, 9)) + _chunk(b"IEND", b""))


def write_png(path, width, height, rows):
    # type: (str, int, int, Sequence[bytes]) -> bytes
    data = encode_png(width, height, rows)
    with open(path, "wb") as handle:
        handle.write(data)
    return data


def png_size(data):
    # type: (bytes) -> Tuple[int, int]
    if not data or data[:8] != PNG_SIG:
        return 0, 0
    if len(data) < 24:
        return 0, 0
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def _hex_color(value, default=(0, 0, 0)):
    # type: (str, tuple) -> tuple
    if not value:
        return default
    value = value.strip()
    if value.startswith("#"):
        value = value[1:]
        if len(value) == 3:
            value = "".join(ch * 2 for ch in value)
        try:
            return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))
        except (ValueError, IndexError):
            return default
    named = {
        "black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0),
        "green": (0, 176, 80), "gray": (137, 137, 137), "grey": (137, 137, 137),
        "blue": (0, 160, 245), "orange": (227, 108, 10),
    }
    return named.get(value.lower(), default)


class Canvas(object):
    """Egyszerű RGBA raszter-vászon."""

    def __init__(self, width, height, bg=(255, 255, 255)):
        # type: (int, int, tuple) -> None
        self.width = max(1, int(width))
        self.height = max(1, int(height))
        row = bytearray()
        for _ in range(self.width):
            row.extend((bg[0], bg[1], bg[2], 255))
        self.rows = [bytearray(row) for _ in range(self.height)]

    def pixel(self, x, y, color):
        # type: (int, int, tuple) -> None
        if 0 <= x < self.width and 0 <= y < self.height:
            idx = x * 4
            self.rows[y][idx:idx + 4] = bytes((color[0], color[1], color[2], 255))

    def fill_rect(self, x, y, width, height, color):
        # type: (int, int, int, int, tuple) -> None
        for yy in range(max(0, y), min(self.height, y + height)):
            row = self.rows[yy]
            for xx in range(max(0, x), min(self.width, x + width)):
                idx = xx * 4
                row[idx:idx + 4] = bytes((color[0], color[1], color[2], 255))

    def rect(self, x, y, width, height, color):
        # type: (int, int, int, int, tuple) -> None
        for xx in range(x, min(self.width, x + width)):
            self.pixel(xx, y, color)
            self.pixel(xx, y + height - 1, color)
        for yy in range(y, min(self.height, y + height)):
            self.pixel(x, yy, color)
            self.pixel(x + width - 1, yy, color)

    def line(self, x0, y0, x1, y1, color):
        # type: (int, int, int, int, tuple) -> None
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.pixel(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            err2 = 2 * err
            if err2 >= dy:
                err += dy
                x0 += sx
            if err2 <= dx:
                err += dx
                y0 += sy

    def text(self, x, y, text, color=(0, 0, 0), scale=1, bold=False):
        # type: (int, int, str, tuple, int, bool) -> int
        """Szöveg rajzolása; visszaadja a szélességet pixelben."""
        pen_x = x
        for char in text or "":
            pattern, accent = glyph_data(char)
            for row_idx, row in enumerate(pattern):
                for col_idx, bit in enumerate(row):
                    if bit == "1":
                        px = pen_x + col_idx * scale
                        py = y + (row_idx + 2) * scale
                        self.fill_rect(px, py, scale, scale, color)
                        if bold:
                            self.fill_rect(px + scale, py, max(1, scale // 2), scale, color)
            self._accent(pen_x, y, accent, color, scale, bold)
            pen_x += CHAR_W * scale
        return pen_x - x

    def _accent(self, x, y, accent, color, scale, bold):
        # type: (int, int, str, tuple, int, bool) -> None
        if not accent:
            return
        points = []
        if accent == "acute":
            points = [(3, 0), (2, 1)]
        elif accent == "grave":
            points = [(1, 0), (2, 1)]
        elif accent == "dia":
            points = [(1, 0), (3, 0)]
        elif accent == "double":
            points = [(1, 0), (3, 0), (2, 1)]
        for px, py in points:
            self.fill_rect(x + px * scale, y + py * scale, scale, scale, color)
            if bold:
                self.fill_rect(x + px * scale + scale, y + py * scale,
                               max(1, scale // 2), scale, color)

    @staticmethod
    def text_width(text, scale=1):
        # type: (str, int) -> int
        return len(text or "") * CHAR_W * scale

    def to_png(self):
        # type: () -> bytes
        return encode_png(self.width, self.height, self.rows)


def wrap_text(text, width_chars):
    # type: (str, int) -> List[str]
    """Szöveg tördelése szóhatáron (a nagyon hosszú szót is vágja)."""
    text = "" if text is None else str(text)
    if width_chars <= 0:
        return [text]
    lines = []
    for raw_line in text.split("\n"):
        words = raw_line.split(" ")
        current = ""
        for word in words:
            while len(word) > width_chars:
                if current:
                    lines.append(current)
                    current = ""
                lines.append(word[:width_chars])
                word = word[width_chars:]
            candidate = word if not current else current + " " + word
            if len(candidate) <= width_chars:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        lines.append(current)
    return lines or [""]


def _cell_parts(cell):
    # type: (object) -> List[dict]
    """Cella egységesítése sorokra: [{text,color,bold,bg}]."""
    if isinstance(cell, dict):
        bg = cell.get("bg")
        if "lines" in cell:
            out = []
            for line in cell["lines"]:
                if isinstance(line, dict):
                    out.append({
                        "text": str(line.get("text", "")),
                        "color": line.get("color", cell.get("color", "#000000")),
                        "bold": line.get("bold", cell.get("bold", False)),
                        "bg": line.get("bg", bg),
                    })
                else:
                    out.append({"text": str(line), "color": cell.get("color", "#000000"),
                                "bold": cell.get("bold", False), "bg": bg})
            return out or [{"text": "", "color": "#000000", "bold": False, "bg": bg}]
        return [{"text": str(cell.get("text", "")),
                 "color": cell.get("color", "#000000"),
                 "bold": cell.get("bold", False), "bg": bg}]
    return [{"text": "" if cell is None else str(cell),
             "color": "#000000", "bold": False, "bg": None}]


def _cell_text(cell):
    return " ".join(part["text"] for part in _cell_parts(cell))


def render_table_png(header_rows, body_rows, path=None, title=None, scale=2,
                     col_chars=None):
    # type: (List[List[object]], List[List[object]], Optional[str], Optional[str], int, Optional[List[int]]) -> bytes
    """Táblázat PNG-be rajzolása (fejléc kék, PASS zöld, FAIL piros)."""
    ncols = 1
    for row in list(header_rows) + list(body_rows):
        ncols = max(ncols, len(row))
    if col_chars is None:
        col_chars = []
        for col in range(ncols):
            longest = 4
            for row in list(header_rows) + list(body_rows):
                if col < len(row):
                    for part in _cell_parts(row[col]):
                        longest = max(longest, len(part["text"]))
            col_chars.append(max(6, min(32, longest)))
    else:
        col_chars = list(col_chars)[:ncols]
        while len(col_chars) < ncols:
            col_chars.append(12)
    pad = 4 * scale
    col_px = [chars * CHAR_W * scale + 2 * pad for chars in col_chars]
    margin = 10 * scale
    title_h = (LINE_H * scale + 6 * scale) if title else 0
    line_px = LINE_H * scale

    prepared = []
    total_h = margin * 2 + title_h
    for is_header, rows in ((True, header_rows), (False, body_rows)):
        for row in rows:
            cell_lines = []
            max_lines = 1
            for col in range(ncols):
                cell = row[col] if col < len(row) else ""
                parts = _cell_parts(cell)
                lines = []
                for part in parts:
                    wrapped = wrap_text(part["text"], col_chars[col])
                    for line in wrapped:
                        lines.append({"text": line, "color": part["color"],
                                      "bold": part["bold"], "bg": part["bg"]})
                max_lines = max(max_lines, len(lines))
                cell_lines.append(lines)
            height = max_lines * line_px + 2 * pad
            prepared.append((is_header, cell_lines, height))
            total_h += height
    total_w = margin * 2 + sum(col_px)
    canvas = Canvas(total_w, total_h, (255, 255, 255))
    y = margin
    if title:
        canvas.text(margin, y, title, (0, 0, 0), scale, True)
        y += title_h
    for is_header, cell_lines, height in prepared:
        x = margin
        for col in range(ncols):
            width = col_px[col]
            bg = (0, 160, 245) if is_header else (255, 255, 255)
            if not is_header:
                for line in cell_lines[col]:
                    if line.get("bg"):
                        bg = _hex_color(line["bg"], (255, 255, 255))
            canvas.fill_rect(x, y, width, height, bg)
            canvas.rect(x, y, width, height, (160, 160, 160))
            for idx, line in enumerate(cell_lines[col]):
                color = (255, 255, 255) if is_header else _hex_color(line["color"])
                canvas.text(x + pad, y + pad + idx * line_px, line["text"], color,
                            scale, is_header or line["bold"])
            x += width
        y += height
    data = canvas.to_png()
    if path:
        with open(path, "wb") as handle:
            handle.write(data)
    return data


def render_chart_png(path=None, title="EMC grafikon (minta)"):
    # type: (Optional[str], str) -> bytes
    """Egyszerű, programozott grafikon a szintetikus mintákhoz."""
    import math
    width, height = 560, 300
    canvas = Canvas(width, height, (255, 255, 255))
    left, top, right, bottom = 50, 30, width - 20, height - 40
    canvas.text(left, 8, title, (0, 0, 0), 2, True)
    axis = (0, 0, 0)
    canvas.line(left, top, left, bottom, axis)
    canvas.line(left, bottom, right, bottom, axis)
    grid = (210, 210, 210)
    for i in range(1, 6):
        y = top + (bottom - top) * i // 6
        canvas.line(left, y, right, y, grid)
    for i in range(1, 8):
        x = left + (right - left) * i // 8
        canvas.line(x, top, x, bottom, grid)
    for i, label in enumerate(("30", "75", "120", "180", "245")):
        x = left + (right - left) * i // 4
        canvas.text(x - 6, bottom + 5, label, axis, 1)
    canvas.text(right - 40, bottom + 18, "MHz", axis, 1)
    canvas.text(4, top - 10, "dBuV", axis, 1)
    points = []
    for i in range(0, right - left):
        freq = i / float(right - left)
        value = (0.55 + 0.25 * math.sin(freq * 17.0) +
                 0.12 * math.sin(freq * 63.0))
        y = bottom - int(value * (bottom - top))
        points.append((left + i, y))
    for i in range(1, len(points)):
        canvas.line(points[i - 1][0], points[i - 1][1], points[i][0], points[i][1],
                    (0, 80, 180))
    data = canvas.to_png()
    if path:
        with open(path, "wb") as handle:
            handle.write(data)
    return data


def decode_png(data):
    # type: (bytes) -> Tuple[int, int, List[bytearray]]
    """PNG visszafejtése RGBA sorokra (8 bit, nem átlapolt)."""
    if not data or data[:8] != PNG_SIG:
        raise ValueError("Nem PNG fájl.")
    pos = 8
    width = height = 0
    color_type = 6
    bit_depth = 8
    interlace = 0
    idat = []
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        payload = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, interlace = \
                struct.unpack(">IIBBBBB", payload)
        elif tag == b"IDAT":
            idat.append(payload)
        elif tag == b"IEND":
            break
    if bit_depth != 8 or interlace != 0:
        raise ValueError("Nem támogatott PNG (bitmélység/interlace).")
    channels = {0: 1, 2: 3, 4: 2, 6: 4}.get(color_type)
    if channels is None:
        raise ValueError("Nem támogatott PNG színtípus.")
    raw = zlib.decompress(b"".join(idat))
    stride = width * channels
    rows = []
    previous = bytearray(stride)
    offset = 0
    for _ in range(height):
        filt = raw[offset]
        offset += 1
        line = bytearray(raw[offset:offset + stride])
        offset += stride
        for i in range(stride):
            left = line[i - channels] if i >= channels else 0
            up = previous[i]
            up_left = previous[i - channels] if i >= channels else 0
            if filt == 1:
                line[i] = (line[i] + left) & 0xFF
            elif filt == 2:
                line[i] = (line[i] + up) & 0xFF
            elif filt == 3:
                line[i] = (line[i] + ((left + up) >> 1)) & 0xFF
            elif filt == 4:
                p = left + up - up_left
                pa, pb, pc = abs(p - left), abs(p - up), abs(p - up_left)
                pred = left if pa <= pb and pa <= pc else (up if pb <= pc else up_left)
                line[i] = (line[i] + pred) & 0xFF
        previous = line
        rgba = bytearray(width * 4)
        for x in range(width):
            if channels == 4:
                rgba[x * 4:x * 4 + 4] = line[x * 4:x * 4 + 4]
            elif channels == 3:
                rgba[x * 4:x * 4 + 3] = line[x * 3:x * 3 + 3]
                rgba[x * 4 + 3] = 255
            elif channels == 2:
                value = line[x * 2]
                rgba[x * 4:x * 4 + 4] = bytes((value, value, value, line[x * 2 + 1]))
            else:
                value = line[x]
                rgba[x * 4:x * 4 + 4] = bytes((value, value, value, 255))
        rows.append(rgba)
    return width, height, rows


def png_to_dib(data):
    # type: (bytes) -> bytes
    """PNG -> Windows CF_DIB (32 bites, alulról felfelé)."""
    width, height, rows = decode_png(data)
    header = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 32, 0,
                         width * height * 4, 0, 0, 0, 0)
    out = [header]
    for y in range(height - 1, -1, -1):
        line = rows[y]
        bgra = bytearray(width * 4)
        for x in range(width):
            r, g, b = line[x * 4], line[x * 4 + 1], line[x * 4 + 2]
            bgra[x * 4:x * 4 + 4] = bytes((b, g, r, 255))
        out.append(bytes(bgra))
    return b"".join(out)
