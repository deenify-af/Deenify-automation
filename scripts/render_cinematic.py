"""Render one cinematic vertical Short (1080x1920, 30 fps) from output/timeline.json + narration.

Everything is drawn in code (free, no stock footage, no AI images): a living sky with stars and
a crescent, a drifting mosque skyline, swaying lanterns, gold dust and a faint geometric
pattern. Captions follow the narration word by word (Luckiest Guy, white with dark outline,
the spoken word in gold). Each Hadith gets its own colour theme; episodes of one Hadith share
it, so a story feels like one series.
"""
import json
import math
import random
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path("output")
FONTS = Path("assets/fonts")
W, H, FPS = 1080, 1920, 30

EMERALD, GOLD, IVORY, MIDNIGHT = (11, 61, 59), (212, 175, 55), (248, 235, 214), (28, 28, 28)
THEMES = [  # sky top, sky mid, horizon glow, skyline far, skyline near
    {"name": "emerald night", "sky": [(6, 28, 30), (11, 61, 59), (40, 96, 82)], "far": (14, 52, 50), "near": (8, 26, 26), "moon": True},
    {"name": "golden dawn", "sky": [(20, 32, 48), (120, 86, 60), (232, 176, 98)], "far": (70, 50, 42), "near": (34, 24, 22), "moon": False},
    {"name": "midnight blue", "sky": [(8, 12, 30), (22, 36, 72), (54, 72, 110)], "far": (24, 34, 60), "near": (12, 16, 32), "moon": True},
    {"name": "dusk amber", "sky": [(28, 18, 34), (96, 50, 46), (214, 128, 64)], "far": (64, 36, 36), "near": (30, 18, 20), "moon": True},
]


