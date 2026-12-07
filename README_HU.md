# EMC Test Report Analyzer – felhasználói útmutató

Verzió: 1.0.0

A program EMC (elektromágneses összeférhetőség) emissziós mérési
Word-riportokból (`.docx`) kinyeri a mérésblokkokat, rendszerezi a
paramétereket és a limit-sávokat, majd szűrhető, összegző táblázatokban
jeleníti meg őket. Az eredmény Wordbe, képként, PNG-be, Excelbe és CSV-be
exportálható.

A program **kizárólag a Python standard könyvtárát** használja. Nincs
szükség `pip install`-ra, internetre vagy admin jogra.

---

## 1. Telepítés és indítás

### Windows – a legegyszerűbb

1. Csomagolja ki a `dist/emc_analyzer.zip` fájlt egy írható mappába
   (pl. `C:\EMCReportTool`).
2. Kattintson duplán a `run.bat` fájlra.

A `run.bat` beállítja az UTF-8 kódlapot, elindítja az indítóablakot, majd a
főprogramot. Ha a Python nincs a PATH-ban, próbálja a `py -3` indítót.

### Parancssorból

```bat
cd C:\EMCReportTool
python -m emc_analyzer
```

Fájlok közvetlen megnyitása:

```bat
python -m emc_analyzer "C:\riportok\minta.docx"
```

### Követelmények

- Windows 7/10/11 (a Windows-specifikus vágólap- és képkonverziós részekhez).
- Python **3.8 vagy újabb**, `tkinter` támogatással (a hivatalos Windows
  Python-telepítő alapból tartalmazza).
- Linux/macOS: a program elindul, de a vágólap-kép és az EMF/WMF konvertálás
  nem támogatott; a PNG/Excel export és az elemzés működik.

### Hordozható változat (opcionális)

A `tools/make_downloader.py` előállítja a `dist/letolto.py` letöltőt, amely a
GitHubról letölti a hordozható Python 3.12-t, kicsomagolja, majd elindítja a
programot. A letöltő forrása csak ASCII karaktereket tartalmaz. Ha a céges
proxy tiltja a GitHubot:

1. Töltse le kézzel a `python.tar.gz` fájlt (python-build-standalone,
   20241206, Windows x86_64, shared install_only).
2. Tegye a `letolto.py` mellé.
3. Futtassa a `letolto.py`-t.

A `tools/make_portable.py` egy kész hordozható mappát állít össze
(`dist/portable`), ha a `python.tar.gz` elérhető.

---

## 2. Első használat

1. Indítsa el a programot.
2. **Fájlok megnyitása** – egy vagy több `.docx` kiválasztása.
   **Mappa megnyitása** – a mappa összes `.docx` fájlja rekurzívan.
3. A betöltés háttérszálon fut; a bal alsó folyamatjelző és a státuszsor
   mutatja az állapotot.
4. A bal oldali szűrő-panelben válasszon értékeket; a jobb oldali fülek
   automatikusan frissülnek.

A betöltés után a státuszsor jelzi a mérések és fájlok számát, valamint azt,
hány mérésnek nincs Word-könyvjelzője.

---

## 3. A felület

### Szűrő-panel (bal oldal)

- **Teszt (kiemelt, kék doboz):** egy vagy több teszt külön-külön, illetve
  „All test”. A tesztek melletti szám a találatok száma.
- **Paraméter-listák:** minden paraméterhez (HW config, DUT mode, Test config,
  Port, Polarization, RBW, Detector(s), Frequency range, Setup, HW, Receiver,
  Antenna, Artificial Network, Probe, Attenuation, Adat-ellenőrzés, Chapter,
  File) értéklista találatszámmal.
- A listák **kaszkádosak**: csak azok az értékek látszanak, amelyek a többi
  kiválasztott szűrő mellett előfordulnak.
- Egy kattintás be-/kikapcsolja az értéket.
- A **Dátum** lista mindig legalul van.
- A listák magassága az alsó fogantyú húzásával állítható.
- Az egérgörgő a lista fölött a listát görgeti.
- **Ambient (noise) mérések is:** alapból az ambient mérések minden
  elemzésből kimaradnak; ez a jelölő bekapcsolja őket.
- **Törlés:** minden szűrő és az ambient kapcsoló visszaállítása.

### Fülek (jobb oldal)

1. **Mérések**
2. **Worst-case results**
3. **Best-case results**
4. **Result Summary Table**
5. **Complete Test Results**
6. **Rangsor**
7. **Figyelmeztetések (N)**
8. **Betöltött fájlok**

---

## 4. Mérések fül

