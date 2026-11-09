"""Create three short ElevenLabs Roger voice samples for DEENIFY only.

This isolated test never reads the monthly queue and never regenerates production audio.
"""
import os
import time
from pathlib import Path

import requests

VOICE_ID = "pO3ZuaXj0mFWxTrn1tPt"
MODEL_ID = "eleven_multilingual_v2"
OUT = Path("voice-samples")
API_KEY = os.environ.get("ELEVENLABS_API_KEY")

TEXT = """Assalamu Alaikum wa Rahmatullahi wa Barakatuhu.

Bismillahir Rahmanir Raheem.

Aaj hum baat karenge ek aisi Hadith ke baare mein, jo hamari zindagi ko ek khoobsurat paighaam deti hai.

Rasoolullah Sallallahu Alayhi Wasallam ne farmaya:

Innamal a'malu binniyat.

Yaani, har amal ka daromadar niyyat par hai.

SubhanAllah. Sochiye, ek chhota sa nek kaam bhi Allah ke nazdeek kitna bada ban sakta hai, agar hamari niyyat sachchi ho.

Isliye, apni niyyat ko hamesha saaf rakhiye.

Allah Subhanahu Wa Ta'ala hamare aamaal ko qubool farmaye.

Aameen Ya Rabbal Aalameen.

This is DEENIFY. Every Hadith. A Timeless Reminder."""

SAMPLES = [
    ("01_warm_natural", 0.50, 0.75, 0.20),
    ("02_emotional_storyteller", 0.40, 0.75, 0.55),
    ("03_traditional_lecture", 0.70, 0.80, 0.15),
]


def main():
    if not API_KEY:
        raise RuntimeError("Missing ELEVENLABS_API_KEY GitHub secret.")
    OUT.mkdir(parents=True, exist_ok=True)
    endpoint = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}"
    headers = {"xi-api-key": API_KEY, "Content-Type": "application/json", "Accept": "audio/mpeg"}

    for name, stability, similarity, style in SAMPLES:
        payload = {
            "text": TEXT,
            "model_id": MODEL_ID,
            "voice_settings": {
                "stability": stability,
                "similarity_boost": similarity,
                "style": style,
                "use_speaker_boost": True,
            },
        }
        response = None
        for attempt in range(3):
            response = requests.post(endpoint, headers=headers, json=payload, timeout=180)
            if response.ok:
                break
            if response.status_code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise RuntimeError(f"ElevenLabs failed for {name}: HTTP {response.status_code}: {response.text[:400]}")
            time.sleep(4 * (attempt + 1))
        target = OUT / f"{name}.mp3"
        target.write_bytes(response.content)
        if target.stat().st_size < 1000:
            raise RuntimeError(f"Audio file looks empty: {target}")
        print(f"Created {target} ({target.stat().st_size} bytes)")

    (OUT / "LISTENING_NOTES.txt").write_text(
        "Compare the three samples for natural Hinglish rhythm, Arabic/Islamic term pronunciation, "
        "warmth, pauses and clarity. Synthetic pronunciation must be checked by a qualified Arabic speaker "
        "before public release. These are voice tests only; no production audio or publishing was changed.\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
