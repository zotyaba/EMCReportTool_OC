# AGENTS.md – EMC Test Report feldolgozó (teljes megbízás, autonóm éjszakai munka)

Ez a fájl a TELJES megbízás. Ebben van minden követelmény, definíció, döntés és kérés. Tekintsd az egyetlen igazságforrásnak. Ha a munka közben a kontextusod tömörítődik vagy elfelejtesz valamit, olvasd újra ezt a fájlt és a `STATE.md`-t.

---

## 0. KÜLDETÉS ÉS MŰKÖDÉSI SZABÁLYOK (ELŐSZÖR EZT OLVASD EL)

**Küldetés:** a nulláról megépíteni egy teljes, működő, tesztelt asztali programot (Python + tkinter), amely EMC (elektromágneses összeférhetőség) test report Word-fájlokból (`.docx`) kinyeri az emissziós mérések összes adatát, egy ablakban listázza, szűri, worst-case / best-case értékeket számol és összegző táblázatokat generál, Wordbe/Excelbe/PNG-be exportálható formában.

**A felhasználó alszik. Reggelre KÉSZ, működő programot akar.** Ezért:

1. **SOHA ne kérdezz vissza.** Nincs senki, aki válaszolna. Ha valami nem egyértelmű: válaszd a legésszerűbb értelmezést, írd be egy sorban a `DECISIONS.md`-be (mit döntöttél és miért), és dolgozz tovább.
2. **Ne állj meg, amíg a 13. fejezet (Befejezési ellenőrzőlista) minden pontja nem teljesül.** Ne írj "folytassam?" jellegű üzenetet. Ne zárd le a munkát félig kész állapotban. Ha az összes fázis kész, jön a "keményítő kör" (13. fejezet), és csak utána állj meg.
3. **A gépet szabadon használhatod:** fájlok létrehozása/törlése a projektmappán belül, parancsok futtatása, Python futtatása, tesztek, git. Ne nyúlj a projektmappán kívüli fájlokhoz (kivéve ideiglenes mappák: temp). Ne telepíts semmit globálisan.
4. **Jogosultságok (a legelső lépés):** lásd 1. fejezet. Az elején kérd el az összes szükséges jogot egyszerre, utána ne kérj újat.
5. **Egy fájl legfeljebb ~500 sor.** Hosszabb modult bontsd szét. Nagy fájlt ne egyetlen írási művelettel készíts: modulonként, kisebb darabokban építkezz, és minden darab után futtass tesztet / `python -m py_compile`-t.
6. **Minden fázis végén:** a teszteknek zöldnek kell lenniük, a repo működő állapotban van, frissítsd a `STATE.md`-t, és `git commit`. Ne hagyd a repót törött állapotban úgy, hogy továbblépsz.
7. **Elakadási protokoll:** ha ugyanazon a hibán 3 különböző próbálkozás után sem jutsz előre, ne ragadj bele. Írd le a `BLOCKERS.md`-be (mi a hiba, mit próbáltál), valósíts meg egy egyszerűbb, működő tartalék-megoldást, és lépj tovább. Később, a keményítő körben térj vissza.
8. **Nincs placeholder.** Nem maradhat `TODO`, `pass`-szal kitöltött függvény, "később implementálandó" a kész funkciókban. Vagy megvalósítod, vagy kifejezetten kimarad, és akkor a `README_HU.md`-ben és a `FINAL_REPORT.md`-ben szerepel, hogy kimaradt és miért.
9. **Ne találj ki adatot.** Ha egy riport-részlet szerkezetét nem ismered, általánosíts, ne ráncigáld egy konkrét mintára, és írd le a feltételezést.
10. **Hosszan futó vagy beragadó parancs ellen:** minden tesztfuttatás kapjon időkorlátot (pl. `timeout 120` Linuxon, vagy a Python `subprocess` `timeout=` paramétere). GUI-teszt mindig automatikusan záródjon be (`root.after(...)` + `destroy`), hogy sose ragadjon be az éjszaka.

---

## 1. ELSŐ LÉPÉSEK (sorrendben)

### 1.1 Jogosultságok
Cél: az éjszaka folyamán egyetlen engedélykérés se állítson meg.
- Ha az opencode támogatja, hozz létre a projekt gyökerében egy `opencode.json`-t, amely minden szükséges műveletet engedélyez, például:
  ```json
  { "$schema": "https://opencode.ai/config.json",
    "permission": { "edit": "allow", "bash": "allow", "webfetch": "allow" } }
  ```
  (Ha a séma nálad eltér, igazítsd a használt opencode verzió dokumentációjához / `opencode --help`-hez.)
- Utána végezz egy **jogosultság-bemelegítést**: egymás után hajtsd végre mindazt a műveletfajtát, amire később szükség lesz, hogy a felhasználó az elején (amíg még ébren van) mindegyikre megadhassa a jóváhagyást ("allow always"):
  fájl létrehozása és szerkesztése, mappa létrehozása, `python --version`, Python szkript futtatása, `python -m unittest`, `python -m py_compile`, `git init` / `git add` / `git commit`, fájl másolása és törlése a projekten belül, zip készítése, `pip --version` (csak nézd meg, ne használd telepítésre), környezet-lekérdezések (`where`/`which`, `echo`).
- Ezután ne kérj több jogot. Ha mégis egy művelet blokkolódik, ne várj: keress megkerülő megoldást (más parancs, Python szkript), és jegyezd a `BLOCKERS.md`-be.

### 1.2 Környezet felmérése (és rögzítése a `ENV_NOTES.md`-ben)
- Operációs rendszer, Python verzió (`python --version`, `py --version`, `python3 --version`).
- Van-e `tkinter` (`python -c "import tkinter; print(tkinter.TkVersion)"`), van-e kijelző / `xvfb-run` / `Xvfb` (Linuxon).
- Van-e git; van-e `python3.8` vagy régebbi értelmező a kompatibilitás-ellenőrzéshez; van-e internet (ne függj tőle).
- Ha a gép Windows: a Windows-specifikus részek (vágólap, EMF konvertálás) itt valóban kipróbálhatók. Ha Linux/macOS: ezeket nem tudod élesben tesztelni, ilyenkor óvatosan, `sys.platform` védelemmel írd meg, és a `FINAL_REPORT.md`-ben jelöld "Windowson kézzel tesztelendő"-ként.
- Ha a `samples/` mappában (vagy a projektmappában bárhol) van valódi `.docx` minta: használd a fejlesztéshez és teszteléshez, de **ne másold tartalmát a dokumentációba / tesztekbe**, mert bizalmas ügyfél-adatot tartalmazhat. Ha nincs, a szintetikus generátor (9. fejezet) pótolja.

### 1.3 Állapotfájlok (hozd létre az elején, tartsd karban végig)
- `STATE.md`: fázis-lista kipipálható checkboxokkal, mi kész, mi folyamatban, mi a következő lépés. Minden fázis végén frissítsd. Ez a "memóriád" – ha elveszted a fonalat, innen folytasd.
- `DECISIONS.md`: minden önálló döntésed 1–2 sorban.
- `BLOCKERS.md`: nem megoldott problémák.
- `CHANGELOG.md`: verziók szerint.
- `git init` a projekt gyökerében, `.gitignore` (`dist/`, `__pycache__/`, `*.pyc`, `*_konyvjelzos.docx`). Nincs távoli repó: csak helyi commitok, **ne pusholj sehova**.

