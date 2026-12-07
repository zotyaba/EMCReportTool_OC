# STATE – EMC Test Report feldolgozó

## Fázisok

- [x] F0 – Előkészítés (jogosultságok, környezet, állapotfájlok, repo-váz, SPEC)
- [x] F1 – Mag: model, docx_parser, paramparse, loader, szintetikus generátor, parser-tesztek
- [x] F2 – Elemzés: analysis (szűrés, sáv-érték, worst/best, rangsor, ambient), consistency
- [x] F3 – Táblázatok és export: tables, export (xlsx/csv), raster (PNG + font)
- [x] F4 – GUI alap: főablak, betöltés, szűrők, Mérések fül, Betöltött fájlok, F5
- [x] F5 – GUI haladó: Worst/Best, Summary, Complete, Rangsor, Figyelmeztetések, DataGrid, export
- [x] F6 – Windows-integráció: clipboard, imgconv, bookmarks, splash, run.bat
- [x] F7 – Immunitás-heurisztika és nem emissziós adatok
- [ ] F8 – Átadás: zip, README_HU, SPEC, CHANGELOG
- [ ] F9 – Keményítő kör

## Jelenlegi állapot

- 114 automatikus teszt zöld (parser, analysis, tables, xlsx, raster,
  clipboard offsets, bookmarks, imgconv, immunitás, hibatűrés, GUI smoke,
  Python 3.8 AST, teljesítmény).
- GUI füstteszt lefutott (betöltés, minden fül, summary/complete/ranking,
  export, F5, üres riport, bezárás).
- Következő: F8 csomagolás (README_HU kész, FINAL_REPORT, dist zip), majd F9.

## Következő lépés

- `FINAL_REPORT.md`, `tools/make_zip.py`, utolsó teljes teszt, commit.
