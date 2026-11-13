# DEENIFY

**Every Hadith. A Timeless Reminder.**

Fully automatic cinematic YouTube Shorts and Instagram Reels from Sahih al-Bukhari, four a day, every 6 hours at **00:00, 06:00, 12:00 and 18:00 India time**, running in GitHub Actions (no laptop, no paid services).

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

## Workflows

| Workflow | When | Uploads? |
|---|---|---|
| DEENIFY Daily Shorts | Every 6 hours, or by hand | Scheduled: public. By hand: choose none / private / unlisted / public. |
| DEENIFY Test Build (no upload) | Every pull request, or by hand | Never. Download the built Shorts from the run's artifacts. |

## Keeping it running for years

- **Translations:** a weekly scheduled Claude task (Mondays) tops `data/translations/` up to about 30 days of stock and validates it, with no reminders needed.
- **YouTube login:** the Google Cloud OAuth app must be **In production** (not *Testing*), or Google expires the upload permission after 7 days.
- **Actions minutes:** each run takes a few minutes, well inside the free 2,000 minutes per month for private repos.
- **Versions:** Python packages are pinned in `requirements.txt`, and the voice model is cached between runs.

## One-time setup

GitHub Actions secret `DEENIFY_YOUTUBE_TOKEN_JSON` = the full Google OAuth `token.json` (with refresh token, `youtube.upload` scope). Never commit or paste it in chat.

## Religious-content disclosure

Hindi and Roman Hinglish wording, other than owner-approved entries, is AI translation from the workbook's English text. It is not scholar-verified and is labelled as such. Arabic text and source references are never altered.

Fonts: Luckiest Guy (Apache 2.0), Cinzel and Poppins (OFL), from Google Fonts. See `assets/fonts/LICENSES.txt`.
