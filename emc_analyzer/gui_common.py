# -*- coding: utf-8 -*-
"""Közös táblázat-kimenet: Word, kép, PNG, Excel."""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import clipboard, export, raster
from .table_model import render_html
from .theme import FAIL, PASS


class TableOutputMixin(object):
    """Táblázatokat megjelenítő fül közös kimeneti műveletei."""

    tables = []
    table_canvas = None
    table_selector = None

    def cell_count(self):
        total = 0
        for table in self.tables:
            grid, _merges = table.grid()
            total += sum(1 for row in grid for cell in row if cell is not None)
        return total

    def current_table(self):
        index = 0
        if self.table_selector is not None:
            try:
                index = int(self.table_selector.current())
            except (ValueError, tk.TclError):
                index = 0
        if 0 <= index < len(self.tables):
            return self.tables[index]
        return self.tables[0] if self.tables else None

    def set_tables(self, tables):
        self.tables = list(tables)
        if hasattr(self, "table_selector") and self.table_selector is not None:
            values = [table.title or ("Táblázat %d" % (i + 1))
                      for i, table in enumerate(self.tables)]
            self.table_selector.configure(values=values)
            if values:
                self.table_selector.current(0)
        self._display_current()

    def _display_current(self):
        if hasattr(self, "table_canvas") and self.table_canvas is not None:
            self.table_canvas.set_table(self.current_table())

    def on_table_selector(self, _event=None):
        self._display_current()

    def build_output_buttons(self, parent):
        frame = ttk.Frame(parent)
        ttk.Button(frame, text="Másolás Wordbe",
                   command=self.copy_word).pack(side="left", padx=2)
        ttk.Button(frame, text="Másolás képként",
                   command=self.copy_image).pack(side="left", padx=2)
        ttk.Button(frame, text="PNG mentés",
                   command=self.save_png).pack(side="left", padx=2)
        ttk.Button(frame, text="Excel export",
                   command=self.export_xlsx).pack(side="left", padx=2)
        return frame

    def copy_word(self):
        if not self.tables:
            messagebox.showinfo("Másolás", "Nincs mit másolni: generáljon táblázatot.",
                                parent=self)
            return
        count = self.cell_count()
        if count > 1500:
            if not messagebox.askyesno(
                    "Nagy táblázat",
                    "A táblázat %d cellát tartalmaz. A Word nagyon nagy, sok "
                    "hivatkozásos táblázat beillesztésekor lelassulhat.\n\n"
                    "Folytatja a másolást?" % count, parent=self):
                return
        html = render_html(self.tables, fragment=False,
                           title=self.tables[0].title if self.tables else "EMC")
        self.configure(cursor="watch")
        try:
            self.update_idletasks()
            ok = clipboard.copy_html(html)
            if not ok:
                self.clipboard_clear()
                self.clipboard_append(html)
        finally:
            self.configure(cursor="")
        app = getattr(self, "app", None)
        if app:
            app.status("Táblázat a vágólapon (Wordbe illeszthető)." if ok
                       else "HTML a vágólapon szövegként (vágólap-képesség korlátozott).")

    def copy_image(self):
        table = self.current_table()
        if table is None:
            messagebox.showinfo("Másolás", "Nincs mit másolni: generáljon táblázatot.",
                                parent=self)
            return
        header, body = table.raster_args()
        data = raster.render_table_png(header, body, title=table.title, scale=2)
        self.configure(cursor="watch")
        try:
            self.update_idletasks()
            ok = clipboard.copy_image(data)
        finally:
            self.configure(cursor="")
        if not ok:
            messagebox.showinfo("Kép vágólap",
                                "A kép vágólapra másolása ezen az operációs "
                                "rendszeren nem támogatott. Használja a PNG mentést.",
                                parent=self)
        else:
            app = getattr(self, "app", None)
            if app:
                app.status("Táblázat képe a vágólapon.")

    def save_png(self):
        table = self.current_table()
        if table is None:
            messagebox.showinfo("PNG mentés", "Nincs mit menteni: generáljon táblázatot.",
                                parent=self)
            return
        path = filedialog.asksaveasfilename(
            title="Táblázat mentése PNG-be", defaultextension=".png",
            filetypes=[("PNG kép", "*.png")])
        if not path:
            return
        header, body = table.raster_args()
        try:
            raster.render_table_png(header, body, path=path, title=table.title, scale=2)
        except Exception as exc:
            messagebox.showerror("PNG hiba", str(exc), parent=self)
            return
        app = getattr(self, "app", None)
        if app:
            app.status("PNG mentve: %s" % path)

    def export_xlsx(self):
        if not self.tables:
            messagebox.showinfo("Excel export", "Nincs mit exportálni.",
                                parent=self)
            return
        path = filedialog.asksaveasfilename(
            title="Táblázat mentése Excelbe", defaultextension=".xlsx",
            filetypes=[("Excel munkafüzet", "*.xlsx")])
        if not path:
            return
        try:
            export.export_tables(path, self.tables)
        except Exception as exc:
            messagebox.showerror("Excel hiba", str(exc), parent=self)
            return
        app = getattr(self, "app", None)
        if app:
            app.status("Excel mentve: %s" % path)
