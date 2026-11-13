"""Create Hindi Piper narration for the selected Short and mux it with video."""
import json
import subprocess
from pathlib import Path

ROOT = Path(".")
MODEL = ROOT / "models/piper/hi_IN-rohan-medium.onnx"
CONFIG = ROOT / "models/piper/hi_IN-rohan-medium.onnx.json"
OUT = ROOT / "output"
AUDIO = OUT / "audio"
FINAL = OUT / "final_videos"

def run(args, **kwargs):
    subprocess.run(args, check=True, **kwargs)

def main():
    items = json.loads((OUT / "daily_scripts.json").read_text(encoding="utf-8"))
    if len(items) != 1:
        raise RuntimeError(f"Expected exactly 1 script, got {len(items)}")
    AUDIO.mkdir(parents=True, exist_ok=True)
    FINAL.mkdir(parents=True, exist_ok=True)
    item = items[0]
    ident = item["content_id"]
    video = OUT / "videos" / f"{ident}.mp4"
    wav = AUDIO / f"{ident}.wav"
    final = FINAL / f"{ident}.mp4"
    run(["piper", "--model", str(MODEL), "--config", str(CONFIG), "--output_file", str(wav)], input=item.get("narration_hindi") or item["hindi_devanagari"], text=True)
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stream_loop", "-1", "-i", str(video), "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(final)])
    item["final_video"] = str(final)
    (OUT / "daily_scripts.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Generated Hindi narration and assembled one Short.")

if __name__ == "__main__":
    main()
