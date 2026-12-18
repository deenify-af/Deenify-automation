# DEENIFY

**Every Hadith. A Timeless Reminder.**

Fully automatic cinematic YouTube Shorts and Instagram Reels from Sahih al-Bukhari, eight a day, every 3 hours at **00:00, 03:00, 06:00, 09:00, 12:00, 15:00, 18:00 and 21:00 India time**, running in GitHub Actions.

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
   - The narration is the free local Kokoro voice `hm_omega` (male Hindi).

## Friday full-surah videos

Every **Friday at 12:00 India time**, one complete surah goes up as a landscape YouTube video, in order from 1 to 114 (`data/quran_state.json`).

- **Ayah by ayah:** each ayah is recited in full by Mishary Rashid Alafasy, then its Urdu meaning is read by a free neural voice (`ur-PK-AsadNeural`, through edge-tts). The Arabic and the Hinglish (Roman Urdu) appear on screen. Surahs other than 1 and 9 open with the Bismillah.
- **Always one full video per surah**, never cut. Al-Baqarah is about 4 hours.
- **Wording:** the published Maududi translation (Urdu + Roman Urdu) from `data/quran/quran_maududi.json`. There is no AI translation; sources are in `data/quran/SOURCES.md`. The Arabic uses the Madinah Mushaf (KFGQPC) font from the `quran-text` package.
- **Timing:** built at 02:00 IST on Friday (with a 06:00 backup), then uploaded as a scheduled video, which YouTube makes public at exactly 12:00 IST. It also gets chapters per ayah group and a custom thumbnail.
- **Needs a verified YouTube channel** (youtube.com/verify) for videos over 15 minutes and for custom thumbnails.

## Workflows

| Workflow | When | Uploads? |
|---|---|---|
| DEENIFY Daily Shorts | Every 3 hours (8/day), or by hand | Scheduled: public. By hand: choose none / private / unlisted / public. |
| DEENIFY Friday Surah | Fridays 02:00 IST (backup 06:00), or by hand | Scheduled: public at Friday 12:00 IST. By hand: none / private / unlisted / scheduled. |
| DEENIFY Test Build (no upload) | Every pull request, or by hand | Never. Download the built Shorts from the run's artifacts. |

## Keeping it running for years

- **Translations:** GitHub Actions does not generate translations. Add stored wording with `scripts/translation_batch.py` and pass `scripts/validate_translations.py` before uploads can continue. The workflow safely stops when the next Hadith has no stored wording.
- **YouTube login:** the Google Cloud OAuth app must be **In production** (not *Testing*), or Google expires the upload permission after 7 days.
- **Actions artifacts:** output artifacts are kept for 7 days to reduce storage use. Old artifacts may still need to be cleared manually before uploads can be restored.
- **Versions:** Python packages are pinned in `requirements.txt`, and the voice model is cached between runs.

## One-time setup

GitHub Actions secret `DEENIFY_YOUTUBE_TOKEN_JSON` = the full Google OAuth `token.json` (with refresh token, `youtube.upload` scope). Never commit or paste it in chat.

## Religious-content disclosure

Hindi and Roman Hinglish wording, other than owner-approved entries, is AI translation from the workbook's English text. It is not scholar-verified and is labelled as such. Arabic text and source references are never altered.

Fonts: Luckiest Guy (Apache 2.0), Cinzel and Poppins (OFL), from Google Fonts. See `assets/fonts/LICENSES.txt`.
