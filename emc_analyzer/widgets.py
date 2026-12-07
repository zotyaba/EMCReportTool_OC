# -*- coding: utf-8 -*-
"""Újrahasznosítható tkinter widgetek: görgethető panel, szűrőlista,
többválasztós lista és rendezhető adatrács."""
from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from .theme import BG, FAIL, GRID, MISSING, PANEL, PASS, WARN


class ScrollableFrame(ttk.Frame):
    """Görgethető konténer (a belső frame szélessége követi a vásznat)."""

    def __init__(self, master, bg=BG, **kwargs):
        super().__init__(master, **kwargs)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.vbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vbar.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.inner = ttk.Frame(self.canvas)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._on_inner)
        self.canvas.bind("<Configure>", self._on_canvas)
        self.canvas.bind("<Enter>", lambda _e: self.canvas.bind_all("<MouseWheel>", self._wheel))
        self.canvas.bind("<Leave>", lambda _e: self.canvas.unbind_all("<MouseWheel>"))

    def _on_inner(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas(self, event):
        self.canvas.itemconfigure(self._window, width=event.width)

    def _wheel(self, event):
        self.canvas.yview_scroll(-3 if event.delta > 0 else 3, "units")
        return "break"

    def scroll_to_top(self):
        self.canvas.yview_moveto(0)


class FilterList(ttk.Frame):
    """Egy paraméter értékei találatszámmal, görgethető, állítható magassággal."""

    def __init__(self, master, field, on_change, height=130):
        super().__init__(master)
        self.field = field
        self.on_change = on_change
        self.selected = set()
        self._height = height
        self._drag_y = None
        self._start_height = None
        header = ttk.Frame(self)
        header.pack(fill="x")
        self.title_var = tk.StringVar(value=field)
        ttk.Label(header, textvariable=self.title_var, style="Header.TLabel").pack(
            side="left", padx=2)
        self.count_var = tk.StringVar(value="")
        ttk.Label(header, textvariable=self.count_var, foreground=MISSING).pack(
            side="right", padx=2)
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, height=height, bg=PANEL, highlightthickness=1,
                                highlightbackground=GRID, bd=0)
        self.scroll = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll.pack(side="right", fill="y")
        self.inner = ttk.Frame(self.canvas)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(
            self._window, width=e.width))
        self.canvas.bind("<MouseWheel>", self._wheel)
        self.canvas.bind("<Enter>", lambda _e: self.canvas.bind_all("<MouseWheel>", self._wheel))
        self.canvas.bind("<Leave>", lambda _e: self.canvas.unbind_all("<MouseWheel>"))
        grip = ttk.Separator(self, orient="horizontal")
        grip.pack(fill="x", pady=(1, 2))
        grip.configure(cursor="sb_v_double_arrow")
        grip.bind("<ButtonPress-1>", self._grip_press)
        grip.bind("<B1-Motion>", self._grip_motion)

    def _grip_press(self, event):
        self._drag_y = event.y_root
        self._start_height = int(self.canvas.cget("height"))

    def _grip_motion(self, event):
        if self._drag_y is None:
            return
        new_height = max(50, self._start_height + (event.y_root - self._drag_y))
        self.canvas.configure(height=new_height)
        self._height = new_height

    def _wheel(self, event):
        self.canvas.yview_scroll(-3 if event.delta > 0 else 3, "units")
        return "break"

    def set_values(self, counts, selected, height=None):
        if height:
            self._height = height
        self.selected = set(selected)
        for child in self.inner.winfo_children():
            child.destroy()
        self.title_var.set(self.field)
        self.count_var.set("(%d)" % len(self.selected) if self.selected else "")
        for value, count in counts:
            var = tk.BooleanVar(value=value in self.selected)
            text = "%s (%d)" % (value, count)
            cb = ttk.Checkbutton(self.inner, text=text, variable=var,
                                 command=lambda v=value, var=var: self._toggle(v, var))
            cb.pack(anchor="w", fill="x")
            cb.bind("<MouseWheel>", self._wheel)
        if not counts:
            ttk.Label(self.inner, text="nincs találat", foreground=MISSING).pack(
                anchor="w", padx=4)
        self.canvas.configure(height=self._height)
        self.canvas.yview_moveto(0)

    def _toggle(self, value, var):
        if var.get():
            self.selected.add(value)
        else:
            self.selected.discard(value)
        self.count_var.set("(%d)" % len(self.selected) if self.selected else "")
        self.on_change(self.field, set(self.selected))


