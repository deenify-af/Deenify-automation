# Quran Hinglish audit tools

These scripts rebuild `data/quran/quran_maududi.json` → `roman_urdu` and run the full checks (see `data/quran/HINGLISH_VERIFICATION.md`). They were run outside CI. Inputs are the repaired Urdu and the original quran.com Roman Urdu (git history before the rebuild).

1. `fixurdu.py`, `fixurdu2.py`: repair broken Urdu words (spacing only). The fixes were also hand-reviewed and logged in `urdu_text_corrections.json`.
2. `align.py`: align every Urdu word to quran.com's Roman words, letter skeleton by letter skeleton.
3. `dictbuild2.py` + `manual_dict.py`: one spelling per Urdu word (quran.com where it matches, hand-written otherwise).
4. `gen.py`: build the Hinglish word for word, resolving context words (is/us, mein/main…).
5. `verify.py`: run the 12 checks.

After any change to the Quran text, re-run steps 2–5, update `data/quran/VERIFIED_SHA256`, and commit the new report.
