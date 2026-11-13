# Quran ayat series: text sources

`quran_maududi.json` has all 114 surahs and 6,236 ayat (Hafs, Kufan count). The Arabic and the meaning of the translation are exactly as published. The only changes to the Urdu are repairs to digitisation errors in the source (broken words, a few one-letter typos, one ayah boundary), listed one by one in `urdu_text_corrections.json`. Nothing is machine-translated.

| Field | What it is | Source |
|---|---|---|
| `arabic` | Uthmani Hafs text, Madinah Mushaf encoding | The Noble Qur'an Encyclopedia (quranenc.com), via the `quran-json` v3.1.2 package by Risan Bagja Pradana (CC-BY-SA 4.0) |
| `urdu` | Urdu translation by Sayyid Abul A'la Maududi (Tafheem-ul-Quran) | tanzil.net/trans/ur.maududi, via `quran-json` v3.1.2 |
| `roman_urdu` | Hinglish: a word-for-word Roman version of the `urdu` text above, so the screen shows exactly what the Urdu voice reads | Rebuilt in this repo (see `HINGLISH_VERIFICATION.md`). Spellings come from quran.com's Roman Urdu Maududi (via github.com/druvx13/quran-data) wherever they match the Urdu word, plus about 450 rare words spelled by hand |
| `name`, `meaning` | Surah transliterated name and English meaning | `quran-json` v3.1.2 |

Recitation audio is downloaded at build time (Mishary Rashid Alafasy, everyayah.com, with quran.com's audio CDN as a fallback). It is never stored in the repo.

The Arabic is drawn with the KFGQPC Uthmanic Hafs font (King Fahd Glorious Quran Printing Complex). It is loaded at build time from the `quran-text` Python package and is not committed here, because its licence does not allow redistribution.

Tanzil translations may be shared with attribution and without changes. Check the translator's terms before monetising.
