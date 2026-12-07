# -*- coding: utf-8 -*-
"""Táblázat kirajzolása tkinter Canvasra (színek, hivatkozások)."""
from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from .raster import wrap_text
from .theme import BG, BLUE, GRID, PANEL


class TableCanvas(ttk.Frame):
    def __init__(self, master, on_ref=None):
        super().__init__(master)
        self.on_ref = on_ref
        self.table = None
        self.canvas = tk.Canvas(self, bg=PANEL, highlightthickness=1,
                                highlightbackground=GRID)
        self.vbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.hbar = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=self.vbar.set, xscrollcommand=self.hbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vbar.grid(row=0, column=1, sticky="ns")
        self.hbar.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.font = tkfont.Font(family="Segoe UI", size=9)
        self.bold = tkfont.Font(family="Segoe UI", size=9, weight="bold")
        self.title_font = tkfont.Font(family="Segoe UI", size=11, weight="bold")
        self._ref_seq = 0

    def set_table(self, table):
        self.table = table
        self._render()

    def _render(self):
        self.canvas.delete("all")
        self.canvas.configure(scrollregion=(0, 0, 1, 1))
        if self.table is None:
            self.canvas.create_text(10, 10, anchor="nw", text="Nincs táblázat.",
                                   fill="#898989", font=self.font)
            return
        grid, merges = self.table.grid()
        if not grid:
            return
        ncols = max(len(row) for row in grid)
        line_h = self.font.metrics("linespace") + 2
        margin = 8
        title_h = (self.title_font.metrics("linespace") + 8) if self.table.title else 0

        widths = [60] * ncols
        for row in grid:
            for col, cell_obj in enumerate(row):
                if cell_obj is None:
                    continue
                for item in cell_obj.lines:
                    text = item.get("text", "")
                    if item.get("ref") and not item.get("whole_link"):
                        text += " [%s]" % item["ref"]
                    widths[col] = max(widths[col], self.font.measure(text) + 14)
        widths = [min(420, max(60, width)) for width in widths]

        row_heights = []
        for row in grid:
            max_lines = 1
            for col, cell_obj in enumerate(row):
                if cell_obj is None:
                    continue
                chars = max(4, (widths[col] - 8) // max(1, self.font.measure("M")))
                count = 1
                for item in cell_obj.lines:
                    count += len(wrap_text(item.get("text", ""), chars)) - 1
                max_lines = max(max_lines, count)
            row_heights.append(max_lines * line_h + 8)

        total_w = margin * 2 + sum(widths)
        total_h = margin * 2 + title_h + sum(row_heights)
        self.canvas.configure(scrollregion=(0, 0, total_w, total_h))
        y = margin
        if self.table.title:
            self.canvas.create_text(margin, y, anchor="nw", text=self.table.title,
                                    font=self.title_font, fill="#0078B8")
            y += title_h
        xs = []
        x = margin
        for width in widths:
            xs.append(x)
            x += width
        header_count = len(self.table.header_rows)

        occupied = set()
        for r, row in enumerate(grid):
            for c, cell_obj in enumerate(row):
                if cell_obj is None or (r, c) in occupied:
                    continue
                colspan = max(1, cell_obj.colspan)
                rowspan = max(1, cell_obj.rowspan)
                for rr in range(r, min(len(grid), r + rowspan)):
                    for cc in range(c, min(ncols, c + colspan)):
                        occupied.add((rr, cc))
                w = sum(widths[c:c + colspan])
                h = sum(row_heights[r:r + rowspan])
                x0 = xs[c]
                y0 = y + sum(row_heights[:r])
                is_header = r < header_count
                self.canvas.create_rectangle(
                    x0, y0, x0 + w, y0 + h,
                    fill=BLUE if is_header else PANEL,
                    outline=GRID, width=1)
                chars = max(4, (w - 8) // max(1, self.font.measure("M")))
                ty = y0 + 4
                for item in cell_obj.lines:
                    color = "#FFFFFF" if is_header else (item.get("color") or "#1F1F1F")
                    font = self.bold if (is_header or item.get("bold")) else self.font
                    text = item.get("text", "")
                    ref = item.get("ref", "")
                    if ref and item.get("whole_link") and item.get("anchor"):
                        tag = "ref%d" % self._ref_seq
                        self._ref_seq += 1
                        self.canvas.create_text(x0 + 4, ty, anchor="nw", text=text,
                                                fill="#0563C1", font=font, tags=(tag,))
                        self.canvas.tag_bind(tag, "<Button-1>",
                                             lambda _e, a=item["anchor"]: self._open(a))
                        self.canvas.tag_bind(tag, "<Enter>",
                                             lambda _e: self.canvas.configure(cursor="hand2"))
                        self.canvas.tag_bind(tag, "<Leave>",
                                             lambda _e: self.canvas.configure(cursor=""))
                        ty += line_h
                        continue
                    wrapped = wrap_text(text, chars)
                    last_line = len(wrapped) - 1
                    for line_index, line_text in enumerate(wrapped):
                        prefix = line_text
                        if ref and line_index == last_line:
                            prefix = line_text + " "
                        self.canvas.create_text(x0 + 4, ty, anchor="nw", text=prefix,
                                                fill=color, font=font)
                        if ref and line_index == last_line:
                            tag = "ref%d" % self._ref_seq
                            self._ref_seq += 1
                            rx = x0 + 4 + font.measure(prefix)
                            self.canvas.create_text(rx, ty, anchor="nw", text="[%s]" % ref,
                                                    fill="#0563C1", font=font, tags=(tag,))
                            self.canvas.tag_bind(tag, "<Button-1>",
                                                 lambda _e, a=item.get("anchor"): self._open(a))
                            self.canvas.tag_bind(tag, "<Enter>",
                                                 lambda _e: self.canvas.configure(cursor="hand2"))
                            self.canvas.tag_bind(tag, "<Leave>",
                                                 lambda _e: self.canvas.configure(cursor=""))
                        ty += line_h

    def _open(self, anchor):
        if anchor and self.on_ref:
            self.on_ref(anchor)
