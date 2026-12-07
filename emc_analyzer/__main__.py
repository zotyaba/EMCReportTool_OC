# -*- coding: utf-8 -*-
"""Program belépési pont: python -m emc_analyzer [--ready-flag FÁJL] [fájlok]."""
from __future__ import annotations

import argparse
import ctypes
import logging
import os
import sys
import traceback


def _program_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _log_path():
    return os.path.join(_program_root(), "emc_analyzer.log")


def _setup_logging():
    kwargs = dict(filename=_log_path(), level=logging.INFO,
                  format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        logging.basicConfig(encoding="utf-8", **kwargs)
    except TypeError:  # Python 3.8
        logging.basicConfig(**kwargs)
    except Exception:
        logging.basicConfig(level=logging.INFO)


def _set_dpi_awareness():
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _show_error(message):
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Indítási hiba", message)
        root.destroy()
    except Exception:
        sys.stderr.write(message + "\n")
        traceback.print_exc()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        description="EMC Test Report feldolgozó (Word .docx)")
    parser.add_argument("--ready-flag", dest="ready_flag", default="",
                        help="A főablak kész állapotát jelző fájl (splash).")
    parser.add_argument("files", nargs="*", help="Megnyitandó .docx fájlok vagy mappa.")
    args = parser.parse_args(argv)
    _setup_logging()
    _set_dpi_awareness()
    try:
        from .gui import App
        app = App(ready_flag=args.ready_flag or None,
                  initial_paths=args.files or None)
        app.mainloop()
        return 0
    except Exception as exc:
        logging.exception("Indítási hiba")
        if args.ready_flag:
            try:
                with open(args.ready_flag, "w", encoding="utf-8") as handle:
                    handle.write("error")
            except OSError:
                pass
        _show_error("A program nem indult el.\n\n%s: %s\n\nRészletek: %s"
                    % (type(exc).__name__, exc, _log_path()))
        return 1


if __name__ == "__main__":
    sys.exit(main())
