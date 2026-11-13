"""Pick the next surah in order and write its script (weekly full-surah video).

Writes output/daily_scripts.json ([item], "series": "quran-surah"). The ayat (Arabic, Urdu, Roman Urdu)
are copied unchanged from data/quran/quran_maududi.json. The spoken intro and outro are fixed channel
narration, never part of the translation.
"""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from quran_queue import TRANSLATION_STATUS, content_id, load_state, load_surah

OUT = Path("output")
IST = ZoneInfo("Asia/Kolkata")
TRANSLATOR = "Tarjuma: Maulana Maududi (Tafheem-ul-Quran)"
RECITER = "Tilawat: Mishary Rashid Alafasy"


def next_friday_noon(now):
    """Next Friday 12:00 IST that is at least 30 minutes away."""
    t = now.astimezone(IST).replace(hour=12, minute=0, second=0, microsecond=0)
    t += timedelta(days=(4 - t.weekday()) % 7)
    if t - now < timedelta(minutes=30):
        t += timedelta(days=7)
    return t


def main():
    override = os.environ.get("DEENIFY_START_OVERRIDE", "").strip()   # test builds only, e.g. "112"
    n = int(override) if override else load_state()["next_surah"]
    if n > 114:
        print("::notice title=Quran complete::All 114 surahs have been posted. Alhamdulillah.")
        raise SystemExit(1)
    s = load_surah(n)
    name, name_ar, count = s["name"], s["name_arabic"], len(s["ayat"])
    nxt = load_surah(n + 1) if n < 114 else None
    if nxt:
        outro_ur = f"سورۃ {name_ar} مکمل ہوئی۔ اگلی سورۃ، سورۃ {nxt['name_arabic']}، اگلے جمعہ کو، ان شاء اللہ۔"
        outro_ro = f"Surah {name} mukammal hui. Agli Surah, Surah {nxt['name']}, agle Jumma ko, In sha Allah."
    else:
        outro_ur, outro_ro = "الحمد للہ، قرآن مجید مکمل ہوا۔", "Alhamdulillah, Quran Majeed mukammal hua."
    now = datetime.now(IST)
    publish_at = next_friday_noon(now)
    # Backup run: if this Friday's surah is already scheduled, do nothing (never schedule two in one week).
    if not override and os.environ.get("DEENIFY_PRIVACY") == "scheduled":
        done = [p for p in load_state()["published"] if p.get("publish_at")]
        target = publish_at.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ")
        if any(p["publish_at"] == target for p in done):
            print(f"This Friday's surah is already scheduled ({target}); nothing to do.")
            if os.environ.get("GITHUB_ENV"):
                with open(os.environ["GITHUB_ENV"], "a") as f:
                    f.write("DEENIFY_SKIP=1\n")
            return
    revelation = {"meccan": "Makki", "medinan": "Madani"}.get(s["revelation"], s["revelation"])
    item = {
        "series": "quran-surah", "content_id": content_id(n), "surah": n,
        "surah_name": name, "surah_name_arabic": name_ar, "surah_meaning": s["meaning"],
        "revelation": revelation, "ayat_count": count, "ayat": s["ayat"],
        "bismillah": n not in (1, 9),
        "intro_ur": f"سورۃ {name_ar}، اردو ترجمے کے ساتھ۔", "intro_roman": f"Surah {name}, Urdu tarjume ke saath.",
        "outro_ur": outro_ur, "outro_roman": outro_ro,
        "translation_status": TRANSLATION_STATUS, "screen_note": f"{TRANSLATOR}  ·  {RECITER}",
        "source": f"https://quran.com/{n}",
        "publish_at": publish_at.isoformat(), "date": now.date().isoformat(),
        "youtube_title": f"Surah {name} ({n}) | Full Surah with Urdu Tarjuma + Hinglish | Mishary Alafasy"[:100],
        "youtube_tags": ["Quran", f"Surah {name}", "Quran Urdu Tarjuma", "Urdu Translation", "Hinglish",
                         "Mishary Alafasy", "Tafheem ul Quran", "Maududi", "DEENIFY"],
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "daily_scripts.json").write_text(json.dumps([item], ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Next surah: {n} {name} ({count} ayat). Publishes {publish_at:%a %d %b %Y %H:%M} IST.")


if __name__ == "__main__":
    main()
