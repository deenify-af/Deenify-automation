# Hinglish tarjuma: how it was made and checked

## Why it was rebuilt

The original Hinglish came from quran.com's Roman Urdu version of Maududi's translation. Checked against the Urdu that the voice reads, it had real problems:

- **English inside the Hinglish** in about 2,270 ayat: glosses such as "(Lo! We sent upon them one Shout…)" in 54:31, and "(cattle devoted to idols)" in 5:103.
- **A negation dropped.** 5:103 read "Allah ne koi Bahirah muqarrar kiya hai", the opposite of the Urdu "نہ کوئی بحیرہ مقرر کیا".
- **Text cut off.** 40:22 stopped mid-sentence.
- **Notes added or missing.** Some notes were added that aren't in Maududi's Urdu (1:7), and some of Maududi's own notes were dropped (2:4 "(یعنی قرآن)", 2:91, 2:128).
- **Extra words glued onto spellings,** e.g. "bail cow", "salihon neik", "na sharqi" (this one added a negation).

## How it was rebuilt

The Hinglish is now a **word-for-word Roman version of Maududi's Urdu**: one Hinglish word for every Urdu word, in the same order, with nothing added and nothing left out. That means the screen always shows exactly what the Urdu voice says.

- **Spellings** were taken from quran.com wherever its word matched the Urdu word letter for letter. That covers 99.7% of the text, and each word has one spelling throughout.
- **About 450 rare words** were spelled by hand.
- **Words that read differently by context** (اس is/us, ان in/un, میں mein/main, کیا kya/kiya, تو to/tu, جن jin/jinn, طور taur/Toor, کہیں/گھر kahin ghir, قسم qasam/qism, بھلا bhala/bhula…) follow quran.com's reading in that ayah. Where quran.com had none, a grammar rule decides, and every one of those 359 cases was read by hand.

## Urdu source repairs

The Tanzil Urdu text had digitisation errors that would also make the voice stumble:

- about 300 broken words (e.g. "او ر" for "اور", "کتا ب" for "کتاب"),
- 6 one-letter typos (e.g. 61:8 "پوا" for "پورا"),
- the end of 23:14 misplaced into 23:15, which put 23:14–16 out of step with the Arabic (quran.com has it correctly).

Every repair is listed in `urdu_text_corrections.json`. No wording was changed.

## Checks: all pass on all 6,236 ayat (204,281 words)

| # | Check |
|---|---|
| 1 | Every ayah has Hinglish |
| 2 | Exactly one Hinglish word per Urdu word |
| 3 | Each word's consonants match its Urdu word |
| 4 | Each word starts and ends with a vowel where the Urdu does (catches "jhutl ge" for "jhutlao ge") |
| 5 | Every negation (نہ / نہیں / مت / نا-) kept, none added |
| 6 | Prophets' and places' names spelled one way and capitalised |
| 7 | Numbers identical |
| 8 | No English words |
| 9 | Same Urdu word, same spelling everywhere (except context words) |
| 10 | Brackets match the Urdu |
| 11 | No extra words hidden inside multi-word spellings |
| 12 | Independent cross-check: 99.2% median letter agreement with quran.com's Hinglish. The ayat that differ most are where quran.com was faulty (40:22, 5:103, 54:31…). |

On top of the checks, the following were read by hand:

- a random sample of 30 ayat,
- the 15 ayat that differ most from quran.com,
- every context-dependent word without a quran.com reading,
- all 776 multi-word spellings.

The full report is in `hinglish_verification_report.json`. The scripts that rebuild and check it are in `tools/quran_text_audit/`.

Every build runs `scripts/verify_quran_text.py`. It stops if the text is changed without being re-checked (via the `VERIFIED_SHA256` checksum), or if a negation, number or bracket goes missing.

## Spelling style and limits

- The spelling is everyday Hinglish in quran.com's style ("Rubb", "hain", "rahey", "ke").
- Urdu doesn't write the izafat, so "deen-e-haqq" appears only where quran.com marked it.
- **This is a transliteration of Maududi's Urdu, not a new translation, and it has not been checked by a scholar.** Before public use, an Urdu-reading person should spot-check a few surahs against the Urdu.
