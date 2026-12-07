# -*- coding: utf-8 -*-
"""GUI színek, betűk és ttk stílusok."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

BG = "#F3F5F8"
PANEL = "#FFFFFF"
BLUE = "#00A0F5"
BLUE_DARK = "#0078B8"
BLUE_LIGHT = "#E3F2FD"
PASS = "#00B050"
FAIL = "#E00000"
WARN = "#E36C0A"
MISSING = "#898989"
TEXT = "#1F1F1F"
GRID = "#C8CDD3"

FONT = ("Segoe UI", 9)
FONT_SMALL = ("Segoe UI", 8)
FONT_BOLD = ("Segoe UI", 9, "bold")
FONT_TITLE = ("Segoe UI", 12, "bold")
FONT_BIG = ("Segoe UI", 16, "bold")


def apply_theme(root):
    # type: (tk.Tk) -> ttk.Style
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    root.configure(bg=BG)
    style.configure(".", font=FONT, background=BG, foreground=TEXT)
    style.configure("TFrame", background=BG)
    style.configure("Panel.TFrame", background=PANEL)
    style.configure("Card.TFrame", background=PANEL, relief="flat")
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
    style.configure("Header.TLabel", background=BG, foreground=BLUE_DARK,
                    font=FONT_BOLD)
    style.configure("Title.TLabel", background=BG, foreground=BLUE_DARK,
                    font=FONT_TITLE)
    style.configure("Status.TLabel", background="#E8ECF0", foreground=TEXT)
    style.configure("TButton", padding=(8, 3))
    style.configure("Accent.TButton", background=BLUE, foreground="white",
                    padding=(10, 4))
    style.map("Accent.TButton", background=[("active", BLUE_DARK)])
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", padding=(10, 5), background="#DCE3EA")
    style.map("TNotebook.Tab",
              background=[("selected", BLUE)],
              foreground=[("selected", "white")])
    style.configure("Treeview", rowheight=22, background=PANEL,
                    fieldbackground=PANEL, borderwidth=0)
    style.configure("Treeview.Heading", font=FONT_BOLD, background="#DCE3EA")
    style.configure("TLabelframe", background=BG)
    style.configure("TLabelframe.Label", background=BG, font=FONT_BOLD)
    style.configure("TCheckbutton", background=BG)
    style.configure("TRadiobutton", background=BG)
    style.configure("TEntry", fieldbackground="white")
    style.configure("TCombobox", fieldbackground="white")
    style.configure("Horizontal.TProgressbar", background=BLUE,
                    troughcolor="#DCE3EA")
    style.configure("TSeparator", background=GRID)
    return style


def color_for_status(status):
    # type: (str) -> str
    value = (status or "").upper()
    if value.startswith("ELT") or value.startswith("FAIL"):
        return FAIL
    if value.startswith("FIGY") or value.startswith("WARN"):
        return WARN
    if value.startswith("OK") or value.startswith("PASS"):
        return PASS
    return MISSING
