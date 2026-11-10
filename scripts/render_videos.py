"""Render silent DEENIFY vertical video drafts from reviewed segment JSON.

This stage deliberately creates silent visual drafts: it does not synthesize speech,
alter Hadith wording, or publish to YouTube. Add approved narration only after a
commercially suitable voice backend has been selected.
"""
import json
import os
import subprocess
import textwrap
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUTPUT_DIR = Path("output")
VIDEO_DIR = OUTPUT_DIR / "videos"
WIDTH, HEIGHT = 1080, 1920
FPS = 30
MIN_DURATION = 12
MAX_DURATION = 60


def load_font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def wrap_by_pixels(draw, text, font, max_width):
    words = str(text).split()
    lines, current = [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def make_card(segment, destination):
    image = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)
    top = (11, 61, 59)
    bottom = (28, 28, 28)
    for y in range(HEIGHT):
        t = y / (HEIGHT - 1)
        color = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        draw.line((0, y, WIDTH, y), fill=color)
    gold = (212, 175, 55)
    ivory = (248, 235, 214)
    # Subtle Islamic-inspired geometric ornament, purely abstract.
    pattern = (19, 76, 72)
    for cx, cy in [(150, 470), (930, 470), (150, 1370), (930, 1370)]:
        for radius in (48, 78, 108):
            draw.regular_polygon((cx, cy, radius), n_sides=8,
                                 rotation=22.5, outline=pattern, width=3)
        draw.ellipse((cx - 13, cy - 13, cx + 13, cy + 13),
                     outline=(35, 91, 84), width=2)
    for x in range(170, WIDTH - 150, 90):
        draw.line((x, 390, x + 35, 425), fill=(15, 68, 65), width=2)
        draw.line((x, 425, x + 35, 390), fill=(15, 68, 65), width=2)

    # Restrained geometric framing, not a depiction of sacred figures.
    draw.rounded_rectangle((55, 70, WIDTH - 55, HEIGHT - 70), radius=36,
                           outline=gold, width=4)
    draw.line((130, 250, WIDTH - 130, 250), fill=gold, width=3)
    draw.text((WIDTH // 2, 180), "DEENIFY", font=load_font(64, True),
              fill=gold, anchor="mm")
    draw.text((WIDTH // 2, 315), "A TIMELESS HADITH REMINDER",
              font=load_font(27, True), fill=ivory, anchor="mm")

    quote = str(segment.get("roman_hinglish_text") or "").strip()
    # Use a readable Roman transliteration when the runner lacks an Arabic
    # fallback font, avoiding tofu boxes for the honorific glyph.
    quote = quote.replace("ﷺ", "Sallallahu Alaihi Wasallam")
    quote = quote.replace("\\ufdfa", "Sallallahu Alaihi Wasallam")
    quote = quote.replace("﷽", "Bismillahir Rahmanir Raheem")
    if not quote:
        raise ValueError(
            f"No approved Roman Hinglish text for {segment.get('content_id')}. "
            "Add a reviewed translation before rendering this Hadith."
        )
    font_size = 43
    max_text_height = 900
    while font_size >= 28:
        quote_font = load_font(font_size)
        lines = []
        for paragraph in quote.splitlines():
            if paragraph.strip():
                lines.extend(wrap_by_pixels(draw, paragraph, quote_font, 820))
            else:
                lines.append("")
        line_height = int(font_size * 1.55)
        if len(lines) * line_height <= max_text_height:
            break
        font_size -= 2

    total_height = len(lines) * line_height
    y = 875 - total_height // 2
    for line in lines:
        if line:
            draw.text((WIDTH // 2, y), line, font=quote_font,
                      fill=ivory, anchor="ma")
        y += line_height

    ref = f"Sahih al-Bukhari | Hadith {segment.get('hadith_number', '')}"
    draw.line((130, 1510, WIDTH - 130, 1510), fill=gold, width=3)
    draw.text((WIDTH // 2, 1580), ref, font=load_font(30, True),
              fill=gold, anchor="mm")
    draw.text((WIDTH // 2, 1670), "Every Hadith. A Timeless Reminder.",
              font=load_font(27), fill=ivory, anchor="mm")
    draw.text((WIDTH // 2, 1760), "FOLLOW FOR MORE REMINDERS",
              font=load_font(25, True), fill=ivory, anchor="mm")
    image.save(destination, quality=95)


def safe_id(value):
    import re
    return re.sub(r"[^A-Za-z0-9._-]+", "-", str(value)).strip("-")


def main():
    now = datetime.now(timezone.utc)
    segment_file = OUTPUT_DIR / f"deenify_segments_{now:%Y_%m}.json"
    if not segment_file.exists():
        raise FileNotFoundError(f"Missing segment file: {segment_file}")
    segments = json.loads(segment_file.read_text(encoding="utf-8"))
    if not isinstance(segments, list) or not segments:
        raise ValueError("No segments found to render.")

    translation_path = Path("data/roman_hinglish_sample.json")
    if not translation_path.exists():
        raise FileNotFoundError("Missing reviewed Roman Hinglish sample translations.")
    translations = json.loads(translation_path.read_text(encoding="utf-8"))

    sample_only = os.environ.get("SAMPLE_ONLY", "true").strip().lower() not in ("0", "false", "no")
    selected_segments = segments[:1] if sample_only else segments
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    rendered = []
    print("Sample mode: rendering only the first segment." if sample_only
          else f"Full mode: rendering {len(selected_segments)} segments.")
    for index, segment in enumerate(selected_segments, start=1):
        segment_id = safe_id(segment.get("segment_id"))
        if not segment_id:
            raise ValueError("Segment has no usable segment_id.")
        translation = translations.get(str(segment.get("content_id")))
        if not translation or translation.get("review_status") != "user_approved_sample_wording":
            raise ValueError(
                f"No approved Roman Hinglish translation for {segment.get('content_id')}."
            )
        segment["roman_hinglish_text"] = translation.get("text", "")
        image_path = VIDEO_DIR / f"{segment_id}.png"
        video_path = VIDEO_DIR / f"{segment_id}.mp4"
        duration = max(MIN_DURATION, min(MAX_DURATION,
                         int(segment.get("estimated_duration_seconds") or MIN_DURATION)))
        make_card(segment, image_path)
        vf = (
            f"zoompan=z='min(zoom+0.0005,1.04)':d={duration * FPS}:"
            f"s={WIDTH}x{HEIGHT}:fps={FPS},format=yuv420p"
        )
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-loop", "1", "-i", str(image_path), "-t", str(duration),
            "-vf", vf, "-an", "-c:v", "libx264", "-preset", "ultrafast",
            "-crf", "25", "-movflags", "+faststart", str(video_path)
        ], check=True)
        rendered.append({
            "segment_id": segment_id,
            "video_file": str(video_path),
            "duration_seconds": duration,
            "audio": "not_added",
            "on_screen_hadith_text": "Roman Hinglish",
            "narration_language_target": "Roman Hinglish",
            "status": "silent_visual_draft_needs_review"
        })
        print(f"Rendered {index}/{len(segments)}: {video_path.name}")

    manifest = {
        "project": "DEENIFY",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "sample_only": sample_only,
        "segments_available": len(segments),
        "videos_requested": len(selected_segments),
        "videos_rendered": len(rendered),
        "status": "silent_visual_drafts_needs_human_review",
        "note": "Approved Roman Hinglish Hadith text is displayed on screen. No TTS, audio, or YouTube publishing is performed by this stage.",
        "files": rendered,
    }
    (OUTPUT_DIR / "video_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Completed {len(rendered)} silent video drafts.")


if __name__ == "__main__":
    main()
