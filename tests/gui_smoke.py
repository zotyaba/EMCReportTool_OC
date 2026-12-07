# -*- coding: utf-8 -*-
"""GUI füstteszt: betöltés, fülek, generálás, export, frissítés, bezárás."""
from __future__ import annotations

import os
import sys
import tempfile
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from emc_analyzer.gui import App  # noqa: E402
from emc_analyzer import export  # noqa: E402


def main():
    sample = sys.argv[1] if len(sys.argv) > 1 else ""
    tmp = tempfile.mkdtemp(prefix="emc_gui_")
    if not sample:
        from make_sample_docx import make_sample_batch
        sample = make_sample_batch(tmp)[0]
    app = App()
    app.withdraw()
    app.load_paths([sample], synchronous=True)
    app.update()
    if app.filtered_measurements:
        app.show_measurement(app.filtered_measurements[0])
    app.update()
    selected_key = (app.current_measurement.mkey
                    if app.current_measurement is not None else None)
    for index in range(len(app.notebook.tabs())):
        app.notebook.select(index)
        app.update()
    if app.filtered_measurements:
        app.selected_filters["Test"] = {app.filtered_measurements[0].test_name}
        app.refresh_all()
        app.update()
    app.summary_tab.generate()
    app.complete_tab.generate()
    app.ranking_tab.generate()
    app.worst_tab.generate()
    app.best_tab.generate()
    app.update()
    if app.summary_tab.tables:
        export.export_tables(os.path.join(tmp, "smoke.xlsx"), app.summary_tab.tables)
    if app.complete_tab.tables:
        export.export_tables(os.path.join(tmp, "complete.xlsx"),
                             app.complete_tab.tables)
    # üres riport: minden fülnek kezelnie kell a nulla mérést
    from make_sample_docx import DocBuilder
    empty_builder = DocBuilder()
    empty_builder.heading("Empty", 1)
    empty_builder.para("Nincs mérés.")
    empty_path = os.path.join(tmp, "empty.docx")
    empty_builder.save(empty_path)
    app.load_paths([empty_path], synchronous=True)
    app.update()
    app.summary_tab.generate()
    app.complete_tab.generate()
    app.ranking_tab.generate()
    app.worst_tab.generate()
    app.best_tab.generate()
    app.update()
    app._refresh_key = selected_key
    app.load_paths([sample], synchronous=True, preserve=True)
    app.update()
    if selected_key is not None and app.current_measurement is not None:
        assert app.current_measurement.mkey == selected_key, (
            "A kijelölés nem maradt meg F5 után: %r != %r"
            % (app.current_measurement.mkey, selected_key))
    app.destroy()
    print("OK")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(1)
