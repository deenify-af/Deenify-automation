# Deenify Learnings (draft automation)

The third YouTube channel was created under the existing Deenify Google account.

- Channel: [Deenify Learnings](https://www.youtube.com/@DeenifyLearnings)
- Channel ID: `UCVC94KMRrcPaIqwNXu8WCmw`
- Existing DEENIFY and Deenify Sunnah channels are separate and will not share queue state or upload credentials.

## 6,000-Shorts target

- Six Shorts per day for 1,000 days (6,000 total).
- Six evenly spaced India-time slots: 00:00, 04:00, 08:00, 12:00, 16:00, and 20:00.
- Topic rotation: Islamic reminders/Quran reflections, habits/personal growth, and halal business lessons.
- `calendar.csv` contains 6,000 numbered slots; each is marked `planned` and `script_not_ready`.

## Status

The channel shell and 6,000-slot calendar are ready on the review branch. The publishing workflow, reviewed scripts, generation method, and channel-specific OAuth token are not ready. Uploads remain disabled. Do not reuse DEENIFY's token or Hadith queue.

Before automatic posting:
1. Create/verify the channel-specific Google OAuth token and save it as GitHub Actions secret `GENERAL_CHANNEL_YOUTUBE_TOKEN_JSON`.
2. Build a script queue with source notes and review checks.
3. Run build-only and private/unlisted tests.
4. Enable the 6-per-day public schedule after confirming content, credentials, and start date.

This setup uses no paid AI service by default. If Gemini is used for script generation, its free access is quota-limited and not guaranteed for every account; do not enable billing for this workflow.
