# Döntések (DECISIONS)

- **D001 – Csak stdlib.** A program kizárólag a Python standard könyvtárára épül (nincs pip, nincs külső csomag); a .docx olvasás, .xlsx írás, PNG írás saját kód.
- **D002 – Python 3.8+.** Nincs `match`, nincs PEP 604 (`X | Y`) futásidejű típus, nincs `list[int]` futásidejű generikus; `from __future__ import annotations` használható. A 3.8-at AST-alapú tiltásvizsgálat ellenőrzi.
- **D003 – Előjel.** A belső `dev` = mért − limit (pozitív = FAIL). A riportban látott margin-előjelet a parser megfordítja. A Complete Test Results numerikus formátuma kifejezetten riport-előjellel ír (margin pozitív).
- **D004 – Heading a mérvadó.** A paraméterek a headingből és a paramétertáblákból készülnek; a Folder name csak ellenőrzési forrás.
- **D005 – PDF kimarad.** Standard könyvtárral nem megbízható; a loader kiterjesztés-alapú, így később bővíthető.
- **D006 – Ismeretlen bekezdés-szám.** A `EMC_P<n>` könyvjelzőnévl a `w:body` közvetlen gyerekeinek bejárásakor a `w:p` bekezdések 1-alapú sorszámát használja (minden bekezdés, a táblázatokon belüliek nélkül).
- **D007 – Szín- és betűkészlet.** A PNG-író 5×7-es saját bittérkép-betűkészletet használ; a magyar ékezetes betűket saját glyph + ékezetpont/pontok jelöli. A szöveg tördelése szóhatáron történik.
- **D008 – Summary cella-modell.** A táblázatcellák sorai (`lines`) külön színt/hivatkozást hordozhatnak; a HTML/PNG/XLSX render ezt közösen használja.
- **D009 – Ambient.** `DUT mode == "Ambient noise"` vagy a headingben `ambient`/`noise` szó → ambient; alapból kimarad minden elemzésből.
- **D010 – Könyvjelzők.** Hiányzó könyvjelzőnél a parser `EMC_P<n>` nevet ad; a beszúrás másolatot készít (`*_konyvjelzos.docx`), az eredetit nem módosítja.
- **D011 – GUI felosztás.** A GUI több modulra bontva (gui, filterpanel, tab_*), hogy egy fájl se legyen 500 sor fölött.
- **D012 – Betöltés.** A betöltés háttérszálban fut, a tkinter csak a főszálból (`after` + queue) frissül.
- **D013 – Dátum.** A Folder name eleji `yymmdd_HHMM` formátumból; 2000-es évekre értelmezve (pl. 260728 → 2026-07-28).
- **D014 – Ismeretlen táblázat.** Minden paramétertábla fejléc→érték párokká alakul; ismeretlen fejléc is bekerül `params`-ba a nyers néven.
- **D015 – Hibakezelés.** Egy mérés parse-hibája warning + tovább; fájlszintű hiba `file_warnings`, a többi fájl betöltődik.
- **D016 – Modul-bontás.** A nagy modulok szétválasztva: `docx_tables.py` (táblák/blokkok), `docx_immunity.py` (immunitás), `configparse.py` (HW/Test config), `immunitytext.py` (immunitás-szöveg), `table_model.py` (cella/tábla/HTML), `tableview.py` (Canvas), `imageview.py`, `filterpanel.py`, `tab_*.py`.
- **D017 – Táblázatcella.** A cella több színes/hivatkozott sort hordoz; a HTML/PNG/XLSX render ugyanazt a modellt használja. A `[ref]` szövegben a szögletes zárójel nem kattintható, csak a szám.
- **D018 – GDI+ konvertálás.** A GDI+ temp fájlokon keresztül dolgozik (bemenet + PNG kimenet), így nem kell IStream-vtable-t kezelni; a temp fájlok minden ágon törlődnek.
- **D019 – Letöltő.** A `dist/letolto.py` forrása csak ASCII; a python-build-standalone 20241206-os, Windows x86_64-es `install_only` archívumát tölti. Kézi `python.tar.gz` tartalék támogatott.
- **D020 – GUI állapot.** A betöltés háttérszálon fut; a szűrő/ambient/F5 állapot megmarad. Az üres riport minden fület kezel.
- **D021 – Fejezet-hozzárendelés.** Az immunitás fejezetek `ChapterResult.file_path` mezőt kapnak, hogy a kikapcsolt fájl fejezetei is kimaradjanak.

