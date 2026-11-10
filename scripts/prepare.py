"""Select one deterministic short Hadith for the requested India-local slot."""
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import openpyxl

SOURCE = Path("data/Sahih-al-Bukhari-Hadiths.xlsx")
OUT = Path("output")
BASE_DATE = datetime(2026, 11, 11, tzinfo=ZoneInfo("Asia/Kolkata")).date()
MAX_SOURCE_WORDS = 85
SLOT_CRONS = {"30 0 * * *": 0, "30 6 * * *": 1, "30 12 * * *": 2}
SLOT_TIMES = {"06:00": 0, "12:00": 1, "18:00": 2}

def clean(value):
    return " ".join(str(value or "").split())

def get_slot_index():
    cron = os.environ.get("DEENIFY_SCHEDULE_CRON", "")
    if cron in SLOT_CRONS:
        return SLOT_CRONS[cron]
    slot = os.environ.get("DEENIFY_MANUAL_SLOT", "06:00")
    if slot not in SLOT_TIMES:
        raise ValueError(f"Unknown manual slot: {slot}")
    return SLOT_TIMES[slot]

def main():
    wb = openpyxl.load_workbook(SOURCE, read_only=True, data_only=True)
    sheet = wb["Sahih al-Bukhari"]
    rows = list(sheet.iter_rows(values_only=True))
    headers = rows[0]
    records = [dict(zip(headers, row)) for row in rows[1:]
               if row[0] is not None and row[5] and row[6]]
    eligible = [r for r in records if len(clean(r.get("English")).split()) <= MAX_SOURCE_WORDS]
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    day_index = max(0, (today - BASE_DATE).days)
    slot_index = get_slot_index()
    record_index = day_index * 3 + slot_index
    if record_index >= len(eligible):
        raise RuntimeError(f"No eligible Hadith at index {record_index}; available: {len(eligible)}")
    r = eligible[record_index]
    item = {
        "hadith_number": clean(r.get("Hadith No.")),
        "book_number": clean(r.get("Book No.")),
        "topic": clean(r.get("Topic (Book)")),
        "narrator": clean(r.get("Narrator")),
        "arabic": clean(r.get("Arabic")),
        "english": clean(r.get("English")),
        "source": clean(r.get("Source Link")),
        "date": today.isoformat(),
        "slot": ["06:00", "12:00", "18:00"][slot_index],
        "status": "selected"
    }
    OUT.mkdir(exist_ok=True)
    path = OUT / f"hadith_queue_{today:%Y_%m_%d}.json"
    path.write_text(json.dumps([item], ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Selected one Hadith for {today} at {item['slot']}: {item['hadith_number']}")

if __name__ == "__main__":
    main()