class MultiSelectList(ttk.Frame):
    """Dimenzió-választó lista (jelölőnégyzetekkel)."""

    def __init__(self, master, values, height=120, on_change=None, title=""):
        super().__init__(master)
        self.on_change = on_change
        self.selected = []
        self.vars = {}
        if title:
            ttk.Label(self, text=title, style="Header.TLabel").pack(anchor="w")
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, height=height, bg=PANEL, highlightthickness=1,
                                highlightbackground=GRID)
        scroll = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.inner = ttk.Frame(self.canvas)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(
            self._window, width=e.width))
        self.canvas.bind("<MouseWheel>", self._wheel)
        self.set_values(values, [])

    def _wheel(self, event):
        self.canvas.yview_scroll(-3 if event.delta > 0 else 3, "units")
        return "break"

    def set_values(self, values, selected):
        selected = list(selected)
        for child in self.inner.winfo_children():
            child.destroy()
        self.vars = {}
        self.selected = selected
        for value in values:
            var = tk.BooleanVar(value=value in selected)
            self.vars[value] = var
            cb = ttk.Checkbutton(self.inner, text=value, variable=var,
                                 command=self._changed)
            cb.pack(anchor="w", fill="x")
            cb.bind("<MouseWheel>", self._wheel)

    def _changed(self):
        self.selected = [value for value, var in self.vars.items() if var.get()]
        if self.on_change:
            self.on_change(self.selected)

    def get_selected(self):
        return [value for value, var in self.vars.items() if var.get()]


