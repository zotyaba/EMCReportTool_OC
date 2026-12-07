# -*- coding: utf-8 -*-
"""Grafikon-megjelenítő nagyítással (PNG/GIF közvetlen, egyéb GDI+)."""
from __future__ import annotations

import base64
import tkinter as tk
from tkinter import ttk

from . import imgconv
from .theme import BG, GRID, MISSING, PANEL


class ImageViewer(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self._orig = None
        self._image = None
        self._zoom = 100
        self._syncing = False
        controls = ttk.Frame(self)
        controls.pack(fill="x", pady=(2, 3))
        ttk.Label(controls, text="Nagyítás:").pack(side="left")
        self.scale = ttk.Scale(controls, from_=10, to=400, orient="horizontal",
                               command=self._on_scale, length=180)
        self.zoom_var = tk.StringVar(value="100")
        self._syncing = True
        self.scale.set(100)
        self._syncing = False
        self.scale.pack(side="left", padx=4)
        self.entry = ttk.Entry(controls, textvariable=self.zoom_var, width=6)
        self.entry.pack(side="left")
        self.entry.bind("<Return>", self._on_entry)
        ttk.Label(controls, text="%").pack(side="left", padx=(2, 8))
        self.reset_button = ttk.Button(controls, text="Alapméret",
                                      command=lambda: self.set_zoom(100))
        self.reset_button.pack(side="left")
        self.info_var = tk.StringVar(value="")
        ttk.Label(controls, textvariable=self.info_var, foreground=MISSING).pack(
            side="right")
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, bg=PANEL, highlightthickness=1,
                                highlightbackground=GRID)
        self.vbar = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        self.hbar = ttk.Scrollbar(body, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=self.vbar.set, xscrollcommand=self.hbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vbar.grid(row=0, column=1, sticky="ns")
        self.hbar.grid(row=1, column=0, sticky="ew")
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        self._placeholder("Nincs kiválasztott grafikon.")

    def _placeholder(self, text):
        self.canvas.delete("all")
        self.canvas.configure(scrollregion=(0, 0, 1, 1))
        self.canvas.create_text(12, 12, anchor="nw", text=text, fill=MISSING,
                                font=("Segoe UI", 9))

    def clear(self):
        self._orig = None
        self._image = None
        self._placeholder("Nincs kiválasztott grafikon.")
        self.info_var.set("")

    def set_image(self, data, ext):
        self._orig = None
        self._image = None
        if not data:
            self._placeholder("A méréshez nincs grafikon a riportban.")
            self.info_var.set("")
            return
        ext = (ext or "").lower().lstrip(".")
        payload = data
        if ext not in ("png", "gif"):
            try:
                payload = imgconv.to_png(data, ext)
            except Exception as exc:
                self._placeholder("A kép nem jeleníthető meg ezen a gépen.\n%s" % exc)
                self.info_var.set("")
                return
            ext = "png"
        try:
            encoded = base64.b64encode(payload).decode("ascii")
            photo = tk.PhotoImage(data=encoded)
        except tk.TclError as exc:
            self._placeholder("A kép nem jeleníthető meg: %s" % exc)
            return
        self._orig = photo
        self._zoom = 100
        self._syncing = True
        self.scale.set(100)
        self.zoom_var.set("100")
        self._syncing = False
        self._show()

    def _show(self):
        if self._orig is None:
            return
        self.canvas.delete("all")
        pct = self._zoom
        try:
            if pct >= 100:
                factor = max(1, int(round(pct / 100.0)))
                self._image = self._orig.zoom(factor)
            else:
                factor = max(1, int(round(100.0 / pct)))
                self._image = self._orig.subsample(factor)
        except tk.TclError:
            self._image = self._orig
        self.canvas.create_image(0, 0, anchor="nw", image=self._image)
        self.canvas.configure(scrollregion=(0, 0, self._image.width(),
                                            self._image.height()))
        self.info_var.set("%dx%d px" % (self._image.width(), self._image.height()))

    def set_zoom(self, pct):
        try:
            pct = int(round(float(pct)))
        except (TypeError, ValueError):
            return
        pct = max(10, min(800, pct))
        self._zoom = pct
        self._syncing = True
        self.scale.set(pct)
        self.zoom_var.set(str(pct))
        self._syncing = False
        self._show()

    def _on_scale(self, value):
        if self._syncing:
            return
        self.set_zoom(float(value))

    def _on_entry(self, _event=None):
        try:
            value = float(self.zoom_var.get().replace(",", "."))
        except ValueError:
            self.zoom_var.set(str(self._zoom))
            return
        self.set_zoom(value)
