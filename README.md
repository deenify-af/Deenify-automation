# DEENIFY

**Every Hadith. A Timeless Reminder.**

Fully automatic YouTube Shorts from Sahih al-Bukhari, three a day at **06:00, 12:00 and 18:00 India time**, running in GitHub Actions (no laptop, no paid services).

## How it works

1. **Strict order.** Hadith are posted 1, 2, 3, … `data/publish_state.json` stores the next position and only moves forward after YouTube confirms an upload. A missed or failed run never skips a Hadith, and a re-run never repeats one.
2. **Story episodes.** Long Hadith are split into episodes ("Hissa 2 / 8") at full stops, without changing a single word, and posted back to back with a "next episode" hook.
3. **Wording.**
   - Owner-approved wording in `data/approved_translations.json` is always used when present (Hadith 1 is there).
   - Otherwise the episode is translated automatically on the runner (Helsinki-NLP models, no account/token), then **quality-checked**: back-translation to English, "Allah" and the Prophet ﷺ kept, numbers kept, no garbled or looping output.
   - **Passed:** posted publicly, labelled on screen and in the description as AI translation, not scholar-verified.
   - **Failed:** uploaded as **Private**, listed under `needs_review` in `data/publish_state.json`, and the queue moves on.
4. **Hinglish subtitles** are made locally by `scripts/hinglish.py` (natural spellings such as "karta hai", "Rasool", "niyyat").

## Workflows

| Workflow | When | Uploads? |
|---|---|---|
| DEENIFY Daily Shorts | 3× daily schedule, or by hand | Scheduled: public. By hand: choose none / private / unlisted / public. |
| DEENIFY Test Build (no upload) | Every pull request, or by hand | Never. Builds complete Shorts you can download from the run's artifacts. |

## Correcting wording or reviewing held episodes

Add or edit an entry in `data/approved_translations.json` (key = content id, e.g. `bukhari-2-ep1of2`) with `hindi_devanagari`, `roman_hinglish_text` and `"approved": true`. Approved wording always wins over automatic translation.

## One-time setup

GitHub Actions secret `DEENIFY_YOUTUBE_TOKEN_JSON` = the full Google OAuth `token.json` (with refresh token, `youtube.upload` scope). Never commit or paste it in chat.

## Religious-content disclosure

Automatic translations are machine-generated from the workbook's English text and checked only by software. They are not scholar-verified and are labelled as such. Arabic text and source references are never altered.
