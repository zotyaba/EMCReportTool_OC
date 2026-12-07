# -*- coding: utf-8 -*-
"""F?ablak exporthoz ?s k?nyvjelz?kh?z tartoz? m?veletei (mixin)."""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox

from . import bookmarks, export
from .table_model import write_csv
from .tables import measurements_table


class ExportActionsMixin(object):
    # ------------------------------------------------------------------
    # Könyvjelzők
    # ------------------------------------------------------------------
    def insert_bookmarks(self):
        if not self.report.files:
            messagebox.showinfo("Könyvjelzők", "Nincs betöltött fájl.", parent=self)
            return
        if not messagebox.askyesno(
                "Könyvjelzők beszúrása",
                "A program másolatot készít minden fájlról "
                "(*_konyvjelzos.docx), és a másolatba szúrja a hiányzó "
                "EMC_P... könyvjelzőket.\n\nAz eredeti fájlok nem változnak. "
                "Folytatja?", parent=self):
            return
        outputs = []
        errors = []
        for path in self.report.files:
            try:
                outputs.append(bookmarks.add_bookmarks(path))
            except Exception as exc:
                errors.append("%s: %s" % (os.path.basename(path), exc))
        text = "%d másolat elkészült." % len(outputs)
        if outputs:
            text += "\n\n" + "\n".join(outputs[:8])
            if len(outputs) > 8:
                text += "\n..."
        if errors:
            text += "\n\nHibák:\n" + "\n".join(errors[:8])
        messagebox.showinfo("Könyvjelzők", text, parent=self)
        if outputs and messagebox.askyesno(
                "Könyvjelzők", "Betölti a könyvjelzős másolatokat?", parent=self):
            self.load_paths(outputs)

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------
    def export_active_xlsx(self):
        try:
            tab = self.notebook.nametowidget(self.notebook.select())
        except (tk.TclError, KeyError):
            tab = None
        if hasattr(tab, "export_current"):
            tab.export_current()
        else:
            self.export_raw_xlsx()

    def export_active_png(self):
        try:
            tab = self.notebook.nametowidget(self.notebook.select())
        except (tk.TclError, KeyError):
            tab = None
        if hasattr(tab, "save_png"):
            tab.save_png()
        else:
            messagebox.showinfo("PNG export",
                                "Válassza a Result Summary vagy a Complete fület.",
                                parent=self)

    def export_raw_xlsx(self):
        path = filedialog.asksaveasfilename(
            title="Nyers adatok mentése Excelbe", defaultextension=".xlsx",
            filetypes=[("Excel munkafüzet", "*.xlsx")])
        if not path:
            return
        try:
            export.export_measurements_xlsx(path, self.filtered_measurements)
        except Exception as exc:
            messagebox.showerror("Excel hiba", str(exc), parent=self)
            return
        self.status("Nyers adatok exportálva: %s" % path)

    def export_raw_csv(self):
        path = filedialog.asksaveasfilename(
            title="Nyers adatok mentése CSV-be", defaultextension=".csv",
            filetypes=[("CSV fájl", "*.csv")])
        if not path:
            return
        try:
            write_csv(path, measurements_table(self.filtered_measurements))
        except Exception as exc:
            messagebox.showerror("CSV hiba", str(exc), parent=self)
            return
        self.status("Nyers adatok CSV-be exportálva: %s" % path)

