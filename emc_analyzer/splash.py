# -*- coding: utf-8 -*-
"""Külön folyamatú indítóablak (splash)."""
from __future__ import annotations

import base64
import os
import sys
import time
import tkinter as tk
from tkinter import ttk

from ._logo import LOGO_B64
from .version import APP_NAME_HU, VERSION


def main(argv=None):
    argv = argv or sys.argv
    flag = argv[1] if len(argv) > 1 else ""
    root = tk.Tk()
    root.title(APP_NAME_HU)
    width, height = 430, 300
    root.update_idletasks()
    x = (root.winfo_screenwidth() - width) // 2
    y = (root.winfo_screenheight() - height) // 2
    root.geometry("%dx%d+%d+%d" % (width, height, x, y))
    root.overrideredirect(True)
    root.configure(bg="#FFFFFF")
    frame = tk.Frame(root, bg="#FFFFFF", highlightthickness=2,
                     highlightbackground="#00A0F5")
    frame.pack(fill="both", expand=True)
    try:
        logo = tk.PhotoImage(data=LOGO_B64)
        logo_label = tk.Label(frame, image=logo, bg="#FFFFFF")
        logo_label.image = logo
        logo_label.pack(pady=(18, 6))
    except tk.TclError:
        tk.Label(frame, text="EMC", font=("Segoe UI", 32, "bold"),
                 fg="#00A0F5", bg="#FFFFFF").pack(pady=(24, 6))
    tk.Label(frame, text=APP_NAME_HU, font=("Segoe UI", 12, "bold"),
             fg="#1F1F1F", bg="#FFFFFF").pack()
    tk.Label(frame, text="Verzió %s" % VERSION, font=("Segoe UI", 9),
             fg="#898989", bg="#FFFFFF").pack(pady=(1, 8))
    bar = ttk.Progressbar(frame, mode="indeterminate", length=300)
    bar.pack(pady=4)
    bar.start(12)
    tk.Label(frame, text="Betöltés\u2026 (első indításnál hosszabb lehet)",
             font=("Segoe UI", 9), fg="#0078B8", bg="#FFFFFF").pack(pady=(8, 4))
    started = time.time()
    limit = 30.0 if flag else 5.0

    def poll():
        if flag and os.path.exists(flag):
            try:
                os.unlink(flag)
            except OSError:
                pass
            root.destroy()
            return
        if time.time() - started > limit:
            root.destroy()
            return
        root.after(200, poll)

    root.after(200, poll)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
