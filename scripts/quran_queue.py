"""Shared logic for the weekly full-surah videos.

- Surahs are posted in order 1 to 114, one complete surah per video, never cut.
- Text comes only from data/quran/quran_maududi.json (published Maududi translation; see
  data/quran/SOURCES.md). Nothing is translated on the fly.
- Progress lives in data/quran_state.json and only moves forward after YouTube confirms the upload.
"""
import json
from pathlib import Path

DATA = Path("data/quran/quran_maududi.json")
STATE = Path("data/quran_state.json")
TRANSLATION_STATUS = "PUBLISHED_TRANSLATION_MAUDUDI"


def load_surahs():
    return json.loads(DATA.read_text(encoding="utf-8"))


def load_surah(n):
    for s in load_surahs():
        if s["surah"] == n:
            return s
    return None


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8"))


def save_state(state):
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def content_id(n):
    return f"surah-{n}"


def matches_repository(item):
    """True if every ayah in the script is exactly what the repository stores."""
    s = load_surah(item["surah"])
    if not s or len(s["ayat"]) != len(item["ayat"]):
        return False
    return all(a[k] == b[k] for a, b in zip(s["ayat"], item["ayat"]) for k in ("ayah", "arabic", "urdu", "roman_urdu"))
