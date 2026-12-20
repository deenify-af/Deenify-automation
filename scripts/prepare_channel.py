"""Build one source-backed Short for either secondary DEENIFY channel.

Learnings: exact stored Maududi Urdu + repo-verified Roman Urdu for the next Quran ayah.
Sunnah: sequential Sahih al-Bukhari text from the repository, then Sahih Muslim Arabic
from a pinned public dataset; its Hindi/Roman translation is generated separately and labeled.
"""
import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(".")
OUT = ROOT / "output"
IST = ZoneInfo("Asia/Kolkata")
HADITH_API_COMMIT = "df57907be35291c91ad6a6691180e22ca9920784"
SLOT_CRONS = {
    "30 18 * * *": "00:00",
    "30 22 * * *": "04:00",
    "30 2 * * *": "08:00",
    "30 6 * * *": "12:00",
    "30 10 * * *": "16:00",
    "30 14 * * *": "20:00",
}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_calendar(slug):
    path = ROOT / "channels" / slug / "calendar.csv"
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_channel_state(slug):
    path = ROOT / "channels" / slug / "publish_state.json"
    if path.exists():
        return read_json(path)
    if slug == "sunnah-shorts":
        return {"next_index": 0, "next_collection": "bukhari", "next_hadith": 43, "next_episode": 1, "published": []}
    return {"next_index": 0, "published": []}


def flatten_quran():
    sys.path.insert(0, str(Path(__file__).parent))
    from quran_queue import load_surahs
    verses = []
    for surah in load_surahs():
        for ayah in surah["ayat"]:
            verses.append((surah, ayah))
    return verses


def quran_item(index, calendar_row):
    verses = flatten_quran()
    if index >= min(6000, len(verses)):
        raise RuntimeError("The 6,000-Short Quran plan is complete; no repeat content was selected.")
    surah, ayah = verses[index]
    s, a = int(surah["surah"]), int(ayah["ayah"])
    content_id = calendar_row["content_id"]
    reference = f"Qur'an {s}:{a}"
    source = f"https://quran.com/{s}/{a}"
    text_urdu, roman = ayah["urdu"].strip(), ayah["roman_urdu"].strip()
    if not text_urdu or not roman:
        raise RuntimeError(f"{reference} has no verified Urdu/Roman wording in the repository.")
    item = {
        "series": "quran-ayah",
        "channel_slug": "general-shorts",
        "channel_name": "Deenify Learnings",
        "channel_tagline": "QURAN · AMAL · ZINDAGI",
        "content_id": content_id,
        "sequence_index": index,
        "next_index": index + 1,
        "render_seed": index + 1,
        "surah": s,
        "ayah": a,
        "topic": calendar_row.get("topic", "Quran reflection"),
        "reference": reference,
        "source": source,
        "source_text_arabic": ayah["arabic"],
        "hindi_devanagari": text_urdu,
        "roman_hinglish_text": roman,
        "translation_status": "PUBLISHED_TRANSLATION_MAUDUDI",
        "translation_note": "Published Maududi Urdu translation; Roman Urdu is the repository-verified transliteration. The translation has not been scholar-verified for this video.",
        "screen_note": "Maududi tarjuma · Roman Urdu",
        "intro_hi": "",
        "intro_roman": "",
        "outro_hi": "",
        "outro_roman": "",
        "episode_label": f"Surah {surah['name']} · Ayah {a}",
        "next_label": "",
        "card_title": f"QURAN {s}:{a}",
        "card_subtitle": surah["name"],
        "youtube_title": f"Quran Reflection | Surah {s}:{a} | Deenify Learnings #Shorts",
        "youtube_description": (
            f"{reference}\n"
            "Urdu translation: Maulana Maududi (Tafheem-ul-Quran). Roman Urdu is a transliteration, "
            "not a new translation. This text has not been scholar-reviewed for this video.\n"
            f"Read the verse: {source}\n\n"
            "DEENIFY LEARNINGS — Quran reflections for everyday life.\n"
            "#Quran #QuranReflection #UrduTarjuma #DeenifyLearnings #Shorts"
        ),
        "youtube_tags": ["Quran", "Quran Reflection", "Urdu Tarjuma", "Deenify Learnings", "Shorts"],
        "slot": calendar_row.get("slot_ist", "manual"),
    }
    return item


def download_muslim(number):
    url = (
        "https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@"
        f"{HADITH_API_COMMIT}/editions/ara-muslim/{number}.json"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "DEENIFY source reader"})
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise RuntimeError(f"Hadith source returned HTTP {e.code}.") from None
    hadiths = payload.get("hadiths") or []
    if not hadiths:
        return None
    h = hadiths[0]
    return {
        "number": int(h.get("hadithnumber") or number),
        "text": str(h.get("text") or "").strip(),
        "section": (payload.get("metadata") or {}).get("section", {}),
        "url": f"https://sunnah.com/muslim:{int(h.get('hadithnumber') or number)}",
    }