---

## 2. KEMÉNY KORLÁTOK (nem alkuképesek)

- **Célgép:** céges Windows PC-k. Python van rajtuk, de a verzió ismeretlen → a kód legyen **Python 3.8+ kompatibilis** (nincs `match`, nincs `X | Y` típusjelölés futásidőben, nincs `list[int]` / `dict[str,int]` futásidejű generikus, nincs `str.removeprefix`, nincs `zip(strict=)`, stb.; `from __future__ import annotations` használható).
- **`pip install` NEM működik** (céges proxy), **admin jog nincs.** Ezért **csak a Python standard könyvtár**: `zipfile`, `xml.etree.ElementTree`, `tkinter`, `csv`, `json`, `sqlite3`, `statistics`, `re`, `zlib`, `struct`, `ctypes`, `base64`, `html`, `os`, `sys`, `datetime`, `unittest`, `argparse`, `threading`, `subprocess`, `tempfile`, `shutil`.
- Külső csomag (pl. `openpyxl`, `Pillow`, `python-docx`, `lxml`, `pandas`, `numpy`, `matplotlib`, `reportlab`) **TILOS.** A `.docx`-et saját kóddal kell olvasni (zip + XML), az `.xlsx`-et saját kóddal kell írni, a PNG-t saját kóddal kell írni.
- PDF bemenet: standard könyvtárral nem megoldható megbízhatóan, ezért **a PDF kimarad** (lásd 12. fejezet), kivéve ha a végén marad idő egy minimális, jól elkülönített kísérletre.
- **Átadás:** egy mappa / zip + `run.bat`. Nem nagy telepítő.
- **Nyelv:** a felület, a hibaüzenetek, a súgó **magyarul**. A teszt- és módszernevek **angolul** maradnak (Conducted Emissions, Radiated Emissions, AN, CP, RE_BIC, QP, PK, AV, CAVG stb.). A kódazonosítók, modul- és függvénynevek angolul lehetnek; a kommentek lehetnek magyarul vagy angolul, de legyen következetes.
- A riportok **bizalmas ügyfél-adatot** tartalmazhatnak. Minden minta, teszt és példa **anonimizált / szintetikus** legyen (pl. "PROJECTNAME", "R13D21L").
- **Csak emisszió (CE/RE) elemzés** a fő funkció. A grafikon a riportból **kivett kép**, nem rajzoljuk újra.

---

## 3. DEFINÍCIÓK (VÁLTOZTATHATATLANOK)

- **Eltérés (dev)** = mért szint − limit, dB-ben.
  - **Negatív = a limit alatt = PASS** (más néven "margin").
  - **Pozitív = túllépés = FAIL** (más néven "deviation").
  - **A riportokban ELLENTÉTES az előjel:** ott pozitív margin = PASS (pl. `21.2 dB` zöld PASS), negatív érték = FAIL (pl. `-4.67 dB` piros FAIL). **A parser a beolvasáskor megfordítja az előjelet:** `dev = -(riportban látott érték)`. A GUI-ban és az exportban ezt **soha nem fordítjuk vissza**, kivéve ahol kifejezetten "riport-előjellel" formátumot kér a felhasználó (Complete Test Results számformátum, lásd 6. fejezet).
- **Sáv-érték** = egy elnevezett limit-sávban (Teszt + Limit sáv) **egyetlen** érték: a **legrosszabb** (legnagyobb eltérés = legnagyobb `dev`) az összes detektor és az összes érintett mérés között.
- **Átlagos eltérés** = a sáv-értékek számtani átlaga dB-ben, simán számként (nem lineáris átlag, nem súlyozott). **Alacsonyabb = jobb.** Példa: sáv-értékek (3, 5, 6) jobbak, mint (1, 4, 13), mert 4,67 < 6,0.
- **Worst-case** = a legnagyobb `dev` (legrosszabb); **Best-case** = a legkisebb `dev`.

---

## 4. A BEMENETI RIPORT FELÉPÍTÉSE (valós minták alapján)

A bemenet Word `.docx`. Egy riport sok **mérésblokkból** áll. Egy mérésblokk, sorrendben:

1. **Címsor** (Word "Heading 2" vagy "Heading 3", automatikus többszintű számozással: `3.10.1`, `6.4`, `4.16`; a számozás a Word `numbering.xml`-ből és a stílusokból jön, **nem szerepel a bekezdés szövegében**!). A cím tartalmazza: a teszt módszert, a frekvenciatartományt, a port/polarizáció/konfig elemeket, esetenként a detektort szögletes zárójelben (`[QP]`), majd " – " után a projekt/minta azonosítót, a DUT módot és a módosítást (HW config).
2. **`Folder name: ...`** sor (a mérés mappaneve, benne dátum + idő + teszt + tartomány + RBW + detektorok + konfig + mód).
3. **1–2 paramétertábla** (lásd lent: a teszt típusától függő fejlécek).
4. **Jelmagyarázat-sor** (pl. "Green: Average (AV), Black: Quasi-Peak (QP)" vagy "... Peak (PK)").
5. **Grafikon** (beágyazott kép: PNG, néha EMF/WMF) – a limit-vonalak feliratokkal (pl. "QP 120 kHz", "AV 9 kHz").
6. **Eredménytábla** (`Band/ Test No.` fejléccel).

### 4.1 Hat valós (anonimizált) példa a megjelenésre

**Példa 1 – AN (Artificial Network), két sáv, egy FAIL:**
- Cím: `3.10.1 AN, 30 – 120 MHz, IGN, [QP] – R13D21L PROJECTNAME B0, Mode4, MOD_8`
- Folder name: `260728_0835_SBBP_AN_FFT_R13D21L_PROJECTNAME_B0_30-120MHz_120kHz_QPAV_IGN_Mode4_MOD_8`
- 1. paramétertábla: `Artificial Network | Connector | Preamplifier | Receiver | Attenuation` → `NNMB-8124 | IGN | - | ESRP | 10 dB external`
- 2. paramétertábla: `Frequency | Bandwidth | Step size | Measuring time` → `30 – 120 MHz | 120kHz | 30 kHz | 1000 ms / FFT`
- Jelmagyarázat: "Green: Average (AV), Black: Quasi-Peak (QP)"
- Eredménytábla: fejléc `Band/ Test No. | Frequency range [MHz] | 120 kHz AV margin/deviation | 120 kHz QP margin/deviation | Result`
  - `SA1/ FM 1 | 75 - 90 | (üres) | -4.67 dB (piros) | FAIL (piros)`
  - `G3/ FM 2 | 87.5 - 108 | (üres) | 1.12 dB | PASS (zöld)`

