"""Pick the next Hadith episode in strict order (1, 2, 3, ...) from the saved progress.

The position comes from data/publish_state.json, not from today's date, so a missed or
failed run never skips a Hadith and a re-run never repeats one.
"""
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from deenify_queue import LOW_STOCK_EPISODES, load_approved, load_hadith, load_state, load_translations, upcoming, wording_for

OUT = Path("output")
SLOT_CRONS = {"30 18 * * *": "00:00", "30 21 * * *": "03:00", "30 0 * * *": "06:00", "30 3 * * *": "09:00", "30 6 * * *": "12:00", "30 9 * * *": "15:00", "30 12 * * *": "18:00", "30 15 * * *": "21:00"}


def main():
    state = load_state()
    override = os.environ.get("DEENIFY_START_OVERRIDE", "").strip()   # test builds only; never saved
    if override:
        n, _, ep = override.partition(":")
        state = {**state, "next_hadith": int(n), "next_episode": int(ep or 1)}
    hadith = load_hadith()
    items, gaps = upcoming(state, hadith, 1)
    if not items:
        raise RuntimeError("Queue finished: no Hadith left after the saved position.")
    item = items[0]
    slot = SLOT_CRONS.get(os.environ.get("DEENIFY_SCHEDULE_CRON", ""), os.environ.get("DEENIFY_MANUAL_SLOT") or "manual")
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    item.update({"date": today.isoformat(), "slot": slot, "skipped_no_text": gaps, "status": "selected"})
    OUT.mkdir(exist_ok=True)
    (OUT / "hadith_queue.json").write_text(json.dumps([item], ensure_ascii=False, indent=2), encoding="utf-8")
    label = f"episode {item['episode']} of {item['total_episodes']}" if item["total_episodes"] > 1 else "single Short"
    if gaps:
        print(f"::warning::Hadith {gaps} have no English text or source link in the workbook and were passed over.")
    ahead, _ = upcoming(state, hadith, LOW_STOCK_EPISODES)
    approved, stored = load_approved(), load_translations()
    ready = 0
    for x in ahead:
        if wording_for(x["content_id"], approved, stored) is None:
            break
        ready += 1
    if ready < LOW_STOCK_EPISODES:
        print(f"::warning title=Translations running low::Only {ready} translated episode(s) are queued "
              f"(about {ready // 4} days). Add the next batch to data/translations/.")
    print(f"Next in order: Hadith {item['hadith_number']} ({label}) -> {item['content_id']}")


if __name__ == "__main__":
    main()
