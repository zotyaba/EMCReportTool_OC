# CHANGELOG

## 1.0.0 – 2026-12-07

### Új

- Word `.docx` EMC riportok saját (zip + XML) feldolgozása: címsorok,
  automatikus számozás, könyvjelzők, Folder name, paramétertáblák,
  jelmagyarázat, grafikon, eredménytábla.
- Paraméter-normalizálás (Original/MODn/Tuned, Test config, RBW, frekvencia,
  detektorok, dátum).
- Adat-ellenőrzés (erős/gyenge eltérések, előjel-ellenőrzés).
- Szűrés kaszkádos értéklistákkal, találatszámmal, ambient kapcsolóval.
- Sáv-érték, átlagos eltérés, worst/best, rangsor lefedettséggel.
- Result Summary Table (dimenziók, presetek, cella-típusok, `[ref]`,
  `passonly`, `head_refs`).
- Complete Test Results (megjegyzés-módok, riport-előjel, `only_fail`,
  `refs_fail_only`, Chapter oszlop, immunitás sorok).
- Saját PNG-író 5×7-es bittérkép-betűkészlettel, magyar ékezetekkel.
- Saját XLSX-író (OOXML, stílusok, egyesített cellák) és CSV export.
- Windows vágólap: CF_HTML és CF_DIB; GDI+ EMF/WMF/JPEG/BMP/TIFF -> PNG.
- Könyvjelző-beszúrás másolatba (`*_konyvjelzos.docx`).
- Splash indítóablak és `run.bat`.
- Immunitás-heurisztika (PASS/FAILED, konfiguráció, moduláció).
- Szintetikus, anonim mintagenerátor és átfogó tesztcsomag.
- Hordozható Python letöltő (ASCII forrás) és portable segédeszközök.
