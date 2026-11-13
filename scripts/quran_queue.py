"""Shared logic for the Quran ayat series: strict order, parts for very long ayat, saved progress.

Rules this module enforces:
- Ayat are posted in mushaf order: 1:1, 1:2, ... 114:6. Nothing is skipped.
- One ayah = one Short. A very long ayah (recitation + meaning would not fit a 3-minute Short)
  becomes two parts: part 1 is the recitation (tilawat), part 2 is the Urdu meaning (tarjuma).
  The Arabic and the translation are never cut, shortened or changed.
- Wording comes only from data/quran/quran_maududi.json (published Maududi translation, see
  data/quran/SOURCES.md). Nothing is translated on the fly.
- Progress lives in data/quran_state.json and only moves forward after a confirmed public upload.
"""
import json
from pathlib import Path

DATA = Path("data/quran/quran_maududi.json")
STATE = Path("data/quran_state.json")
TRANSLATION_STATUS = "PUBLISHED_TRANSLATION_MAUDUDI"

# Rough length estimate (seconds) used only to decide whether an ayah needs two parts.
RECITE_SECONDS_PER_WORD = 1.2      # Alafasy murattal, measured roughly on Al-Fatiha / Ayat al-Kursi
URDU_SECONDS_PER_WORD = 0.42       # Urdu neural voice
FRAME_SECONDS = 10                 # intro, "tarjuma" label, outro, pauses
SPLIT_ABOVE_SECONDS = 165          # YouTube Shorts may be up to 180 s


def load_quran():
    """List of ayah records in mushaf order."""
    out = []
    for s in json.loads(DATA.read_text(encoding="utf-8")):
        for a in s["ayat"]:
            out.append({
                "surah": s["surah"], "ayah": a["ayah"], "surah_name": s["name"],
                "surah_name_arabic": s["name_arabic"], "surah_meaning": s["meaning"],
                "surah_ayat": len(s["ayat"]), "revelation": s["revelation"],
                "arabic": a["arabic"], "urdu": a["urdu"], "roman_urdu": a["roman_urdu"],
            })
    return out


def estimate_seconds(rec):
    return (RECITE_SECONDS_PER_WORD * len(rec["arabic"].split())
            + URDU_SECONDS_PER_WORD * len(rec["urdu"].split()) + FRAME_SECONDS)


def parts_for(rec):
    """[(part, total, mode)] where mode is 'full', 'tilawat' or 'tarjuma'."""
    if estimate_seconds(rec) > SPLIT_ABOVE_SECONDS:
        return [(1, 2, "tilawat"), (2, 2, "tarjuma")]
    return [(1, 1, "full")]


def content_id(surah, ayah, part, total):
    base = f"quran-{surah}-{ayah}"
    return base if total == 1 else f"{base}-p{part}of{total}"


def upcoming(state, quran, count):
    """The next `count` videos in strict order from the saved position."""
    pos = (state["next_surah"], state["next_ayah"])
    out = []
    for rec in quran:
        if (rec["surah"], rec["ayah"]) < pos:
            continue
        for part, total, mode in parts_for(rec):
            if (rec["surah"], rec["ayah"]) == pos and part < state.get("next_part", 1):
                continue
            out.append({**rec, "part": part, "total_parts": total, "mode": mode,
                        "content_id": content_id(rec["surah"], rec["ayah"], part, total)})
            if len(out) >= count:
                return out
    return out


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8"))


def save_state(state):
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stored_text(surah, ayah):
    for rec in load_quran():
        if rec["surah"] == surah and rec["ayah"] == ayah:
            return rec
    return None


def matches_repository(item):
    """True if the script's Arabic and translation are exactly what the repository stores."""
    rec = stored_text(item["surah"], item["ayah"])
    return bool(rec) and all(item.get(k) == rec[k] for k in ("arabic", "urdu", "roman_urdu"))
