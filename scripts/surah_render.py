"""Render a landscape (1920x1080) full-surah video fast enough for hours of audio.

Instead of drawing every frame in Python, the scene is split in two:
  1. a 16-second seamlessly looping animated background (sky, stars, crescent, mosque skyline,
     swaying lanterns, gold dust), drawn once with the same art as the Shorts;
  2. one transparent "screen" image per text change (title card, the ayah in Arabic, Hinglish
     caption lines, header and footer).
ffmpeg loops (1), lays the screens (2) over it at the right times and adds the audio in one pass.
Also writes a YouTube thumbnail and chapter list.
"""
import json
import math
import random
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import render_cinematic as rc

OUT = Path("output")
W, H, FPS, LOOP = 1920, 1080, 24, 16
GOLD, IVORY, MIDNIGHT = rc.GOLD, rc.IVORY, rc.MIDNIGHT
rc.W, rc.H = W, H        # reuse the Shorts art at landscape size


def font(name, size, weight=None):
    return rc.font(name, size, weight)


def quran_font(size):
    """KFGQPC Uthmanic Hafs (Madinah Mushaf) font from the quran-text package (not committed: licence)."""
    from PIL import features
    import quran_text_data
    if not features.check("raqm"):
        raise RuntimeError("Pillow has no Raqm text shaping; Arabic would render wrongly. Install libraqm/libfribidi.")
    path = Path(quran_text_data.__file__).parent / "UthmanicHafs-v-3.0.ttf"
    return ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.RAQM)


# ---------------------------------------------------------------- 1. looping background
def background_loop(theme, seed, path):
    rnd = random.Random(seed)
    sky = rc.sky_layer(theme)
    pattern = rc.pattern_layer(seed).crop((120, 120, 120 + W, 120 + H))
    far = rc.skyline(2400, 600, theme["far"], seed * 7 + 1, 0.7).crop((200, 0, 200 + W, 600))
    near = rc.skyline(2400, 480, theme["near"], seed * 7 + 2, 0.85).crop((100, 0, 100 + W, 480))
    lantern = rc.lantern_sprite()
    base = sky.copy()
    base.alpha_composite(pattern)
    stars = [(rnd.randint(0, W), rnd.randint(0, 620), rnd.uniform(1.0, 2.6), rnd.randint(1, 3), rnd.uniform(0, 6.28))
             for _ in range(220)]
    dust = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(0.6, 2.0), rnd.choice([1, 2])) for _ in range(60)]
    lanterns = [(420, 0.6, 0.0), (W - 420, 0.5, 2.1)]
    frames = LOOP * FPS
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                           "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE)
    for fi in range(frames):
        ph = 2 * math.pi * fi / frames                     # every motion repeats exactly once per loop
        frame = base.copy()
        d = ImageDraw.Draw(frame)
        for sx, sy, sr, k, p in stars:
            a = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(k * ph + p))
            d.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=rc.lerp(theme["sky"][0], IVORY, a))
        if theme["moon"]:
            mx, my = 1560, 250
            d.ellipse((mx - 62, my - 62, mx + 62, my + 62), fill=(250, 236, 200))
            d.ellipse((mx - 37, my - 74, mx + 87, my + 50), fill=rc.lerp(theme["sky"][0], theme["sky"][1], 0.2))
        frame.alpha_composite(far, dest=(0, H - 600 - 170))
        frame.alpha_composite(near, dest=(0, H - 480))
        for px, py, pr, k in dust:
            y = (py - H * k * fi / frames) % H
            x = px + 10 * math.sin(ph + py)
            d.ellipse((x - pr, y - pr, x + pr, y + pr), fill=(240, 200, 110))
        for lx, sc, p in lanterns:
            spr = lantern.resize((int(180 * sc), int(420 * sc))).rotate(5 * math.sin(2 * ph + p), center=(90 * sc, 0),
                                                                        resample=Image.BICUBIC)
            frame.alpha_composite(spr, dest=(int(lx - 90 * sc), 0))
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError("ffmpeg failed on the background loop")


# ---------------------------------------------------------------- 2. text screens
def shade():
    """Darkening behind the text area so it reads over any theme."""
    from PIL import ImageFilter
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((110, 200, W - 110, 900), radius=60, fill=150)
    ImageDraw.Draw(m).rectangle((0, 960, W, H), fill=200)
    m = m.filter(ImageFilter.GaussianBlur(50))
    img = Image.new("RGBA", (W, H), (6, 12, 14, 0))
    img.putalpha(m)
    return img


def wrap(text, f, maxw, rtl=False):
    lines, cur = [], []
    for w in text.split():
        trial = " ".join(cur + [w])
        box = f.getbbox(trial, direction="rtl") if rtl else f.getbbox(trial)
        if cur and box[2] - box[0] > maxw:
            lines.append(" ".join(cur))
            cur = []
        cur.append(w)
    if cur:
        lines.append(" ".join(cur))
    return lines


