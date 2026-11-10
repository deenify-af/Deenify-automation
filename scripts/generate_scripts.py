"""Create review-ready narration scripts from the monthly DEENIFY Hadith queue.

Hadith wording and references are carried over from the source spreadsheet.
Generated scripts remain pending human review and are never auto-published.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

OUTPUT_DIR = Path("output")


def clean(value):
    """Normalize spreadsheet text without changing its wording."""
    if value is None:
        return ""
    return " ".join(str(value).split())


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

    opening = (
        "A timeless reminder from the Prophet Muhammad, "
        "peace and blessings be upon him."
    )
    # Source spreadsheets often already include "Narrated ...:" in this field.
    # Do not append a second "reported:" attribution.
    attribution = f"{narrator} " if narrator else "The narration states: "
    narration = (
        f"{opening} In {reference}, {attribution}"
        f"“{english}” "
        "Reflect on the guidance in this narration and put it into practice "
        "with sincerity. Follow DEENIFY for more Hadith reminders."
    )

    topic_label = topic if topic else "A timeless reminder"
    title = f"{topic_label} | Sahih al-Bukhari #{hadith_number} #Shorts"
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
        "hook": None,
        "voiceover_text": None,
        "voiceover_language": "Roman Hinglish",
        "voiceover_text_roman_hinglish": None,
        "translation_status": "awaiting_approved_roman_hinglish_translation",
        "source_english_for_translation": english,
        "on_screen_quote": None,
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
