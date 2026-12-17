# Deenify Sunnah Shorts (draft)

This is a separate 10,000-Short series for the existing Deenify Sunnah channel.

- Channel ID: `UCxJi4l16vmEpSBJmlfwLCTg`
- Target: 10,000 Shorts, five per day, over 2,000 days.
- Calendar: `calendar.csv` contains 10,000 planned slots (2,000 days × five prayer names).
- Intended slots: Fajr, Dhuhr, Asr, Maghrib, and Isha. Exact times vary daily.
- Topics: daily Sunnah, ethical business guidance, and practical lessons from the Prophet Muhammad's life and authentic Sunnah.
- Target style: Hindi narration and Roman Hinglish captions.
- Uploading is disabled.

## Required before scheduling

Prayer times depend on the selected local mosque timetable or calculation method. Mumbai is set as the location; confirm the prayer-time source/method before creating an exact release schedule. Confirm reliable source references and review the scripts; do not present disputed or weak reports as authenticated Sunnah.

Use a separate OAuth token, queue, and published-state file. Do not reuse DEENIFY's credentials or progress. Add the token in GitHub Actions as `SUNNAH_CHANNEL_YOUTUBE_TOKEN_JSON`; never commit it.

Five posts each day is a 2,000-day plan. The calendar and publishing workflow still need to be built and tested before any uploads.
