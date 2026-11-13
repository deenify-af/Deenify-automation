"""Render one branded vertical Short with Roman transliteration text."""
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path("output")
VIDEOS = OUT / "videos"
W, H = 1080, 1920

def font(size, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(path, size)

def wrap(draw, text, f, max_width):
    lines, current = [], ""
    for word in text.split():
        candidate = (current + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=f)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines

def make_image(item, path):
    image = Image.new("RGB", (W, H), (11, 61, 59))
    draw = ImageDraw.Draw(image)
    for y in range(H):
        t = y / (H - 1)
        color = tuple(int(a * (1 - t) + b * t) for a, b in zip((11, 61, 59), (28, 28, 28)))
        draw.line((0, y, W, y), fill=color)
    gold, ivory = (212, 175, 55), (248, 235, 214)
    draw.rounded_rectangle((55, 70, W - 55, H - 70), radius=36, outline=gold, width=4)
    draw.text((W // 2, 180), "DEENIFY", font=font(68, True), fill=gold, anchor="mm")
    draw.text((W // 2, 310), "A TIMELESS HADITH REMINDER", font=font(28, True), fill=ivory, anchor="mm")
    if item.get("episode_label"):
        draw.rounded_rectangle((W // 2 - 170, 360, W // 2 + 170, 430), radius=35, fill=gold)
        draw.text((W // 2, 395), item["episode_label"].upper(), font=font(32, True), fill=(28, 28, 28), anchor="mm")
    text = item["roman_hinglish_text"].replace("ﷺ", "Sallallahu Alaihi Wasallam")
    size = 43
    while size >= 28:
        text_font = font(size)
        lines = wrap(draw, text, text_font, 820)
        if len(lines) * int(size * 1.55) < 900:
            break
        size -= 2
    y = 850 - (len(lines) * int(size * 1.55)) // 2
    for line in lines:
        draw.text((W // 2, y), line, font=text_font, fill=ivory, anchor="ma")
        y += int(size * 1.55)
    draw.line((130, 1510, W - 130, 1510), fill=gold, width=3)
    draw.text((W // 2, 1580), item["reference"], font=font(30, True), fill=gold, anchor="mm")
    if item.get("screen_note"):
        draw.text((W // 2, 1460), item["screen_note"], font=font(24), fill=ivory, anchor="mm")
    draw.text((W // 2, 1670), "Every Hadith. A Timeless Reminder.", font=font(27), fill=ivory, anchor="mm")
    footer = item.get("next_label") or "FOLLOW FOR MORE REMINDERS"
    draw.text((W // 2, 1760), footer.upper(), font=font(25, True), fill=gold if item.get("next_label") else ivory, anchor="mm")
    image.save(path)

def main():
    items = json.loads((OUT / "daily_scripts.json").read_text(encoding="utf-8"))
    if len(items) != 1:
        raise RuntimeError(f"Expected exactly 1 script, got {len(items)}")
    VIDEOS.mkdir(parents=True, exist_ok=True)
    item = items[0]
    ident = item["content_id"]
    png, mp4 = VIDEOS / f"{ident}.png", VIDEOS / f"{ident}.mp4"
    make_image(item, png)
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-i", str(png), "-t", "60",
        "-vf", "zoompan=z='min(zoom+0.0005,1.04)':d=1800:s=1080x1920:fps=30,format=yuv420p",
        "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "25",
        "-movflags", "+faststart", str(mp4)
    ], check=True)
    manifest = [{"content_id": item["content_id"], "video": str(mp4), "title": item["youtube_title"], "description": item["youtube_description"]}]
    (OUT / "video_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Rendered one vertical Short.")

if __name__ == "__main__":
    main()
