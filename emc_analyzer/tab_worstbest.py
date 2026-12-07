# -*- coding: utf-8 -*-
"""Worst-case / Best-case eredményfül (tetszőleges csoportosítás)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import analysis
from .model import fmt_signed
from .theme import FAIL, PASS
from .widgets import DataGrid, MultiSelectList


def dimension_values(app):
    values = ["Chapter", "Test", "Band"]
    for field in analysis.available_filter_fields(app.enabled_measurements):
        if field not in values:
            values.append(field)
    return values


class WorstBestTab(ttk.Frame):
    def __init__(self, master, app, worst=True):
        super().__init__(master)
        self.app = app
        self.worst = worst
        self._dim_values = []
        top = ttk.Frame(self)
        top.pack(fill="x", padx=4, pady=4)
        title = "Worst-case results" if worst else "Best-case results"
        ttk.Label(top, text=title, style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="Frissítés", command=self.generate).pack(
            side="right", padx=2)
        ttk.Button(top, text="Excel export", command=self.export).pack(
            side="right", padx=2)
        self.dims = MultiSelectList(top, [], height=58,
                                    title="Csoportosítás")
        self.dims.pack(side="left", fill="x", expand=True, padx=8)
        self.grid = DataGrid(self, [], on_select=self._selected, height=18)
        self.grid.pack(fill="both", expand=True, padx=4, pady=4)
        self.status_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.status_var).pack(fill="x", padx=6, pady=2)

    def refresh(self):
        values = dimension_values(self.app)
        if values != self._dim_values:
            self._dim_values = values
            selected = self.dims.get_selected() or ["Test", "HW config"]
            self.dims.set_values(values, selected)

    def generate(self):
        dims = self.dims.get_selected()
        rows = analysis.worst_best_rows(self.app.filtered_measurements, dims,
                                        worst=self.worst)
        columns = [(dim, dim, 120) for dim in dims]
        columns.extend([("Band", "Band", 90), ("Detector", "Detector", 70),
                        ("Dev", "Eltérés", 80), ("Test", "Test", 60),
                        ("Heading", "Heading", 80), ("File", "Fájl", 140)])
        data = []
        for row in rows:
            data.append({
                "Band": row["band"],
                "Detector": row["det"],
                "Dev": "%s dB" % fmt_signed(row["dev"]),
                "Test": row["test"],
                "Heading": row["heading_no"],
                "File": row["measurement"].file_name,
                "_tags": ("fail",) if row["dev"] > 1e-9 else ("pass",),
                "_measurement": row["measurement"],
                "_row": row,
            })
            for dim in dims:
                data[-1][dim] = row.get(dim, "")
        self.grid.set_data(data, columns=columns)
        self.status_var.set("%d csoport." % len(data))
        self.app.status("%s elkészült." % ("Worst-case" if self.worst else "Best-case"))

    def _selected(self, row):
        measurement = row.get("_measurement")
        if measurement is not None:
            self.app.show_measurement(measurement)

    def export(self):
        from tkinter import filedialog, messagebox
        from .export import export_tables
        if not self.grid.get_rows():
            messagebox.showinfo("Export", "Előbb készítse el a listát.", parent=self)
            return
        path = filedialog.asksaveasfilename(
            title="Lista mentése Excelbe", defaultextension=".xlsx",
            filetypes=[("Excel munkafüzet", "*.xlsx")])
        if not path:
            return
        try:
            export_tables(path, [self.grid.as_table(
                "Worst-case results" if self.worst else "Best-case results")])
        except Exception as exc:
            messagebox.showerror("Excel hiba", str(exc), parent=self)
            return
        self.app.status("Excel mentve: %s" % path)

    def export_current(self):
        self.export()
