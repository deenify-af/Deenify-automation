"""Split each complete English Hadith into short, consecutive narration segments.

The original translation is preserved byte-for-byte at the Python string level:
joining each Hadith's segment text reconstructs the source translation exactly.
No Hadith is summarized, paraphrased, or silently truncated.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

OUTPUT_DIR = Path("output")
MAX_WORDS = 90
PREFERRED_MIN_WORDS = 55
WORDS = re.compile(r"\S+")
SENTENCE_END = re.compile(r"[.!?؟][\"'”’)]*$")


def split_exact_text(text, max_words=MAX_WORDS):
    """Split on word boundaries, preferring sentence endings, preserving all text."""
    matches = list(WORDS.finditer(text))
    if not matches:
        return []

    chunks = []
    start_word = 0
    while start_word < len(matches):
        remaining = len(matches) - start_word
        if remaining <= max_words:
            end_word = len(matches)
        else:
            hard_end = start_word + max_words
            preferred_start = min(start_word + PREFERRED_MIN_WORDS, hard_end)

            sentence_ends = [
                i + 1
                for i in range(preferred_start, hard_end)
                if SENTENCE_END.search(matches[i].group())
            ]
            end_word = sentence_ends[-1] if sentence_ends else hard_end

        char_start = matches[start_word].start()
        char_end = (
            matches[end_word].start()
            if end_word < len(matches)
            else len(text)
        )
        chunks.append(text[char_start:char_end])
        start_word = end_word

    # This assertion protects against dropped or altered punctuation/spacing.
    if "".join(chunks) != text:
        raise AssertionError("Hadith segmentation changed the original translation.")
    return chunks


def main():
    now = datetime.now(timezone.utc)
    input_path = OUTPUT_DIR / f"deenify_scripts_{now:%Y_%m}.json"
    if not input_path.exists():
        raise FileNotFoundError(f"Script file not found: {input_path}")

    with input_path.open("r", encoding="utf-8") as handle:
        scripts = json.load(handle)

    if not isinstance(scripts, list) or not scripts:
        raise ValueError("Expected a non-empty list of Hadith scripts.")

    segments = []
    hadiths_split = 0

    for item in scripts:
        original = str(item.get("english_translation") or "")
        if not original.strip():
            raise ValueError(
                f"Hadith {item.get('hadith_number')} has no English translation."
            )

        parts = split_exact_text(original)
        if not parts:
            raise ValueError(f"Hadith {item.get('hadith_number')} produced no parts.")

        if len(parts) > 1:
            hadiths_split += 1

        total = len(parts)
        for part_number, part_text in enumerate(parts, start=1):
            is_first = part_number == 1
            is_last = part_number == total
            hadith_number = item.get("hadith_number", "unknown")
            narrator = str(item.get("narrator") or "").strip()

            if is_first:
                lead_in = (
                    f"Sahih al-Bukhari, Hadith {hadith_number}. "
                    f"{narrator} "
                    if narrator else
                    f"Sahih al-Bukhari, Hadith {hadith_number}. "
                )
            else:
                lead_in = (
                    f"Continuing Sahih al-Bukhari, Hadith {hadith_number}, "
                    f"Part {part_number} of {total}. "
                )

            word_count = len(WORDS.findall(part_text))
            # Approximate timing for planning only; final timing comes from audio.
            estimated_seconds = max(1, round((word_count + len(WORDS.findall(lead_in))) / 145 * 60))

            segments.append({
                "segment_id": f"{item.get('content_id', 'hadith-' + str(hadith_number))}-part-{part_number:02d}",
                "content_id": item.get("content_id"),
                "hadith_number": hadith_number,
                "book_number": item.get("book_number"),
                "topic": item.get("topic"),
                "reference": item.get("reference"),
                "source": item.get("source"),
                "part_number": part_number,
                "total_parts": total,
                "is_first_part": is_first,
                "is_last_part": is_last,
                "hadith_text": part_text,
                "spoken_lead_in": lead_in,
                "voiceover_text": None,
                "voiceover_language": "Roman Hinglish",
                "voiceover_text_roman_hinglish": None,
                "translation_status": "awaiting_approved_roman_hinglish_translation",
                "source_english_for_translation": lead_in + part_text,
                "word_count": word_count,
                "estimated_duration_seconds": estimated_seconds,
                "narration_voice": "male, deep and emotional",
                "visual_style": "cinematic Islamic architecture + gentle animation + emerald/gold/ivory typography",
                "aspect_ratio": "9:16",
                "resolution": "1080x1920",
                "status": "needs_human_review",
            })

        reconstructed = "".join(part for part in parts)
        if reconstructed != original:
            raise AssertionError(f"Hadith {item.get('hadith_number')} did not round-trip.")

    output_path = OUTPUT_DIR / f"deenify_segments_{now:%Y_%m}.json"
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(segments, handle, ensure_ascii=False, indent=2)

    print("DEENIFY segment plan created!")
    print("Hadith records processed:", len(scripts))
    print("Hadiths split into multiple parts:", hadiths_split)
    print("Total video segments:", len(segments))
    print("Max words per Hadith segment:", max(s["word_count"] for s in segments))
    print("Output:", output_path)
    print("Integrity: all original English translations preserved exactly")
    print("Status: needs_human_review (no videos published)")


if __name__ == "__main__":
    main()