def next_sunnah_record(state):
    sys.path.insert(0, str(Path(__file__).parent))
    from deenify_queue import load_hadith, split_sunnah_episodes
    collection = state.get("next_collection", "bukhari")
    number = int(state.get("next_hadith", 43))
    episode = int(state.get("next_episode", 1))
    if collection == "bukhari":
        hadith = load_hadith()
        while number <= max(hadith):
            source_number = number
            record = hadith.get(source_number)
            if not record or not record.get("english") or not record.get("source"):
                number += 1
                episode = 1
                continue
            full_text = record["english"]
            parts = split_sunnah_episodes(full_text)
            if episode > len(parts):
                number += 1
                episode = 1
                continue
            total = len(parts)
            part = parts[episode - 1]
            next_pointer = (
                {"collection": "bukhari", "number": source_number, "episode": episode + 1}
                if episode < total else
                {"collection": "bukhari", "number": source_number + 1, "episode": 1}
            )
            return ({
                "collection": "bukhari",
                "number": record["hadith_number"],
                "source_text": part,
                "source_text_full": full_text,
                "episode": episode,
                "total_episodes": total,
                "topic": record.get("topic") or "Sunnah reminder",
                "source": record["source"],
                "api_source": "repository workbook",
            }, next_pointer)
        collection, number, episode = "muslim", 1, 1
    while collection == "muslim":
        record = download_muslim(number)
        if record is None:
            raise RuntimeError(f"Hadith source ended at Sahih Muslim {number - 1}; refusing to repeat content.")
        number = record["number"]
        full_text = record["text"]
        parts = split_sunnah_episodes(full_text)
        if not parts or episode > len(parts):
            number += 1
            episode = 1
            continue
        total = len(parts)
        part = parts[episode - 1]
        next_pointer = (
            {"collection": "muslim", "number": number, "episode": episode + 1}
            if episode < total else
            {"collection": "muslim", "number": number + 1, "episode": 1}
        )
        return ({
            "collection": "muslim",
            "number": number,
            "source_text": part,
            "source_text_full": full_text,
            "episode": episode,
            "total_episodes": total,
            "topic": "Sunnah reminder",
            "source": record["url"],
            "api_source": f"Fawaz Ahmed Hadith API pinned at {HADITH_API_COMMIT}",
        }, next_pointer)
    raise RuntimeError("No unused Sahih hadith source was found.")

def prayer_publish_at(prayer):
    today = datetime.now(IST).date()
    date_text = today.strftime("%d-%m-%Y")
    url = (
        "https://api.aladhan.com/v1/timingsByCity/"
        f"{date_text}?city=Mumbai&country=India&method=1&school=1"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "DEENIFY prayer scheduler"})
    with urllib.request.urlopen(req, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    timings = payload.get("data", {}).get("timings", {})
    raw = timings.get(prayer, "")
    clock = raw.split()[0]
    local = datetime.strptime(f"{today.isoformat()} {clock}", "%Y-%m-%d %H:%M").replace(tzinfo=IST)
    now = datetime.now(IST)
    if local <= now + timedelta(minutes=2):
        tomorrow = today + timedelta(days=1)
        date_text = tomorrow.strftime("%d-%m-%Y")
        url = (
            "https://api.aladhan.com/v1/timingsByCity/"
            f"{date_text}?city=Mumbai&country=India&method=1&school=1"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "DEENIFY prayer scheduler"})
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        raw = payload.get("data", {}).get("timings", {}).get(prayer, "")
        clock = raw.split()[0]
        local = datetime.strptime(f"{tomorrow.isoformat()} {clock}", "%Y-%m-%d %H:%M").replace(tzinfo=IST)
    return local.isoformat(timespec="seconds")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", required=True, choices=["general-shorts", "sunnah-shorts"])
    args = ap.parse_args()
    slug = args.channel
    index = load_channel_state(slug)["next_index"]
    calendar = read_calendar(slug)
    if index >= len(calendar):
        raise RuntimeError(f"{slug} has reached the end of its planned calendar; refusing to repeat.")
    row = calendar[index]
    if slug == "general-shorts":
        item = quran_item(index, row)
    else:
        state = load_channel_state(slug)
        record, next_pointer = next_sunnah_record(state)
        prayer = row["prayer"]
        item = {
            "series": "sunnah-hadith",
            "channel_slug": slug,
            "channel_name": "Deenify Sunnah",
            "channel_tagline": "SUNNAH · BUSINESS · DAILY LIFE",
            "content_id": row["content_id"],
            "sequence_index": index,
            "next_index": index + 1,
            "next_source": next_pointer,
            "render_seed": index + 1,
            "collection": record["collection"],
            "hadith_number": record["number"],
            "episode": record["episode"],
            "total_episodes": record["total_episodes"],
            "source_text": record["source_text"],
            "source_text_full": record["source_text_full"],
            "source_api": record["api_source"],
            "topic": row.get("topic", record["topic"]),
            "reference": f"Sahih al-{record['collection'].title()} · Hadith {record['number']}" + (f" · Part {record['episode']}/{record['total_episodes']}" if record["total_episodes"] > 1 else ""),
            "source": record["source"],
            "translation_status": "PENDING_AI_TRANSLATION",
            "screen_note": "",
            "intro_hi": "",
            "intro_roman": "",
            "outro_hi": "",
            "outro_roman": "",
            "episode_label": prayer,
            "next_label": "",
            "card_title": f"{prayer.upper()} SUNNAH",
            "card_subtitle": f"{record['collection'].title()} · {record['number']}" + (f" · Part {record['episode']}/{record['total_episodes']}" if record["total_episodes"] > 1 else ""),
            "youtube_title": f"{prayer} Sunnah | {record['collection'].title()} Hadith {record['number']} #Shorts",
            "youtube_description": "",
            "youtube_tags": ["Sunnah", "Hadith", "Islamic Reminder", "Deenify Sunnah", "Shorts"],
            "slot": prayer,
            "publish_at": prayer_publish_at(prayer),
        }
    OUT.mkdir(exist_ok=True)
    (OUT / "daily_scripts.json").write_text(json.dumps([item], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared {item['content_id']} from {item['reference']}.")


if __name__ == "__main__":
    main()
