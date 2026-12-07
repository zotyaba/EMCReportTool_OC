# -*- coding: utf-8 -*-
"""Betöltött fájlok fül: be/ki kapcsolás, eltávolítás."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .theme import FAIL, PASS, WARN
from .widgets import DataGrid


class FilesTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        top = ttk.Frame(self)
        top.pack(fill="x", padx=4, pady=4)
        ttk.Label(top, text="Betöltött fájlok", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="Be/ki", command=self.toggle_selected).pack(
            side="right", padx=2)
        ttk.Button(top, text="Eltávolítás", command=self.remove_selected).pack(
            side="right", padx=2)
        ttk.Button(top, text="Mind be", command=self.enable_all).pack(
            side="right", padx=2)
        self.grid = DataGrid(self, [
            ("File", "Fájl", 520), ("Enabled", "Bekapcsolva", 100),
            ("Count", "Mérések", 80), ("Status", "Állapot", 260),
        ], on_select=self._selected, height=20)
        self.grid.pack(fill="both", expand=True, padx=4, pady=4)
        self.grid.tree.bind("<Double-1>", lambda _e: self.toggle_selected())
        self.info_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.info_var).pack(fill="x", padx=6, pady=3)

    def refresh(self):
        counts = {}
        for m in self.app.report.measurements:
            counts[m.file_path] = counts.get(m.file_path, 0) + 1
        warnings = dict(self.app.report.file_warnings)
        rows = []
        for path in self.app.report.files:
            enabled = self.app.file_enabled.get(path, True)
            status = warnings.get(path, "OK")
            rows.append({
                "File": path,
                "Enabled": "igen" if enabled else "nem",
                "Count": counts.get(path, 0),
                "Status": status,
                "_tags": ("fail",) if path in warnings else
                          (("pass",) if enabled else ("gray",)),
                "_path": path,
            })
        self.grid.set_data(rows)
        self.info_var.set("%d fájl, %d mérés" % (len(rows), len(self.app.report.measurements)))

    def _selected(self, row):
        self.info_var.set(row.get("_path", ""))

    def toggle_selected(self):
        row = self.grid.selected_row()
        if row:
            self.app.toggle_file(row["_path"])

    def remove_selected(self):
        row = self.grid.selected_row()
        if row:
            self.app.remove_files([row["_path"]])

    def enable_all(self):
        self.app.set_all_files(True)
