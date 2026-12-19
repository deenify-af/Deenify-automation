"""Advance only a secondary channel queue after YouTube confirms a public/scheduled upload."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

RESULT = Path("output/upload_result.json")


def main():
    if not RESULT.exists():
        raise RuntimeError("No confirmed YouTube upload result was written.")
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    slug = result.get("channel_slug")
    if slug not in {"general-shorts", "sunnah-shorts"}:
        raise RuntimeError(f"Unexpected channel slug: {slug!r}")
    if result.get("privacy") not in {"public", "scheduled"}:
        print(f"Test upload ({result.get('privacy')}); channel progress unchanged.")
        return
    state_path = Path("channels") / slug / "publish_state.json"
    if state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
    elif slug == "sunnah-shorts":
        state = {"next_index": 0, "next_collection": "bukhari", "next_hadith": 43, "next_episode": 1, "published": []}
    else:
        state = {"next_index": 0, "published": []}
    published = state.setdefault("published", [])
    if any(row.get("content_id") == result.get("content_id") for row in published):
        print(f"{result['content_id']} was already recorded.")
        return
    if int(state.get("next_index", 0)) != int(result["sequence_index"]):
        raise RuntimeError(
            f"Progress conflict: saved next_index={state.get('next_index')}, "
            f"upload sequence_index={result['sequence_index']}."
        )
    published.append({
        "content_id": result["content_id"],
        "url": result["url"],
        "slot": result.get("slot"),
        "privacy": result["privacy"],
        "source": result.get("source"),
        "publish_at": result.get("publish_at"),
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    state["next_index"] = int(result["next_index"])
    if slug == "sunnah-shorts":
        state["next_collection"] = result["next_collection"]
        state["next_hadith"] = int(result["next_hadith"])
        state["next_episode"] = int(result["next_episode"])
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Recorded {result['content_id']}. Next queue index: {state['next_index']}.")


if __name__ == "__main__":
    main()
