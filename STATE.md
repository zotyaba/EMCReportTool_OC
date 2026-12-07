# STATE – EMC Test Report feldolgozó

## Fázisok

- [x] F0 – Előkészítés (jogosultságok, környezet, állapotfájlok, repo-váz, SPEC)
- [x] F1 – Mag: model, docx_parser, paramparse, loader, szintetikus generátor, parser-tesztek
- [x] F2 – Elemzés: analysis (szűrés, sáv-érték, worst/best, rangsor, ambient), consistency
- [ ] F3 – Táblázatok és export: tables, export (xlsx/csv), raster (PNG + font)
- [ ] F4 – GUI alap: főablak, betöltés, szűrők, Mérések fül, Betöltött fájlok, F5
- [ ] F5 – GUI haladó: Worst/Best, Summary, Complete, Rangsor, Figyelmeztetések, DataGrid, export
- [ ] F6 – Windows-integráció: clipboard, imgconv, bookmarks, splash, run.bat
- [ ] F7 – Immunitás-heurisztika és nem emissziós adatok
- [ ] F8 – Átadás: zip, README_HU, SPEC, CHANGELOG
- [ ] F9 – Keményítő kör

## Jelenlegi állapot

- F0–F2 kész. 58 teszt zöld.
- Parser: szintetikus minta (7 mérés, 1 immunitás fejezet) helyesen olvasódik.
- Következő: F3 – tables.py, export.py (saját xlsx), raster.py bővítése
  táblázat-renderrel, tesztek.

## Következő lépés

- F3 táblázat-motor és export.