**Példa 2 – RE_BIC (sugárzott), három sáv, sok limit-vonal:**
- Cím: `6.4 RE_BIC, 30 – 245 MHz, Horizontal – R13D21L PROJECTNAME B0, Mode_2`
- Folder name: `260713_1553_SBBP_RE_BIC_FFT_R13D21L_ PROJECTNAME _B0_30-245MHz_120kHz_PKAV_Horizontal_Mode_2` (figyelem: szóközök / elírások vannak a mappanévben)
- 1. tábla: `Antenna | Polarization | Preamplifier | Receiver | Attenuation` → `BBA 9106 + VHBA 9123 | Horizontal | BBV 9743 B | ESRP | 0 dB`
- 2. tábla: `Frequency | Bandwidth | Step size | Measuring time` → `30 – 245 MHz | 120kHz | 30 kHz | 1000 ms / FFT`
- Jelmagyarázat: "Green: Average (AV), Black: Peak (PK)"
- Eredménytábla (`120 kHz AV margin/deviation | 120 kHz PK margin/deviation`):
  - `M1 | 30 - 75 | 45.46 dB | (üres) | PASS`
  - `M2 | 75 - 400 | 26.65 dB | (üres) | PASS`
  - `G5/ DAB | 172 - 242 | 8.3 dB | 4.75 dB | PASS`

**Példa 3 – CP (Current Probe), kilépő FAIL-ek, 9 kHz RBW:**
- Cím: `4.16 CP, 0.15 – 30 MHz, Common, side_B, 50mm, [QP] – R12 PROJECT D2, Mode1, Original` (a cím két sorba törhet)
- Folder name: `260826_1544_SBBP_CP_FFT_R12_PROEJCT_D2_0.15-30MHz_9kHz_QPAV_Common_50mm_side_B_Mode1_Original`
- 1. tábla: `Probe | Probe position | Harness | Receiver` → `EZ17 | 50mm | side_B | ESRP`
- 2. tábla: `Frequency | Bandwidth | Step size | Measuring time` → `0.15 – 30 MHz | 9kHz | 2.25 kHz | 1000 ms / FFT`
- Eredménytábla (`9 kHz AV margin/deviation | 9 kHz QP margin/deviation`):
  - `LW | 0.15 - 0.28 | 21.2 dB | 21.97 dB | PASS`
  - `AM | 0.53 - 1.7 | -4.87 dB | -3.15 dB | FAIL`
  - `SW | 1.7 - 30 | -5.84 dB | -5.04 dB | FAIL`
- A grafikon x-tengelye lehet logaritmikus.

**Példa 4 – AN, egyetlen sáv, PASS:** `3.6 AN, 0.1 – 30 MHz, IGN, [QP] – R13D21L PROJECT B0, Mode4, Original`; sor: `G1/ MW | 0.53 - 1.7 | 42.14 dB | 44.92 dB | PASS`. (A Folder name-ben a tartomány `0.1-120MHz`, a módban `Mode2` – tipikus eltérés a heading és a mappanév között!)

**Példa 5 – AN, BAT port, FAIL:** `4.11.1 AN, 30 – 120 MHz, BAT-_A – SbW PROEJCT B0, M3, HWA` (elírás: "PROEJCT"); Folder name: `261014_1150_SBBP_AN_FFT_SbW_PROJECT_B0_30-120MHz_PKAV_BAT-_A_M3_5A_HWA` (itt nincs RBW a névben); sor: `FM | 70 - 120 | -7.36 dB | (üres) | FAIL`. Jelmagyarázat: "Green: Average (AV), Black: Peak (PK)".

**Példa 6 – RE_BIC, négy sáv, egy FAIL:** `9.5 RE_BIC, 30 – 241 MHz, Horizontal – SbW PROJECT B0, GDU_STBY, HWA+RWA`; Folder name: `261015_1823_SBBP_RE_BIC_FFT_SbW_ PROJECT _B0_30-241MHz_120kHz_QP_Horizontal_M1p2_STBY_HWA_and_RWA`; sorok: `B_ | 30 - 70 | 35.24 dB | 38.69 dB | PASS`, `FM | 70 - 120 | 4.31 dB | 1.32 dB | PASS`, `DAB | 141 - 174 | -6.72 dB | -9.2 dB | FAIL`, `TV | 174 - 241 | 3.63 dB | 0.44 dB | PASS`.

### 4.2 Fontos megfigyelések a szerkezetről (a parser ezekre épüljön)

- **A teszt típusok:** AN (Artificial Network, vezetett), CP (Current Probe, vezetett), RE_BIC (sugárzott, antennával), és további, hasonló szerkezetű emissziós módszerek lehetnek (RE, CE, ALSE-alapú emisszió…) – a parser **általános** legyen, ne csak ezt a hármat ismerje.
- **A paramétertáblák fejléce típusonként más** (AN: `Artificial Network/Connector/Preamplifier/Receiver/Attenuation`; RE_BIC: `Antenna/Polarization/Preamplifier/Receiver/Attenuation`; CP: `Probe/Probe position/Harness/Receiver`; mellé mindig `Frequency/Bandwidth/Step size/Measuring time`). A parser a **fejléc-szöveg alapján** olvassa a táblákat (kulcs → érték), ne pozíció alapján. Ismeretlen fejléc is kerüljön be nyers paraméterként.
- **Az eredménytábla fejléce dinamikus:** `<RBW> <DETEKTOR> margin/deviation` (pl. `120 kHz AV margin/deviation`, `9 kHz QP margin/deviation`, `120 kHz PK margin/deviation`). Egy sáv sorában egy detektor oszlopa **üres** is lehet (az a detektor abban a sávban nem értelmezett). Az oszlopok halmaza mérésenként különbözik.
- **Sáv-név (`Band/ Test No.`)** lehet összetett: `SA1/ FM 1`, `G3/ FM 2`, `G5/ DAB`, vagy egyszerű: `M1`, `LW`, `AM`, `SW`, `FM`, `DAB`, `TV`, `B_`. A sáv-név a limit-sáv azonosítója; a **Teszt + sáv-név** együtt azonosít egy limit-sávot (a sáv-érték csoportosításához).
- **Az érték cella** szöveg: `-4.67 dB`, `1.12 dB`, `8.3 dB`. A szám tizedespont (de lehet tizedesvessző is → mindkettőt kezeld). A szín (piros/zöld) és a `PASS`/`FAIL` felirat az adott sor teljes eredménye.
- **A címekben elírások, eltérő írásmódok vannak**, ezeket normalizálni kell (`paramparse`): pl. `Origi` / `Ori_Chk` / `OriChk` → `Original`; `VEH_conn` / `VEH_Conn` / `VehiConn` → ugyanaz az érték; `PROEJCT`/`PROJECJT` elírások a projektnévben (ezt nem kell javítani, csak ne zavarjon); szóközök a mappanévben (`R13D21L_ PROJECTNAME _B0`).
- **Heading ↔ Folder name eltérések gyakoriak** (pl. a heading `Original`, a mappanév `Tuned`; heading `0.1 – 30 MHz`, mappanév `0.1-120MHz`; heading `Mode4`, mappanév `Mode2`). Ezeket az Adat-ellenőrzés jelzi (7. fejezet 13. pont); **a heading a mérvadó.**
- **A "HWA+RWA", "HWA", "RWA" valódi hardver-nevek**, ne tekintsd kábelnek/konfigurációnak.
- **HW config** csak `Original` vagy `MODn` (MOD_8, MOD1, Tuned család stb.) jellegű módosítás-azonosító. **Test config** = kábel- / mérési konfiguráció (`All_harness`, `BAT_A`, `BAT-_A`, `IGN`, `side_B`, `Common`, `50mm`, `VEH_Conn`, `CAN`, `Vertical`/`Horizontal` stb.). A szétválasztáshoz **szűk regexet** használj (`paramparse._CFG_RE` + `is_test_config`), ne általános szabályt, mert "HWA+RWA" valódi HW név.
- **A dátum** a Folder name elejéből jön: `yymmdd_HHMM` (pl. `260728_0835` → 2026-07-28 08:35).
- **Képek:** a grafikon általában PNG, de lehet **EMF / WMF** (és JPEG/BMP/TIFF). Windowson ezeket GDI+-szal (ctypes) PNG-vé kell konvertálni a megjelenítéshez.
- **Word szerkezeti robusztusság:** a címsorokat stílusnév alapján ismerd fel (`Heading 1..9`, magyar Word: `Címsor 1..9`, stílus-azonosítók `Heading2`, `Cmsor2`…), ÉS az `w:outlineLvl` alapján is, ÉS a `w:numPr`-os bekezdések számozásából. A táblázatokat és bekezdéseket a **dokumentum sorrendjében** (`w:body` gyerekei) járd be. A kép lehet `w:drawing` (`a:blip r:embed`) vagy `w:pict` (`v:imagedata r:id`). Lehet beágyazott táblázat, összevont cella (`w:gridSpan`, `w:vMerge`), változó oszlopszám – a parser ezekre ne dőljön el. **Hibatűrés:** egy furcsa szerkezetű mérés nem állíthatja le a teljes feldolgozást: kerüljön figyelmeztetésbe, és menjen tovább.

