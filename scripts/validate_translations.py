"""Check every stored translation in data/translations/ before it can be used.

Errors (block): unknown content id, English that doesn't match the workbook episode exactly,
missing Hindi/Roman, wrong script, "Allah" or the Prophet's ﷺ honorific dropped, odd length.
Run: python scripts/validate_translations.py   (exit code 1 on any error)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deenify_queue import TRANSLATIONS, episodes_for, load_hadith  # noqa: E402

import json  # noqa: E402


def share(text, lo, hi):
    letters = re.findall(r"[^\W\d_]", text)
    return sum(lo <= ch <= hi for ch in letters) / max(1, len(letters))


def check(cid, t, episode):
    errs = []
    if episode is None:
        return [f"{cid}: not a valid episode id"]
    if " ".join(t.get("english", "").split()) != " ".join(episode["episode_english"].split()):
        errs.append(f"{cid}: English does not match the workbook episode text")
    hi, ro, en = t.get("hindi_devanagari", ""), t.get("roman_hinglish_text", ""), episode["episode_english"]
    if not hi.strip() or not ro.strip():
        return errs + [f"{cid}: missing Hindi or Roman text"]
    if share(hi, "ऀ", "ॿ") < 0.9:
        errs.append(f"{cid}: Hindi is not mostly Devanagari")
    if share(ro, "A", "z") < 0.95:
        errs.append(f"{cid}: Roman text is not mostly Latin letters")
    if "Allah" in en and ("अल्लाह" not in hi or "Allah" not in ro):
        errs.append(f"{cid}: 'Allah' missing in Hindi or Roman")
    if "ﷺ" in en and ("सल्लल्लाहु" not in hi or "Sallallahu" not in ro):
        errs.append(f"{cid}: Prophet's honorific (ﷺ) missing")
    ratio = len(hi.split()) / max(1, len(en.split()))
    if not 0.7 <= ratio <= 2.6:
        errs.append(f"{cid}: Hindi length looks wrong ({ratio:.2f}x the English)")
    return errs


def main():
    episodes = {}
    for rec in load_hadith().values():
        if rec["english"] and rec["source"]:
            for e in episodes_for(rec):
                episodes[e["content_id"]] = e
    errors, total = [], 0
    for f in sorted(TRANSLATIONS.glob("*.json")):
        for cid, t in json.loads(f.read_text(encoding="utf-8")).items():
            total += 1
            errors += check(cid, t, episodes.get(cid))
    for e in errors:
        print("ERROR", e)
    print(f"Checked {total} stored translation(s): {len(errors)} error(s).")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
