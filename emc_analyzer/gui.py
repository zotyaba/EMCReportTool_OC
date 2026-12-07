# -*- coding: utf-8 -*-
"""Főablak: eszköztár, szűrők, fülek, háttérbetöltés, állapotsor."""
from __future__ import annotations

import logging
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import analysis, bookmarks, export, loader, theme
from .filterpanel import FilterPanel
from .model import LoadReport
from .tab_complete import CompleteTab
from .tab_files import FilesTab
from .tab_measure import MeasurementsTab
from .tab_ranking import RankingTab
from .tab_summary import SummaryTab
from .tab_warnings import WarningsTab
from .tab_worstbest import WorstBestTab
from .table_model import write_csv
from .tables import measurements_table
from .version import APP_NAME_HU, VERSION


class App(tk.Tk):
    def __init__(self, ready_flag=None, initial_paths=None):
        super().__init__()
        self.title("%s %s" % (APP_NAME_HU, VERSION))
        self.geometry("1400x850")
        self.minsize(1000, 650)
        self.withdraw()
        theme.apply_theme(self)
        self.report = LoadReport()
        self.file_enabled = {}
        self.selected_filters = {}
        self.use_ambient = tk.BooleanVar(value=False)
        self.current_measurement = None
        self.loading = False
        self._queue = queue.Queue()
        self._ready_flag = ready_flag
        self._refresh_key = None
        self._filter_timer = None
        self._busy_widgets = []
        self.logger = logging.getLogger("emc_analyzer")
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.report_callback_exception = self._exception
        self.after(100, self._poll_queue)
        self.after(120, self.show_front)
        self.bind("<F5>", lambda _e: self.refresh_docs())
        self.bind("<Control-o>", lambda _e: self.open_files())
        if initial_paths:
            self.after(200, lambda: self.load_paths(initial_paths))

    # ------------------------------------------------------------------
    # Felépítés
    # ------------------------------------------------------------------
    def _build(self):
        toolbar = ttk.Frame(self, padding=(6, 5))
        toolbar.pack(side="top", fill="x")
        buttons = [
            ("Fájlok megnyitása", self.open_files),
            ("Mappa megnyitása", self.open_folder),
            ("Doksik frissítése (F5)", self.refresh_docs),
            ("Könyvjelzők beszúrása", self.insert_bookmarks),
        ]
        for text, command in buttons:
            button = ttk.Button(toolbar, text=text, command=command)
            button.pack(side="left", padx=2)
            self._busy_widgets.append(button)
        self.export_button = ttk.Menubutton(toolbar, text="Export")
        menu = tk.Menu(self.export_button, tearoff=False)
        menu.add_command(label="Excel \u2013 aktív táblázat", command=self.export_active_xlsx)
        menu.add_command(label="PNG \u2013 aktív táblázat", command=self.export_active_png)
        menu.add_separator()
        menu.add_command(label="Excel \u2013 nyers adatok", command=self.export_raw_xlsx)
        menu.add_command(label="CSV \u2013 nyers adatok", command=self.export_raw_csv)
        self.export_button["menu"] = menu
        self.export_button.pack(side="left", padx=2)
        self._busy_widgets.append(self.export_button)
        ttk.Label(toolbar, text="EMC riport feldolgozó",
                  style="Header.TLabel").pack(side="right", padx=8)

        statusbar = ttk.Frame(self)
        statusbar.pack(side="bottom", fill="x")
        self.progress = ttk.Progressbar(statusbar, mode="determinate", maximum=100,
                                        length=180)
        self.progress.pack(side="left", padx=(6, 4), pady=3)
        self.status_var = tk.StringVar(value="Kész.")
        ttk.Label(statusbar, textvariable=self.status_var,
                  style="Status.TLabel").pack(side="left", fill="x", expand=True)
        self.count_var = tk.StringVar(value="")
        ttk.Label(statusbar, textvariable=self.count_var,
                  style="Status.TLabel").pack(side="right", padx=8)

        main = tk.PanedWindow(self, orient="horizontal", sashrelief="raised",
                              sashwidth=5, bg=theme.BG)
        main.pack(fill="both", expand=True)
        self.filter_panel = FilterPanel(main, self)
        main.add(self.filter_panel, minsize=260, width=310, stretch="never")
        self.notebook = ttk.Notebook(main)
        main.add(self.notebook, minsize=650, stretch="always")

        self.measure_tab = MeasurementsTab(self.notebook, self)
        self.worst_tab = WorstBestTab(self.notebook, self, worst=True)
        self.best_tab = WorstBestTab(self.notebook, self, worst=False)
        self.summary_tab = SummaryTab(self.notebook, self)
        self.complete_tab = CompleteTab(self.notebook, self)
        self.ranking_tab = RankingTab(self.notebook, self)
        self.warnings_tab = WarningsTab(self.notebook, self)
        self.files_tab = FilesTab(self.notebook, self)
        self.notebook.add(self.measure_tab, text="Mérések")
        self.notebook.add(self.worst_tab, text="Worst-case results")
        self.notebook.add(self.best_tab, text="Best-case results")
        self.notebook.add(self.summary_tab, text="Result Summary Table")
        self.notebook.add(self.complete_tab, text="Complete Test Results")
        self.notebook.add(self.ranking_tab, text="Rangsor")
        self.notebook.add(self.warnings_tab, text="Figyelmeztetések (0)")
        self.notebook.add(self.files_tab, text="Betöltött fájlok")
        self.notebook.bind("<<NotebookTabChanged>>", self._tab_changed)

    # ------------------------------------------------------------------
    # Adatok
    # ------------------------------------------------------------------
    @property
    def enabled_measurements(self):
        return [m for m in self.report.measurements
                if self.file_enabled.get(m.file_path, True)]

    @property
    def active_measurements(self):
        return analysis.active_measurements(self.enabled_measurements,
                                            self.use_ambient.get())

    @property
    def enabled_chapters(self):
        return [c for c in self.report.chapters
                if self.file_enabled.get(c.file_path, True)]

    @property
    def filtered_measurements(self):
        return analysis.apply_filters(self.enabled_measurements,
                                      self.selected_filters,
                                      self.use_ambient.get())

    def show_front(self):
        try:
            self.deiconify()
            self.lift()
            self.focus_force()
        except tk.TclError:
            pass
        if self._ready_flag:
            try:
                with open(self._ready_flag, "w", encoding="utf-8") as handle:
                    handle.write("ready")
            except OSError:
                pass
            self._ready_flag = None

    def status(self, message):
        self.status_var.set(message)
        try:
            self.update_idletasks()
        except tk.TclError:
            pass

    def set_progress(self, percent, message=""):
        try:
            self.progress["value"] = max(0, min(100, int(percent)))
        except tk.TclError:
            return
        if message:
            self.status(message)

    def _set_busy(self, busy):
        state = "disabled" if busy else "normal"
        for widget in self._busy_widgets:
            try:
                widget.configure(state=state)
            except tk.TclError:
                pass
        self.loading = busy

    # ------------------------------------------------------------------
    # Betöltés
    # ------------------------------------------------------------------
    def open_files(self):
        paths = filedialog.askopenfilenames(
            title="EMC riportok kiválasztása", parent=self,
            filetypes=[("Word riport", "*.docx"), ("Minden fájl", "*.*")])
        if paths:
            self.load_paths(list(paths))

    def open_folder(self):
        path = filedialog.askdirectory(title="Mappa kiválasztása (rekurzív .docx)",
                                       parent=self)
        if path:
            self.load_paths([path])

    def load_paths(self, paths, synchronous=False, preserve=False):
        if self.loading:
            self.status("Betöltés már folyamatban van.")
            return
        files = loader.collect_docx(paths)
        if not files:
            messagebox.showinfo("Betöltés", "Nem található .docx fájl a kiválasztott helyen.",
                                parent=self)
            return
        self._set_busy(True)
        self.progress["value"] = 0
        self.status("Betöltés: %d fájl..." % len(files))
        if synchronous:
            try:
                report = loader.load_files(
                    files, progress=lambda frac, msg: self.set_progress(frac * 100, msg))
            except Exception as exc:
                self._set_busy(False)
                self._exception(type(exc), exc, None)
                return
            self._finish_load(report, files, preserve)
            return
        threading.Thread(target=self._load_thread, args=(files, preserve),
                         daemon=True).start()

    def _load_thread(self, files, preserve):
        try:
            report = loader.load_files(
                files, progress=lambda frac, msg: self._queue.put(("progress", frac, msg)))
            self._queue.put(("done", report, files, preserve))
        except Exception as exc:
            self._queue.put(("error", exc, None, preserve))

    def _poll_queue(self):
        try:
            while True:
                message = self._queue.get_nowait()
                kind = message[0]
                if kind == "progress":
                    _kind, frac, text = message
                    self.set_progress(frac * 100, text)
                elif kind == "done":
                    _kind, report, files, preserve = message
                    self._finish_load(report, files, preserve)
                elif kind == "error":
                    _kind, exc, _files, _preserve = message
                    self._set_busy(False)
                    self._exception(type(exc), exc, None)
        except queue.Empty:
            pass
        self.after(100, self._poll_queue)

    def _finish_load(self, report, files, preserve):
        old = self.report
        if preserve:
            old_paths = set(m.file_path for m in old.measurements)
            old_chapters = list(old.chapters)
            old_enabled = dict(self.file_enabled)
            failed_paths = set(path for path, _err in report.file_warnings)
            for path in old_paths:
                if path not in report.files and not os.path.exists(path):
                    report.files.append(path)
                    report.file_warnings.append((path, "A fájl nem található."))
                    failed_paths.add(path)
            kept = [m for m in old.measurements if m.file_path in failed_paths]
            if kept:
                report.measurements.extend(kept)
            kept_chapters = [c for c in old_chapters if c.file_path in failed_paths]
            if kept_chapters:
                report.chapters.extend(kept_chapters)
            self.file_enabled = {}
            for path in report.files:
                self.file_enabled[path] = old_enabled.get(path, True)
            self.report = report
        else:
            self.report = report
            self.file_enabled = {path: True for path in report.files}
            self.selected_filters = {}
            self.use_ambient.set(False)
            self.current_measurement = None
            self._refresh_key = None
        try:
            self.progress["value"] = 100
        except tk.TclError:
            pass
        self._set_busy(False)
        self.refresh_all()
        if preserve and self._refresh_key:
            key = self._refresh_key
            for m in self.filtered_measurements:
                if m.mkey == key:
                    self.show_measurement(m)
                    break
            self._refresh_key = None
        self.status("Betöltés kész: %d mérés, %d fájl." %
                    (len(report.measurements), len(report.files)))
        if report.file_warnings:
            lines = ["%s: %s" % (os.path.basename(path), error)
                     for path, error in report.file_warnings[:8]]
            if len(report.file_warnings) > 8:
                lines.append("... és még %d hiba." % (len(report.file_warnings) - 8))
            messagebox.showwarning("Betöltési figyelmeztetések", "\n".join(lines),
                                   parent=self)
        for path, error in report.file_warnings:
            self.logger.warning("Betöltési hiba: %s: %s", path, error)

    def refresh_docs(self):
        if self.loading:
            self.status("Betöltés folyamatban, kérjük várjon.")
            return
        if not self.report.files:
            messagebox.showinfo("Frissítés", "Nincs betöltött fájl.", parent=self)
            return
        if self.current_measurement is not None:
            self._refresh_key = self.current_measurement.mkey
        self.load_paths(list(self.report.files), preserve=True)

    def refresh_all(self):
        self.filter_panel.refresh()
        self.measure_tab.refresh()
        self.warnings_tab.refresh()
        self.files_tab.refresh()
        self.summary_tab.refresh()
        self.complete_tab.refresh()
        self.worst_tab.refresh()
        self.best_tab.refresh()
        self.ranking_tab.refresh()
        self._update_titles()
        self._update_counts()
        if self.current_measurement is None and self.filtered_measurements:
            self.current_measurement = self.filtered_measurements[0]

    def _update_titles(self):
        count = len(self.warnings_tab.rows) if hasattr(self.warnings_tab, "rows") else 0
        try:
            self.notebook.tab(self.warnings_tab,
                              text="Figyelmeztetések (%d)" % count)
        except tk.TclError:
            pass

    def _update_counts(self):
        missing = sum(1 for m in self.enabled_measurements
                      if (m.anchor or "").startswith("EMC_P"))
        self.count_var.set("Mérések: %d | Fájlok: %d | Hiányzó könyvjelző: %d" % (
            len(self.filtered_measurements), len(self.report.files), missing))

    # ------------------------------------------------------------------
    # Szűrők
    # ------------------------------------------------------------------
    def on_filter_change(self, field, values):
        if self._filter_timer:
            try:
                self.after_cancel(self._filter_timer)
            except tk.TclError:
                pass
        self._filter_timer = self.after(80, self._apply_filter_refresh)

    def _apply_filter_refresh(self):
        self._filter_timer = None
        self.refresh_all()
        self.status("Szűrő módosítva: %d mérés." % len(self.filtered_measurements))

    def on_ambient_change(self):
        self.on_filter_change("Ambient", set())

    def reset_filters(self):
        self.selected_filters = {}
        self.use_ambient.set(False)
        self.refresh_all()
        self.status("Szűrők törölve.")

    # ------------------------------------------------------------------
    # Fájlok
    # ------------------------------------------------------------------
    def toggle_file(self, path):
        self.file_enabled[path] = not self.file_enabled.get(path, True)
        self.refresh_all()

    def set_all_files(self, enabled):
        for path in self.report.files:
            self.file_enabled[path] = enabled
        self.refresh_all()

    def remove_files(self, paths):
        paths = set(paths)
        self.report.files = [p for p in self.report.files if p not in paths]
        self.report.measurements = [m for m in self.report.measurements
                                    if m.file_path not in paths]
        self.report.chapters = [c for c in self.report.chapters
                                if c.file_path not in paths]
        self.report.file_warnings = [(p, e) for p, e in self.report.file_warnings
                                     if p not in paths]
        for path in paths:
            self.file_enabled.pop(path, None)
        self.current_measurement = None
        self.refresh_all()

    # ------------------------------------------------------------------
    # Kiválasztás / hivatkozások
    # ------------------------------------------------------------------
    def show_measurement(self, measurement):
        if measurement is None:
            return
        self.current_measurement = measurement
        self.measure_tab.show_measurement(measurement)
        try:
            self.notebook.select(self.measure_tab)
        except tk.TclError:
            pass
        self.status("Kiválasztva: %s %s" % (measurement.heading_no,
                                            measurement.heading_title))

    def jump_to_anchor(self, anchor):
        if not anchor:
            return
        for m in self.enabled_measurements:
            if m.anchor == anchor:
                self.show_measurement(m)
                return
            if m.chapter_anchor == anchor:
                self.show_measurement(m)
                return
        self.status("A hivatkozás célja nem található: %s" % anchor)

    def _tab_changed(self, _event=None):
        try:
            tab = self.notebook.nametowidget(self.notebook.select())
        except (tk.TclError, KeyError):
            return
        if tab is self.summary_tab:
            self.summary_tab.refresh()
        elif tab is self.complete_tab:
            self.complete_tab.refresh()
        elif tab is self.ranking_tab:
            self.ranking_tab.refresh()
        elif tab is self.worst_tab or tab is self.best_tab:
            tab.refresh()

    # ------------------------------------------------------------------
    # Könyvjelzők
    # ------------------------------------------------------------------
    def insert_bookmarks(self):
        if not self.report.files:
            messagebox.showinfo("Könyvjelzők", "Nincs betöltött fájl.", parent=self)
            return
        if not messagebox.askyesno(
                "Könyvjelzők beszúrása",
                "A program másolatot készít minden fájlról "
                "(*_konyvjelzos.docx), és a másolatba szúrja a hiányzó "
                "EMC_P... könyvjelzőket.\n\nAz eredeti fájlok nem változnak. "
                "Folytatja?", parent=self):
            return
        outputs = []
        errors = []
        for path in self.report.files:
            try:
                outputs.append(bookmarks.add_bookmarks(path))
            except Exception as exc:
                errors.append("%s: %s" % (os.path.basename(path), exc))
        text = "%d másolat elkészült." % len(outputs)
        if outputs:
            text += "\n\n" + "\n".join(outputs[:8])
            if len(outputs) > 8:
                text += "\n..."
        if errors:
            text += "\n\nHibák:\n" + "\n".join(errors[:8])
        messagebox.showinfo("Könyvjelzők", text, parent=self)
        if outputs and messagebox.askyesno(
                "Könyvjelzők", "Betölti a könyvjelzős másolatokat?", parent=self):
            self.load_paths(outputs)

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------
    def export_active_xlsx(self):
        try:
            tab = self.notebook.nametowidget(self.notebook.select())
        except (tk.TclError, KeyError):
            tab = None
        if hasattr(tab, "export_current"):
            tab.export_current()
        else:
            self.export_raw_xlsx()

    def export_active_png(self):
        try:
            tab = self.notebook.nametowidget(self.notebook.select())
        except (tk.TclError, KeyError):
            tab = None
        if hasattr(tab, "save_png"):
            tab.save_png()
        else:
            messagebox.showinfo("PNG export",
                                "Válassza a Result Summary vagy a Complete fület.",
                                parent=self)

    def export_raw_xlsx(self):
        path = filedialog.asksaveasfilename(
            title="Nyers adatok mentése Excelbe", defaultextension=".xlsx",
            filetypes=[("Excel munkafüzet", "*.xlsx")])
        if not path:
            return
        try:
            export.export_measurements_xlsx(path, self.filtered_measurements)
        except Exception as exc:
            messagebox.showerror("Excel hiba", str(exc), parent=self)
            return
        self.status("Nyers adatok exportálva: %s" % path)

    def export_raw_csv(self):
        path = filedialog.asksaveasfilename(
            title="Nyers adatok mentése CSV-be", defaultextension=".csv",
            filetypes=[("CSV fájl", "*.csv")])
        if not path:
            return
        try:
            write_csv(path, measurements_table(self.filtered_measurements))
        except Exception as exc:
            messagebox.showerror("CSV hiba", str(exc), parent=self)
            return
        self.status("Nyers adatok CSV-be exportálva: %s" % path)

    # ------------------------------------------------------------------
    # Hibakezelés / bezárás
    # ------------------------------------------------------------------
    def _exception(self, exc_type, exc_value, tb):
        self.logger.exception("Váratlan hiba", exc_info=(exc_type, exc_value, tb))
        try:
            messagebox.showerror(
                "Váratlan hiba",
                "%s: %s\n\nA részletek az emc_analyzer.log fájlban találhatók."
                % (exc_type.__name__, exc_value), parent=self)
        except tk.TclError:
            pass
        self.status("Hiba: %s" % exc_value)

    def _on_close(self):
        try:
            self.destroy()
        except tk.TclError:
            pass
