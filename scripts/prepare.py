"""Select exactly three deterministic, short Hadith records for the India-local day."""
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import openpyxl

SOURCE = Path("data/Sahih-al-Bukhari-Hadiths.xlsx")
OUT = Path("output")
BASE_DATE = datetime(2026, 11, 11, tzinfo=ZoneInfo("Asia/Kolkata")).date()
DAILY_COUNT = 3
MAX_SOURCE_WORDS = 85

def clean(value):
    return " ".join(str(value or "").split())

def main():
    wb = openpyxl.load_workbook(SOURCE, read_only=True, data_only=True)
    sheet = wb["Sahih al-Bukhari"]
    rows = list(sheet.iter_rows(values_only=True))
    headers = rows[0]
    records = [dict(zip(headers, row)) for row in rows[1:]
               if row[0] is not None and row[5] and row[6]]
    # One complete, relatively short narration per Short. Keep selection stable
    # for a given India-local date, with no daily overlap.
    eligible = [r for r in records if len(clean(r.get("English")).split()) <= MAX_SOURCE_WORDS]
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    day_index = max(0, (today - BASE_DATE).days)
    start = day_index * DAILY_COUNT
    selected = eligible[start:start + DAILY_COUNT]
    if len(selected) != DAILY_COUNT:
        raise RuntimeError(f"Only {len(selected)} eligible Hadiths available for {today}; need 3.")
    queue = []
    for r in selected:
        queue.append({
            "hadith_number": clean(r.get("Hadith No.")),
            "book_number": clean(r.get("Book No.")),
            "topic": clean(r.get("Topic (Book)")),
            "narrator": clean(r.get("Narrator")),
            "arabic": clean(r.get("Arabic")),
            "english": clean(r.get("English")),
            "source": clean(r.get("Source Link")),
            "date": today.isoformat(),
            "status": "selected"
        })
    OUT.mkdir(exist_ok=True)
    path = OUT / f"hadith_queue_{today:%Y_%m_%d}.json"
    path.write_text(json.dumps(queue, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Selected {len(queue)} unique Hadiths for {today}: {[x['hadith_number'] for x in queue]}")

if __name__ == "__main__":
    main()
