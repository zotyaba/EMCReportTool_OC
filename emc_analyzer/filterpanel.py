# -*- coding: utf-8 -*-
"""Bal oldali szűrő-panel: kiemelt teszt-választó, kaszkádos listák."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import analysis
from .theme import BG, BLUE, BLUE_LIGHT, FONT_BOLD, MISSING, PANEL
from .widgets import FilterList, ScrollableFrame


class FilterPanel(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master, width=310)
        self.app = app
        self.lists = {}
        self.heights = {}
        self._test_inner = None
        top = ttk.Frame(self)
        top.pack(fill="x", padx=6, pady=(6, 2))
        ttk.Label(top, text="Szűrők", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="Törlés", width=7,
                   command=self.app.reset_filters).pack(side="right")
        ttk.Label(top, text="Ambient (noise) mérések is").pack(side="right", padx=4)
        ttk.Checkbutton(top, variable=self.app.use_ambient,
                        command=self.app.on_ambient_change).pack(side="right")
        self.scroll = ScrollableFrame(self, bg=BG)
        self.scroll.pack(fill="both", expand=True, padx=2, pady=2)
        self.inner = self.scroll.inner
        self.test_box = tk.Frame(self.inner, bg=BLUE_LIGHT, bd=1, relief="solid",
                                 highlightbackground=BLUE)
        self.test_box.pack(fill="x", padx=3, pady=(2, 6))
        title = tk.Label(self.test_box, text="Teszt (kiemelt)", bg=BLUE_LIGHT,
                         fg="#0078B8", font=FONT_BOLD, anchor="w")
        title.pack(fill="x", padx=5, pady=(4, 1))
        self._test_inner = tk.Frame(self.test_box, bg=BLUE_LIGHT)
        self._test_inner.pack(fill="x", padx=3, pady=(0, 4))
        self.all_test_var = tk.BooleanVar(value=True)
        self._test_built = False

    def refresh(self):
        selected = self.app.selected_filters
        active = analysis.active_measurements(
            self.app.enabled_measurements, self.app.use_ambient.get())
        self._build_tests(active, selected)
        fields = [f for f in analysis.available_filter_fields(active) if f != "Test"]
        if "Date" in fields:
            fields.remove("Date")
            fields.append("Date")
        for field in fields:
            if field not in self.lists:
                widget = FilterList(self.inner, field, self._on_list_change,
                                    height=self.heights.get(field, 130))
                widget.pack(fill="x", padx=3, pady=1)
                self.lists[field] = widget
            counts = analysis.cascading_counts(active, selected, field,
                                               use_ambient=True)
            values = set(value for value, _count in counts)
            chosen = set(selected.get(field, set()))
            for value in chosen:
                if value not in values:
                    counts.append((value, 0))
            counts.sort(key=lambda item: item[0].lower())
            self.lists[field].set_values(counts, chosen,
                                         height=self.heights.get(field, 130))
        for field in list(self.lists.keys()):
            if field not in fields:
                self.lists.pop(field).destroy()

    def _build_tests(self, active, selected):
        for child in self._test_inner.winfo_children():
            child.destroy()
        counts = analysis.cascading_counts(active, selected, "Test", use_ambient=True)
        chosen = set(selected.get("Test", set()))
        values = [value for value, _count in counts]
        for value in chosen:
            if value not in values:
                counts.append((value, 0))
        counts.sort(key=lambda item: item[0].lower())
        all_state = not chosen
        self.all_test_var.set(all_state)
        all_cb = tk.Checkbutton(
            self._test_inner, text="All test", variable=self.all_test_var,
            bg=BLUE_LIGHT, activebackground=BLUE_LIGHT, anchor="w",
            font=FONT_BOLD, command=self._on_all_test)
        all_cb.pack(fill="x")
        self._test_vars = {}
        for value, count in counts:
            var = tk.BooleanVar(value=value in chosen)
            self._test_vars[value] = var
            cb = tk.Checkbutton(
                self._test_inner, text="%s (%d)" % (value, count), variable=var,
                bg=BLUE_LIGHT, activebackground=BLUE_LIGHT, anchor="w",
                command=lambda v=value: self._on_test(v))
            cb.pack(fill="x")
        self._test_built = True

    def _on_all_test(self):
        if not self.all_test_var.get():
            self.all_test_var.set(True)
            return
        for var in self._test_vars.values():
            var.set(False)
        self.app.selected_filters.pop("Test", None)
        self.app.on_filter_change("Test", set())

    def _on_test(self, value):
        checked = set(v for v, var in self._test_vars.items() if var.get())
        self.all_test_var.set(not checked)
        if checked:
            self.app.selected_filters["Test"] = checked
        else:
            self.app.selected_filters.pop("Test", None)
        self.app.on_filter_change("Test", checked)

    def _on_list_change(self, field, values):
        if values:
            self.app.selected_filters[field] = set(values)
        else:
            self.app.selected_filters.pop(field, None)
        self.app.on_filter_change(field, values)
