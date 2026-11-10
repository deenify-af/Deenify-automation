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


## Rehaan narration (manual voice step)

The workflow prepares the approved Devanagari sample at
`output/voiceover/rehan_hadith_1.txt` and includes it in the downloadable
GitHub Actions artifact. Open that text in Microsoft Clipchamp, select the
Hindi (India) Rehaan voice, generate the narration, and export the audio.

The voice-generation step is intentionally manual: Clipchamp voice generation
is not currently wired to a supported free batch API. Do not use ElevenLabs or
any paid TTS API for this workflow. The Roman Hinglish on-screen sample remains
the approved wording in `data/roman_hinglish_sample.json`.

Only the first Hadith sample is prepared for Rehaan at this stage. Additional
Hadith translations must be reviewed and approved before narration at scale.
