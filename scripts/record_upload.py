"""Move the queue forward after YouTube confirms the upload of a scheduled post.

Moves forward only for a confirmed public post. Manual private/unlisted tests never move it.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deenify_queue import load_state, save_state  # noqa: E402
import quran_queue  # noqa: E402

RESULT = Path("output/upload_result.json")


def main():
    if not RESULT.exists():
        print("No upload result; queue position unchanged.")
        return
    r = json.loads(RESULT.read_text(encoding="utf-8"))
    if r.get("privacy") != "public" and not r.get("held_for_review"):
        print(f"{r['content_id']} uploaded as {r.get('privacy')} (test); queue position unchanged.")
        return
    if r.get("series") == "quran":
        record_quran(r)
        return
    state = load_state()
    if (state["next_hadith"], state["next_episode"]) > (r["hadith_number"], r["episode"]):
        print(f"{r['content_id']} was already recorded; nothing to do.")
        return
    entry = {
        "content_id": r["content_id"], "url": r["url"], "slot": r.get("slot"), "privacy": r.get("privacy"),
        "translation_status": r.get("translation_status"),
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    state["published"].append(entry)
    for n in r.get("skipped_no_text", []):
        if n not in state["passed_over_no_text"]:
            state["passed_over_no_text"].append(n)
    if r["episode"] < r["total_episodes"]:
        state["next_hadith"], state["next_episode"] = r["hadith_number"], r["episode"] + 1
    else:
        state["next_hadith"], state["next_episode"] = r["hadith_number"] + 1, 1
    save_state(state)
    print(f"Recorded {r['content_id']}. Next: Hadith {state['next_hadith']}, episode {state['next_episode']}.")


def record_quran(r):
    state = quran_queue.load_state()
    if (state["next_surah"], state["next_ayah"], state.get("next_part", 1)) > (r["surah"], r["ayah"], r["part"]):
        print(f"{r['content_id']} was already recorded; nothing to do.")
        return
    state["published"].append({
        "content_id": r["content_id"], "url": r["url"], "slot": r.get("slot"), "privacy": r.get("privacy"),
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    if r["part"] < r["total_parts"]:
        state["next_part"] = r["part"] + 1
    else:
        nxt = quran_queue.upcoming({"next_surah": r["surah"], "next_ayah": r["ayah"], "next_part": r["part"] + 1},
                                   quran_queue.load_quran(), 1)
        if nxt:
            state["next_surah"], state["next_ayah"], state["next_part"] = nxt[0]["surah"], nxt[0]["ayah"], 1
        else:
            state["next_surah"], state["next_ayah"], state["next_part"] = 115, 1, 1   # whole Quran posted
    quran_queue.save_state(state)
    print(f"Recorded {r['content_id']}. Next: Surah {state['next_surah']}, ayat {state['next_ayah']}, part {state['next_part']}.")


if __name__ == "__main__":
    main()