---

## 5. JAVASOLT ADATMODELL

`Measurement` (egy mérésblokk), mezők (a nevek javaslatok, de legyen egységes):
- azonosítás: `file_path`, `heading_text`, `heading_no` (a címsor sorszáma, pl. `3.4`), `chapter_no` (főfejezet sorszáma, pl. `3`), `anchor` (a SAJÁT címsor Word-könyvjelzője), `chapter_anchor` (a főfejezet könyvjelzője), `folder_name`, `date` (a Folder name-ből).
- paraméterek (`params`: dict, szűrhető): `Test`, `Frequency range`, `DUT mode`, `HW config`, `Test config`, `Port` / `Polarization` / `Connector`, `Antenna`/`Artificial Network`/`Probe`, `RBW`, `Detector(s)`, `Receiver`, `Attenuation`, `Preamplifier`, `HW`, `Setup`, `Date`, `Adat-ellenőrzés` (OK / ELTÉRÉS / Figyelmeztetés), stb.
- `bands`: lista `BandResult(name, f_low, f_high, per_detector: {det: dev}, verdict)`; a `dev` már a **mi előjelünkkel** (szint − limit).
- `image`: a grafikon (bájtok + formátum), `table_image` nem tárolt: az eredménytáblát a GUI saját magából rajzolja.
- `issues`: lista `Issue(weight: erős/gyenge, field, heading_val, folder_val, param_val, result_val, note)`; `warnings`: parse-szintű figyelmeztetések.
- `ChapterResult` (nem emissziós fejezetek, 7. fejezet 15. pont): `number`, `title`, `anchor`, `verdict`, `items` (FAILED heading-ek konfigurációval/modulációval).
- `LoadReport`: betöltés összegzése: fájlonként mérések, `warnings`, `file_warnings`, `chapters`.

---

## 6. MODULOK (javasolt felosztás; igazíthatod, de legyen tiszta réteghatár)

```
emc_analyzer/
  __init__.py, __main__.py, version.py
  model.py            adatmodell (dataclass-ok)
  docx_parser.py      .docx -> Measurement-ek (zipfile + xml.etree), számozás, könyvjelzők, képek
  paramparse.py       cím / mappanév / táblázat paraméterek normalizálása (Original/MODn, Test config...)
  consistency.py      Adat-ellenőrzés (Issue-k)
  analysis.py         szűrés, sáv-érték, worst/best, rangsor, is_ambient
  tables.py           összegző táblázatok (Result Summary, Complete Test Results), HTML render
  export.py           saját .xlsx író (formázott), CSV
  raster.py           saját PNG-író + beágyazott bittérkép-betűkészlet (magyar ékezetekkel: áéíóöőúüű ÁÉÍÓÖŐÚÜŰ)
  imgconv.py          EMF/WMF/JPEG/BMP/TIFF -> PNG Windowson GDI+-szal (ctypes); más OS-en tartalék
  clipboard.py        Windows vágólap: HTML (CF_HTML) és kép (CF_DIB/PNG), ctypes
  bookmarks.py        hiányzó Word-könyvjelzők beszúrása másolatba
  loader.py           fájlok / mappa betöltése, load_each, folyamatjelzés
  widgets.py          DataGrid, TableCanvas, ImageViewer (tkinter)
  gui.py              főablak, fülek, szűrő-panel, állapotsor
  theme.py            színek, betűk
  splash.py           külön folyamatú indítóablak
tests/                unittest; szintetikus riportgenerátor (9. fejezet); GUI füsttest
tools/                make_zip.py, update_portable.py, make_downloader.py, make_assets.py
docs/SPEC.md          a specifikáció (te írod meg ebből a fájlból, a végére naprakészen)
README_HU.md          felhasználói útmutató
run.bat               indító
```

Réteg-szabály: a `docx_parser`, `paramparse`, `consistency`, `analysis`, `tables`, `export`, `raster` **nem importálhat tkintert** (így GUI nélkül is tesztelhetők). Csak a `gui`, `widgets`, `splash` használ tkintert.

---

## 7. FUNKCIÓK – TELJES LISTA (minden pont kötelező, hacsak nincs "opcionális" jelzés)

### 7.1 Beolvasás
Fájlok vagy mappa (rekurzívan `.docx`) kiválasztása; minden mérés struktúrált adatként (paraméterek, limit-sorok, kép). Folyamatjelző: fájlonként ÉS fájlon belül is halad (`parse_docx(progress=callback)`); a státuszsor %-ot is mutat. A betöltés háttérszálban fusson, hogy a GUI ne fagyjon (tkinterhez csak a főszálból nyúlj: `after()` és sor/queue).

### 7.2 Szűrők
- Szűrő minden paraméterre; **egy kattintással** be-/kikapcsolható érték; mellette **találatszám**; a **dátum legalul** a listában.
- **Külön, kiemelt (kék) teszt-választó doboz:** több teszt egyenként, vagy "All test".
- **Kaszkádos szűrők:** csak a már kiválasztott szűrők mellett előforduló értékek jelennek meg.
- A lista fölötti egérgörgetés a **listát** görgeti (ne a teljes panelt).
- A bal oldali szűrő-listák **magassága húzással állítható**.
- Paraméternevek: **HW config** (volt "Módosítás"; csak Original/MODn), **Test config** (kábel/mérési konfig: All_harness, BAT_A…), **RBW** (volt "Bandwidth"). **Limit-detektor** és **step size** NINCS a szűrők között.
- Az "Ambient (noise) mérések is" jelölőnégyzet (lásd 7.17).

