"""Shared DEENIFY queue logic: strict Hadith order, story episodes, approvals and saved progress.

Rules this module enforces:
- Hadith are taken in strict numeric order (1, 2, 3, ...). Nothing is skipped silently.
- Long Hadith become consecutive story episodes. The English text is split exactly at
  word/sentence boundaries; joining the episodes reproduces the original byte-for-byte.
- Progress lives in data/publish_state.json and only moves forward after a confirmed upload.
- Wording comes only from the repository: owner-approved wording (data/approved_translations.json)
  first, then stored AI translations (data/translations/*.json, labelled "not scholar-verified").
  If an episode has no stored wording, the run stops and alerts; nothing is translated on the fly.
"""
import json
import re
from pathlib import Path

import openpyxl

SOURCE = Path("data/Sahih-al-Bukhari-Hadiths.xlsx")
STATE = Path("data/publish_state.json")
APPROVED = Path("data/approved_translations.json")
TRANSLATIONS = Path("data/translations")

EPISODE_MAX_WORDS = 85        # one episode must fit comfortably in one Short
EPISODE_PREFERRED_MIN = 45    # prefer ending an episode at a full stop after this many words
SUNNAH_EPISODE_MAX_WORDS = 32 # shorter source chunks leave room for an accurate Hindi translation
SUNNAH_EPISODE_PREFERRED_MIN = 18

# Owner-approved wording (used whenever present for an episode).
PUBLIC_STATUSES = {
    "OWNER_WORDING_PRESERVED",
    "APPROVED_BY_CHANNEL_OWNER_NOT_SCHOLAR_VERIFIED",
}
# Stored AI translation (Claude), validated by scripts/validate_translations.py, always labelled.
AI_STORED = "AI_TRANSLATION_CLAUDE_NOT_SCHOLAR_VERIFIED"
POSTABLE_PUBLICLY = PUBLIC_STATUSES | {AI_STORED}
LOW_STOCK_EPISODES = 80   # warn when fewer than ~20 days (4 posts a day) of translations remain

_WORDS = re.compile(r"\S+")
_SENTENCE_END = re.compile(r"[.!?؟][\"'”’)]*$")


def clean(value):
    return " ".join(str(value or "").split())


def split_episodes(text, max_words=EPISODE_MAX_WORDS, preferred_min=EPISODE_PREFERRED_MIN):
    """Split text into evenly sized episodes, ending at full stops where possible,
    without changing a single character."""
    matches = list(_WORDS.finditer(text))
    if not matches:
        return []
    chunks, start = [], 0
    while start < len(matches):
        remaining = len(matches) - start
        if remaining <= max_words:
            end = len(matches)
        else:
            episodes_left = -(-remaining // max_words)            # ceiling division
            target = start + -(-remaining // episodes_left)       # even share of what is left
            hard_end = start + max_words
            ends = [i + 1 for i in range(start + min(preferred_min, max_words - 1), hard_end)
                    if _SENTENCE_END.search(matches[i].group())]
            end = min(ends, key=lambda e: abs(e - target)) if ends else min(target, hard_end)
        char_start = matches[start].start()
        char_end = matches[end].start() if end < len(matches) else len(text)
        chunks.append(text[char_start:char_end].strip())
        start = end
    if " ".join(chunks) != " ".join(text.split()):
        raise AssertionError("Episode split changed the original Hadith text.")
    return chunks


def split_sunnah_episodes(text):
    """Keep Sunnah source-backed narrations short enough to render as Shorts."""
    return split_episodes(
        text,
        max_words=SUNNAH_EPISODE_MAX_WORDS,
        preferred_min=SUNNAH_EPISODE_PREFERRED_MIN,
    )


def load_hadith():
    """All workbook rows keyed by Hadith number (int), in workbook order."""
    wb = openpyxl.load_workbook(SOURCE, read_only=True, data_only=True)
    rows = list(wb["Sahih al-Bukhari"].iter_rows(values_only=True))
    headers = rows[0]
    out = {}
    for row in rows[1:]:
        if row[0] is None:
            continue
        r = dict(zip(headers, row))
        n = int(r["Hadith No."])
        out[n] = {
            "hadith_number": n,
            "book_number": clean(r.get("Book No.")),
            "topic": clean(r.get("Topic (Book)")),
            "narrator": clean(r.get("Narrator")),
            "arabic": clean(r.get("Arabic")),
            "english": clean(r.get("English")),
            "source": clean(r.get("Source Link")),
        }
    return out


def content_id(number, episode, total):
    return f"bukhari-{number}" if total == 1 else f"bukhari-{number}-ep{episode}of{total}"


def episodes_for(record):
    parts = split_episodes(record["english"])
    total = len(parts)
    return [
        {
            **record,
            "episode": i,
            "total_episodes": total,
            "episode_english": part,
            "content_id": content_id(record["hadith_number"], i, total),
        }
        for i, part in enumerate(parts, start=1)
    ]


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8"))


def save_state(state):
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_approved():
    if not APPROVED.exists():
        return {}
    return json.loads(APPROVED.read_text(encoding="utf-8"))


def save_approved(data):
    APPROVED.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_translations():
    """All stored AI translations, keyed by content id."""
    out = {}
    for f in sorted(TRANSLATIONS.glob("*.json")):
        out.update(json.loads(f.read_text(encoding="utf-8")))
    return out


def wording_for(cid, approved=None, translations=None):
    """(hindi, roman, status) for an episode, or None if the repository has no wording for it."""
    approved = load_approved() if approved is None else approved
    a = approved.get(cid)
    if is_publishable(a):
        return a["hindi_devanagari"], a["roman_hinglish_text"], approval_status(a)
    t = (load_translations() if translations is None else translations).get(cid)
    if t and t.get("hindi_devanagari", "").strip() and t.get("roman_hinglish_text", "").strip():
        return t["hindi_devanagari"], t["roman_hinglish_text"], AI_STORED
    return None


def upcoming(state, hadith, count):
    """The next `count` episodes in strict order, starting from the saved position.
    Hadith with no English text or source are reported, not silently skipped."""
    n, ep = state["next_hadith"], state["next_episode"]
    out, gaps = [], []
    last = max(hadith)
    while len(out) < count and n <= last:
        rec = hadith.get(n)
        if not rec or not rec["english"] or not rec["source"]:
            gaps.append(n)
            n, ep = n + 1, 1
            continue
        eps = episodes_for(rec)
        out.extend(eps[ep - 1:])
        n, ep = n + 1, 1
    return out[:count], gaps


def approval_status(approval):
    """The owner approves an entry by setting "approved": true. That is the only switch.
    Approved drafts are labelled as owner-approved, never as scholar-verified."""
    if not approval or approval.get("approved") is not True:
        return "NOT_APPROVED"
    status = approval.get("status")
    return status if status in PUBLIC_STATUSES else "APPROVED_BY_CHANNEL_OWNER_NOT_SCHOLAR_VERIFIED"


def is_publishable(approval):
    return approval_status(approval) in PUBLIC_STATUSES \
        and bool(approval.get("hindi_devanagari", "").strip()) \
        and bool(approval.get("roman_hinglish_text", "").strip())
