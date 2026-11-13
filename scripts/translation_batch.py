"""Tools for adding AI translation batches to data/translations/.

  python scripts/translation_batch.py stock            # how many days of translations are queued
  python scripts/translation_batch.py next 40 > todo.json
        # the next 40 untranslated episodes in strict order (content id, narrator, exact English)
  python scripts/translation_batch.py add done.json
        # add translations {content_id: {hindi_devanagari, roman_hinglish_text}} as a new batch file,
        # copying the exact English from the workbook; then run validate_translations.py

Follow docs/TRANSLATION_GUIDE.md for wording rules.
"""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deenify_queue import TRANSLATIONS, episodes_for, load_approved, load_hadith, load_state, load_translations, upcoming, wording_for  # noqa: E402


def queue_status(limit=100000):
    state, hadith = load_state(), load_hadith()
    approved, stored = load_approved(), load_translations()
    items, _ = upcoming(state, hadith, limit)
    ready = 0
    for x in items:
        if wording_for(x["content_id"], approved, stored) is None:
            break
        ready += 1
    missing = [x for x in items if wording_for(x["content_id"], approved, stored) is None]
    return ready, missing


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stock"
    if cmd == "stock":
        ready, _ = queue_status(2000)
        print(json.dumps({"ready_episodes": ready, "days_at_2_per_day": ready // 2, "days_at_4_per_day": ready // 4}))
    elif cmd == "next":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
        _, missing = queue_status(len(load_translations()) + n + 500)
        out = [{"content_id": x["content_id"], "hadith_number": x["hadith_number"], "episode": x["episode"],
                "total_episodes": x["total_episodes"], "narrator": x["narrator"],
                "english": x["episode_english"]} for x in missing[:n]]
        print(json.dumps(out, ensure_ascii=False, indent=1))
    elif cmd == "add":
        new = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        eps = {}
        for rec in load_hadith().values():
            if rec["english"] and rec["source"]:
                for e in episodes_for(rec):
                    eps[e["content_id"]] = e
        out = {}
        for cid, t in new.items():
            if cid not in eps:
                raise SystemExit(f"Unknown content id: {cid}")
            e = eps[cid]
            out[cid] = {"hadith_number": e["hadith_number"], "episode": e["episode"],
                        "total_episodes": e["total_episodes"], "english": e["episode_english"],
                        "hindi_devanagari": t["hindi_devanagari"].strip(),
                        "roman_hinglish_text": t["roman_hinglish_text"].strip(),
                        "translator": "Claude (AI), not scholar-verified",
                        "translated_on": date.today().isoformat()}
        existing = sorted(TRANSLATIONS.glob("bukhari-batch-*.json"))
        nxt = (int(existing[-1].stem.split("-")[-1]) + 1) if existing else 1
        path = TRANSLATIONS / f"bukhari-batch-{nxt:03d}.json"
        order = sorted(out, key=lambda c: (out[c]["hadith_number"], out[c]["episode"]))
        path.write_text(json.dumps({c: out[c] for c in order}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Wrote {len(out)} translations to {path}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
