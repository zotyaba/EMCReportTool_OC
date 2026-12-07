# -*- coding: utf-8 -*-
"""Figyelmeztetések fül: adat-ellenőrzési eltérések."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .table_model import Table, cell
from .theme import FAIL, MISSING, WARN
from .widgets import DataGrid


class WarningsTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.rows = []
        top = ttk.Frame(self)
        top.pack(fill="x", padx=4, pady=4)
        ttk.Label(top, text="Adat-ellenőrzés", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text="Súly:").pack(side="left", padx=(12, 2))
        self.weight_var = tk.StringVar(value="Mind")
        combo = ttk.Combobox(top, textvariable=self.weight_var, width=10,
                             values=("Mind", "erős", "gyenge"), state="readonly")
        combo.pack(side="left")
        combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        self.count_var = tk.StringVar(value="")
        ttk.Label(top, textvariable=self.count_var, foreground=MISSING).pack(
            side="left", padx=8)
        ttk.Button(top, text="Ugrás a méréshez", command=self.jump).pack(
            side="right", padx=2)
        ttk.Button(top, text="Excel export", command=self.export).pack(
            side="right", padx=2)
        self.grid = DataGrid(self, [
            ("Weight", "Súly", 60), ("Field", "Mező", 110),
            ("Heading", "Heading érték", 110), ("Folder", "Mappanév érték", 140),
            ("Param", "Paramétertábla", 130), ("Result", "Eredménytábla", 130),
            ("Note", "Megjegyzés", 180), ("File", "Fájl", 120),
            ("Measurement", "Mérés", 80), ("HeadingNo", "Heading nr.", 70),
            ("HeadingText", "Heading szöveg", 300),
        ], on_select=self._selected, height=16)
        self.grid.pack(fill="both", expand=True, padx=4, pady=4)
        self.detail_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.detail_var, wraplength=1000).pack(
            fill="x", padx=6, pady=3)
        self.selected = None
        parse_frame = ttk.LabelFrame(self, text="Parse figyelmeztetések (külön)")
        parse_frame.pack(fill="x", padx=4, pady=(0, 4))
        self.parse_list = tk.Listbox(parse_frame, height=4, font=("Segoe UI", 8))
        parse_scroll = ttk.Scrollbar(parse_frame, orient="vertical",
                                     command=self.parse_list.yview)
        self.parse_list.configure(yscrollcommand=parse_scroll.set)
        self.parse_list.pack(side="left", fill="x", expand=True, padx=2, pady=2)
        parse_scroll.pack(side="right", fill="y")

    def refresh(self):
        wanted = self.weight_var.get()
        rows = []
        for m in self.app.enabled_measurements:
            if wanted != "Mind" and wanted not in ("erős", "gyenge"):
                wanted = "Mind"
            for issue in m.issues:
                if wanted != "Mind" and issue.weight != wanted:
                    continue
                rows.append({
                    "Weight": issue.weight,
                    "Field": issue.field,
                    "Heading": issue.heading_val,
                    "Folder": issue.folder_val,
                    "Param": issue.param_val,
                    "Result": issue.result_val,
                    "Note": issue.note,
                    "File": m.file_name,
                    "Measurement": "%s %s" % (m.heading_no, m.heading_title),
                    "HeadingNo": m.heading_no,
                    "HeadingText": m.heading_title,
                    "_tags": ("fail",) if issue.weight == "erős" else ("warn",),
                    "_measurement": m,
                })
        self.rows = rows
        self.grid.set_data(rows)
        self.count_var.set("%d eltérés" % len(rows))
        self.parse_list.delete(0, "end")
        for message in self.app.report.warnings:
            self.parse_list.insert("end", message)
        for path, error in self.app.report.file_warnings:
            self.parse_list.insert("end", "%s: %s" % (path, error))
        if rows:
            self.detail_var.set("%s – %s" % (rows[0]["HeadingNo"], rows[0]["HeadingText"]))
        else:
            self.detail_var.set("Nincs adat-ellenőrzési eltérés.")

    def _selected(self, row):
        self.selected = row.get("_measurement")
        if self.selected:
            self.detail_var.set("%s – %s (%s)" % (
                self.selected.heading_no, self.selected.heading_title,
                self.selected.file_name))

    def jump(self):
        row = self.grid.selected_row()
        if row and row.get("_measurement"):
            self.app.show_measurement(row["_measurement"])

    def as_table(self):
        header = [cell("Súly", bold=True), cell("Mező", bold=True),
                  cell("Heading érték", bold=True), cell("Mappanév érték", bold=True),
                  cell("Paramétertábla", bold=True), cell("Eredménytábla", bold=True),
                  cell("Megjegyzés", bold=True), cell("Fájl", bold=True),
                  cell("Mérés", bold=True), cell("Heading nr.", bold=True),
                  cell("Heading szöveg", bold=True)]
        body = []
        for row in self.rows:
            body.append([
                cell(row["Weight"], FAIL if row["Weight"] == "erős" else WARN),
                cell(row["Field"]), cell(row["Heading"]), cell(row["Folder"]),
                cell(row["Param"]), cell(row["Result"]), cell(row["Note"]),
                cell(row["File"]), cell(row["Measurement"]),
                cell(row["HeadingNo"]), cell(row["HeadingText"]),
            ])
        return Table(header_rows=[header], body_rows=body,
                     title="Adat-ellenőrzési eltérések")

    def export(self):
        from tkinter import filedialog, messagebox
        from .export import export_tables
        path = filedialog.asksaveasfilename(
            title="Figyelmeztetések mentése Excelbe", defaultextension=".xlsx",
            filetypes=[("Excel munkafüzet", "*.xlsx")])
        if not path:
            return
        try:
            export_tables(path, [self.as_table()])
        except Exception as exc:
            messagebox.showerror("Export hiba", str(exc), parent=self)
            return
        self.app.status("Figyelmeztetések exportálva: %s" % path)
