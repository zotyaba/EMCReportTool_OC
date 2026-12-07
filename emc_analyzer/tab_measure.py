# -*- coding: utf-8 -*-
"""Mérések fül: lista, paramétertábla, eredménytábla, grafikon."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .model import fmt_signed
from .table_model import Cell, Table, cell, line
from .tableview import TableCanvas
from .theme import (BG, BLUE_LIGHT, FAIL, MISSING, PANEL, PASS, WARN,
                    color_for_status)
from .widgets import DataGrid
from .imageview import ImageViewer


def _param_table(m):
    header = [cell("Paraméter", bold=True), cell("Érték", bold=True)]
    order = ["Test", "Frequency range", "DUT mode", "HW config", "Test config",
             "Port", "Polarization", "RBW", "Detector(s)", "Receiver",
             "Antenna", "Artificial Network", "Probe", "Probe position",
             "Harness", "Attenuation", "Preamplifier", "HW", "Setup",
             "Adat-ellenőrzés", "Chapter", "Date"]
    rows = []
    used = set()
    for key in order:
        if key in m.params:
            used.add(key)
            color = color_for_status(m.params[key]) if key == "Adat-ellenőrzés" else None
            rows.append([cell(key), cell(m.params[key], color)])
    for key in sorted(m.params.keys()):
        if key not in used and not key.startswith("_"):
            rows.append([cell(key), cell(m.params[key])])
    rows.append([cell("Heading"), cell("%s %s" % (m.heading_no, m.heading_title))])
    rows.append([cell("Fájl"), cell(m.file_name)])
    rows.append([cell("Mappa"), cell(m.folder_name)])
    return Table(header_rows=[header], body_rows=rows, title="Paraméterek")


def _result_table(m):
    dets = set()
    for band in m.bands:
        dets.update(band.per_detector.keys())
    dets = sorted(dets)
    rbw = m.params.get("RBW", "")
    header = [cell("Band/ Test No.", bold=True), cell("Frequency range [MHz]", bold=True)]
    header.extend(cell(("%s %s margin/deviation" % (rbw, det)).strip(), bold=True)
                  for det in dets)
    header.append(cell("Result", bold=True))
    rows = []
    for band in m.bands:
        row = [cell(band.name), cell(band.freq_text)]
        for det in dets:
            value = band.per_detector.get(det)
            if value is None:
                row.append(cell("", MISSING))
            else:
                color = FAIL if value > 1e-9 else PASS
                row.append(cell("%s dB" % fmt_signed(value), color))
        color = FAIL if band.verdict.upper().startswith("FAIL") or band.is_fail() else PASS
        row.append(cell(band.verdict, color, True))
        rows.append(row)
    return Table(header_rows=[header], body_rows=rows,
                 title="Eredménytábla (a riport adataiból)")


class MeasurementsTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.current = None
        self.show_heading_no = tk.BooleanVar(value=False)
        top = ttk.Frame(self)
        top.pack(fill="x", padx=4, pady=(4, 2))
        ttk.Label(top, text="Mérések", style="Title.TLabel").pack(side="left")
        ttk.Checkbutton(top, text="Heading nr. oszlop",
                        variable=self.show_heading_no,
                        command=self.refresh).pack(side="left", padx=8)
        self.count_var = tk.StringVar(value="")
        ttk.Label(top, textvariable=self.count_var, foreground=MISSING).pack(
            side="left", padx=8)

        paned = tk.PanedWindow(self, orient="horizontal", sashrelief="raised",
                               sashwidth=5, bg=BG)
        paned.pack(fill="both", expand=True, padx=4, pady=4)
        self.grid_widget = DataGrid(paned, self._columns(), on_select=self._on_select,
                                    height=18)
        paned.add(self.grid_widget, minsize=320, stretch="always")

        right = tk.PanedWindow(paned, orient="vertical", sashrelief="raised",
                               sashwidth=5, bg=BG)
        paned.add(right, minsize=400, stretch="always")
        self.detail_border = tk.Frame(right, bg=BG, bd=0, highlightthickness=2,
                                      highlightbackground=BG)
        right.add(self.detail_border, minsize=260, stretch="always")
        inner = ttk.Frame(self.detail_border)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        self.heading_var = tk.StringVar(value="Nincs kiválasztott mérés.")
        ttk.Label(inner, textvariable=self.heading_var, style="Header.TLabel",
                  wraplength=800).pack(fill="x", padx=4, pady=(3, 1))
        self.issue_var = tk.StringVar(value="")
        self.issue_label = ttk.Label(inner, textvariable=self.issue_var)
        self.issue_label.pack(fill="x", padx=4, pady=(0, 3))
        tables = tk.PanedWindow(inner, orient="horizontal", sashrelief="raised",
                                sashwidth=4, bg=BG)
        tables.pack(fill="both", expand=True, padx=2, pady=2)
        self.param_canvas = TableCanvas(tables, on_ref=self.app.jump_to_anchor)
        tables.add(self.param_canvas, minsize=240, stretch="always")
        self.result_canvas = TableCanvas(tables, on_ref=self.app.jump_to_anchor)
        tables.add(self.result_canvas, minsize=300, stretch="always")
        self.image_viewer = ImageViewer(right)
        right.add(self.image_viewer, minsize=140, stretch="always")

    def _columns(self):
        cols = [("Heading", "Heading", 190), ("Test", "Test", 55),
                ("HW config", "HW config", 80), ("DUT mode", "DUT mode", 65),
                ("Test config", "Test config", 100), ("Port", "Port/Pol.", 75),
                ("RBW", "RBW", 60), ("Freq", "Freq", 105),
                ("Bands", "Bands", 50), ("Worst", "Worst", 70),
                ("Ell", "Ell.", 65)]
        if self.show_heading_no.get():
            cols.insert(0, ("HeadingNo", "Heading nr.", 70))
        return cols

    def refresh(self):
        rows = []
        for m in self.app.filtered_measurements:
            worst = m.worst()
            worst_text = "-" if worst is None else "%s dB" % fmt_signed(worst[2])
            status = m.params.get("Adat-ellenőrzés", "OK")
            tags = ()
            if status.startswith("ELT"):
                tags = ("fail",)
            elif status.startswith("FIGY"):
                tags = ("warn",)
            elif worst is not None and worst[2] > 1e-9:
                tags = ("fail",)
            else:
                tags = ("pass",)
            port = m.params.get("Port") or m.params.get("Polarization") or ""
            rows.append({
                "HeadingNo": m.heading_no,
                "Heading": m.heading_title,
                "Test": m.test_name,
                "HW config": m.params.get("HW config", ""),
                "DUT mode": m.params.get("DUT mode", ""),
                "Test config": m.params.get("Test config", ""),
                "Port": port,
                "RBW": m.params.get("RBW", ""),
                "Freq": m.params.get("Frequency range", ""),
                "Bands": len(m.bands),
                "Worst": worst_text,
                "Ell": status,
                "_tags": tags,
                "_mkey": m.mkey,
                "_measurement": m,
            })
        self.grid_widget.set_data(rows, columns=self._columns())
        self.count_var.set("%d mérés" % len(rows))
        if self.current is not None:
            found = self.grid_widget.select_where(
                lambda row: row.get("_mkey") == self.current.mkey)
            if not found:
                self.current = None
        if self.current is None and rows:
            first = rows[0]["_measurement"]
            self.show_measurement(first, select=True)
        elif not rows:
            self._clear_details()

    def _on_select(self, row):
        measurement = row.get("_measurement")
        if measurement is not None:
            self.current = measurement
            self._show_details(measurement)

    def show_measurement(self, m, select=True):
        self.current = m
        self._show_details(m)
        if select:
            self.grid_widget.select_where(lambda row: row.get("_mkey") == m.mkey)

    def _clear_details(self):
        self.heading_var.set("Nincs kiválasztott mérés.")
        self.issue_var.set("")
        self.detail_border.configure(highlightbackground=BG)
        self.param_canvas.set_table(None)
        self.result_canvas.set_table(None)
        self.image_viewer.clear()

    def _show_details(self, m):
        self.heading_var.set("Heading: %s %s" % (m.heading_no, m.heading_title))
        status = m.params.get("Adat-ellenőrzés", "OK")
        if m.issues:
            strong = sum(1 for i in m.issues if i.weight == "erős")
            weak = len(m.issues) - strong
            self.issue_var.set("Adat-ellenőrzés: %s  (erős: %d, gyenge: %d)"
                               % (status, strong, weak))
            self.issue_label.configure(foreground=FAIL if strong else WARN)
            self.detail_border.configure(highlightbackground=FAIL)
        else:
            self.issue_var.set("Adat-ellenőrzés: OK")
            self.issue_label.configure(foreground=PASS)
            self.detail_border.configure(highlightbackground=BG)
        self.param_canvas.set_table(_param_table(m))
        self.result_canvas.set_table(_result_table(m))
        self.image_viewer.set_image(m.image, m.image_ext)
