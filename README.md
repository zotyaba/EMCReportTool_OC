# EMCReportTool_OC

EMC (elektromágneses összeférhetőség) emissziós Word-riportok (`.docx`)
feldolgozó asztali programja. Python + tkinter, **kizárólag a Python
standard könyvtárával** – nincs `pip install`, nincs külső csomag.

## Letöltés

A legfrissebb, futtatható csomag a **Releases** oldalon érhető el:

- [Legfrissebb release](https://github.com/zotyaba/EMCReportTool_OC/releases/latest)
- `EMCReportTool_OC_dist.zip` – a teljes `dist` mappa (program + letöltő)
- `emc_analyzer.zip` – csak a futtatható program

## Indítás

1. Csomagolja ki a zipet egy írható mappába.
2. Windows: kattintson a `run.bat` fájlra.
3. Parancssorból: `python -m emc_analyzer`

Python 3.8 vagy újabb szükséges (tkinter támogatással).

## Dokumentáció

- [README_HU.md](README_HU.md) – részletes felhasználói útmutató
- [docs/SPEC.md](docs/SPEC.md) – specifikáció
- [FINAL_REPORT.md](FINAL_REPORT.md) – státusz, tesztek, ismert korlátok

## Fő funkciók

- `.docx` riportok beolvasása, címsorok/paramétertáblák/eredménytáblák/
  grafikonok kinyerése.
- Szűrés, kaszkádos értéklisták, ambient mérések kezelése.
- Worst-case / Best-case, sáv-érték, átlagos eltérés, rangsor.
- Result Summary Table és Complete Test Results, Word/PNG/Excel/CSV export.
- Windows vágólap (CF_HTML, CF_DIB), EMF/WMF konvertálás GDI+-szal.
- Könyvjelző-beszúrás másolatba, `[ref]` hivatkozások Wordhöz.
- Immunitás fejezetek heurisztikus PASS/FAIL kinyerése.
