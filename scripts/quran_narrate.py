"""Audio for a Quran ayat Short: Qari recitation, then the Urdu meaning read by a neural voice.

- Recitation: Mishary Rashid Alafasy, one mp3 per ayah from everyayah.com (quran.com's audio CDN as
  fallback). Played complete, never cut.
- Urdu voice: Microsoft neural voice ur-PK-AsadNeural through edge-tts (free). It reads the stored
  Maududi translation exactly; each sentence is synthesised separately so captions can follow it.
Writes output/audio/<id>.wav and output/timeline.json (same shape as narrate.py).
"""
import asyncio
import json
import re
import subprocess
import time
import urllib.request
import wave
from pathlib import Path

import numpy as np

from narrate import pair_roman

OUT = Path("output")
RATE = 44100
VOICE, VOICE_RATE = "ur-PK-AsadNeural", "-6%"
LEAD, GAP, AFTER_RECITE, TAIL = 0.4, 0.35, 0.8, 1.4
RECITERS = [
    "https://everyayah.com/data/Alafasy_128kbps/{s:03d}{a:03d}.mp3",
    "https://verses.quran.com/Alafasy/mp3/{s:03d}{a:03d}.mp3",
]


def decode(path):
    """Any audio file -> mono int16 at RATE."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(RATE), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16)


def fetch_recitation(s, a, dest):
    errors = []
    for url in RECITERS:
        u = url.format(s=s, a=a)
        for attempt in range(3):
            try:
                req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 DEENIFY"})
                data = urllib.request.urlopen(req, timeout=60).read()
                if len(data) < 2000:
                    raise RuntimeError(f"file too small ({len(data)} bytes)")
                dest.write_bytes(data)
                print(f"Recitation from {u} ({len(data) // 1024} KB)")
                return dest
            except Exception as exc:   # try again, then the next source
                errors.append(f"{u}: {exc}")
                time.sleep(3 * (attempt + 1))
    raise RuntimeError("Could not download the recitation:\n" + "\n".join(errors))


def tts(text, dest):
    import edge_tts
    for attempt in range(4):
        try:
            asyncio.run(edge_tts.Communicate(text, VOICE, rate=VOICE_RATE).save(str(dest)))
            if dest.stat().st_size > 500:
                return decode(dest)
            raise RuntimeError("empty audio")
        except Exception as exc:
            if attempt == 3:
                raise RuntimeError(f"Urdu voice failed for: {text[:60]}... ({exc})")
            time.sleep(5 * (attempt + 1))


def urdu_sentences(text):
    return [x.strip() for x in re.split(r"(?<=[۔؟!])\s+", text) if x.strip()]


def silence(sec):
    return np.zeros(int(sec * RATE), np.int16)


def main():
    item = json.loads((OUT / "daily_scripts.json").read_text(encoding="utf-8"))[0]
    tmp = OUT / "audio" / "parts"
    tmp.mkdir(parents=True, exist_ok=True)
    mode = item["mode"]

    plan = [("intro", item["intro_ur"], item["intro_roman"])]
    if mode in ("full", "tilawat"):
        plan.append(("recitation", None, ""))
    if mode in ("full", "tarjuma"):
        if item.get("tarjuma_ur"):
            plan.append(("label", item["tarjuma_ur"], item["tarjuma_roman"]))
        ur = urdu_sentences(item["urdu"])
        for u, r in zip(ur, pair_roman(ur, item["roman_urdu"])):
            plan.append(("meaning", u, r))
    if item.get("outro_ur"):
        plan.append(("outro", item["outro_ur"], item["outro_roman"]))

    chunks, timeline, t = [silence(LEAD)], [], LEAD
    for i, (kind, ur_text, roman) in enumerate(plan):
        if kind == "recitation":
            data = decode(fetch_recitation(item["surah"], item["ayah"], tmp / "recitation.mp3"))
        else:
            data = tts(ur_text, tmp / f"{i:02d}.mp3")
        dur = len(data) / RATE
        timeline.append({"kind": kind, "start": round(t, 3), "end": round(t + dur, 3), "roman": roman})
        pause = AFTER_RECITE if kind == "recitation" else GAP
        chunks += [data, silence(pause)]
        t += dur + pause
    chunks.append(silence(TAIL))
    audio = np.concatenate(chunks)
    wav = OUT / "audio" / f"{item['content_id']}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(audio.tobytes())
    duration = len(audio) / RATE
    (OUT / "timeline.json").write_text(json.dumps({"audio": str(wav), "duration": round(duration, 3),
                                                   "segments": timeline}, ensure_ascii=False, indent=2), encoding="utf-8")
    rec = next((s for s in timeline if s["kind"] == "recitation"), None)
    recite = f", recitation {rec['end'] - rec['start']:.1f}s" if rec else ""
    print(f"Audio {duration:.1f}s ({len(timeline)} parts{recite}).")
    if duration > 179:
        print(f"::warning title=Longer than a Short::{item['content_id']} is {duration:.0f}s; YouTube may not treat it as a Short.")


if __name__ == "__main__":
    main()
