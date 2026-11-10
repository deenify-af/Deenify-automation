"""Generate a free Piper Hindi narration and mux it into the rendered sample video.

The first release is intentionally sample-only: only Hadith 1 has approved
Devanagari narration and Roman Hinglish on-screen wording in the repository.
"""
import subprocess
from pathlib import Path

ROOT = Path(".")
MODEL = ROOT / "models/piper/hi_IN-rohan-medium.onnx"
CONFIG = ROOT / "models/piper/hi_IN-rohan-medium.onnx.json"
TEXT = ROOT / "data/voice_sample_devanagari.txt"
VIDEO_DIR = ROOT / "output/videos"
AUDIO_DIR = ROOT / "output/audio"
FINAL_DIR = ROOT / "output/final_videos"


def run(command, **kwargs):
    subprocess.run(command, check=True, **kwargs)


def main():
    for path in (MODEL, CONFIG, TEXT):
        if not path.is_file():
            raise FileNotFoundError(f"Required narration input is missing: {path}")
    videos = sorted(VIDEO_DIR.glob("*.mp4"))
    if len(videos) != 1:
        raise RuntimeError(
            f"Expected exactly one rendered sample video, found {len(videos)}. "
            "Keep SAMPLE_ONLY enabled until each Hadith has approved narration."
        )

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    audio_path = AUDIO_DIR / "bukhari-1-rohan.wav"
    final_path = FINAL_DIR / "bukhari-1.mp4"
    narration = TEXT.read_text(encoding="utf-8").strip()
    if not narration:
        raise ValueError("Approved Devanagari narration text is empty.")

    run(
        ["piper", "--model", str(MODEL), "--config", str(CONFIG),
         "--output_file", str(audio_path)],
        input=narration,
        text=True,
    )
    # Loop the still-motion video if needed; -shortest ends exactly with narration.
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-stream_loop", "-1", "-i", str(videos[0]), "-i", str(audio_path),
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", str(final_path),
    ])
    print(f"Generated narration: {audio_path}")
    print(f"Assembled narrated Short: {final_path}")


if __name__ == "__main__":
    main()