- Bal oldali lista: Heading, Test, HW config, DUT mode, Test config,
  Port/Pol., RBW, Freq, Bands, Worst, Ell.
- A **Heading nr.** oszlop jelölőnégyzettel kapcsolható.
- Az **Ell.** oszlop az adat-ellenőrzés eredménye: OK / Figyelmeztetés /
  ELTÉRÉS. A színek: zöld = OK, narancs = figyelmeztetés, piros = eltérés.
- Kiválasztott mérésnél:
  - felül a `Heading: 3.4 cím` felirat;
  - piros keret, ha a méréshez adat-ellenőrzési eltérés tartozik;
  - a paramétertábla;
  - a riport eredménytáblájának saját rajzolású képe (PASS zöld, FAIL piros);
  - a riportból kivett grafikon.
- A grafikon nagyítható a csúszkával vagy a `%` mezőbe írt értékkel
  (10–800%). Az „Alapméret” gomb 100%-ra állít.
- Ha a kép EMF/WMF/JPEG/BMP/TIFF, Windowson automatikus PNG-konvertálás
  történik. Ha ez nem lehetséges, a program szöveges üzenetet jelenít meg,
  nem hibát.

---

## 5. Worst-case / Best-case results

- Válassza ki a **csoportosítás dimenzióit** (pl. Test, HW config, DUT mode,
  Test config, Port, Polarization, Band, Chapter, …).
- **Frissítés** gombra soronként a legrosszabb (Worst-case) vagy a legjobb
  (Best-case) érték jelenik meg.
- A sorra kattintva a program átvált a Mérések fülre, és megjeleníti az adott
  mérést.
- Az **Excel export** a látható listát menti.

A worst-case a legnagyobb `dev` (mért − limit) érték; a best-case a legkisebb.
A negatív `dev` a limit alatt van (PASS), a pozitív túllépés (FAIL).

---

## 6. Result Summary Table

Teszt módszerenként (pl. AN, CP, RE_BIC) készül táblázat.

Beállítások:

- **Teszt:** egy teszt vagy „All test”.
- **Preset:** előre beállított dimenzió-kombinációk:
  - Worst-case Summary (HW config × sáv)
  - AN-stílus (mód+oldal × port)
  - Sáv+port × mód
  - Sáv × mód
  - Sáv × HW config
  - Csak worst-case
- **Sorok / Oszlopok:** tetszőleges dimenziók, több szintű fejléccel.
- **Cella típusa:**
  - **szöveg:** `PASS` / `FAILED` fejsor + `x.x dB <DET> margin|deviation
    [in <sáv>]`; hiányzó detektor: `No <DET> result`;
  - **szám:** sávonként egy előjeles szám;
  - **detektor-sorok:** detektoronként `AV: -4.7 dB`, `QP: +2.1 dB`.
- **PASS esetén csak PASS:** PASS eredménynél csak a PASS felirat, margin
  nélkül.
- **[ref] hivatkozás:** a mérés fejezetszáma kattintható hivatkozásként.
- **Fejléc [ref]:** a PASS/FAILED fejsor mellé is kerüljön-e hivatkozás
  (nincs / csak FAILED / csak PASS / mindkettő).

A **Táblázat generálása** gomb után a táblázat a vásznon jelenik meg. Ha több
teszt van, a „Megjelenített táblázat” legördülő listából válthat.

Kimenetek:

- **Másolás Wordbe:** a táblázat HTML-ként kerül a vágólapra; Wordben
  Ctrl+V. A hivatkozások csak akkor működnek, ha a cél Word-riportban benne
  vannak a könyvjelzők (lásd 12. pont).
- **Másolás képként:** a táblázat képe a vágólapra (CF_DIB).
- **PNG mentés:** saját PNG-íróval, magyar ékezetes feliratokkal.
- **Excel export:** formázott `.xlsx` (fejléc, színek, szélességek).

Nagy táblázat (1500+ cella) másolásakor a program figyelmeztet. Wordben a
nagyon nagy, sok hivatkozásos táblázat beillesztése lelassulhat; ilyenkor
érdemes a PNG vagy Excel exportot használni.

---

## 7. Complete Test Results

Oszlopok: **Chapter | Test | [csoport-oszlopok] | Result | Comment**.

Beállítások:

- **Csoport-oszlopok:** a teszten felül tetszőleges dimenziók.
- **Megjegyzés-mód:**
  - auto (hibás sávnál minden detektor, egyébként a legrosszabb);
  - csak a legrosszabb;
  - sávonként;
  - sávonként és detektoronként;
  - csak deviation;
  - nincs.