class DataGrid(ttk.Frame):
    """Treeview-alapú lista: oszlop-átméretezés, átrendezés, sorhúzás."""

    def __init__(self, master, columns, on_select=None, height=12,
                 selectmode="browse"):
        super().__init__(master)
        self.columns = list(columns)
        self.on_select = on_select
        self._rows = {}
        self._press_x = None
        self._press_col = None
        self._press_item = None
        self._resize_row = None
        self._row_start = None
        ids = [c[0] for c in self.columns]
        self.tree = ttk.Treeview(self, columns=ids, show="headings",
                                 height=height, selectmode=selectmode)
        self.vbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.hbar = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=self.vbar.set, xscrollcommand=self.hbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.vbar.grid(row=0, column=1, sticky="ns")
        self.hbar.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self._configure_columns()
        self.tree.tag_configure("fail", foreground=FAIL)
        self.tree.tag_configure("pass", foreground=PASS)
        self.tree.tag_configure("warn", foreground=WARN)
        self.tree.tag_configure("gray", foreground=MISSING)
        self.tree.bind("<<TreeviewSelect>>", self._selected)
        self.tree.bind("<Double-1>", self._double)
        self.tree.bind("<ButtonPress-1>", self._press)
        self.tree.bind("<B1-Motion>", self._motion)
        self.tree.bind("<ButtonRelease-1>", self._release)

    def _configure_columns(self):
        ids = [c[0] for c in self.columns]
        self.tree.configure(columns=ids, displaycolumns=ids)
        for cid, title, width in self.columns:
            self.tree.heading(cid, text=title)
            self.tree.column(cid, width=width, minwidth=40, stretch=False, anchor="w")

    def set_columns(self, columns):
        self.columns = list(columns)
        self._configure_columns()

    def set_data(self, rows, columns=None):
        if columns:
            new_ids = [column[0] for column in columns]
            current_ids = [column[0] for column in self.columns]
            if new_ids != current_ids:
                self.set_columns(columns)
            else:
                self.columns = list(columns)
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._rows = {}
        ids = [c[0] for c in self.columns]
        for index, row in enumerate(rows):
            iid = "r%d" % index
            values = []
            for cid in ids:
                value = row.get(cid, "")
                values.append("" if value is None else str(value))
            tags = row.get("_tags", ())
            self.tree.insert("", "end", iid=iid, values=values, tags=tags)
            self._rows[iid] = row

    def get_rows(self):
        return [self._rows[iid] for iid in self.tree.get_children() if iid in self._rows]

    def as_table(self, title=""):
        # type: (str) -> object
        from .table_model import Table, cell
        header = [cell(column[1], bold=True) for column in self.columns]
        body = []
        for row in self.get_rows():
            body.append([cell(row.get(column[0], "")) for column in self.columns])
        return Table(header_rows=[header], body_rows=body, title=title)

    def selected_row(self):
        selection = self.tree.selection()
        if not selection:
            return None
        return self._rows.get(selection[0])

    def select_where(self, predicate):
        for iid, row in self._rows.items():
            if predicate(row):
                self.tree.selection_set(iid)
                self.tree.see(iid)
                self.tree.focus(iid)
                self._selected()
                return True
        return False

    def _selected(self, _event=None):
        row = self.selected_row()
        if row is not None and self.on_select:
            self.on_select(row)

    def _double(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region != "separator":
            return
        col = self.tree.identify_column(max(1, event.x - 3))
        try:
            index = int(col.replace("#", "")) - 1
        except ValueError:
            return
        ids = [c[0] for c in self.columns]
        if not (0 <= index < len(ids)):
            return
        cid = ids[index]
        font = tkfont.nametofont("TkDefaultFont")
        width = font.measure(self.tree.heading(cid).get("text", "")) + 30
        for iid in self.tree.get_children():
            values = self.tree.item(iid, "values")
            if index < len(values):
                width = max(width, font.measure(str(values[index])) + 20)
        self.tree.column(cid, width=min(700, max(50, width)))

    def _press(self, event):
        region = self.tree.identify_region(event.x, event.y)
        self._press_x = event.x
        self._press_col = None
        self._press_item = None
        self._resize_row = None
        if region == "heading":
            if event.y > 19:
                self._resize_row = event.y_root
                self._row_start = int(ttk.Style(self).lookup("Treeview", "rowheight") or 22)
            else:
                self._press_col = self.tree.identify_column(event.x)
        elif region == "cell":
            self._press_item = self.tree.identify_row(event.y)

    def _motion(self, event):
        if self._resize_row is not None:
            delta = event.y_root - self._resize_row
            ttk.Style(self).configure("Treeview",
                                      rowheight=max(16, self._row_start + delta))

    def _release(self, event):
        if self._resize_row is not None:
            self._resize_row = None
            return
        if self._press_col and self._press_x is not None and abs(event.x - self._press_x) > 20:
            target = self.tree.identify_column(event.x)
            if target and target != self._press_col:
                ids = [c[0] for c in self.columns]
                try:
                    src = ids[int(self._press_col.replace("#", "")) - 1]
                    tgt = ids[int(target.replace("#", "")) - 1]
                except (ValueError, IndexError):
                    return
                display = self.tree["displaycolumns"]
                if display == "#all" or display == ("#all",):
                    display = list(ids)
                else:
                    display = list(display)
                if src in display and tgt in display:
                    display.remove(src)
                    display.insert(display.index(tgt), src)
                    self.tree["displaycolumns"] = display
        elif self._press_item:
            target = self.tree.identify_row(event.y)
            if target and target != self._press_item:
                self.tree.move(self._press_item, "", self.tree.index(target))
        self._press_col = None
        self._press_item = None
        self._press_x = None


class Tooltip(object):
    """Egyszerű tooltip ttk widgetekhez."""

    def __init__(self, widget, text, delay=500):
        self.widget = widget
        self.text = text
        self.delay = delay
        self._after = None
        self._tip = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        self._after = self.widget.after(self.delay, self._show)

    def _cancel(self):
        if self._after:
            try:
                self.widget.after_cancel(self._after)
            except tk.TclError:
                pass
            self._after = None

    def _show(self):
        if self._tip or not self.text:
            return
        try:
            x = self.widget.winfo_rootx() + 16
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        except tk.TclError:
            return
        self._tip = tk.Toplevel(self.widget)
        self._tip.wm_overrideredirect(True)
        self._tip.wm_geometry("+%d+%d" % (x, y))
        label = tk.Label(self._tip, text=self.text, justify="left",
                         background="#FFFFE1", relief="solid", borderwidth=1,
                         font=("Segoe UI", 8), padx=4, pady=2)
        label.pack()

    def _hide(self, _event=None):
        self._cancel()
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None