### 7.3 Mérések fül
- Lista (kompakt oszlopok); lent a kiválasztott mérés **paraméter-táblázata**; mellette/alatta a riport **eredménytáblájának képe** (saját rajzolás a tárolt adatokból: PASS zöld, FAIL piros, a többi fekete); és a riportból kivett **grafikon** (csúszkás nagyítás + beírható % nagyítás).
- A listában "Ell." oszlop (Adat-ellenőrzés), opcionálisan a "Heading nr." oszlop (jelölőnégyzettel kapcsolható).
- Nézetben: "Heading: 3.4 cím" felirat, piros keret, ha a méréshez Issue tartozik.
- Kép-megjelenítés: PNG/GIF közvetlenül (tk.PhotoImage); EMF/WMF/JPEG/BMP/TIFF az `imgconv`-on át PNG-vé. Ha a konvertálás nem lehetséges (nem Windows), "A kép nem jeleníthető meg ezen a gépen" felirat, ne hiba.

### 7.4 Worst-case results / Best-case results
Két külön fül; **tetszőleges csoportosítás** (a felhasználó választ dimenziókat: pl. Teszt, HW config, DUT mode, Test config, Port, sáv…); soronként a legrosszabb (ill. legjobb) érték; **sorra kattintva az adott mérés** megjelenik (ugrás a Mérések fülre / előnézet).

### 7.5 Result Summary Table (teszt módszerenként)
Beállítható: **sorok** és **oszlopok** (több dimenzió, többszintű fejléc), **cella-típus**:
- **szöveg:** `PASS` / `FAILED` fejsor + előjeles `margin` / `deviation` sorok (szöveges cella formátum: `x.x dB <DET> margin|deviation [in <sáv>]`; hiányzó detektor: `No <DET> result`),
- **szám:** sávonként egy szám,
- **detektor-sorok:** `Detector` oszlop + AV/QP/PK sorok, előjeles számok.

**Minta-beállítások (presetek, a dimenzió-választó motor fölött):** Worst-case Summary (HW config × sáv), AN-stílus (mód+oldal × port), sáv+port × mód, sáv × mód, sáv × HW config, csak worst-case.

**Hivatkozás `[ref]`:** a cellák értéke után a mérés fejezetének sorszáma, kattintható belső hivatkozás (Word-könyvjelző). A `[ref]` alapból a deviation / margin sorok mellé kerül; a `PASS` / `FAILED` fejsor mellé külön választható (`head_refs`: egyik sem / csak FAILED / csak PASS / mindkettő). A Complete Test Results megjegyzéssorai is kapnak `[ref]`-et. **A hivatkozás csak abban a Word-riportban működik, amelyben a könyvjelzők benne vannak** (lásd 7.17).
**"PASS esetén csak PASS" opció (`passonly`):** PASS-nál csak a `PASS` felirat, margin nélkül.

**Kimenet:** másolás Wordbe (HTML vágólap), másolás képként, PNG mentés (saját író), Excel (formázott .xlsx).

### 7.6 Complete Test Results
Oszlopok: **fejezet | teszt | [csoport-oszlopok] | eredmény | megjegyzés.** Beállítások (`tables.CompleteOpts`, az alapértelmezés a korábbi/alap kimenettel egyezzen):
- csoportosítás tetszőleges dimenziókra a teszten felül;
- **megjegyzés-mód:** auto (hibás sávnál minden detektor, egyébként a legkisebb margin) / csak a legrosszabb / sávonként / sávonként és detektoronként / csak deviation / nincs;
- **formátum:** szöveg vagy előjeles szám (**riport-előjellel**, tehát itt a margin pozitív);
- `[ref]`, **Chapter oszlop**, frekvenciatartomány a leírásban, N (mérésszám), legrosszabb érték az eredmény alatt, félkövér legrosszabb, "PASS esetén nincs megjegyzés", jelzés adat-eltérésnél;
- **`only_fail`:** csak FAILED esetekhez megjegyzés (PASS mellé semmi margin-info, bármelyik megjegyzés-módnál);
- **`refs_fail_only`:** `[ref]` csak FAILED esetekhez.
- A **Chapter oszlop** csak a **főfejezet sorszáma** (a Word számozásából, pl. "3"; számozás híján a fejezet jele / címe), és hivatkozás: Ctrl+kattintás a főfejezet Word-könyvjelzőjére (`Measurement.chapter_anchor`) ugrik.

### 7.7 Rangsor fül
Kombinációk (a felhasználó által választott dimenziók szerint) rangsora: **legrosszabb sáv** / **sáv-átlag** (átlagos eltérés) / **FAIL sávok száma** szerint; **lefedettség-jelzéssel** (hány sávot/mérést fed le a kombináció a teljes halmazhoz képest, hogy hiányos kombináció ne tűnjön jónak).

### 7.8 Export
Excel (.xlsx) a fülekről (formázott); szűrt nyers adatok exportja (xlsx és csv). Az xlsx-et saját kóddal kell írni (zip + XML: `[Content_Types].xml`, `_rels`, `xl/workbook.xml`, `xl/worksheets/sheetN.xml`, `xl/styles.xml`, `sharedStrings` vagy inline string). Legyen benne: fejléc-stílus, szín, oszlopszélesség, félkövér, cellaszínek, és hogy az Excel hibátlanul megnyissa (a fájl érvényes OOXML legyen; ellenőrizd zip + XML jóformáltsággal és a szerkezet egyezésével egy minimális érvényes xlsx-szel).

### 7.9 Betöltött fájlok fül
Abszolút útvonal, **be/ki kapcsolás** (a kikapcsolt fájl mérései kimaradnak **mindenhonnan**), eltávolítás.

### 7.10 Listák (DataGrid: Worst/Best, Mérések, Rangsor)
Oszlopszélesség húzással (dupla kattintás = automatikus szélesség), **oszlopsorrend** fejléc-húzással, **sorok kézi áthúzása**, **sormagasság** a fejléc alsó szélével. A bal oldali szűrő-listák magassága húzással állítható. (Nice-to-have: a Summary táblák – `TableCanvas` – oszlopai is átméretezhetők, levágott cellaszövegnek tooltip.)

### 7.11 Képek
Lásd 7.3. `imgconv`: Windowson GDI+ (`gdiplus.dll`, ctypes), más OS-en nem tesztelhető → védd `sys.platform`-mal, és a hiba ne dobja el az alkalmazást.

### 7.12 Hibatűrés
Eltérő szerkezetű riport nem állítja le a feldolgozást: figyelmeztetés + folytatás. Sérült/nem olvasható fájl: `file_warnings`, a többi fájl betöltődik.

