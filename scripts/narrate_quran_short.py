"""Urdu narration for a single Quran ayah using the existing free Edge TTS dependency."""
import asyncio
import json
import subprocess
from pathlib import Path

import edge_tts

OUT = Path("output")
VOICE = "ur-PK-AsadNeural"
RATE = "-6%"


def duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True,
    )
    return float(result.stdout.strip())


async def main_async():
    item = json.loads((OUT / "daily_scripts.json").read_text(encoding="utf-8"))[0]
    text = item.get("hindi_devanagari", "").strip()
    roman = item.get("roman_hinglish_text", "").strip()
    if item.get("series") != "quran-ayah" or not text or not roman:
        raise RuntimeError("Expected a prepared Quran ayah with Urdu and Roman Urdu.")
    audio_dir = OUT / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    audio = audio_dir / f"{item['content_id']}.mp3"
    await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(audio))
    seconds = duration(audio)
    if seconds <= 0 or audio.stat().st_size < 500:
        raise RuntimeError("Urdu voice service returned an empty audio file.")
    item["final_video"] = str(OUT / "final_videos" / f"{item['content_id']}.mp4")
    (OUT / "daily_scripts.json").write_text(json.dumps([item], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    timeline = {
        "audio": str(audio),
        "duration": round(seconds + 1.2, 3),
        "segments": [{"kind": "hadith", "start": 0.0, "end": round(seconds, 3), "roman": roman}],
    }
    (OUT / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Created Urdu narration for {item['content_id']} ({seconds:.1f}s).")


if __name__ == "__main__":
    asyncio.run(main_async())
