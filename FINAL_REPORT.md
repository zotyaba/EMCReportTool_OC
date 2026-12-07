# FINAL REPORT – EMC Test Report Analyzer 1.0.0

Készült: 2026-12-07

## 1. Mi készült el

| Terület | Állapot |
|---|---|
| 7.1 Beolvasás (fájl/mappa, háttérszál, folyamatjelző) | kész |
| 7.2 Szűrők (kaszkád, találatszám, kék teszt-doboz, ambient, dátum legalul) | kész |
| 7.3 Mérések fül (lista, paramétertábla, eredménytábla, grafikon, nagyítás) | kész |
| 7.4 Worst/Best-case (tetszőleges csoportosítás, sorra kattintás) | kész |
| 7.5 Result Summary Table (dimenziók, presetek, cella-típusok, `[ref]`, `passonly`, `head_refs`) | kész |
| 7.6 Complete Test Results (minden opció, Chapter oszlop, immunitás) | kész |
| 7.7 Rangsor (worst / átlag / FAIL-szám, lefedettség) | kész |
| 7.8 Export (Word HTML, kép, PNG, xlsx, CSV) | kész |
| 7.9 Betöltött fájlok (be/ki, eltávolítás) | kész |
| 7.10 DataGrid (oszlopszélesség, átrendezés, sorhúzás, sormagasság) | kész |
| 7.11 Képek (PNG/GIF közvetlen, EMF/WMF/JPEG/BMP/TIFF GDI+) | kész (valós EMF/WMF kézi tesztet igényel) |
| 7.12 Hibatűrés | kész |
| 7.13 Adat-ellenőrzés (erős/gyenge, előjel, megjelenítés) | kész |
| 7.14 Doksik frissítése (F5, állapot megőrzése) | kész |
| 7.15 Immunitás-heurisztika | kész (heurisztikus) |
| 7.16 Hivatkozások / könyvjelzők / másolat | kész |
| 7.17 Ambient mérések | kész |
| 7.18 Vágólap (CF_HTML, CF_DIB, 1500 cella figyelmeztetés) | kész |
| 7.19 Splash + `run.bat` | kész |
| PDF bemenet | szándékosan kimaradt (standard könyvtárral nem megbízható) |

További megvalósított elemek:

- Saját `.docx` olvasó (zip + XML): stílusok, `w:outlineLvl`, `numbering.xml`
  automatikus számozás, könyvjelzők, `w:drawing`/`w:pict` képek,
  `gridSpan`/`vMerge`, dokumentum-sorrend.
- Saját `.xlsx` író (OOXML, stílusok, színek, egyesített cellák,
  oszlopszélesség).
- Saját PNG-író 5×7 bittérkép-betűkészlettel, magyar ékezetekkel.
- GDI+ alapú képkonvertálás (ctypes), BMP fallback.
- Windows vágólap CF_HTML/CF_DIB.
- Könyvjelző-beszúrás másolatba.
- Szintetikus, anonim mintagenerátor (3 fájl, almappa, 7 mérés,
  immunitás fejezet, szándékos hibák).
- 114 automatikus teszt.

## 2. Indítás

```bat
cd D:\CODE\EMCReportTool_OC
run.bat
```

vagy:

```bat
python -m emc_analyzer
```

## 3. Teszteredmények

- `python -m unittest discover -s tests`: **115 teszt, mind zöld**
  (6,5 s alatt, 2026-12-07).
- `python -m py_compile` / `compileall`: minden `.py` fájl hibátlan.
- GUI füstteszt (`tests/gui_smoke.py`): **OK** – betöltés, minden fül,
  szűrés, Summary/Complete/Rangsor/Worst/Best generálás, xlsx export,
  F5 frissítés, üres riport, automatikus bezárás.
- Teljesítmény: 120 méréses szintetikus riport betöltése ~0,2 s
  (a teszt 20 s-os felső korlátot használ).
- Python 3.8: a gépen nincs 3.8-as értelmező, ezért AST-alapú tiltott-
  konstrukció ellenőrzés fut (`tests/test_py38_compat.py`): nincs `match`,
  PEP 604, futásidejű `list[int]`, `removeprefix`, `zip(strict=)`.
- Külső csomag: az importellenőrzés szerint nincs (csak stdlib).
- Könyvjelző-beszúrás: az eredeti fájl hash-e változatlan, a másolat
  újraolvasható, nincs duplikált könyvjelző.
- CF_HTML: a StartHTML/StartFragment/EndFragment/EndHTML offsetek
  bájtpontosak (UTF-8).
