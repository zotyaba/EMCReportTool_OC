# Környezet-felmérés (ENV_NOTES)

- Operációs rendszer: Windows (win32), munkamappa: `D:\CODE\EMCReportTool_OC`
- Python: 3.14.7 (a `python` és a `py` launcher is ezt adja)
- tkinter: elérhető, Tk 9.0; kijelző van (Windows asztali munkamenet)
- git: 2.55.0.windows.5
- pip: 26.3 (csak ellenőrzésre; a program nem használ külső csomagot)
- Python 3.8 értelmező: nem található a gépen → a 3.8-kompatibilitást AST-alapú tiltott-konstrukció ellenőrzéssel biztosítjuk (`tests/test_py38_compat.py`).
- Internet: nem szükséges a működéshez; a letöltő eszköz opcionális.
- Valódi `.docx` minta a projektmappában: nem található → szintetikus generátor (`tests/make_sample_docx.py`).
- Windows-specifikus részek (vágólap, GDI+ EMF/WMF konvertálás) ezen a gépen élesben tesztelhetők (a tesztjeink lefedik, ahol generálható minta van).

## Fontos környezeti megjegyzések

- A `python -m unittest` és a `python -m py_compile` működik.
- A GUI füstteszt ezen a gépen futtatható (van kijelző), ezért a `tests/gui_smoke.py` a teljes folyamatot végigjárja és automatikusan bezár.
- Nincs szükség `xvfb`-re (Windows).
