# -*- coding: utf-8 -*-
"""Rangsor fül: kombinációk legrosszabb sáv / sáv-átlag / FAIL-szám szerint."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import analysis
from .model import fmt_signed
from .widgets import DataGrid, MultiSelectList
from .tab_worstbest import dimension_values


CRITERIA = {
    "Legrosszabb sáv": "worst",
    "Sáv-átlag (alacsonyabb jobb)": "avg",
    "FAIL sávok száma": "fails",
}


class RankingTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self._dim_values = []
        top = ttk.Frame(self)
        top.pack(fill="x", padx=4, pady=4)
        ttk.Label(top, text="Rangsor", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text="Rendezés:").pack(side="left", padx=(12, 2))
        self.criterion_var = tk.StringVar(value=list(CRITERIA.keys())[0])
        combo = ttk.Combobox(top, textvariable=self.criterion_var, width=30,
                             state="readonly", values=list(CRITERIA.keys()))
        combo.pack(side="left")
        ttk.Button(top, text="Rangsor készítése", style="Accent.TButton",
                   command=self.generate).pack(side="right", padx=2)
        ttk.Button(top, text="Excel export", command=self.export).pack(
            side="right", padx=2)
        self.dims = MultiSelectList(top, [], height=58, title="Kombináció dimenziói")
        self.dims.pack(side="left", fill="x", expand=True, padx=8)
        self.grid = DataGrid(self, [], on_select=self._selected, height=18)
        self.grid.pack(fill="both", expand=True, padx=4, pady=4)
        self.status_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.status_var).pack(fill="x", padx=6, pady=2)

    def refresh(self):
        values = dimension_values(self.app)
        if values != self._dim_values:
            self._dim_values = values
            selected = self.dims.get_selected() or ["HW config", "DUT mode"]
            self.dims.set_values(values, selected)

    def generate(self):
        dims = self.dims.get_selected()
        rows = analysis.ranking(self.app.filtered_measurements, dims)
        criterion = CRITERIA.get(self.criterion_var.get(), "worst")
        rows = analysis.sort_ranking(rows, criterion)
        columns = [(dim, dim, 120) for dim in dims]
        columns.extend([
            ("Worst", "Legrosszabb sáv", 100), ("Avg", "Sáv-átlag", 90),
            ("Fail", "FAIL sávok", 80), ("Coverage", "Lefedettség", 110),
            ("N", "Mérésszám", 80),
        ])
        data = []
        for row in rows:
            data.append({
                "Worst": "" if row["worst"] is None else "%s dB" % fmt_signed(row["worst"]),
                "Avg": "" if row["avg"] is None else "%s dB" % fmt_signed(row["avg"]),
                "Fail": row["fail_bands"],
                "Coverage": "%.0f%% (%d sáv)" % (row["coverage"] * 100,
                                                 row["band_count"]),
                "N": row["measurement_count"],
                "_tags": ("fail",) if row["fail_bands"] else ("pass",),
                "_measurement": row.get("worst_measurement"),
                "_row": row,
            })
            for dim in dims:
                data[-1][dim] = row.get(dim, "")
        self.grid.set_data(data, columns=columns)
        self.status_var.set("%d kombináció." % len(data))
        self.app.status("Rangsor elkészült.")

    def _selected(self, row):
        measurement = row.get("_measurement")
        if measurement is not None:
            self.app.show_measurement(measurement)

    def export(self):
        from tkinter import filedialog, messagebox
        from .export import export_tables
        if not self.grid.get_rows():
            messagebox.showinfo("Export", "Előbb készítse el a rangsort.", parent=self)
            return
        path = filedialog.asksaveasfilename(
            title="Rangsor mentése Excelbe", defaultextension=".xlsx",
            filetypes=[("Excel munkafüzet", "*.xlsx")])
        if not path:
            return
        try:
            export_tables(path, [self.grid.as_table("Rangsor")])
        except Exception as exc:
            messagebox.showerror("Excel hiba", str(exc), parent=self)
            return
        self.app.status("Excel mentve: %s" % path)

    def export_current(self):
        self.export()
