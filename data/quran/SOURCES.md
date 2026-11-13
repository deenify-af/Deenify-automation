# Quran ayat series: text sources

`quran_maududi.json` has all 114 surahs and 6,236 ayat (Hafs, Kufan count). The text is stored exactly as published and is never edited or machine-translated.

| Field | What it is | Source |
|---|---|---|
| `arabic` | Uthmani Hafs text, Madinah Mushaf encoding | The Noble Qur'an Encyclopedia (quranenc.com), via the `quran-json` v3.1.2 package by Risan Bagja Pradana (CC-BY-SA 4.0) |
| `urdu` | Urdu translation by Sayyid Abul A'la Maududi (Tafheem-ul-Quran) | tanzil.net/trans/ur.maududi, via `quran-json` v3.1.2 |
| `roman_urdu` | Roman Urdu (Hinglish) version of the same Maududi translation | As published on quran.com, taken from github.com/druvx13/quran-data (`data/ur.romanmaududi.txt`) |
| `name`, `meaning` | Surah transliterated name and English meaning | `quran-json` v3.1.2 |

Recitation audio is downloaded at build time (Mishary Rashid Alafasy, everyayah.com, with quran.com's audio CDN as a fallback). It is never stored in the repo.

The Arabic is drawn with the KFGQPC Uthmanic Hafs font (King Fahd Glorious Quran Printing Complex). It is loaded at build time from the `quran-text` Python package and is not committed here, because its licence does not allow redistribution.

Tanzil translations may be shared with attribution and without changes. Check the translator's terms before monetising.
