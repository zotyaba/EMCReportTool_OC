# -*- coding: utf-8 -*-
"""Result Summary Table fül."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import analysis
from .gui_common import TableOutputMixin
from .tableview import TableCanvas
from .tables import SUMMARY_PRESETS, SummaryOpts, build_summary
from .theme import MISSING
from .widgets import MultiSelectList, Tooltip


class SummaryTab(ttk.Frame, TableOutputMixin):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.tables = []
        self.table_canvas = None
        self.table_selector = None
        self._dim_values = []
        self._initialized = False
        controls = ttk.Frame(self)
        controls.pack(fill="x", padx=4, pady=4)
        ttk.Label(controls, text="Result Summary Table",
                  style="Title.TLabel").pack(side="left")
        ttk.Label(controls, text="Teszt:").pack(side="left", padx=(12, 2))
        self.test_var = tk.StringVar(value="All test")
        self.test_combo = ttk.Combobox(controls, textvariable=self.test_var,
                                       width=14, state="readonly")
        self.test_combo.pack(side="left")
        ttk.Label(controls, text="Preset:").pack(side="left", padx=(12, 2))
        self.preset_var = tk.StringVar(value="Worst-case Summary")
        self.preset_combo = ttk.Combobox(controls, textvariable=self.preset_var,
                                         width=32, state="readonly",
                                         values=list(SUMMARY_PRESETS.keys()))
        self.preset_combo.pack(side="left")
        self.preset_combo.bind("<<ComboboxSelected>>", self._on_preset)

        dims = ttk.Frame(self)
        dims.pack(fill="x", padx=4, pady=2)
        self.rows_list = MultiSelectList(dims, [], height=90,
                                         title="Sorok (dimenziók)")
        self.rows_list.pack(side="left", fill="both", expand=True, padx=(0, 3))
        self.cols_list = MultiSelectList(dims, [], height=90,
                                         title="Oszlopok (dimenziók)")
        self.cols_list.pack(side="left", fill="both", expand=True, padx=(3, 0))

        options = ttk.Frame(self)
        options.pack(fill="x", padx=4, pady=2)
        ttk.Label(options, text="Cella:").pack(side="left")
        self.cell_var = tk.StringVar(value="szöveg")
        self.cell_combo = ttk.Combobox(options, textvariable=self.cell_var, width=14,
                                       state="readonly",
                                       values=("szöveg", "szám", "detektor-sorok"))
        self.cell_combo.pack(side="left", padx=(2, 10))
        ttk.Label(options, text="Fejléc [ref]:").pack(side="left")
        self.head_var = tk.StringVar(value="nincs")
        self.head_combo = ttk.Combobox(options, textvariable=self.head_var, width=14,
                                       state="readonly",
                                       values=("nincs", "csak FAILED", "csak PASS",
                                               "mindkettő"))
        self.head_combo.pack(side="left", padx=(2, 10))
        Tooltip(self.head_combo, "A PASS/FAILED fejsor mellé is kerüljön-e [ref].")
        self.passonly_var = tk.BooleanVar(value=False)
        cb = ttk.Checkbutton(options, text="PASS esetén csak PASS",
                             variable=self.passonly_var)
        cb.pack(side="left", padx=4)
        Tooltip(cb, "PASS eredménynél csak a PASS felirat jelenik meg, margin nélkül.")
        self.show_ref_var = tk.BooleanVar(value=True)
        cb2 = ttk.Checkbutton(options, text="[ref] hivatkozás",
                              variable=self.show_ref_var)
        cb2.pack(side="left", padx=4)
        Tooltip(cb2, "A mérés fejezetszáma kattintható hivatkozásként.")
        ttk.Button(options, text="Táblázat generálása", style="Accent.TButton",
                   command=self.generate).pack(side="right", padx=4)

        selector = ttk.Frame(self)
        selector.pack(fill="x", padx=4)
        ttk.Label(selector, text="Megjelenített táblázat:").pack(side="left")
        self.table_selector = ttk.Combobox(selector, state="readonly", width=40)
        self.table_selector.pack(side="left", padx=4)
        self.table_selector.bind("<<ComboboxSelected>>", self.on_table_selector)
        self.build_output_buttons(selector).pack(side="right")
        self.table_canvas = TableCanvas(self, on_ref=app.jump_to_anchor)
        self.table_canvas.pack(fill="both", expand=True, padx=4, pady=(2, 4))
        self.status_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.status_var, foreground=MISSING).pack(
            fill="x", padx=6, pady=2)

    def refresh(self):
        values = self._dimension_values()
        if not self._initialized and values:
            self._initialized = True
            self._dim_values = values
            self.rows_list.set_values(values, ["HW config"])
            self.cols_list.set_values(values, ["Band"])
        elif values != self._dim_values:
            self._dim_values = values
            rows_sel = self.rows_list.get_selected()
            cols_sel = self.cols_list.get_selected()
            if not rows_sel and "HW config" in values:
                rows_sel = ["HW config"]
            if not cols_sel and "Band" in values:
                cols_sel = ["Band"]
            self.rows_list.set_values(values, rows_sel)
            self.cols_list.set_values(values, cols_sel)
        tests = ["All test"] + sorted(set(m.test_name for m in self.app.active_measurements))
        self.test_combo.configure(values=tests)
        if self.test_var.get() not in tests:
            self.test_var.set("All test")

    def _dimension_values(self):
        values = ["Chapter", "Test", "Band"]
        for field in analysis.available_filter_fields(self.app.enabled_measurements):
            if field not in values:
                values.append(field)
        return values

    def _on_preset(self, _event=None):
        preset = SUMMARY_PRESETS.get(self.preset_var.get())
        if not preset:
            return
        self.rows_list.set_values(self._dim_values or self._dimension_values(),
                                  preset["rows"])
        self.cols_list.set_values(self._dim_values or self._dimension_values(),
                                  preset["cols"])
        reverse = {"text": "szöveg", "number": "szám", "detector": "detektor-sorok"}
        self.cell_var.set(reverse.get(preset["cell_type"], "szöveg"))
        self.generate()

    def _head_code(self):
        return {"nincs": "none", "csak FAILED": "fail", "csak PASS": "pass",
                "mindkettő": "both"}.get(self.head_var.get(), "none")

    def _cell_code(self):
        return {"szöveg": "text", "szám": "number",
                "detektor-sorok": "detector"}.get(self.cell_var.get(), "text")

    def generate(self):
        test = self.test_var.get()
        if test == "All test":
            test = ""
        opts = SummaryOpts(
            rows=self.rows_list.get_selected(),
            cols=self.cols_list.get_selected(),
            cell_type=self._cell_code(),
            passonly=self.passonly_var.get(),
            head_refs=self._head_code(),
            show_ref=self.show_ref_var.get(),
            test=test,
        )
        tables = build_summary(self.app.filtered_measurements, opts)
        self.set_tables(tables)
        if tables:
            self.status_var.set("%d táblázat, %d cella." % (
                len(tables), self.cell_count()))
            self.app.status("Result Summary elkészült.")
        else:
            self.status_var.set("Nincs megjeleníthető adat a kiválasztott szűrőkkel.")

    def try_generate(self):
        if not self.tables:
            self.generate()

    def export_current(self):
        self.export_xlsx()

    def current_for_export(self):
        return self.current_table()
