# DEENIFY translation guide

Every episode needs two texts: `hindi_devanagari` (spoken by the Piper voice) and `roman_hinglish_text` (on-screen captions). Both are translations of the episode's exact English text from the workbook.

## Non-negotiable

- **Translate exactly what the English says.** Don't add, summarise, explain, merge or drop anything. Brackets in the English stay as brackets.
- **Never add Quran verses, stories, names or details** that aren't in the English.
- Keep every person's name, place name and number. Keep Quran references, written like `(Surah Alaq, 96:1-3)`.
- **Allah** stays "अल्लाह" / "Allah".
- Every **ﷺ** becomes "(सल्लल्लाहु अलैहि वसल्लम)" / "(Sallallahu Alaihi Wasallam)".
- If an English passage is unclear, translate it literally. Don't guess at a meaning.

## Narrator line (first episode of each Hadith only)

Start with the narrator from the workbook's Narrator column:

- "Narrated 'Aisha:" becomes "हज़रत आयशा (रज़ियल्लाहु अन्हा) से रिवायत है कि …" / "Hazrat Aisha (radiyallahu anha) se riwayat hai ki …"
- Use **anhu** for a man, **anha** for a woman, and **anhuma** for Ibn Abbas, Ibn Umar and Abdullah bin Amr (father and son both Companions).
- For a later narrator (Tabi'i, e.g. Said bin Jubair), write "… से रिवायत है" with no honorific.

Later episodes continue the text directly, with no narrator line.

## Style

- Write natural, warm Hindustani with familiar Urdu Islamic words: wahi, farishta, ibaadat, Imaan, namaz, roza, zakat, Hajj, hijrat, niyyat, Rasool, Nabi, Jannat, Dua, sadqa, deen.
- **Allah's Messenger (ﷺ)** becomes "अल्लाह के रसूल (सल्लल्लाहु अलैहि वसल्लम)".
- **The Prophet (ﷺ)** becomes "नबी (सल्लल्लाहु अलैहि वसल्लम)".
- **Said** (by the Prophet) becomes "फ़रमाया" / "farmaya".
- **Hindi:** use nukta where natural (ज़, फ़, ख़, ग़, क़).
- **Roman:** use everyday spelling, like `Allah ke Rasool (Sallallahu Alaihi Wasallam) ne farmaya`, `ki`, `hai`, `nahin`, `mein`, `woh`, `yeh`, `aap`. Avoid academic transliteration.
- Keep the Hindi and Roman sentence for sentence, so the captions line up with the voice.

## Process (scheduled task or by hand)

1. `python scripts/translation_batch.py stock`
2. `python scripts/translation_batch.py next 40 > todo.json`
3. Write `done.json` as `{content_id: {"hindi_devanagari": "...", "roman_hinglish_text": "..."}}`.
4. `python scripts/translation_batch.py add done.json`
5. `python scripts/validate_translations.py`. It must report 0 errors.
6. Commit only the new `data/translations/bukhari-batch-NNN.json`.
