"""Create review-ready narration scripts from the monthly DEENIFY Hadith queue.

This stage does not invent Hadith wording or references. It carries the English
translation and source fields forward from the reviewed source spreadsheet.
Every generated script remains pending human review.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

OUTPUT_DIR = Path("output")


def clean(value):
    """Convert spreadsheet values to safe, readable strings."""
    if value is None:
        return ""
    return str(value).strip()


def build_script(item, index):
    hadith_number = clean(item.get("hadith_number"))
    book_number = clean(item.get("book_number"))
    topic = clean(item.get("topic"))
    narrator = clean(item.get("narrator"))
    arabic = clean(item.get("arabic"))
    english = clean(item.get("english"))
    source = clean(item.get("source"))

    if not english:
        raise ValueError(f"Hadith {hadith_number or index} has no English text.")
    if not source:
        raise ValueError(f"Hadith {hadith_number or index} has no source link.")

    reference_parts = ["Sahih al-Bukhari"]
    if book_number:
        reference_parts.append(f"Book {book_number}")
    if hadith_number:
        reference_parts.append(f"Hadith {hadith_number}")
    reference = " | ".join(reference_parts)

    opening = "A timeless reminder from the Prophet Muhammad, peace and blessings be upon him."
    attribution = f"{narrator} reported: " if narrator else "The narration states: "
    narration = (
        f"{opening} "
        f"In {reference}, {attribution}\u201c{english}\u201d "
        "This is a reminder to reflect on the guidance in this narration "
        "and put it into practice with sincerity. "
        "Follow DEENIFY for more Hadith reminders."
    )

    topic_label = topic if topic else "A timeless reminder"
    title = f"{topic_label} | Sahih al-Bukhari #Shorts"
    description = (
        f"{reference}.\n"
        "English wording is carried over from the DEENIFY source database.\n"
        f"Source: {source}\n\n"
        "DEENIFY — Every Hadith. A Timeless Reminder.\n"
        "#Hadith #SahihAlBukhari #IslamicReminder #Shorts"
    )

    return {
        "content_id": f"bukhari-{hadith_number or index}",
        "hadith_number": hadith_number,
        "book_number": book_number,
        "topic": topic,
        "narrator": narrator,
        "arabic": arabic,
        "english_translation": english,
        "reference": reference,
        "source": source,
        "hook": opening,
        "voiceover_text": narration,
        "on_screen_quote": english,
        "youtube_title": title,
        "youtube_description": description,
        "hashtags": [
            "#Hadith",
            "#SahihAlBukhari",
            "#IslamicReminder",
            "#Shorts",
        ],
        "creative_direction": {
            "visual_mix": [
                "cinematic Islamic architecture and landscapes",
                "gentle animated storytelling elements",
                "premium emerald, antique-gold and ivory typography",
            ],
            "aspect_ratio": "9:16",
            "resolution": "1080x1920",
            "frame_rate": 30,
            "narration_voice": "male, deep and emotional",
            "music": "none by default",
        },
        "status": "needs_human_review",
        "review_checklist": [
            "Verify Arabic text against a trusted edition.",
            "Verify English translation and Hadith reference against the cited source.",
            "Review narration for meaning and pronunciation before recording.",
            "Approve visuals and subtitles before publishing.",
        ],
    }


def main():
    now = datetime.now(timezone.utc)
    queue_path = OUTPUT_DIR / f"hadith_queue_{now:%Y_%m}.json"
    if not queue_path.exists():
        raise FileNotFoundError(f"Monthly Hadith queue not found: {queue_path}")

    with queue_path.open("r", encoding="utf-8") as handle:
        queue = json.load(handle)

    if not isinstance(queue, list) or not queue:
        raise ValueError("Hadith queue must be a non-empty JSON list.")

    scripts = [build_script(item, i) for i, item in enumerate(queue, start=1)]

    output_path = OUTPUT_DIR / f"deenify_scripts_{now:%Y_%m}.json"
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(scripts, handle, ensure_ascii=False, indent=2)

    print("DEENIFY narration scripts created!")
    print("Month:", now.strftime("%B %Y"))
    print("Scripts generated:", len(scripts))
    print("Output:", output_path)
    print("Status: needs_human_review (no videos published)")


if __name__ == "__main__":
    main()
