"""Audio for a full-surah video, ayah by ayah: Qari recitation, then the Urdu meaning.

- Recitation: Mishary Rashid Alafasy, one mp3 per ayah (everyayah.com, quran.com CDN as fallback),
  always played complete. Surahs other than 1 and 9 open with the Bismillah recitation.
- Urdu voice: neural voice ur-PK-AsadNeural through edge-tts (free), reading the stored Maududi
  translation exactly, one sentence at a time so the Hinglish captions follow it.
The audio is written straight to disk (a long surah is hours of audio), with output/timeline.json.
"""
import asyncio
import json
import re
import subprocess
import time
import urllib.request
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from narrate import pair_roman

OUT = Path("output")
RATE = 24000
VOICE, VOICE_RATE = "ur-PK-AsadNeural", "-6%"
LEAD, GAP, AFTER_RECITE, AFTER_AYAH, TAIL = 0.6, 0.3, 0.7, 0.9, 2.5
RECITERS = [
    "https://everyayah.com/data/Alafasy_128kbps/{s:03d}{a:03d}.mp3",
    "https://verses.quran.com/Alafasy/mp3/{s:03d}{a:03d}.mp3",
]
TTS_PARALLEL = 6


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(RATE), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16)


def fetch(s, a, dest):
    if dest.exists() and dest.stat().st_size > 2000:
        return dest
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
                return dest
            except Exception as exc:
                errors.append(f"{u}: {exc}")
                time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Could not download recitation {s}:{a}:\n" + "\n".join(errors))


async def tts_all(jobs):
    """jobs: [(text, path)]. Synthesise in parallel with retries."""
    import edge_tts
    sem = asyncio.Semaphore(TTS_PARALLEL)

    async def one(text, path):
        if path.exists() and path.stat().st_size > 500:
            return
        async with sem:
            for attempt in range(5):
                try:
                    await edge_tts.Communicate(text, VOICE, rate=VOICE_RATE).save(str(path))
                    if path.stat().st_size > 500:
                        return
                    raise RuntimeError("empty audio")
                except Exception as exc:
                    if attempt == 4:
                        raise RuntimeError(f"Urdu voice failed for: {text[:60]}... ({exc})")
                    await asyncio.sleep(4 * (attempt + 1))

    await asyncio.gather(*(one(t, p) for t, p in jobs))


def urdu_sentences(text):
    return [x.strip() for x in re.split(r"(?<=[۔؟!])\s+", text) if x.strip()]


def main():
    item = json.loads((OUT / "daily_scripts.json").read_text(encoding="utf-8"))[0]
    n = item["surah"]
    tmp = OUT / "audio" / "parts"
    tmp.mkdir(parents=True, exist_ok=True)

    # 1. plan: (kind, ayah, source-path, roman caption)
    plan, tts_jobs, downloads = [], [], []

    def speak(kind, ayah, text, roman):
        p = tmp / f"tts-{len(tts_jobs):05d}.mp3"
        tts_jobs.append((text, p))
        plan.append((kind, ayah, p, roman))

    def recite(kind, s, a):
        p = tmp / f"recite-{s:03d}{a:03d}.mp3"
        downloads.append((s, a, p))
        plan.append((kind, a, p, ""))

    speak("intro", 0, item["intro_ur"], item["intro_roman"])
    if item["bismillah"]:
        recite("bismillah", 1, 1)
    for ay in item["ayat"]:
        a = ay["ayah"]
        recite("recitation", n, a)
        ur = urdu_sentences(ay["urdu"])
        for u, r in zip(ur, pair_roman(ur, ay["roman_urdu"])):
            speak("meaning", a, u, r)
    speak("outro", 0, item["outro_ur"], item["outro_roman"])

    t0 = time.time()
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda d: fetch(*d), downloads))
    print(f"Downloaded {len(downloads)} recitations in {time.time() - t0:.0f}s")
    t0 = time.time()
    asyncio.run(tts_all(tts_jobs))
    print(f"Synthesised {len(tts_jobs)} Urdu sentences in {time.time() - t0:.0f}s")

    # 2. join everything into one wav, streaming to disk, and record the timeline
    wav_path = OUT / "audio" / f"{item['content_id']}.wav"
    timeline, t = [], 0.0
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)

        def silence(sec):
            nonlocal t
            k = int(sec * RATE)
            w.writeframes(np.zeros(k, np.int16).tobytes())
            t += k / RATE

        silence(LEAD)
        for i, (kind, ayah, path, roman) in enumerate(plan):
            data = decode(path)
            start = t
            w.writeframes(data.tobytes())
            t += len(data) / RATE
            timeline.append({"kind": kind, "ayah": ayah, "start": round(start, 3), "end": round(t, 3), "roman": roman})
            nxt = plan[i + 1][0] if i + 1 < len(plan) else None
            if kind in ("recitation", "bismillah"):
                silence(AFTER_RECITE)
            elif nxt == "recitation":
                silence(AFTER_AYAH)
            else:
                silence(GAP)
        silence(TAIL)
    (OUT / "timeline.json").write_text(json.dumps({"audio": str(wav_path), "duration": round(t, 3), "segments": timeline},
                                                  ensure_ascii=False), encoding="utf-8")
    h, m = divmod(int(t) // 60, 60)
    print(f"Audio {h}h {m:02d}m ({t:.0f}s), {len(timeline)} parts, {len(item['ayat'])} ayat.")


if __name__ == "__main__":
    main()
