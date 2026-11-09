"""Generate DEENIFY MP3 narration for every approved-plan segment.

Uses the free edge-tts client with a US male neural voice. No API key is
required. Audio is a production draft: listen to and approve it before release.
"""
import asyncio
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import edge_tts

OUTPUT_DIR = Path("output")
AUDIO_DIR = OUTPUT_DIR / "audio"
SEGMENT_FILE = OUTPUT_DIR / f"deenify_segments_{datetime.now(timezone.utc):%Y_%m}.json"

VOICE = "en-US-GuyNeural"
RATE = "-8%"
PITCH = "-3Hz"
MAX_CONCURRENT = 4
RETRIES = 3


def safe_filename(value):
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", str(value)).strip("-")
    if not cleaned:
        raise ValueError("A segment is missing its segment_id.")
    return cleaned + ".mp3"


async def synthesize_one(segment, semaphore):
    text = str(segment.get("voiceover_text") or "").strip()
    if not text:
        raise ValueError(f"{segment.get('segment_id')} has no voiceover_text.")

    filename = safe_filename(segment.get("segment_id"))
    destination = AUDIO_DIR / filename

    async with semaphore:
        last_error = None
        for attempt in range(1, RETRIES + 1):
            try:
                communicate = edge_tts.Communicate(
                    text=text,
                    voice=VOICE,
                    rate=RATE,
                    pitch=PITCH,
                )
                await communicate.save(str(destination))
                if not destination.exists() or destination.stat().st_size < 1024:
                    raise RuntimeError("TTS returned an empty or unusually small MP3.")
                return {
                    "segment_id": segment["segment_id"],
                    "hadith_number": segment.get("hadith_number"),
                    "part_number": segment.get("part_number"),
                    "total_parts": segment.get("total_parts"),
                    "audio_file": str(destination),
                    "voice": VOICE,
                    "rate": RATE,
                    "pitch": PITCH,
                    "status": "needs_human_review",
                }
            except Exception as exc:
                last_error = exc
                if destination.exists():
                    destination.unlink()
                if attempt < RETRIES:
                    await asyncio.sleep(attempt * 2)
        raise RuntimeError(
            f"TTS failed for {segment.get('segment_id')}: {last_error}"
        ) from last_error


async def main_async():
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
    results = await asyncio.gather(
        *(synthesize_one(item, semaphore) for item in segments)
    )

    manifest = {
        "project": "DEENIFY",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "voice": VOICE,
        "rate": RATE,
        "pitch": PITCH,
        "segments_requested": len(segments),
        "audio_files_created": len(results),
        "status": "needs_human_review",
        "note": "Listen to every narration and verify Hadith pronunciation before publication.",
        "files": results,
    }
    manifest_path = OUTPUT_DIR / "audio_manifest.json"
    with manifest_path.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)

    print("DEENIFY narration audio generated!")
    print("Segments requested:", len(segments))
    print("MP3 files created:", len(results))
    print("Voice:", VOICE)
    print("Audio folder:", AUDIO_DIR)
    print("Manifest:", manifest_path)
    print("Status: needs_human_review (nothing published)")


if __name__ == "__main__":
    asyncio.run(main_async())