- **Szám (riport-előjellel):** az eredmény előjeles szám; itt a margin
  pozitív (a riport konvenciója szerint).
- **Chapter oszlop:** a főfejezet sorszáma, kattintható hivatkozás.
- **Frekvenciatartomány:** a teszt leírásában.
- **N (mérésszám).**
- **Legrosszabb érték** az eredmény alatt; félkövér legrosszabb.
- **Adat-eltérés jelzése:** „Adat-ellenőrzés: ELTÉRÉS” a megjegyzésben.
- **Csak FAILED megjegyzés:** PASS mellé semmilyen margin-info nem kerül.
- **[ref] csak FAILED:** hivatkozás csak FAILED eseteknél.

A nem emissziós (immunitás) fejezetek külön sorban jelennek meg, ha nincs
aktív szűrő. A megjegyzés a FAILED alkalmak konfigurációját és modulációját
mutatja (pl. `RI112 BCI / CW / AM`), `[ref]` hivatkozással.

---

## 8. Rangsor

- Válassza ki a kombináció dimenzióit (pl. HW config, DUT mode).
- Rendezés: **legrosszabb sáv**, **sáv-átlag** (alacsonyabb a jobb) vagy
  **FAIL sávok száma** szerint.
- A **Lefedettség** oszlop mutatja, hogy a kombináció a teljes sávhalmazhoz
  képest hány sávot fed le, hogy egy hiányos kombináció ne tűnjön jobbnak.
- A sorra kattintva a legrosszabb mérés megnyílik a Mérések fülön.
- **Excel export** a látható rangsort menti.

---

## 9. Adat-ellenőrzés (Figyelmeztetések fül)

A parser mérésenként összeveti a címsort, a Folder name-et, a
paramétertáblákat és az eredménytáblát.

**Erős** eltérés: frekvencia, RBW, detektorhalmaz, teszt, DUT mód, HW config
család, port/polarizáció, valamint az eredmény és a margin előjel ellentmondása.

**Gyenge** eltérés: Setup, Test config, HW, a heading további elemei, a sáv a
mért tartományon kívül.

A lista oszlopai: súly, mező, heading / mappanév / paramétertábla /
eredménytábla érték, megjegyzés, fájl, mérés, Heading nr., Heading szöveg.
A szűrő „Mind / erős / gyenge”. A **Ugrás a méréshez** gomb megnyitja a
mérést. Az **Excel export** a lista tartalmát menti.

A fül címe mutatja az eltérések számát. A parse-szintű figyelmeztetések
(furcsa szerkezet, hiányzó eredménytábla) külön listában jelennek meg.

Fontos: a **heading a mérvadó**. Az ellenőrzés csak jelez, a program nem
javítja át a riportot.

---

## 10. Betöltött fájlok

- Abszolút útvonal, be/ki kapcsolás, mérésszám, állapot.
- A kikapcsolt fájl mérései **mindenhonnan** kimaradnak (szűrők, summary,
  complete, rangsor, worst/best, figyelmeztetések).
- Dupla kattintás vagy a **Be/ki** gomb kapcsol.
- **Eltávolítás:** kiveszi a fájlt a betöltött listából (a lemezen nem
  törli).
- **Mind be:** minden fájl engedélyezése.

---

## 11. Doksik frissítése (F5)

A Wordben mentett módosítások újraolvasása.

- A program újraolvassa a betöltött fájlokat.
- A **ki/be állapot, a szűrők és a kijelölt mérés megmaradnak**.
- Ha egy fájl nem olvasható (zárolt, törölt, sérült), a **régi adatai
  megmaradnak**, és a program figyelmeztet.
- Wordben előbb menteni kell (Ctrl+S), különben a fájl zárolt lehet.

---

## 12. Könyvjelzők és Word-hivatkozások

A `[ref]` hivatkozás a mérés saját címsorának Word-könyvjelzőjére mutat.
A program a `_Toc…`, majd a `_Ref…` könyvjelzőket részesíti előnyben.

Ha a címsornak nincs könyvjelzője, a program `EMC_P<szám>` nevet használ.
Ez Wordben csak akkor működik, ha a könyvjelző be van szúrva:

1. **Fájl → Könyvjelzők beszúrása**.
2. A program **másolatot** készít: `<név>_konyvjelzos.docx`.
   Az eredeti fájl nem változik.
3. A táblázatot ebbe a másolatba illessze be, és a másolatot használja
   tovább.

A státuszsor mutatja, hány mérésnek nincs könyvjelzője.

---

## 13. Ambient (noise) mérések