### 7.13 Adat-ellenőrzés (`consistency.py`)
A parser mérésenként hívja; eredmény: `Measurement.issues`, `params["Adat-ellenőrzés"]` = `OK` / `ELTÉRÉS` / `Figyelmeztetés`.
- **Frekvencia:** heading ↔ Folder name ↔ paramétertábla (**mértékegység-független**, MHz-re átszámolva).
- **RBW:** paramétertábla `Bandwidth` ↔ Folder name ↔ az eredménytábla fejléce (`9 kHz AV margin/deviation`).
- **Detektor:** heading `[QP]` ↔ Folder name (`QPAV`) ↔ az eredménytábla oszlopai (**halmaz-egyenlőség**; `CAVG` = `AV`).
- **Erős** súlyú: frekvencia, RBW, detektor, teszt (token a mappanévben), DUT mód, HW config család (Original / MODn / Tuned), port / polarizáció; **az eredmény–margin előjel eltérés** (pl. `PASS`, de a margin negatív) is erős Issue.
- **Gyenge** súlyú: Setup, Test config, HW, a heading további elemei, az eredménytábla sávja a mért tartományon kívül.
- **A heading a mérvadó** (a paraméterek onnan és a paramétertáblákból készülnek); az ellenőrzés **csak jelez**, és **csak ELTÉRÉST** (különböző értékek), hiányt nem (pl. ha a teszt neve nincs a mappanévben: nem hiba).
- **Megjelenés:** **Figyelmeztetések** fül (táblázat: súly, mező, heading / mappanév / paramétertábla / eredménytábla érték, megjegyzés, fájl, mérés, **Heading nr. + Heading szöveg** oszlop – ez az Excel-exportban is; lent az adott mérés), a Mérések lista "Ell." oszlopa, piros keret a mérés nézetben, fül-cím darabszámmal (pl. "Figyelmeztetések (12)"), szűrhető "Adat-ellenőrzés" paraméter.
- A parse-szintű warningok (`Measurement.warnings`, `LoadReport.warnings`) külön maradnak; fájl-szintű hibák: `LoadReport.file_warnings`.
- Az "eredménytábla" itt az a tábla, amelynek fejléce `Band/ Test No.` – ha a riportokban külön limit-/eszköz-táblázat is lenne RBW-vel, azt a parser vegye figyelembe, ha találja (opcionális).

### 7.14 Doksik frissítése (F5 / gomb)
A betöltött fájlok újraolvasása; a **ki/be állapot, a szűrők és a kijelölt mérés** megmarad (a kijelölést `_mkey` = (útvonal, folder, heading) köti át); **nem olvasható fájlnál a régi adat marad**. (Wordben előbb menteni kell – ezt írd ki a gomb tooltipjébe / README-be.)

### 7.15 Nem emissziós (immunitás) fejezetek – HEURISZTIKA (valódi minta nélkül)
A parser minden **Heading 1** fejezet szövegében és táblázatcelláiban **egyértelmű PASS / PASSED / FAIL / FAILED** közléseket keres (teljes cella / bekezdés, vagy "was/is passed/failed"). **Csak olyan** fejezet kerül be, amelynek **nincs** limit-táblázatos mérése, a címe tesztkódra (pl. `RI112`) vagy immunitás-kulcsszóra (BCI, ALSE, ESD, BCI, antenna immunity…) utal, és **nem összefoglaló**. Eredmény: minden PASS → PASS; akár egy FAILED → FAIL (`ChapterResult.verdict`). A Complete Test Results sorában: Chapter = a fejezet (hivatkozás), leírás = a fejezet címe + frekvenciasáv a heading-ekből, megjegyzés = minden FAILED heading **csak konfigurációja és modulációja**, "FAILED" felirat nélkül (CW / AM / PM; `tables.immunity_label`), mindegyik saját `[ref]`-fel. A szűrők aktív állapotában ezek a sorok **rejtve** vannak. Szintetikus teszt: `tests/test_immunity.py`. (A felhasználó szeretné kinyerni a nem-emissziós tesztekből — pl. BCI, antenna immunity/ALSE — a PASS/FAIL-t, az operating mode-ot és a frekvenciasávot; ha több információt tudsz megbízhatóan kinyerni a szövegből/táblázatokból, tedd meg, de heurisztikának jelöld.)

### 7.16 Hivatkozások, könyvjelzők
- A hivatkozás szövege a címsor sorszáma (`[7.1.15]`, `Measurement.heading_no`; szakaszoknál `SectionResult.number`), **csak a szám kattintható.**
- A cél a mérés **SAJÁT** címsora: `docx_parser._bookmark` (előny: `_Toc…`, majd `_Ref…`; `_Hlk`/`_GoBack` kihagyva). **Szülő-fejezetre visszaesés NINCS.**
- Ha a címsornak nincs könyvjelzője, a név `EMC_P<bekezdés sorszáma>` (`SYNTH_PREFIX`); ez Wordben csak akkor működik, ha a könyvjelző be van szúrva: **Fájl → Könyvjelzők beszúrása a riportba** (`bookmarks.add_bookmarks`; **másolat** készül `<név>_konyvjelzos.docx` néven, az eredeti NEM változik; ebbe a másolatba kell a táblázatot beilleszteni). Betöltés után a státuszsor jelzi, ha hiányzik könyvjelző.
- A könyvjelző-beszúrás: a `word/document.xml`-ben a címsor bekezdésébe `w:bookmarkStart`/`w:bookmarkEnd` (egyedi `w:id`, a név max. 40 karakter, betűvel kezdődik), a többi zip-részt változatlanul másold. Ellenőrizd, hogy az eredmény újra beolvasható és érvényes zip/XML.

### 7.17 Ambient (noise) mérések
`analysis.is_ambient`: DUT mód = "Ambient noise" **vagy** a címben ambient / noise. **Alapból KIMARADNAK minden elemzésből** (szűrők, summary, complete, rangsor). A szűrő-panel "Ambient (noise) mérések is" jelölőnégyzete bekapcsolja (`App.use_ambient`, `App.active_measurements`).

### 7.18 Vágólap
HTML-vágólap: **tömör HTML** (`tables.render_html`: közös CSS a `<head>`-ben, egyező szomszédos futások egy `<span>`-ban, a cellákban csak attribútumok); másolás közben **homokóra** + státusz; **1500 cella fölött figyelmeztetés** (a Word nagy, több ezer cellás, sok hivatkozásos táblázat beillesztésekor erősen terhelt; Win+Ctrl+Shift+B / a hardveres gyorsítás letiltása segíthet grafikus hibánál – ezt írd a README-be). Windows CF_HTML formátum (fejléc `Version/StartHTML/EndHTML/StartFragment/EndFragment`, UTF-8, bájt-offsetek pontosan), `RegisterClipboardFormatW("HTML Format")`. Kép vágólapra: `CF_DIB`.

### 7.19 Indítás (splash)
A `run.bat` azonnal ír a konzolra, külön folyamatban elindítja az indítóablakot (`python -m emc_analyzer.splash <flag>`: logó, név, verzió, "Loading…", első indításnál hosszabb-lehet üzenet), majd a főprogramot `--ready-flag <flag>` kapcsolóval; a főablak **elrejtve épül fel**, kész állapotban **előtérbe kerül** (`App.show_front`), létrehozza a flag-fájlt, amire az indítóablak bezárul, és a `run.bat` konzolja is megszűnik. **Indítási hiba esetén hibaablak** (és a konzol maradjon nyitva a hibával). A logót a `tools/make_assets.py` generálja `_logo.py`-ba (kis programozott logó, saját kód; nincs külső kép).

---

## 8. TÁBLÁZAT-KONVENCIÓK (színek, formázás)

- Fejléc: háttér `#00A0F5`, fehér félkövér szöveg.
- `deviation` (túllépés): `#FF0000` (a mérés-táblázatban a lista színével: FAIL `#E00000`).
- `PASS` / margin-szám: `#00B050` (a mérés-táblázatban `#00A046`).
- Hiányzó eredmény: `#898989`. `TBD`: `#E36C0A`.
- Szöveges cella: `x.x dB <DET> margin|deviation [in <sáv>]`; hiányzó detektor: `No <DET> result`.
- A "giga" kifejezés ne szerepeljen a kimenetekben.
- Számformátum: egy tizedes a megjelenítésben (`4.7 dB`), de a belső érték pontos marad; a tizedesjel a kimeneti szövegben pont.

