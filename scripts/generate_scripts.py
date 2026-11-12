"""Create narration and subtitles only from channel-owner-approved translations.

Unreviewed machine translations are deliberately blocked: technical transliteration
is not suitable as public-facing Roman Hinglish for religious content.
"""
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

OUT = Path("output")

# Channel-owner-approved wording. Add a Hadith only after reviewing both versions.
APPROVED_TRANSLATIONS = {
    "1": {
        "hindi_devanagari": (
            "किसी भी अमल का सवाब उसकी नियत पर निर्भर करता है। "
            "हर इंसान को वही मिलेगा जिसकी उसने नियत की होगी।\n\n"
            "इसलिए, जिसने दुनिया का कोई फायदा पाने या किसी औरत से निकाह करने के लिए "
            "हिजरत की, तो उसकी हिजरत उसी मकसद के लिए मानी जाएगी जिसके लिए उसने हिजरत की थी।"
        ),
        "roman_hinglish_text": (
            "Kisi bhi amal ka sawaab uski niyyat par munhasir hai. "
            "Har insaan ko wahi milega jiski usne niyyat ki hogi.\n\n"
            "Isliye, jisne duniya ka koi faayda paane ya kisi aurat se nikaah karne ke liye "
            "hijrat ki, toh uski hijrat usi maqsad ke liye maani jaayegi "
            "jis ke liye usne hijrat ki thi."
        ),
    }
}

def validate_translation(hadith_number, translation):
    hindi = translation.get("hindi_devanagari", "").strip()
    roman = translation.get("roman_hinglish_text", "").strip()
    if not hindi or not roman:
        raise RuntimeError(f"Hadith {hadith_number}: approved Hindi and Roman Hinglish are both required.")
    if not re.search(r"[\u0900-\u097F]", hindi):
        raise RuntimeError(f"Hadith {hadith_number}: Hindi text must be in Devanagari.")
    if re.search(r"[\u0900-\u097F]", roman):
        raise RuntimeError(f"Hadith {hadith_number}: Roman Hinglish must use Latin letters.")
    if not re.search(r"[A-Za-z]", roman):
        raise RuntimeError(f"Hadith {hadith_number}: Roman Hinglish is missing readable Latin text.")
    if "ITRANS" in roman.upper():
        raise RuntimeError(f"Hadith {hadith_number}: technical ITRANS output is not allowed.")

def main():
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    queue_path = OUT / f"hadith_queue_{today:%Y_%m_%d}.json"
    queue = json.loads(queue_path.read_text(encoding="utf-8"))
    if not queue:
        raise RuntimeError("Hadith queue is empty.")

    results = []
    unapproved = []
    for item in queue:
        hadith_number = str(item["hadith_number"])
        approved = APPROVED_TRANSLATIONS.get(hadith_number)
        if approved is None:
            unapproved.append(hadith_number)
            continue

        validate_translation(hadith_number, approved)
        review_note = (
            "Hindi and Roman Hinglish wording approved by the channel owner; "
            "not independently scholar-verified."
        )
        ref = f"Sahih al-Bukhari | Hadith {hadith_number}"
        results.append({
            "content_id": f"bukhari-{hadith_number}",
            "hadith_number": item["hadith_number"],
            "topic": item["topic"],
            "narrator": item["narrator"],
            "english": item["english"],
            "hindi_devanagari": approved["hindi_devanagari"],
            "roman_hinglish_text": approved["roman_hinglish_text"],
            "reference": ref,
            "source": item["source"],
            "slot": item["slot"],
            "translation_status": "APPROVED_BY_CHANNEL_OWNER_NOT_SCHOLAR_VERIFIED",
            "translation_review_note": review_note,
            "youtube_title": f"{item['topic'] or 'Hadith Reminder'} | Sahih al-Bukhari #{hadith_number} #Shorts",
            "youtube_description": (
                f"{ref}.\n{review_note}\nOriginal English: {item['english']}\n"
                f"Source: {item['source']}\n\nDEENIFY — Every Hadith. A Timeless Reminder.\n"
                "#Hadith #SahihAlBukhari #IslamicReminder #Shorts"
            )
        })

    if unapproved:
        raise RuntimeError(
            "Publishing/rendering blocked. No owner-approved natural Hindi + Roman Hinglish "
            "exists yet for Hadith number(s): " + ", ".join(unapproved) +
            ". Add and review both versions in APPROVED_TRANSLATIONS before retrying. "
            "The old ITRANS fallback has been removed."
        )

    (OUT / "daily_scripts.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Prepared {len(results)} approved Hadith script(s) for {queue[0]['slot']}.")

if __name__ == "__main__":
    main()
