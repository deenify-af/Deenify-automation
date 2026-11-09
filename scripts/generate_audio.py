"""Generate DEENIFY narration MP3s with the user-approved ElevenLabs voice.

The source voiceover text must be reviewed Hinglish before production.
Audio is marked for human review; nothing is automatically published.
"""
import asyncio
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

OUTPUT_DIR = Path("output")
AUDIO_DIR = OUTPUT_DIR / "audio"
SEGMENT_FILE = OUTPUT_DIR / f"deenify_segments_{datetime.now(timezone.utc):%Y_%m}.json"

ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY")
VOICE_ID = "pO3ZuaXj0mFWxTrn1tPt"
MODEL_ID = "eleven_multilingual_v2"
STABILITY = 0.50
SIMILARITY_BOOST = 0.75
STYLE = 0.35
SPEAKER_BOOST = True
MAX_CONCURRENT = 3
RETRIES = 3


def safe_filename(value):
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", str(value)).strip("-")
    if not cleaned:
        raise ValueError("A segment is missing its segment_id.")
    return cleaned + ".mp3"


def synthesize_one(segment):
    text = str(segment.get("voiceover_text") or "").strip()
    if not text:
        raise ValueError(f"{segment.get('segment_id')} has no voiceover_text.")

    destination = AUDIO_DIR / safe_filename(segment.get("segment_id"))
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}"
    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": MODEL_ID,
        "voice_settings": {
            "stability": STABILITY,
            "similarity_boost": SIMILARITY_BOOST,
            "style": STYLE,
            "use_speaker_boost": SPEAKER_BOOST,
        },
    }

    last_error = None
    for attempt in range(1, RETRIES + 1):
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=180)
            if response.status_code >= 400:
                raise RuntimeError(
                    f"ElevenLabs API error {response.status_code}: {response.text[:500]}"
                )
            if len(response.content) < 1024:
                raise RuntimeError("ElevenLabs returned an empty or unusually small MP3.")
            destination.write_bytes(response.content)
            return {
                "segment_id": segment["segment_id"],
                "hadith_number": segment.get("hadith_number"),
                "part_number": segment.get("part_number"),
                "total_parts": segment.get("total_parts"),
                "audio_file": str(destination),
                "provider": "ElevenLabs",
                "voice_id": VOICE_ID,
                "model_id": MODEL_ID,
                "voice_settings": payload["voice_settings"],
                "status": "needs_human_review",
            }
        except Exception as exc:
            last_error = exc
            if destination.exists():
                destination.unlink()
            if attempt < RETRIES:
                time.sleep(attempt * 3)
    raise RuntimeError(
        f"ElevenLabs failed for {segment.get('segment_id')}: {last_error}"
    ) from last_error


async def main_async():
    if not ELEVENLABS_API_KEY:
        raise RuntimeError("Missing ELEVENLABS_API_KEY environment secret.")
    if not SEGMENT_FILE.exists():
        raise FileNotFoundError(f"Segment plan not found: {SEGMENT_FILE}")

    with SEGMENT_FILE.open("r", encoding="utf-8") as handle:
        segments = json.load(handle)
    if not isinstance(segments, list) or not segments:
        raise ValueError("Expected a non-empty list of DEENIFY segments.")

    segment_ids = [item.get("segment_id") for item in segments]
    if any(not item for item in segment_ids) or len(set(segment_ids)) != len(segment_ids):
        raise ValueError("Segment IDs must all be present and unique.")

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    semaphore = asyncio.Semaphore(MAX_CONCURRENT)

    async def bounded(item):
        async with semaphore:
            return await asyncio.to_thread(synthesize_one, item)

    results = await asyncio.gather(*(bounded(item) for item in segments))
    manifest = {
        "project": "DEENIFY",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "ElevenLabs",
        "voice_id": VOICE_ID,
        "model_id": MODEL_ID,
        "voice_settings": {
            "stability": STABILITY,
            "similarity_boost": SIMILARITY_BOOST,
            "style": STYLE,
            "use_speaker_boost": SPEAKER_BOOST,
        },
        "segments_requested": len(segments),
        "audio_files_created": len(results),
        "status": "needs_human_review",
        "note": "Verify Hinglish delivery, Arabic makharij and Hadith wording before publication.",
        "files": results,
    }
    with (OUTPUT_DIR / "audio_manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)

    print("DEENIFY ElevenLabs narration generated.")
    print("Segments requested:", len(segments))
    print("MP3 files created:", len(results))
    print("Voice ID:", VOICE_ID)
    print("Status: needs_human_review (nothing published)")


if __name__ == "__main__":
    asyncio.run(main_async())
