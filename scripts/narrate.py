"""Hindi narration with Piper (free, local) plus a caption timeline.

Each spoken sentence is synthesised separately, so we know exactly when it starts and ends.
The matching Roman Hinglish caption is attached to each sentence for word-by-word captions.
Writes output/audio/<id>.wav and output/timeline.json.
"""
import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np

OUT = Path("output")
MODEL = Path("models/piper/hi_IN-rohan-medium.onnx")
CONFIG = Path("models/piper/hi_IN-rohan-medium.onnx.json")
LEAD, GAP, TAIL = 0.5, 0.38, 1.4          # seconds of silence: before, between sentences, after


def sentences(text, enders):
    return [s.strip() for s in re.split(rf"(?<=[{enders}])\s+", text.replace("\n", " ")) if s.strip()]


def pair_roman(hindi_parts, roman_text):
    """Match Roman caption text to each Hindi sentence (1:1 if counts match, else by length)."""
    roman_parts = sentences(roman_text, ".!?")
    if len(roman_parts) == len(hindi_parts):
        return roman_parts
    words = roman_text.split()
    weights = [len(h) for h in hindi_parts]
    total, out, i = sum(weights), [], 0
    for k, w in enumerate(weights):
        n = len(words) - i if k == len(weights) - 1 else round(len(words) * w / total)
        out.append(" ".join(words[i:i + n]))
        i += n
    return out


def synth(text, path):
    subprocess.run(["piper", "--model", str(MODEL), "--config", str(CONFIG), "--output_file", str(path)],
                   input=text, text=True, check=True, capture_output=True)
    with wave.open(str(path)) as w:
        rate = w.getframerate()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return rate, data


def main():
    item = json.loads((OUT / "daily_scripts.json").read_text(encoding="utf-8"))[0]
    hindi_parts = sentences(item["hindi_devanagari"], "।.!?")
    roman_parts = pair_roman(hindi_parts, item["roman_hinglish_text"])
    segs = []
    if item.get("intro_hi"):
        segs.append(("intro", item["intro_hi"], item["intro_roman"]))
    segs += [("hadith", h, r) for h, r in zip(hindi_parts, roman_parts)]
    if item.get("outro_hi"):
        segs.append(("outro", item["outro_hi"], item["outro_roman"]))

    tmp = OUT / "audio" / "parts"
    tmp.mkdir(parents=True, exist_ok=True)
    rate, chunks, timeline, t = None, [], [], LEAD
    for i, (kind, hi, ro) in enumerate(segs):
        rate, data = synth(hi, tmp / f"{i:02d}.wav")
        dur = len(data) / rate
        timeline.append({"kind": kind, "start": round(t, 3), "end": round(t + dur, 3), "roman": ro})
        chunks += [np.zeros(int((LEAD if i == 0 else GAP) * rate), np.int16), data]
        t += dur + GAP
    chunks.append(np.zeros(int(TAIL * rate), np.int16))
    audio = np.concatenate(chunks)
    wav = OUT / "audio" / f"{item['content_id']}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(audio.tobytes())
    duration = len(audio) / rate
    (OUT / "timeline.json").write_text(json.dumps({"audio": str(wav), "duration": round(duration, 3),
                                                   "segments": timeline}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Narration {duration:.1f}s, {len(timeline)} spoken parts.")


if __name__ == "__main__":
    main()
