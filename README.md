# DEENIFY

**Every Hadith. A Timeless Reminder.**

DEENIFY is an automated Islamic media platform dedicated to sharing authentic Hadith through cinematic storytelling and educational YouTube Shorts.

## Our Content
- Sahih al-Bukhari Hadith collection
- Arabic original Hadith
- English translation
- Hinglish explanations
- Male voice narration
- Cinematic 3D-style visuals
- Animated subtitles

## Brand Identity
- Emerald Green: #0B3D3B
- Antique Gold: #D4AF37
- Warm Ivory: #F8EBD6
- Midnight Black: #1C1C1C

## Automation
- Python
- FFmpeg
- Piper Text-to-Speech
- GitHub Actions
- YouTube Data API

## Publishing Target
100 YouTube Shorts per month.

All Hadith references must be verified before publication.

**DEENIFY — Every Hadith. A Timeless Reminder.**


## Automatic Hindi narration

The GitHub Actions workflow uses the open-source Piper Hindi male voice
`hi_IN-rohan-medium` to synthesize the approved Devanagari narration and
FFmpeg to assemble the narrated vertical video. No Clipchamp, ElevenLabs,
paid TTS API, or API key is used.

The first run is deliberately sample-only. The current repository contains
approved Roman Hinglish on-screen wording and Devanagari narration for Hadith 1
only. The other Hadiths still need reviewed translations and narration text;
the workflow must not invent religious wording or publish unreviewed content.
