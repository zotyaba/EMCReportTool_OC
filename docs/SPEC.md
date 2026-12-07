# SPEC – EMC Test Report Analyzer

Ez a specifikáció az `AGENTS.md` megbízás alapján készült, és a megvalósított
rendszert írja le. A program Python 3.8+ és kizárólag a standard könyvtár
használatával fut; külső csomag nem szükséges.

## 1. Cél és hatókör

EMC emissziós (CE/RE) Word-riportok (`.docx`) feldolgozása:

- mérésblokkok felismerése, paraméterek és limit-sávok kinyerése;
- szűrés, worst-case / best-case, sáv-értékek, átlagos eltérés, rangsor;
- Result Summary Table és Complete Test Results generálása;
- export Wordbe (HTML vágólap), PNG-be és Excelbe (`.xlsx`);
- nem emissziós (immunitás) fejezetek heurisztikus PASS/FAIL kinyerése.

PDF bemenet nem támogatott (standard könyvtárral nem megbízható); a loader
kiterjesztés-alapú, így később bővíthető.

## 2. Előjel-konvenció

- Belső eltérés: `dev = mért szint − limit`.
- `dev < 0` → PASS (margin), `dev > 0` → FAIL (deviation).
- A riportban a margin előjele ellentétes; a parser a beolvasáskor megfordítja:
  `dev = −(riport margin)`.
- A Complete Test Results numerikus formátuma kifejezetten riport-előjellel ír.

## 3. Bemeneti szerkezet

Egy mérésblokk sorrendben:

1. Heading (Word Heading 2/3, automatikus számozás a `numbering.xml`-ből).
2. `Folder name: ...` sor.
3. 1–2 paramétertábla (fejléc → érték).
4. Jelmagyarázat (pl. `Green: Average (AV), Black: Peak (PK)`).
5. Grafikon (PNG/EMF/WMF/JPEG/BMP/TIFF beágyazott kép).
6. Eredménytábla `Band/ Test No.` fejléccel.

A parser a `w:body` gyerekeit dokumentum-sorrendben járja be; a címsorokat
stílusnév, styleId, `w:outlineLvl` és számozás alapján ismeri fel. A
táblázatokat fejléc-szöveg alapján azonosítja (nem pozíció alapján), a
`gridSpan`/`vMerge` cellákat tolerálja.

## 4. Adatmodell

- `BandResult(name, f_low, f_high, per_detector, verdict)` – a `dev` már a
  belső előjellel.
- `Measurement` – heading, chapter, anchor, folder, dátum, `params`,
  `heading_params`, `folder_params`, `table_params`, `result_detectors`,
  `result_rbw`, `bands`, `image`, `issues`, `warnings`, `detectors`.
- `Issue(weight, field, heading_val, folder_val, param_val, result_val, note)`.
- `ChapterResult` / `ChapterItem` – immunitás-heurisztika.
- `ParseResult`, `LoadReport` – fájl- és betöltés-szintű összegzés.

## 5. Paraméter-normalizálás

- `Test`: AN, CP, RE_BIC, RE, CE, ALSE, BCI, ESD stb.
- `Frequency range`: minden egységet MHz-re számol (Hz/kHz/MHz/GHz).
- `RBW`: `Bandwidth` → `RBW`, pl. `120kHz` → `120 kHz`.
- `DUT mode`: `Mode4`, `Mode_2` → `Mode2`, `M1p2` → `Mode1.2`.
- `HW config`: csak `Original`, `MOD_n`, `Tuned` család. Elírások
  (`Origi`, `Ori_Chk`, `OriChk`) → `Original`.
- `Test config`: kábel/mérési konfiguráció (`All_harness`, `BAT-_A`, `IGN`,
  `side_B`, `Common`, `50mm`, `VEH_Conn`, `CAN`, `STBY`).
- A `HWA`, `RWA`, `HWA+RWA` valódi hardver-nevek, nem Test config.
- Dátum a Folder name elejéről: `yymmdd_HHMM`.

## 6. Adat-ellenőrzés

Erős: frekvencia, RBW, detektorhalmaz, teszt, DUT mód, HW config család,
port/polarizáció, eredmény–margin előjel.

Gyenge: Setup, Test config, HW, heading további elemei, a sáv a mért
tartományon kívül.

Csak ELTÉRÉST jelez, hiányt nem. A heading a mérvadó. Az eredmény
`params["Adat-ellenőrzés"]` = `OK` / `Figyelmeztetés` / `ELTÉRÉS`.

## 7. Elemzés

- Sáv-érték: `(Teszt, sáv)` csoportonként a legnagyobb `dev` az összes
  detektor és mérés között.
- Átlagos eltérés: a sáv-értékek számtani átlaga (alacsonyabb = jobb).
- Worst/best: tetszőleges dimenziók szerinti csoportosítás, csoportonként
  a legnagyobb / legkisebb érték.