def pages(lines, per):
    n = -(-len(lines) // per)
    k = -(-len(lines) // n)
    return [lines[i:i + k] for i in range(0, len(lines), k)]


def caption_chunks(roman, max_words=13):
    words, chunks, cur = roman.split(), [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or (len(cur) >= 6 and w[-1] in ",.;:!?"):
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        if chunks and len(cur) <= 3:
            chunks[-1] += " " + " ".join(cur)
        else:
            chunks.append(" ".join(cur))
    return chunks


class Screens:
    def __init__(self, item, workdir):
        self.item, self.dir = item, workdir
        self.dir.mkdir(parents=True, exist_ok=True)
        self.base = shade()
        self.f_brand = font("Cinzel-VF.ttf", 44, 700)
        self.f_head = font("Poppins-SemiBold.ttf", 34)
        self.f_count = font("Poppins-ExtraBold.ttf", 30)
        self.f_note = font("Poppins-SemiBold.ttf", 24)
        self.f_cap = font("Poppins-SemiBold.ttf", 50)
        self.f_title = font("Cinzel-VF.ttf", 110, 700)
        self.f_sub = font("Poppins-SemiBold.ttf", 44)
        self.ar_big = quran_font(70)
        self.ar_small = quran_font(52)
        self.ar_title = quran_font(120)
        self.ar_head = quran_font(40)
        self.cache = {}

    def frame(self, ayah):
        img = self.base.copy()
        d = ImageDraw.Draw(img)
        it = self.item
        d.text((70, 60), "DEENIFY", font=self.f_brand, fill=GOLD, anchor="lm")
        label = f"Surah {it['surah_name']}  ·  "
        lw = d.textlength(label, font=self.f_head)
        aw = self.ar_head.getlength(it["surah_name_arabic"], direction="rtl")
        x0 = W / 2 - (lw + aw) / 2
        d.text((x0, 60), label, font=self.f_head, fill=IVORY, anchor="lm")
        d.text((x0 + lw, 58), it["surah_name_arabic"], font=self.ar_head, fill=IVORY, anchor="lm", direction="rtl")
        if ayah:
            label = f"AYAT {ayah} / {it['ayat_count']}"
            bw = d.textlength(label, font=self.f_count) + 50
            d.rounded_rectangle((W - 70 - bw, 34, W - 70, 88), radius=27, fill=GOLD)
            d.text((W - 70 - bw / 2, 61), label, font=self.f_count, fill=MIDNIGHT, anchor="mm")
        d.line((560, 1000, W - 560, 1000), fill=GOLD, width=2)
        d.text((W // 2, 1040), it["screen_note"], font=self.f_note, fill=IVORY, anchor="mm")
        return img, d

    def arabic(self, d, lines, f, cy, line_h):
        top = cy - line_h * len(lines) / 2
        for i, line in enumerate(lines):
            d.text((W // 2, top + line_h * (i + 0.5)), line, font=f, fill=(250, 238, 205), anchor="mm",
                   direction="rtl", stroke_width=2, stroke_fill=(20, 20, 20))

    def caption(self, d, text, cy):
        lines = wrap(text, self.f_cap, 1640)
        for i, line in enumerate(lines):
            d.text((W // 2, cy + 70 * (i - (len(lines) - 1) / 2)), line, font=self.f_cap, fill=(255, 255, 255),
                   anchor="mm", stroke_width=4, stroke_fill=(15, 15, 15))

    def save(self, key, img):
        p = self.dir / f"{len(self.cache):05d}.png"
        img.save(p, compress_level=1)
        self.cache[key] = p
        return p

    def get(self, key, ayah=0, ar_lines=None, big=True, cap=None, title=False, outro=None):
        if key in self.cache:
            return self.cache[key]
        img, d = self.frame(ayah)
        it = self.item
        if title:
            d.text((W // 2, 360), it["surah_name_arabic"], font=self.ar_title, fill=GOLD, anchor="mm", direction="rtl")
            d.text((W // 2, 530), f"SURAH {it['surah_name'].upper()}", font=self.f_title, fill=GOLD, anchor="mm",
                   stroke_width=3, stroke_fill=MIDNIGHT)
            d.text((W // 2, 640), f"{it['surah_meaning']}  ·  {it['ayat_count']} Ayat  ·  {it['revelation']}",
                   font=self.f_sub, fill=IVORY, anchor="mm")
            d.text((W // 2, 730), "Arabic tilawat · Urdu tarjuma · Hinglish", font=self.f_sub, fill=IVORY, anchor="mm")
        if ar_lines:
            if big:
                self.arabic(d, ar_lines, self.ar_big, 560, 128)
            else:
                self.arabic(d, ar_lines, self.ar_small, 420, 94)
        if cap:
            self.caption(d, cap, 790)
        if outro:
            d.text((W // 2, 460), f"SURAH {it['surah_name'].upper()}", font=self.f_title, fill=GOLD, anchor="mm",
                   stroke_width=3, stroke_fill=MIDNIGHT)
            self.caption(d, outro, 680)
        return self.save(key, img)


def build_screens(item, tl, sc):
    """[(start_time, png)] covering the whole video."""
    segs = tl["segments"]
    ayat = {a["ayah"]: a for a in item["ayat"]}
    bism = item["ayat"][0]["arabic"] if item["surah"] == 1 else None
    events = [(0.0, sc.get("title", title=True))]
    big_pages = {}
    for seg in segs:
        k, a, s0, s1 = seg["kind"], seg["ayah"], seg["start"], seg["end"]
        if k == "intro":
            continue
        if k == "bismillah":
            text = bism or "بِسۡمِ ٱللَّهِ ٱلرَّحۡمَٰنِ ٱلرَّحِيمِ"
            events.append((s0, sc.get("bismillah", ar_lines=[text], big=True)))
        elif k == "recitation":
            if a not in big_pages:
                big_pages[a] = pages(wrap(ayat[a]["arabic"].replace(" ", " "), sc.ar_big, 1700, True), 4)
            pg = big_pages[a]
            weights = [sum(len(x) for x in p) for p in pg]
            t = s0
            for i, p in enumerate(pg):
                events.append((t, sc.get(("rec", a, i), ayah=a, ar_lines=p, big=True)))
                t += (s1 - s0) * weights[i] / sum(weights)
        elif k == "meaning":
            small = pages(wrap(ayat[a]["arabic"].replace(" ", " "), sc.ar_small, 1700, True), 3)
            # the small Arabic pages share the ayah's whole meaning time; captions follow each sentence
            msegs = [x for x in segs if x["kind"] == "meaning" and x["ayah"] == a]
            m0, m1 = msegs[0]["start"], msegs[-1]["end"]
            chunks = caption_chunks(seg["roman"])
            total = sum(len(c) for c in chunks) or 1
            t = s0
            for ci, c in enumerate(chunks):
                frac = min(0.999, max(0.0, (t - m0) / max(0.001, m1 - m0)))
                pi = min(len(small) - 1, int(frac * len(small)))
                events.append((t, sc.get(("mean", a, pi, c), ayah=a, ar_lines=small[pi], big=False, cap=c)))
                t += (s1 - s0) * len(c) / total
        elif k == "outro":
            events.append((s0, sc.get("outro", outro=seg["roman"])))
    events.sort(key=lambda e: e[0])
    return events


def chapters(item, tl):
    """YouTube chapters (first at 0:00, ascending, >= 10 s apart), at most ~60 lines."""
    starts = {}
    for seg in tl["segments"]:
        if seg["kind"] == "recitation" and seg["ayah"] not in starts:
            starts[seg["ayah"]] = seg["start"]
    n = item["ayat_count"]
    step = max(1, -(-n // 60))

    def ts(t):
        t = int(t)
        h, m, s = t // 3600, t % 3600 // 60, t % 60
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

    out, last = ["0:00 Surah introduction"], 0
    for a in range(1, n + 1, step):
        if a in starts and starts[a] - last >= 10:
            b = min(n, a + step - 1)
            out.append(f"{ts(starts[a])} Ayat {a}" + (f"–{b}" if b > a else ""))
            last = starts[a]
    if tl["duration"] - last > 20:
        out.append(f"{ts(tl['duration'] - 15)} Dua / next surah")
    return out if len(out) >= 3 else []


THUMB_TEMPLATE = Path("assets/thumbnail_template.png")   # owner's design: Quran on rehal, lanterns, badge, credits
# One hook is picked at random for each surah (fixed per surah, so a re-run gives the same thumbnail).
THUMB_HOOKS = [
    (["DILON KA SUKOON"], "Allah ki yaad se dilon ko sukoon milta hai (13:28)"),
    (["Kya aap bhi ghar mein", "sukoon chahte hain?"], "Suniye aur samjhiye, har ayat ka matlab"),
]


def _glow_text(img, xy, text, f, fill, stroke=3):
    from PIL import ImageFilter
    g = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).text(xy, text, font=f, fill=(0, 0, 0, 220), anchor="mm", stroke_width=stroke + 6, stroke_fill=(0, 0, 0, 220))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(img).text(xy, text, font=f, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=(20, 16, 10))


def _fit(d, text, name, size, maxw, weight=None, floor=20):
    f = font(name, size, weight)
    while d.textlength(text, font=f) > maxw and size > floor:
        size -= 2
        f = font(name, size, weight)
    return f


def thumbnail(item, path, theme=None):
    import random
    gold, white = (232, 196, 108), (255, 255, 255)
    img = Image.open(THUMB_TEMPLATE).convert("RGBA")
    d = ImageDraw.Draw(img)
    hook, sub = random.Random(f"deenify-surah-{item['surah']}").choice(THUMB_HOOKS)
    item["thumbnail_hook"] = " ".join(hook)
    fh = font("Poppins-ExtraBold.ttf", 46 if len(hook) == 1 else 40)
    for i, line in enumerate(hook):
        _glow_text(img, (975, 185 - 46 * (len(hook) - 1 - i)), line, fh, white)
    _glow_text(img, (1000, 228), sub, _fit(d, sub, "Poppins-SemiBold.ttf", 24, 560), gold, stroke=2)
    _glow_text(img, (1000, 293), "SURAH", font("Cinzel-VF.ttf", 88, 700), gold)
    name = item["surah_name"].upper()
    _glow_text(img, (1000, 382), name, _fit(d, name, "Cinzel-VF.ttf", 88, 610, 700, 50), gold)
    meta = f"{item['surah_meaning']} • {item['ayat_count']} Ayat • {item['revelation']} • Arabic Tilawat"
    if d.textlength(meta, font=font("Poppins-SemiBold.ttf", 26)) > 620:
        meta = f"{item['surah_meaning']} • {item['ayat_count']} Ayat • {item['revelation']}"
    _glow_text(img, (1000, 456), meta, _fit(d, meta, "Poppins-SemiBold.ttf", 30, 620, floor=22), white, stroke=2)
    img.convert("RGB").save(path, quality=92)


def main():
    item = json.loads((OUT / "daily_scripts.json").read_text(encoding="utf-8"))[0]
    tl = json.loads((OUT / "timeline.json").read_text(encoding="utf-8"))
    n, duration = item["surah"], tl["duration"]
    theme = rc.THEMES[n % len(rc.THEMES)]
    work = OUT / "render"
    work.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    bg = work / "background.mp4"
    background_loop(theme, n, bg)
    sc = Screens(item, work / "screens")
    events = build_screens(item, tl, sc)
    print(f"Background loop + {len(sc.cache)} text screens ({len(events)} changes) in {time.time() - t0:.0f}s")

    lines = ["ffconcat version 1.0"]
    for i, (t, png) in enumerate(events):
        end = events[i + 1][0] if i + 1 < len(events) else duration
        lines += [f"file '{png.resolve()}'", f"duration {max(0.05, end - t):.3f}"]
    lines.append(f"file '{events[-1][1].resolve()}'")
    concat = work / "screens.ffconcat"
    concat.write_text("\n".join(lines) + "\n", encoding="utf-8")

    final = OUT / "final_videos" / f"{item['content_id']}.mp4"
    final.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stats_period", "60", "-stats",
        "-stream_loop", "-1", "-i", str(bg),
        "-f", "concat", "-safe", "0", "-i", str(concat),
        "-i", tl["audio"],
        "-filter_complex", f"[1:v]fps={FPS},format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,format=yuv420p[v]",
        "-map", "[v]", "-map", "2:a", "-t", f"{duration:.3f}", "-r", str(FPS),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-g", str(FPS * 10),
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(final),
    ], check=True)
    took = time.time() - t0
    print(f"Encoded {duration / 60:.1f} min of video in {took / 60:.1f} min ({duration / max(took, 1):.1f}x real time)")

    thumb = OUT / "final_videos" / f"{item['content_id']}-thumbnail.jpg"
    thumbnail(item, thumb, theme)
    chap = chapters(item, tl)
    desc = [
        f"Surah {item['surah_name']} ({item['surah_meaning']}) — Surah {n}, {item['ayat_count']} ayat, {item['revelation']}.",
        "Har ayat pehle Arabic tilawat mein, phir Urdu tarjuma (awaaz) aur Hinglish (screen par).", "",
        "Tarjuma: Maulana Sayyid Abul A'la Maududi (Tafheem-ul-Quran). Tilawat: Mishary Rashid Alafasy.",
        "The Urdu narration is a computer (AI) voice reading the published translation; the translation itself is not AI.",
        f"Read along: {item['source']}", "",
    ]
    if chap:
        desc += ["Chapters:"] + chap + [""]
    desc += ["DEENIFY — har Jumma ek mukammal Surah, 12 baje (IST).",
             f"#Quran #Surah{item['surah_name'].replace('-', '').replace(chr(39), '')} #QuranUrduTarjuma #Hinglish #DEENIFY"]
    item.update({"final_video": str(final), "thumbnail": str(thumb), "duration": duration,
                 "youtube_description": "\n".join(desc)[:4900]})
    (OUT / "daily_scripts.json").write_text(json.dumps([item], ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Rendered {final} ({duration / 60:.1f} min, {theme['name']}).")


if __name__ == "__main__":
    main()
