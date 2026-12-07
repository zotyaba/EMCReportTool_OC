# -*- coding: utf-8 -*-
"""Complete Test Results fül."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import analysis
from .gui_common import TableOutputMixin
from .tableview import TableCanvas
from .tables import CompleteOpts, build_complete
from .theme import MISSING
from .widgets import MultiSelectList, Tooltip


COMMENT_MODES = {
    "auto (hibás sávnál minden detektor)": "auto",
    "csak a legrosszabb": "worst",
    "sávonként": "band",
    "sávonként és detektoronként": "band_det",
    "csak deviation": "deviation",
    "nincs": "none",
}


class CompleteTab(ttk.Frame, TableOutputMixin):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.tables = []
        self.table_canvas = None
        self.table_selector = None
        self._dim_values = []
        top = ttk.Frame(self)
        top.pack(fill="x", padx=4, pady=4)
        ttk.Label(top, text="Complete Test Results", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="Táblázat generálása", style="Accent.TButton",
                   command=self.generate).pack(side="right", padx=4)

        mid = ttk.Frame(self)
        mid.pack(fill="x", padx=4, pady=2)
        self.groups_list = MultiSelectList(mid, [], height=80,
                                           title="Csoport-oszlopok (a teszten felül)")
        self.groups_list.pack(side="left", fill="both", expand=True, padx=(0, 6))
        right = ttk.Frame(mid)
        right.pack(side="left", fill="both", expand=True)
        line1 = ttk.Frame(right)
        line1.pack(fill="x", pady=1)
        ttk.Label(line1, text="Megjegyzés-mód:").pack(side="left")
        self.comment_var = tk.StringVar(value=list(COMMENT_MODES.keys())[0])
        combo = ttk.Combobox(line1, textvariable=self.comment_var, width=34,
                             state="readonly", values=list(COMMENT_MODES.keys()))
        combo.pack(side="left", padx=4)
        self.numeric_var = tk.BooleanVar(value=False)
        cb = ttk.Checkbutton(line1, text="Szám (riport-előjellel)",
                             variable=self.numeric_var)
        cb.pack(side="left", padx=4)
        Tooltip(cb, "Az eredmény előjeles szám: a riportban a margin pozitív.")

        checks = ttk.Frame(right)
        checks.pack(fill="x", pady=1)
        self.chapter_var = tk.BooleanVar(value=True)
        self.range_var = tk.BooleanVar(value=True)
        self.n_var = tk.BooleanVar(value=True)
        self.worst_var = tk.BooleanVar(value=True)
        self.bold_var = tk.BooleanVar(value=True)
        self.ref_var = tk.BooleanVar(value=True)
        self.consistency_var = tk.BooleanVar(value=True)
        self.only_fail_var = tk.BooleanVar(value=False)
        self.refs_fail_var = tk.BooleanVar(value=False)
        self.no_pass_var = tk.BooleanVar(value=False)
        items = [
            ("Chapter oszlop", self.chapter_var, "A főfejezet sorszáma, kattintható."),
            ("Frekvenciatartomány", self.range_var, "A teszt leírásában."),
            ("N (mérésszám)", self.n_var, "Hány mérés tartozik a sorhoz."),
            ("Legrosszabb érték", self.worst_var, "Az eredmény alatt."),
            ("Félkövér legrosszabb", self.bold_var, ""),
            ("[ref] hivatkozás", self.ref_var, "A mérés fejezetszáma."),
            ("Adat-eltérés jelzése", self.consistency_var, ""),
            ("Csak FAILED megjegyzés", self.only_fail_var,
             "PASS mellé semmilyen margin-info nem kerül."),
            ("[ref] csak FAILED", self.refs_fail_var, ""),
            ("PASS esetén nincs megjegyzés", self.no_pass_var, ""),
        ]
        for index, (text, var, tip) in enumerate(items):
            cb = ttk.Checkbutton(checks, text=text, variable=var)
            cb.grid(row=index // 5, column=index % 5, sticky="w", padx=3, pady=1)
            if tip:
                Tooltip(cb, tip)

        selector = ttk.Frame(self)
        selector.pack(fill="x", padx=4, pady=(3, 0))
        ttk.Label(selector, text="Megjelenített táblázat:").pack(side="left")
        self.table_selector = ttk.Combobox(selector, state="readonly", width=40)
        self.table_selector.pack(side="left", padx=4)
        self.table_selector.bind("<<ComboboxSelected>>", self.on_table_selector)
        self.build_output_buttons(selector).pack(side="right")
        self.table_canvas = TableCanvas(self, on_ref=app.jump_to_anchor)
        self.table_canvas.pack(fill="both", expand=True, padx=4, pady=2)
        self.status_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.status_var, foreground=MISSING).pack(
            fill="x", padx=6, pady=2)

    def refresh(self):
        values = ["Chapter", "Test"]
        for field in analysis.available_filter_fields(self.app.enabled_measurements):
            if field not in values:
                values.append(field)
        if values != self._dim_values:
            self._dim_values = values
            self.groups_list.set_values(values, self.groups_list.get_selected())

    def generate(self):
        opts = CompleteOpts(
            groups=self.groups_list.get_selected(),
            comment_mode=COMMENT_MODES.get(self.comment_var.get(), "auto"),
            numeric=self.numeric_var.get(),
            show_ref=self.ref_var.get(),
            chapter_column=self.chapter_var.get(),
            show_range=self.range_var.get(),
            show_n=self.n_var.get(),
            show_worst=self.worst_var.get(),
            bold_worst=self.bold_var.get(),
            no_comment_pass=self.no_pass_var.get(),
            flag_consistency=self.consistency_var.get(),
            only_fail=self.only_fail_var.get(),
            refs_fail_only=self.refs_fail_var.get(),
            include_immunity=not bool(self.app.selected_filters),
        )
        chapters = self.app.enabled_chapters if opts.include_immunity else []
        table = build_complete(self.app.filtered_measurements, chapters, opts)
        self.set_tables([table])
        self.status_var.set("%d sor, %d cella." % (len(table.body_rows), self.cell_count()))
        self.app.status("Complete Test Results elkészült.")

    def try_generate(self):
        if not self.tables:
            self.generate()

    def export_current(self):
        self.export_xlsx()

    def current_for_export(self):
        return self.current_table()