- Rangsor: legrosszabb sáv, sáv-átlag, FAIL-sávok száma, lefedettséggel.
- Ambient (noise) mérések alapból kimaradnak; `use_ambient` kapcsolja be.

## 8. Táblázatok

- Result Summary Table: sor-/oszlopdimenziók, cella-típus (szöveg, szám,
  detektor-sorok), presetek, `[ref]`, `passonly`, `head_refs`.
- Complete Test Results: fejezet, teszt, csoportok, eredmény, megjegyzés;
  megjegyzés-módok (auto / worst / sávonként / detektoronként / deviation /
  nincs), szöveg vagy riport-előjeles szám, `only_fail`, `refs_fail_only`,
  Chapter oszlop, N, frekvenciatartomány, legrosszabb érték.
- HTML render: tömör, közös CSS a `<head>`-ben, cellánkénti színek és
  hivatkozások.
- PNG render: saját 5×7 bittérkép-betűkészlet, magyar ékezetekkel.
- XLSX: saját OOXML-író inline stringekkel, stílusokkal, szélességekkel.

## 9. GUI

Bal oldali, görgethető szűrő-panel (kaszkádos értékek, találatszámok,
dátum legalul, kék teszt-választó, ambient jelölő). Jobbra fülek:
Mérések, Worst-case results, Best-case results, Result Summary Table,
Complete Test Results, Rangsor, Figyelmeztetések (N), Betöltött fájlok.

A betöltés háttérszálban fut; a tkinter csak `after()` + queue segítségével
frissül a főszálból. A lista oszlopai húzhatók, átrendezhetők, a sorok
áthúzhatók, a sormagasság állítható.

## 10. Könyvjelzők

A hivatkozás célja a mérés saját címsorának könyvjelzője (`_Toc` > `_Ref`,
`_Hlk`/`_GoBack` kihagyva). Hiányzó könyvjelzőnél `EMC_P<n>` (a `w:body`
szintű bekezdés 1-alapú sorszáma). A „Könyvjelzők beszúrása” másolatot
készít (`*_konyvjelzos.docx`), az eredetit nem módosítja.

## 11. Windows-integráció

- Vágólap: CF_HTML (pontos bájt-offsetekkel) és CF_DIB (saját PNG→DIB).
- EMF/WMF/JPEG/BMP/TIFF → PNG GDI+ (ctypes) segítségével; más OS-en
  graceful fallback.
- `run.bat`: `chcp 65001`, splash külön folyamatban, majd főprogram.
- Hibaablak + `emc_analyzer.log`.

## 12. Tesztelés

- `tests/make_sample_docx.py`: szintetikus, anonim .docx (számozás,
  könyvjelzők, PNG/EMF képek, hat példa, szándékos hibák, ambient,
  immunitás, csonka blokk, összevont cella, több fájl/almappa).
- Egységtesztek: előjel, sáv-érték, átlag, normalizálás, konzisztencia,
  számozás, könyvjelzők, szűrés, worst/best, rangsor, táblázatok, xlsx,
  PNG, CF_HTML, immunitás, hibatűrés, frissítés.
- GUI füstteszt: teljes folyamat, automatikus bezárással.
- Python 3.8 AST-alapú tiltott-konstrukció ellenőrzés.

## 13. Korlátok

- PDF nincs.
- Az immunitás-heurisztika valódi minta nélkül készült; téves negatív/pozitív
  előfordulhat.
- A Word-hivatkozások csak a könyvjelzőket tartalmazó másolatban működnek.
- A vágólapra másolt nagyon nagy táblázat (1500+ cella) Wordben lassú lehet.

## 14. Modulok (megvalósítás)

```
emc_analyzer/
  model.py, docx_numbering.py, docx_parser.py, docx_tables.py,
  docx_immunity.py, paramparse.py, configparse.py, immunitytext.py,
  consistency.py, analysis.py, table_model.py, tables.py, summary_cells.py,
  rawtable.py, export.py, raster.py, raster_font.py, imgconv.py,
  clipboard.py, bookmarks.py, loader.py, theme.py, widgets.py,
  tableview.py, imageview.py, filterpanel.py, gui.py, gui_actions.py,
  gui_common.py, tab_measure.py, tab_worstbest.py, tab_summary.py,
  tab_complete.py, tab_ranking.py, tab_warnings.py, tab_files.py,
  splash.py
```

A nem GUI rétegek (`model`, `docx_*`, `paramparse`, `configparse`,
`immunitytext`, `consistency`, `analysis`, `table_model`, `tables`,
`export`, `raster`) nem importálnak tkintert.

## 15. Tesztek

- `python -m unittest discover -s tests` – 115 teszt, mind zöld.
- `tests/gui_smoke.py` – teljes GUI folyamat, automatikus bezárás.
- `tests/test_py38_compat.py` – AST-alapú Python 3.8 tiltásvizsgálat és
  stdlib-import ellenőrzés.
- `tests/test_performance.py` – 120 méréses szintetikus riport.

