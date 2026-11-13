# DEENIFY

**Every Hadith. A Timeless Reminder.**

Fully automatic cinematic YouTube Shorts and Instagram Reels, four a day, every 6 hours, running in GitHub Actions (no laptop, no paid services):

| India time | Series |
|---|---|
| 00:00 and 12:00 | Sahih al-Bukhari Hadith (2 a day) |
| 06:00 and 18:00 | Quran, ayat ba ayat (2 a day) |

## How it works

1. **Strict order.** Hadith are posted 1, 2, 3, … `data/publish_state.json` stores the next position and only moves forward after YouTube confirms a public upload. A missed or failed run never skips a Hadith; a re-run never repeats one.
2. **Story episodes.** Long Hadith are split into episodes ("Hissa 2 / 8") at full stops, without changing a word, with a spoken "next episode" hook. Hadith 7 (Heraclius) is a 23-part story.
3. **Wording comes only from the repository:**
   - `data/approved_translations.json` holds owner-approved wording (Hadith 1). It always wins.
   - `data/translations/*.json` holds AI translations (Claude), checked by `scripts/validate_translations.py`. They are labelled on screen ("AI anuvaad · scholar-verified nahi") and in the description.
   - Nothing is translated on the fly. If the next episode has no stored wording, the run stops with an alert instead of posting. A warning appears when fewer than ~20 days of translations remain.
4. **Cinematic video, all drawn in code:**
   - The scene is a sky with stars and a crescent, a drifting mosque skyline, swaying lanterns, gold dust and a faint geometric pattern.
   - Each Hadith has its own colour theme.
   - Captions follow the narration word by word (Luckiest Guy, white with dark outline, spoken word in gold).
   - The narration is the free local Piper `hi_IN-rohan-medium` voice.

## Quran ayat series

1. **Strict mushaf order**, 1:1 to 114:6. Progress is kept in `data/quran_state.json` and moves forward only after a confirmed public upload.
2. **One ayah per Short.** About 11 very long ayat (e.g. 2:282) get two parts: part 1 is the recitation and part 2 is the meaning. The text is never cut.
3. **Audio:** the full ayah recited by Mishary Rashid Alafasy, then the Urdu meaning read by a free neural Urdu voice (`ur-PK-AsadNeural`, through edge-tts).
4. **On screen:** the Arabic in the Madinah Mushaf font (KFGQPC, loaded from the `quran-text` package), then word-by-word Hinglish (Roman Urdu) captions.
5. **Wording:** the published Maududi translation (Urdu + Roman Urdu) from `data/quran/quran_maududi.json`. There is no AI translation. Sources are in `data/quran/SOURCES.md`.

## Workflows

| Workflow | When | Uploads? |
|---|---|---|
| DEENIFY Daily Shorts | Every 6 hours, or by hand | Scheduled: public. By hand: choose the series (hadith / quran) and none / private / unlisted / public. |
| DEENIFY Test Build (no upload) | Every pull request, or by hand (e.g. `quran:2:255`, `hadith:3:1`) | Never. Download the built Shorts from the run's artifacts. |

## Keeping it running for years

- **Translations:** a weekly scheduled Claude task (Mondays) tops `data/translations/` up to about 30 days of stock and validates it, with no reminders needed. Hadith now post 2 a day, so the same stock lasts twice as long. The Quran series needs no translation work.
- **YouTube API limit:** each upload uses 1,600 of the default 10,000 daily quota units, so about 6 uploads a day is the ceiling. Four a day stays safely below it.
- **YouTube login:** the Google Cloud OAuth app must be **In production** (not *Testing*), or Google expires the upload permission after 7 days.
- **Actions minutes:** each run takes a few minutes, well inside the free 2,000 minutes per month for private repos.
- **Versions:** Python packages are pinned in `requirements.txt`, and the voice model is cached between runs.

## One-time setup

GitHub Actions secret `DEENIFY_YOUTUBE_TOKEN_JSON` = the full Google OAuth `token.json` (with refresh token, `youtube.upload` scope). Never commit or paste it in chat.

## Religious-content disclosure

Hindi and Roman Hinglish wording, other than owner-approved entries, is AI translation from the workbook's English text. It is not scholar-verified and is labelled as such. Arabic text and source references are never altered.

Fonts: Luckiest Guy (Apache 2.0), Cinzel and Poppins (OFL), from Google Fonts. See `assets/fonts/LICENSES.txt`.
