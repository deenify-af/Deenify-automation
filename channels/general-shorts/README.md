# Separate general Shorts channel (draft)

This profile is separate from DEENIFY. DEENIFY's Hadith queue, state file, translations, YouTube OAuth token, and Instagram integration must not be reused for this channel.

## Target

- Six Shorts each day for up to 1,000 days.
- Six evenly spaced IST slots.
- Topics: Islamic reminders, useful habits, and halal business ideas.
- Keep scripts and queue state in this channel's own folder.

## Before enabling uploads

1. Choose the public channel name and confirm the Google account that owns it.
2. Create and verify channel-specific YouTube OAuth credentials. Store the token in GitHub Actions as `GENERAL_CHANNEL_YOUTUBE_TOKEN_JSON`; do not commit or paste it in chat.
3. Prepare a reviewed starter queue. Islamic references and practical/business claims need source notes and review.
4. Build and test with upload mode `none`; private/unlisted testing must be selected separately.
5. Only enable a public schedule after confirming the content, queue, credentials, and cadence.

This folder is only the configuration scaffold. It has no publishing workflow or content queue yet, so it cannot upload anything.