- XLSX: a generált fájl zipje sértetlen, minden XML jól formált, a
  cellaértékek és a fejlécstílus ellenőrizve.
- PNG: chunk CRC-k helyesek, a visszaolvasás egyezik.
- GDI+ BMP konvertálás Windowson tesztelve; a hibás EMF kezelése
  (ConversionError, nem összeomlás) tesztelve.

## 4. Windowson kézzel tesztelendő

1. **Wordbe illesztés:** Summary/Complete „Másolás Wordbe”, majd Word
   Ctrl+V; a `[ref]` hivatkozások kattinthatók-e a könyvjelzős
   másolatban.
2. **Valós EMF/WMF grafikon:** a szintetikus minta csak fejléces EMF-et
   tartalmaz; egy valódi EMF/WMF riportképpel ellenőrizni kell a GDI+
   konvertálást és a nagyítást.
3. **Valódi .docx minta:** a rendelkezésre álló képek alapján a szerkezet
   egyezik, de éles ügyfél-riporttal még nem futott a program.
4. **Splash + run.bat:** teljes indítás (a splash flag-es tesztje lefutott).
5. **Vágólap-kép:** CF_DIB beillesztése Wordbe/Paintbe.
6. **Hordozható csomag / letöltő:** a `dist/letolto.py` ASCII forrása
   ellenőrzött, de a tényleges letöltés a céges proxy miatt nem futott.
7. **Hálózat/proxy:** a letöltő hibái a proxy környezeti változót írják ki.

## 5. Ismert hibák és korlátok

- **PDF nincs.** A loader kiterjesztés-alapú, később bővíthető.
- Az **immunitás-heurisztika** szintetikus mintán készült; valódi
  riporton téves negatív/pozitív előfordulhat. Csak egyértelmű
  PASS/PASSED/FAIL/FAILED szavakat keres, és kizárja az összefoglalókat.
- A **több soros, összevont eredménytábla-fejléc** nem teljesen támogatott;
  a szokásos egy soros fejlécet feltételezi. Összevont cella esetén sem
  omlik össze a feldolgozás (figyelmeztetés).
- A **Word-hivatkozások** csak a `*_konyvjelzos.docx` másolatban működnek.
- **Windowson kívül** a vágólap-kép és az EMF/WMF konvertálás nem elérhető.
- A **nagyon nagy Word-táblázat** beillesztése lassú lehet; a program 1500
  cella felett figyelmeztet.
- A **GUI** és a táblázat-motor moduljai szét vannak bontva; minden
  forrásfájl 500 sor alatt van. A nagyobb modulok (parser, paramparse)
  tovább bontva (`docx_tables`, `configparse`, `immunitytext`).
- A **valós .docx minták** hiányában a heading/Folder name eltérések
  kezelése a dokumentált szabályokon és a szintetikus teszteken alapul.
- **Python 3.8** értelmező nincs a gépen; a kompatibilitás AST-ellenőrzéssel
  és a 3.8-ban elérhető szintaxis használatával biztosított.

## 6. Döntések összefoglalva

- Belső `dev = mért − limit`; a riport margin-előjelét a parser fordítja.
- A heading a mérvadó; a Folder name csak ellenőrzési forrás.
- Ambient mérések alapból kimaradnak.
- A könyvjelző-beszúrás mindig másolatot készít.
- A `HWA`, `RWA`, `HWA+RWA` hardver-nevek, nem Test config.
- A hiányzó könyvjelző neve `EMC_P<n>` (a body-szintű bekezdés sorszáma).
- A GUI és a táblázat-motor külön modulokban; a nem-GUI rétegek nem
  importálnak tkintert.
- Az xlsx inline stringeket használ (nincs sharedStrings), így egyszerűbb
  és robusztus.
- A PNG-író saját 5×7 fontot használ; az ékezeteket külön ékezetjelek
  rajzolják.

## 7. Javasolt következő lépések

1. Valódi, anonimizált .docx mintákkal a parser finomítása (különösen
   több soros fejlécek, rendhagyó táblák).
2. Valódi EMF/WMF és JPEG/TIFF grafikák tesztelése.
3. Az immunitás-heurisztika finomítása valódi BCI/ALSE riportok alapján.
4. PDF bemenet egy külön, opcionális modullal (ha a környezet engedi).
5. Word-táblázat közvetlen beszúrása COM/OOXML úton a vágólap helyett
   (opcionális, Windows-specifikus).