Az ambient mérések alapból kimaradnak minden elemzésből. A szűrő-panel
„Ambient (noise) mérések is” jelölőnégyzete kapcsolja be őket. A program a
DUT mód (`Ambient noise`) vagy a heading/mappanév `ambient` / `noise` szava
alapján ismeri fel őket.

---

## 14. Exportálás

- **Word:** HTML vágólap (a táblázat formázott, a hivatkozások kattinthatók).
- **Kép:** CF_DIB a vágólapra (Windows).
- **PNG:** saját PNG-író, 5×7-es bittérkép-betűkészlettel, magyar
  ékezetekkel.
- **Excel (.xlsx):** saját OOXML-író; fejléc-stílus, színek, oszlopszélesség,
  félkövér, cellaszínek.
- **CSV:** nyers adatok, UTF-8 BOM-mal (Excelben közvetlenül nyitható).

A fő eszköztár **Export** menüje:
- Excel – aktív táblázat;
- PNG – aktív táblázat;
- Excel – nyers adatok;
- CSV – nyers adatok.

---

## 15. Billentyűk

- **F5** – Doksik frissítése.
- **Ctrl+O** – Fájlok megnyitása.
- **Ctrl+V** – (Wordben) a vágólapra másolt táblázat beillesztése.

---

## 16. Korlátok

- **PDF bemenet nincs.** A standard könyvtárral nem megbízható; a loader
  kiterjesztés-alapú, így később bővíthető.
- Az **immunitás-heurisztika** valódi minta nélkül készült; előfordulhat
  téves negatív/pozitív. A program csak egyértelmű PASS/FAILED szavakat
  keres, és csak akkor jelöl fejezetet, ha annak nincs limit-táblás mérése.
- Az eredménytábla **több soros, összevont fejléce** esetén a parser a
  szokásos egy soros fejlécet feltételezi; ilyenkor figyelmeztetés lehet.
- A Word-hivatkozások csak a könyvjelzőket tartalmazó másolatban működnek.
- Windowson kívül a vágólap-kép és az EMF/WMF konvertálás nem elérhető.
- A nagyon nagy, sok hivatkozásos Word-táblázat beillesztése lassú lehet;
  használjon PNG/Excel exportot.

---

## 17. Hibaelhárítás

**Nem indul el / „python nem található”**
- Telepítse a Python 3.8+ verziót, és jelölje be a „Add Python to PATH”
  opciót.
- Parancssorból: `py -3 -m emc_analyzer`.

**A program elindul, de a fájl nem töltődik be**
- Ellenőrizze, hogy valódi `.docx` (nem `.doc` vagy PDF).
- Nyissa meg Wordben, és mentse újra.
- Nézze meg az `emc_analyzer.log` fájlt a program mellett.

**A kép nem jelenik meg**
- EMF/WMF/JPEG/TIFF esetén Windowson GDI+ szükséges. Ha a konvertálás nem
  sikerül, a program szöveges üzenetet ad; az elemzés ettől még működik.
- Linux/macOS: csak PNG/GIF jeleníthető meg közvetlenül.

**A [ref] hivatkozások nem kattinthatók Wordben**
- Futtassa a „Könyvjelzők beszúrása” műveletet, és a `*_konyvjelzos.docx`
  másolatba illessze be a táblázatot.

**F5 után eltűntek az adatok**
- Ha a fájl zárolt/nem olvasható, a program megtartja a régi adatokat, de
  figyelmeztet. Mentse a Wordben, majd próbálja újra.

**Word lefagy nagyon nagy táblázat beillesztésekor**
- Használjon PNG vagy Excel exportot, vagy bontsa kisebb táblázatokra.
- Windows grafikus hiba esetén próbálja a hardveres gyorsítás tiltását
  (Win+Ctrl+Shift+B a képernyő újrarajzolásához).

**A letöltő nem működik**
- A céges proxy tilthatja a GitHubot. Töltse le kézzel a `python.tar.gz`
  fájlt, tegye a letöltő mellé, és futtassa újra.
- A hibaüzenet kiírja a kivétel típusát és a proxy környezeti változót.

---

## 18. Napló

Minden váratlan hiba bekerül az `emc_analyzer.log` fájlba (a program mellett).
Hiba esetén a program magyar nyelvű hibaablakot mutat, és a naplóra hivatkozik.

---

## 19. Adatvédelem

A program helyben fut, nem küld adatot sehova. A mintafájlok anonimizáltak
(`PROJECTNAME`, `R13D21L`, `SbW`). A „Könyvjelzők beszúrása” mindig
másolatot készít, az eredeti riportot nem módosítja.
