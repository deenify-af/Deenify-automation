"""Pick the next ayah in strict order and build its script (Quran ayat series).

Writes output/daily_scripts.json in the same shape the renderer and uploaders use, with
"series": "quran". The Arabic, Urdu and Roman Urdu come unchanged from
data/quran/quran_maududi.json. The spoken intro/outro lines are fixed channel narration
around the ayah, never part of the translation.
"""
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from quran_queue import TRANSLATION_STATUS, load_quran, load_state, upcoming

OUT = Path("output")
SLOT_CRONS = {"30 18 * * *": "00:00", "30 0 * * *": "06:00", "30 6 * * *": "12:00", "30 12 * * *": "18:00"}
TRANSLATOR = "Tarjuma: Maulana Maududi (Tafheem-ul-Quran)"


def frame(item):
    s, a, part, total, mode = item["surah"], item["ayah"], item["part"], item["total_parts"], item["mode"]
    name_ar, name = item["surah_name_arabic"], item["surah_name"]
    intro_ur, intro_ro = f"سورۃ {name_ar}، آیت نمبر {a}۔", f"Surah {name}, Ayat {a}."
    if mode == "tarjuma":
        intro_ur, intro_ro = f"سورۃ {name_ar}، آیت نمبر {a} کا ترجمہ۔", f"Surah {name}, Ayat {a} ka tarjuma."
    last_of_quran = (s, a) == (114, 6)
    if mode == "tilawat":
        outro_ur = "اس آیت کا ترجمہ اگلی ویڈیو میں، ان شاء اللہ۔"
        outro_ro = "Is ayat ka tarjuma agli video mein, In sha Allah."
        next_label = "Tarjuma agli video mein"
    elif last_of_quran:
        outro_ur, outro_ro, next_label = "الحمد للہ، قرآن مجید مکمل ہوا۔", "Alhamdulillah, Quran Majeed mukammal hua.", "Quran mukammal"
    else:
        outro_ur = "اگلی آیت اگلی ویڈیو میں، ان شاء اللہ۔"
        outro_ro = "Agli ayat agli video mein, In sha Allah."
        next_label = "Agli ayat agli video mein"
    return {
        "intro_ur": intro_ur, "intro_roman": intro_ro,
        "tarjuma_ur": "ترجمہ:" if mode == "full" else "", "tarjuma_roman": "Tarjuma:" if mode == "full" else "",
        "outro_ur": outro_ur, "outro_roman": outro_ro, "next_label": next_label,
        "episode_label": {"tilawat": "Tilawat · Hissa 1/2", "tarjuma": "Tarjuma · Hissa 2/2"}.get(mode, ""),
    }


def main():
    state = load_state()
    override = os.environ.get("DEENIFY_START_OVERRIDE", "").strip()   # test builds only, e.g. 2:255 or 2:282:2
    if override:
        bits = [int(x) for x in override.split(":")]
        state = {**state, "next_surah": bits[0], "next_ayah": bits[1] if len(bits) > 1 else 1,
                 "next_part": bits[2] if len(bits) > 2 else 1}
    items = upcoming(state, load_quran(), 1)
    if not items:
        print("::notice title=Quran complete::All 6,236 ayat have been posted. Alhamdulillah.")
        raise SystemExit(1)
    item = items[0]
    s, a, part, total, mode = item["surah"], item["ayah"], item["part"], item["total_parts"], item["mode"]
    slot = SLOT_CRONS.get(os.environ.get("DEENIFY_SCHEDULE_CRON", ""), os.environ.get("DEENIFY_MANUAL_SLOT") or "manual")
    f = frame(item)
    reference = f"Surah {item['surah_name']} ({s}) | Ayat {a}"
    part_txt = {"tilawat": " | Tilawat (1/2)", "tarjuma": " | Tarjuma (2/2)"}.get(mode, "")
    source = f"https://quran.com/{s}/{a}"
    show_meaning = mode != "tilawat"
    desc_lines = [
        f"Surah {item['surah_name']} ({item['surah_meaning']}) — Ayat {s}:{a}{part_txt}", "",
        item["arabic"], "",
    ]
    if show_meaning:
        desc_lines += ["Urdu tarjuma:", item["urdu"], "", "Hinglish:", item["roman_urdu"], ""]
    else:
        desc_lines += ["Is ayat ka Urdu aur Hinglish tarjuma agli video (Hissa 2/2) mein.", ""]
    desc_lines += [
        f"{TRANSLATOR}. Recitation: Mishary Rashid Alafasy.",
        "Urdu narration is a computer (AI) voice reading the published translation.",
        f"Read the ayah: {source}", "",
        "DEENIFY — Quran, ayat ba ayat.",
        "#Quran #QuranTarjuma #UrduTarjuma #IslamicReminder #Shorts",
    ]
    title = f"Surah {item['surah_name']} {s}:{a}{part_txt} | Urdu + Hinglish Tarjuma #Shorts"
    ig_lines = [f"Surah {item['surah_name']} · Ayat {s}:{a}{part_txt.replace(' | ', ' · ')}", "", item["arabic"], ""]
    if show_meaning:
        ig_lines += [item["roman_urdu"][:1200], ""]
    ig_lines += [f"{TRANSLATOR}. Recitation: Mishary Rashid Alafasy.", f"Source: {source}", "",
                 "DEENIFY — Quran, ayat ba ayat.", "#quran #qurantarjuma #islamicreminder #islam #deen #muslim #reels"]
    result = {
        **item, **f, "series": "quran", "slot": slot,
        "date": datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat(),
        "reference": reference, "screen_note": TRANSLATOR, "source": source,
        "translation_status": TRANSLATION_STATUS,
        "youtube_title": title[:100], "youtube_description": "\n".join(desc_lines)[:4900],
        "youtube_tags": ["Quran", "Quran Tarjuma", "Urdu Tarjuma", f"Surah {item['surah_name']}", "Islamic Reminder", "DEENIFY"],
        "instagram_caption": "\n".join(ig_lines)[:2150],
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "daily_scripts.json").write_text(json.dumps([result], ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Next in order: Surah {s} ayat {a} ({mode}, part {part}/{total}) -> {item['content_id']}")


if __name__ == "__main__":
    main()
