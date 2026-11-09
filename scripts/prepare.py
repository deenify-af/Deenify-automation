
import openpyxl
import json
from pathlib import Path
from datetime import datetime

# DEENIFY configuration
FILE = "data/Sahih-al-Bukhari-Hadiths.xlsx"
MONTHLY_TARGET = 100

# Load Hadith database
workbook = openpyxl.load_workbook(
    FILE, read_only=True, data_only=True
)

sheet = workbook["Sahih al-Bukhari"]

rows = list(sheet.iter_rows(values_only=True))
headers = rows[0]

records = [
    dict(zip(headers, row))
    for row in rows[1:]
    if row[0] is not None and row[5] and row[6]
]

# Select a different batch each month
now = datetime.utcnow()
base = datetime(2026, 11, 1)

month_index = (
    (now.year - base.year) * 12
    + now.month - base.month
)

start = month_index * MONTHLY_TARGET
selected = records[start:start + MONTHLY_TARGET]

if len(selected) < MONTHLY_TARGET:
    raise ValueError("Not enough unused Hadith records")

# Prepare source-preserving content queue
queue = []

for item in selected:
    queue.append({
        "hadith_number": item["Hadith No."],
        "book_number": item["Book No."],
        "topic": item["Topic (Book)"],
        "narrator": item["Narrator"],
        "arabic": item["Arabic"],
        "english": item["English"],
        "source": item["Source Link"],
        "status": "pending_review"
    })

# Save monthly queue
output = Path("output")
output.mkdir(exist_ok=True)

filename = output / f"hadith_queue_{now:%Y_%m}.json"

with open(filename, "w", encoding="utf-8") as file:
    json.dump(queue, file, ensure_ascii=False, indent=2)

print("DEENIFY monthly queue created!")
print("Month:", now.strftime("%B %Y"))
print("Hadith records selected:", len(queue))
print("Output:", filename)