---

## 9. TESZTELÉS (kötelező, végig)

### 9.1 Szintetikus riportgenerátor (valódi minta híján ez a teszt-alapod)
Írj `tests/make_sample_docx.py`-t (csak stdlib: `zipfile` + kézzel írt WordprocessingML), amely valósághű `.docx`-et állít elő, **anonim adatokkal**:
- `word/document.xml`, `word/styles.xml` (Heading 1–3 stílusok), `word/numbering.xml` (többszintű lista a Heading stílusokhoz → automatikus `3.10.1` számozás **nem szövegben**), `word/_rels/document.xml.rels`, `[Content_Types].xml`, `word/media/*.png` (a saját `raster.py` PNG-íróddal generált grafikon), egy mérésnél EMF-szerű (akár csak fejléces) kép is.
- Mérésblokkok a 4.1 hat példája szerint (AN / RE_BIC / CP; QP/PK/AV; több sáv; üres detektor-cellák; piros/zöld `w:color`), `Folder name:` sorokkal, két paramétertáblával, jelmagyarázattal, grafikonnal, eredménytáblával.
- **Szándékos hibák:** heading ↔ Folder name eltérés (frekvencia, mód, Original↔Tuned, detektor, RBW, port), elírások (`Origi`, `OriChk`, `VehiConn`, `PROEJCT`), szóközök a mappanévben, tizedesvessző, hiányzó könyvjelző (és olyan is, amelynek van `_Toc` könyvjelzője), Ambient noise mérés, egy `Heading 1` immunitás-fejezet (`RI112` jellegű cím + "PASSED"/"FAILED" cellák), egy nem értelmezhető/csonka mérésblokk (hibatűrés-teszt), egy összevont cellás tábla.
- Több fájl és egy almappa is (a mappa-betöltés teszteléséhez).
- Ha van valódi minta: azt is futtasd át (kimenet nem kerülhet commitba/dokumentációba).

### 9.2 Egységtesztek (`python -m unittest discover -s tests`)
Legalább: dev előjel-megfordítás; sáv-érték (legrosszabb az összes detektor és mérés közül); átlagos eltérés (3,5,6 jobb, mint 1,4,13); paramparse normalizálás; HW config / Test config szétválasztás ("HWA+RWA" HW marad); frekvencia-egység átszámolás; consistency minden szabály (erős/gyenge, `CAVG`=`AV`, hiány nem hiba); heading-számozás a `numbering.xml`-ből; könyvjelző-kiválasztás (`_Toc` > `_Ref`, nincs szülőre esés); `bookmarks.add_bookmarks` (másolat, eredeti érintetlen, újraolvasható); is_ambient; Complete opciók (`only_fail`, `refs_fail_only`, megjegyzés-módok, riport-előjeles formátum); Summary presetek és `passonly`, `head_refs`; xlsx-író (újraolvasható zip + XML jóformáltság + cellaértékek ellenőrzése saját olvasóval); PNG-író (PNG fejléc + CRC + visszaolvasás); CF_HTML offsetek (egységteszt, platformfüggetlenül az építő függvényre); immunitás-heurisztika; hibatűrés (csonka mérés → warning, a többi feldolgozódik); frissítés (kijelölés átkötése).

### 9.3 GUI füsttest
`tests/gui_smoke.py <docx>`: ha van kijelző (Windows, vagy Linuxon `xvfb-run`), hozd létre a főablakot, töltsd be a mintát, járd végig programozottan a füleket, szűrést, summary-generálást, complete-generálást, rangsort, frissítést, exportot, majd `destroy()`; **időkorláttal**, hogy ne ragadjon be. Ha nincs tkinter vagy kijelző: a logikát a GUI-mentes tesztek fedik, és ezt jegyezd a `FINAL_REPORT.md`-be.

### 9.4 Kompatibilitás
`python -m py_compile` minden `.py`-ra; ha van `python3.8` (vagy régebbi) értelmező, futtasd rajta a teszteket is; ha nincs, a 3.8-szintaxist kézzel/`ast` alapú egyszerű ellenőrzéssel (tiltott konstrukciók keresése) biztosítsd. Soha ne használj olyat, amihez csomag kell.

### 9.5 Teljesítmény
Szintetikusan generálj egy nagy riportot (~200–500 mérés, ~30–60 MB-nyi képpel) és mérd: a betöltés ne legyen tűrhetetlenül lassú (cél: pár másodperc / 100 mérés), a szűrés/újraszámolás ne akassza a GUI-t (pl. gyorsítótár, `sqlite3` csak ha kell).

---

## 10. FÁZISOK ÉS ELFOGADÁSI KRITÉRIUMOK

Dolgozz ebben a sorrendben. Egy fázis akkor kész, ha a kritériuma teljesül, a tesztek zöldek, `STATE.md` frissítve, `git commit` megvan.

- **F0 – Előkészítés:** jogosultságok, környezet, állapotfájlok, repo-váz, `docs/SPEC.md` kezdeti változata (e fájl alapján).
- **F1 – Mag (GUI nélkül):** `model`, `docx_parser` (címsor-felismerés, számozás, paramétertáblák, eredménytábla, `Folder name`, kép, könyvjelző), `paramparse`, `loader`; szintetikus generátor; parser-tesztek. **Kritérium:** a szintetikus riportból mind a hat példa-típus helyesen, a mi előjelünkkel olvasódik be; hibatűrés-teszt zöld.
- **F2 – Elemzés:** `analysis` (szűrés, sáv-érték, worst/best, átlagos eltérés, rangsor, ambient), `consistency`. **Kritérium:** minden definíció- és adat-ellenőrzési teszt zöld.
- **F3 – Táblázatok és export:** `tables` (Result Summary + presetek, Complete + összes opció, HTML render), `export` (xlsx, csv), `raster` (PNG + betűkészlet). **Kritérium:** a kimenetek tesztelt, érvényes fájlok; a Summary/Complete opciók tesztjei zöldek.
- **F4 – GUI alap:** főablak, betöltés (fájl/mappa, folyamatjelző, háttérszál), szűrő-panel (kaszkád, kék teszt-doboz, találatszám, dátum legalul, ambient jelölőnégyzet), Mérések fül (lista, paraméter-tábla, eredménytábla-kép, grafikon nagyítással), Betöltött fájlok fül, frissítés (F5). **Kritérium:** GUI füsttest zöld (ahol futtatható).
- **F5 – GUI haladó:** Worst/Best fülek (csoportosítás, sorra kattintás), Summary Table szerkesztő (dimenzió-választó, cella-típus, presetek, `[ref]`/`passonly`/`head_refs`), Complete Test Results szerkesztő (`CompleteOpts` minden opciója), Rangsor, Figyelmeztetések fül, DataGrid funkciók (átméretezés, átrendezés, sormagasság), export-gombok.
- **F6 – Windows-integráció:** `clipboard` (CF_HTML + kép), `imgconv` (GDI+), `bookmarks` + a GUI "Könyvjelzők beszúrása" menü, `splash` + `run.bat`. **Kritérium:** importálható és hibamentes minden OS-en; a Windows-specifikus kód `sys.platform` mögött; ahol nem tesztelhető, jelölve a `FINAL_REPORT.md`-ben.
- **F7 – Immunitás-heurisztika és nem emissziós adatok** (7.15).
- **F8 – Átadás:** `tools/make_zip.py` → `dist/emc_analyzer.zip` (+ `kicsomagol.txt`); `run.bat`; `README_HU.md`; `docs/SPEC.md` végleges; `CHANGELOG.md`. Opcionális, ha van idő: `tools/make_portable.py` (hordozható Python 3.12 + app), `tools/make_downloader.py` → `dist/letolto.py` (a hordozható Python letöltése a GitHub `astral-sh/python-build-standalone` 20241206 kiadásából `urllib`-lel, rendszerproxyval; kézi tartalék: `python.tar.gz` a szkript mellé; **a generált downloader forrása csak ASCII lehet**, `text.encode("ascii")`-vel ellenőrizd; hibánál írja ki a kivétel típusát, a proxyt és egy tippet), `tools/update_portable.py`.
- **F9 – Keményítő kör (13. fejezet).**

