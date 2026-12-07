# -*- coding: utf-8 -*-
"""Logó és egyéb beágyazott assetek generálása (_logo.py)."""
from __future__ import annotations

import base64
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from emc_analyzer import raster


def make_logo():
    canvas = raster.Canvas(380, 150, (255, 255, 255))
    canvas.fill_rect(8, 8, 364, 134, (0, 160, 245))
    canvas.fill_rect(16, 16, 348, 118, (0, 120, 184))
    canvas.text(34, 22, "EMC", (255, 255, 255), 6, True)
    canvas.text(36, 82, "TEST REPORT ANALYZER", (255, 255, 255), 2, False)
    canvas.text(36, 108, "Word \u2192 analysis \u2192 Excel / PNG", (220, 240, 255), 1)
    return canvas.to_png()


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target = os.path.join(root, "emc_analyzer", "_logo.py")
    data = make_logo()
    encoded = base64.b64encode(data).decode("ascii")
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("# -*- coding: utf-8 -*-\n")
        handle.write('"""Automatikusan generált logó (tools/make_assets.py)."""\n')
        handle.write("LOGO_B64 = (\n")
        for index in range(0, len(encoded), 76):
            handle.write("    %r\n" % encoded[index:index + 76])
        handle.write(")\n")
    print(target)


if __name__ == "__main__":
    main()