def font(name, size, weight=None):
    f = ImageFont.truetype(str(FONTS / name), size)
    if weight:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def lerp(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- static layers (drawn once)
def sky_layer(theme):
    top, mid, glow = theme["sky"]
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        c = lerp(top, mid, t / 0.6) if t < 0.6 else lerp(mid, glow, (t - 0.6) / 0.4)
        d.line((0, y, W, y), fill=c)
    return img.convert("RGBA")


def pattern_layer(seed):
    """Faint 8-point-star lattice (Islamic geometric pattern), larger than the frame so it can drift."""
    size = (W + 240, H + 240)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    step, r = 120, 46
    for gy in range(0, size[1] + step, step):
        for gx in range(0, size[0] + step, step):
            cx, cy = gx + (step // 2 if (gy // step) % 2 else 0), gy
            pts = []
            for k in range(16):
                a = math.pi / 8 * k + math.pi / 16
                rr = r if k % 2 == 0 else r * 0.62
                pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
            d.polygon(pts, outline=(*GOLD, 22))
    return img


def skyline(width, height, color, seed, scale):
    """Mosque silhouette strip: domes on drums, minarets with balconies and crescent finials."""
    rnd = random.Random(seed)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    base = height - int(60 * scale)
    d.rectangle((0, base, width, height), fill=color)
    x = rnd.randint(-40, 40)
    while x < width:
        kind = rnd.random()
        if kind < 0.45:                                   # mosque: drum + onion dome
            w = int(rnd.randint(150, 260) * scale)
            drum_h = int(rnd.randint(50, 110) * scale)
            d.rectangle((x, base - drum_h, x + w, base), fill=color)
            dome_w, dome_h = int(w * 0.8), int(w * rnd.uniform(0.55, 0.75))
            cx, top = x + w // 2, base - drum_h
            d.ellipse((cx - dome_w // 2, top - dome_h, cx + dome_w // 2, top + dome_h // 3), fill=color)
            d.polygon([(cx - dome_w // 5, top - dome_h + 10), (cx + dome_w // 5, top - dome_h + 10), (cx, top - dome_h - int(40 * scale))], fill=color)
            d.line((cx, top - dome_h - int(40 * scale), cx, top - dome_h - int(70 * scale)), fill=color, width=max(2, int(4 * scale)))
            d.ellipse((cx - 9 * scale, top - dome_h - 92 * scale, cx + 9 * scale, top - dome_h - 74 * scale), outline=color, width=max(2, int(4 * scale)))
            for k in (0.25, 0.75):                        # small side domes
                sx, sw = x + int(w * k), int(w * 0.26)
                d.ellipse((sx - sw // 2, base - drum_h // 2 - sw // 2, sx + sw // 2, base - drum_h // 2 + sw // 4), fill=color)
            x += w + int(rnd.randint(10, 60) * scale)
        elif kind < 0.75:                                 # minaret
            mw = int(rnd.randint(26, 40) * scale)
            mh = int(rnd.randint(300, 470) * scale)
            d.rectangle((x, base - mh, x + mw, base), fill=color)
            for b in (0.45, 0.75):
                by = base - int(mh * b)
                d.rectangle((x - 10 * scale, by, x + mw + 10 * scale, by + 12 * scale), fill=color)
            d.polygon([(x - 4, base - mh), (x + mw + 4, base - mh), (x + mw // 2, base - mh - int(70 * scale))], fill=color)
            x += mw + int(rnd.randint(40, 110) * scale)
        else:                                             # low arcade with arches (no fill inside arches)
            aw = int(rnd.randint(200, 320) * scale)
            ah = int(rnd.randint(70, 110) * scale)
            d.rectangle((x, base - ah, x + aw, base), fill=color)
            x += aw + int(rnd.randint(0, 40) * scale)
    return img


def lantern_sprite():
    """A fanoos-style lantern with warm glow, pivot at the top centre of the image."""
    w, h = 180, 420
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((10, 190, w - 10, 390), fill=(255, 190, 90, 120))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(26)))
    d = ImageDraw.Draw(img)
    cx = w // 2
    d.line((cx, 0, cx, 170), fill=(*GOLD, 255), width=3)                       # chain
    d.polygon([(cx - 22, 170), (cx + 22, 170), (cx + 34, 200), (cx - 34, 200)], fill=(*GOLD, 255))
    d.polygon([(cx - 40, 200), (cx + 40, 200), (cx + 50, 300), (cx, 350), (cx - 50, 300)], fill=(255, 214, 140, 235))
    for k in (-25, 0, 25):
        d.line((cx + k * 0.8, 200, cx + k * 1.4, 305), fill=(*GOLD, 255), width=4)
    d.line((cx - 50, 300, cx + 50, 300), fill=(*GOLD, 255), width=5)
    d.polygon([(cx - 50, 300), (cx + 50, 300), (cx, 350)], outline=(*GOLD, 255))
    d.polygon([(cx - 8, 350), (cx + 8, 350), (cx, 382)], fill=(*GOLD, 255))
    return img


def vignette():
    img = Image.new("L", (W // 4, H // 4), 0)
    d = ImageDraw.Draw(img)
    for i in range(60):
        d.rectangle((i, i, W // 4 - i, H // 4 - i), outline=int(150 * (1 - i / 60) ** 2))
    a = img.resize((W, H)).filter(ImageFilter.GaussianBlur(30))
    v = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    v.putalpha(a)
    # extra darkening behind the caption zone for readability
    band = Image.new("L", (W, H), 0)
    ImageDraw.Draw(band).rectangle((0, 1040, W, 1560), fill=90)
    band = band.filter(ImageFilter.GaussianBlur(80))
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shade.putalpha(band)
    v.alpha_composite(shade)
    # dark footer panel so the reference and labels stay readable over the skyline
    foot = Image.new("L", (W, H), 0)
    ImageDraw.Draw(foot).rectangle((0, 1600, W, H), fill=200)
    foot = foot.filter(ImageFilter.GaussianBlur(40))
    panel = Image.new("RGBA", (W, H), (8, 12, 12, 0))
    panel.putalpha(foot)
    v.alpha_composite(panel)
    return v


# ---------------------------------------------------------------- captions
def caption_chunks(timeline, max_words=6):
    """Split each spoken part into caption chunks; time words by their length."""
    chunks = []
    for seg in timeline["segments"]:
        words = seg["roman"].split()
        if not words:
            continue
        groups, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) >= max_words or (len(cur) >= 3 and w[-1] in ",.;:!?"):
                groups.append(cur)
                cur = []
        if cur:
            if groups and len(cur) <= 2:
                groups[-1] += cur
            else:
                groups.append(cur)
        total = sum(len(w) + 2 for w in words)
        t, span = seg["start"], seg["end"] - seg["start"]
        for g in groups:
            times = []
            for w in g:
                dt = span * (len(w) + 2) / total
                times.append((t, t + dt))
                t += dt
            chunks.append({"kind": seg["kind"], "words": g, "times": times})
    return chunks


class CaptionPainter:
    def __init__(self):
        self.font = font("LuckiestGuy-Regular.ttf", 74)
        self.cache = {}

    def image(self, words, active):
        key = (tuple(words), active)
        if key in self.cache:
            return self.cache[key]
        f, maxw = self.font, 940
        tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        lines, cur = [], []
        for i, w in enumerate(words):
            trial = " ".join(x for _, x in cur + [(i, w)])
            if cur and tmp.textlength(trial, font=f) > maxw:
                lines.append(cur)
                cur = []
            cur.append((i, w))
        lines.append(cur)
        lh = 92
        img = Image.new("RGBA", (W, lh * len(lines) + 30), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for li, line in enumerate(lines):
            text = " ".join(w for _, w in line)
            x = (W - tmp.textlength(text, font=f)) / 2
            for i, w in line:
                col = GOLD if i == active else (255, 255, 255)
                d.text((x, 10 + li * lh), w, font=f, fill=col, stroke_width=7, stroke_fill=(20, 20, 20))
                x += tmp.textlength(w + " ", font=f)
        self.cache[key] = img
        return img


# ---------------------------------------------------------------- Quran Arabic text
def quran_font(size):
    """KFGQPC Uthmanic Hafs (Madinah Mushaf) font, loaded from the quran-text package (not committed)."""
    from PIL import features
    import quran_text_data
    if not features.check("raqm"):
        raise RuntimeError("Pillow has no Raqm text shaping; Arabic would render wrongly. Install libraqm/libfribidi.")
    path = Path(quran_text_data.__file__).parent / "UthmanicHafs-v-3.0.ttf"
    return ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.RAQM)


class ArabicPager:
    """Lays the ayah out in right-to-left lines and splits it into pages shown in turn over a time span."""

    def __init__(self, text, size, max_lines, panel_alpha):
        self.font = quran_font(size)
        self.line_h = int(size * 1.75)
        self.panel_alpha = panel_alpha
        words = text.replace("\u2009", " ").split()
        lines, cur = [], []
        for w in words:
            trial = " ".join(cur + [w])
            box = self.font.getbbox(trial, direction="rtl", stroke_width=2)
            if cur and box[2] - box[0] > 900:
                lines.append(" ".join(cur))
                cur = []
            cur.append(w)
        if cur:
            lines.append(" ".join(cur))
        n = -(-len(lines) // max_lines)                       # pages, lines spread evenly
        per = -(-len(lines) // n)
        self.pages = [lines[i:i + per] for i in range(0, len(lines), per)]
        sizes = [sum(len(x) for x in p) for p in self.pages]
        total = sum(sizes)
        self.cum = [sum(sizes[:i]) / total for i in range(len(sizes) + 1)]
        self.cache = {}

    def image(self, idx):
        if idx not in self.cache:
            page = self.pages[idx]
            h = self.line_h * len(page) + 60
            img = Image.new("RGBA", (W, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((40, 0, W - 40, h), radius=36, fill=(6, 14, 14, self.panel_alpha))
            for i, line in enumerate(page):
                d.text((W // 2, 30 + self.line_h * i + self.line_h // 2), line, font=self.font, fill=(250, 238, 205),
                       anchor="mm", direction="rtl", stroke_width=2, stroke_fill=(20, 20, 20))
            self.cache[idx] = img
        return self.cache[idx]

    def at(self, t, start, end):
        """(image, alpha) for time t within [start, end], or None outside it."""
        if not (start - 0.1 <= t <= end + 0.3) or end <= start:
            return None
        frac = (t - start) / (end - start)
        idx = max(0, min(len(self.pages) - 1, next((i for i in range(len(self.pages)) if frac < self.cum[i + 1]), len(self.pages) - 1)))
        page_start = start + self.cum[idx] * (end - start)
        alpha = ease((t - page_start + 0.05) / 0.35) * (1 - ease((t - end) / 0.3))
        return self.image(idx), alpha


def paste_faded(frame, img, x, y, alpha):
    if alpha <= 0:
        return
    if alpha < 0.999:
        img = img.copy()
        img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
    frame.alpha_composite(img, dest=(x, y))


# ---------------------------------------------------------------- main
def main():
    item = json.loads((OUT / "daily_scripts.json").read_text(encoding="utf-8"))[0]
    tl = json.loads((OUT / "timeline.json").read_text(encoding="utf-8"))
    quran = item.get("series") == "quran"
    number = int(item["surah"] if quran else item["hadith_number"])
    theme = THEMES[number % len(THEMES)]
    rnd = random.Random(number)

    sky = sky_layer(theme)
    pattern = pattern_layer(number)
    far = skyline(1900, 760, theme["far"], number * 7 + 1, 0.8)
    near = skyline(2100, 620, theme["near"], number * 7 + 2, 1.05)
    lantern = lantern_sprite()
    lanterns = [(150 + rnd.randint(-30, 30), rnd.uniform(0.75, 1.0), rnd.uniform(0, 6.28)),
                (W - 150 + rnd.randint(-30, 30), rnd.uniform(0.6, 0.85), rnd.uniform(0, 6.28))]
    stars = [(rnd.randint(0, W), rnd.randint(0, 1000), rnd.uniform(1.0, 2.8), rnd.uniform(0, 6.28)) for _ in range(170)]
    dust = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(0.6, 2.2), rnd.uniform(14, 40)) for _ in range(70)]
    vig = vignette()
    caps = caption_chunks(tl)
    painter = CaptionPainter()

    f_brand, f_tag = font("Cinzel-VF.ttf", 70, 700), font("Poppins-SemiBold.ttf", 26)
    f_badge, f_ref = font("Poppins-ExtraBold.ttf", 34), font("Poppins-SemiBold.ttf", 34)
    f_title, f_sub = font("Cinzel-VF.ttf", 120, 700), font("Poppins-SemiBold.ttf", 40)
    f_note = font("Poppins-SemiBold.ttf", 24)
    topic = (item.get("topic") or "").strip()
    tagline = "QURAN · AYAT BA AYAT" if quran else "EVERY HADITH. A TIMELESS REMINDER."
    if quran:
        title_big = f"AYAT {item['ayah']}"
        title_lines = [f"Surah {item['surah_name']}", item["surah_meaning"]]
        segs = tl["segments"]
        rec = next((x for x in segs if x["kind"] == "recitation"), None)
        mean = [x for x in segs if x["kind"] in ("label", "meaning")]
        big_ar = ArabicPager(item["arabic"], 74, 6, 120) if rec else None
        small_ar = ArabicPager(item["arabic"], 50, 4, 150) if mean else None
    else:
        title_big = f"HADITH {number}"
        title_lines = ["Sahih al-Bukhari"] + ([topic[:38]] if topic else [])

    duration = tl["duration"]
    frames = int(duration * FPS)
    final = OUT / "final_videos" / f"{item['content_id']}.mp4"
    final.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", tl["audio"], "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(final),
    ], stdin=subprocess.PIPE)

    intro_end = next((s["end"] for s in tl["segments"] if s["kind"] == "intro"), 2.0)
    cover = None
    for fi in range(frames):
        t = fi / FPS
        frame = sky.copy()
        d = ImageDraw.Draw(frame)
        # stars twinkle (upper sky only)
        for (sx, sy, sr, ph) in stars:
            a = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 1.7 + ph))
            c = lerp(theme["sky"][0], IVORY, a)
            d.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=c)
        if theme["moon"]:
            mx, my = 760, 330
            d.ellipse((mx - 70, my - 70, mx + 70, my + 70), fill=(250, 236, 200))
            d.ellipse((mx - 42, my - 84, mx + 98, my + 56), fill=lerp(theme["sky"][0], theme["sky"][1], 0.25))
        else:                                             # rising sun glow
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(g).ellipse((W / 2 - 260, 1050 - 260 - t * 3, W / 2 + 260, 1050 + 260 - t * 3), fill=(255, 210, 140, 90))
            frame.alpha_composite(g.filter(ImageFilter.GaussianBlur(60)) if fi == 0 or fi % 6 == 0 else g)
        # geometric pattern drifting
        ox, oy = int(120 + 60 * math.sin(t * 0.12)), int(120 + t * 1.5) % 240
        frame.alpha_composite(pattern.crop((ox, oy, ox + W, oy + H)))
        # parallax skylines
        frame.alpha_composite(far, dest=(-int(t * 6) % 400 - 400 + 0, H - 760 - 260))
        frame.alpha_composite(near, dest=(-int(t * 13) % 500 - 500 + 0, H - 620))
        # gold dust rising
        for (px, py, pr, spd) in dust:
            y = (py - t * spd) % H
            x = px + 12 * math.sin(t * 0.8 + py)
            d.ellipse((x - pr, y - pr, x + pr, y + pr), fill=(240, 200, 110))
        # swaying lanterns
        for (lx, sc, ph) in lanterns:
            ang = 6 * math.sin(t * 1.1 + ph)
            spr = lantern.resize((int(180 * sc), int(420 * sc))).rotate(ang, center=(90 * sc, 0), resample=Image.BICUBIC)
            frame.alpha_composite(spr, dest=(int(lx - 90 * sc), 0))
        frame.alpha_composite(vig)
        d = ImageDraw.Draw(frame)

        # brand header
        d.text((W // 2, 120), "DEENIFY", font=f_brand, fill=GOLD, anchor="mm")
        d.text((W // 2, 178), tagline, font=f_tag, fill=IVORY, anchor="mm")
        if item.get("episode_label"):
            bw = d.textlength(item["episode_label"].upper(), font=f_badge) + 70
            d.rounded_rectangle((W / 2 - bw / 2, 230, W / 2 + bw / 2, 296), radius=33, fill=GOLD)
            d.text((W // 2, 263), item["episode_label"].upper(), font=f_badge, fill=MIDNIGHT, anchor="mm")

        # opening title card over the intro
        k = 1 - ease((t - intro_end + 0.3) / 0.6)
        if k > 0:
            title = Image.new("RGBA", (W, 560), (0, 0, 0, 0))
            td = ImageDraw.Draw(title)
            s = 0.92 + 0.08 * ease(t / 0.8)
            ft = font("Cinzel-VF.ttf", int(120 * s), 700)
            td.text((W // 2, 120), title_big, font=ft, fill=GOLD, anchor="mm", stroke_width=3, stroke_fill=MIDNIGHT)
            for li, line in enumerate(title_lines):
                td.text((W // 2, 245 + 70 * li), line[:38], font=f_sub, fill=IVORY, anchor="mm")
            title.putalpha(title.getchannel("A").point(lambda v: int(v * k * ease(t / 0.4))))
            frame.alpha_composite(title, dest=(0, 560))

        # Quran: the ayah in Arabic, large during the recitation, smaller above the captions during the meaning
        if quran:
            if big_ar:
                shown = big_ar.at(t, rec["start"], rec["end"])
                if shown:
                    img, a = shown
                    paste_faded(frame, img, 0, 1000 - img.height // 2, a)
            if small_ar:
                shown = small_ar.at(t, mean[0]["start"], mean[-1]["end"])
                if shown:
                    img, a = shown
                    paste_faded(frame, img, 0, 430, a)

        # word-by-word captions
        for c in caps:
            s0, e0 = c["times"][0][0], c["times"][-1][1]
            if s0 - 0.05 <= t <= e0 + 0.12:
                active = next((i for i, (a, b) in enumerate(c["times"]) if a <= t < b), len(c["words"]) - 1)
                cimg = painter.image(c["words"], active)
                y = 1180 - cimg.height // 2
                frame.alpha_composite(cimg, dest=(0, y))
                break

        # footer
        d.line((180, 1640, W - 180, 1640), fill=GOLD, width=3)
        d.text((W // 2, 1690), item["reference"], font=f_ref, fill=GOLD, anchor="mm")
        if item.get("screen_note"):
            d.text((W // 2, 1745), item["screen_note"], font=f_note, fill=IVORY, anchor="mm")
        if item.get("next_label") and t > duration - 4:
            d.text((W // 2, 1800), item["next_label"].upper(), font=f_badge, fill=GOLD, anchor="mm")

        rgb = frame.convert("RGB")
        if cover is None and t >= intro_end + 0.8:
            cover = rgb
        ff.stdin.write(rgb.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg failed while encoding the Short")
    (cover or rgb).save(OUT / "final_videos" / f"{item['content_id']}-cover.jpg", quality=90)

    items = [item]
    item["final_video"] = str(final)
    (OUT / "daily_scripts.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Rendered cinematic Short ({theme['name']}, {duration:.1f}s): {final}")


if __name__ == "__main__":
    main()