---

## 11. UI KÖVETELMÉNYEK

- Ablak: ésszerű alapméret (pl. 1400×850), átméretezhető; bal oldalt szűrő-panel (görgethető, a listák magassága húzható), jobbra fülek: **Mérések | Worst-case results | Best-case results | Result Summary Table | Complete Test Results | Rangsor | Figyelmeztetések (N) | Betöltött fájlok**.
- Felső sáv: Fájlok megnyitása, Mappa megnyitása, Doksik frissítése (F5), Könyvjelzők beszúrása, Export.
- Állapotsor: betöltés %, mérésszám, hiányzó könyvjelző jelzés, műveleti visszajelzés.
- Hibaüzenetek **magyarul**, érthetően (mit történt, mit tegyen a felhasználó); váratlan kivétel: hibaablak a részletekkel + naplófájl (`emc_analyzer.log` a program mellett).
- A "Kiválasztott fül" kék kiemeléssel látszik.
- Magyar ékezetek mindenhol működjenek (UTF-8 mindenütt, a Windows konzol miatt `run.bat`-ban `chcp 65001`).
- Egyértelmű tooltipek a kevésbé triviális opciókhoz (`passonly`, `head_refs`, `only_fail`, `refs_fail_only`).

---

## 12. NYITOTT KÉRDÉSEK – HOGYAN DÖNTS (ne kérdezz, ezt alkalmazd)

- **PDF bemenet:** kimarad (standard könyvtárral nem megoldható megbízhatóan; minta sincs). Írd le a README-ben "Később: PDF". A kód legyen úgy felépítve, hogy a `loader` fájl-kiterjesztés alapján választ parsert, így PDF később hozzáadható.
- **Python verzió a munkahelyen ismeretlen:** 3.8+ szintaxis, a README-ben a minimum 3.8.
- **Heading és Folder name eltér** (pl. Original vs Tuned): a **heading** számít; az Adat-ellenőrzés erős figyelmeztetést ad.
- **Nem emissziós tesztek:** heurisztika (7.15), nem biztos; jelöld "heurisztikus" néven.
- **Ha nem tudod, melyik döntés a jobb:** a felhasználó adatait védő, kevésbé romboló opciót válaszd (pl. másolatot készíts, ne írd felül az eredeti riportot), és a döntést jegyezd a `DECISIONS.md`-be.

---

## 13. BEFEJEZÉSI ELLENŐRZŐLISTA ÉS "KEMÉNYÍTŐ KÖR"

Csak akkor állj meg, ha **mind** igaz:

1. Minden fázis (F0–F8) kész; a 7. fejezet minden pontja megvalósítva (vagy a `FINAL_REPORT.md`-ben indokoltan kimaradt).
2. `python -m unittest discover -s tests` **zöld**, és a tesztszám jelentős (minden 9.2-beli terület lefedve).
3. `python -m py_compile` minden fájlra hibátlan; 3.8-kompatibilitás ellenőrizve.
4. A GUI füsttest lefutott, ahol a környezet engedte; ahol nem, a logikai rétegek tesztjei zöldek, és ez dokumentált.
5. Egyetlen külső csomag sincs importálva (ellenőrizd: `grep`/szkript az `import` sorokon, összevetve a stdlib listával).
6. `dist/emc_analyzer.zip` elkészül, kicsomagolás után a `run.bat` (Windowson) / `python -m emc_analyzer` elindul; a zip nem tartalmaz bizalmas adatot, `__pycache__`-t, tesztmintát valós ügyfél-adattal.
7. `README_HU.md` (telepítés/indítás, minden funkció használata, korlátok, hibaelhárítás: Word-könyvjelzők, nagy táblázat beillesztése, EMF-képek), `docs/SPEC.md` (naprakész), `CHANGELOG.md` kész.
8. Nincs `TODO`/`FIXME`/üres függvény a kész funkciókban (`grep`).
9. A `BLOCKERS.md` minden tétele vagy megoldva, vagy a `FINAL_REPORT.md`-ben szerepel.

**Keményítő kör (ha az 1–9 már teljesül, még csinálj végig):**
- Hibás/furcsa bemenetek: üres fájl, nem-docx fájl `.docx` kiterjesztéssel, jelszavas/sérült zip, nagyon hosszú cím, üres eredménytábla, csak egy detektor, minden érték üres, tizedesvessző, negatív nulla, rendkívül sok mérés.
- GUI-szélső esetek: nulla betöltött mérés mellett minden fül, mindent kiszűrő szűrő, F5 betöltés közben, nagyon keskeny ablak.
- Ismételt kód-átnézés: duplikált logika összevonása, felesleges kód törlése, magyar szövegek helyesírása, következetes elnevezések.
- Teljesítmény-mérés újra; a leglassabb lépés optimalizálása, ha szükséges.
- Utolsó teljes tesztfutás, utolsó `git commit`, `FINAL_REPORT.md`.

### FINAL_REPORT.md (reggelre, a gyökérben) tartalma
1. Mi készült el (funkciók listája a 7. fejezet szerint, állapottal: kész / részleges / kimaradt).
2. Hogyan kell elindítani (3 sor).
3. Teszteredmények (hány teszt, mind zöld-e; mi nem futott le és miért).
4. **Windowson kézzel tesztelendő** lista (vágólap Wordbe, `[ref]` linkek Wordben, EMF/WMF kép, splash, hordozható csomag, céges hálózat).
5. Ismert hibák és korlátok; döntések (`DECISIONS.md` összefoglalva).
6. Javasolt következő lépések (pl. PDF bemenet, valódi immunitás-minta alapján a heurisztika finomítása).

---

## 14. KEZDÉS

Most hajtsd végre: 1. fejezet (jogosultságok + környezet + állapotfájlok) → F0 → F1 → … → F9. **Ne kérdezz. Ne állj meg a 13. fejezet teljesüléséig.** Az első lépések után a felhasználó már nincs jelen; reggel a `FINAL_REPORT.md`-t fogja elolvasni, és a `dist/emc_analyzer.zip`-et kipróbálni.
