"""Build the narration and on-screen script for the selected episode from wording stored in the repo.

Wording, in order of preference:
  1. Owner-approved wording (data/approved_translations.json), e.g. Hadith 1.
  2. Stored AI translation (data/translations/*.json), labelled "AI anuvaad · scholar-verified nahi".
Nothing is translated on the fly. If an episode has no stored wording, the run stops with an
alert so the channel never posts unchecked text.

Story framing (episode intro / "next episode" hook) uses fixed lines. They are channel
narration around the Hadith, never part of the Hadith wording itself.
"""
import json
from pathlib import Path

import sys

from deenify_queue import AI_STORED, wording_for

OUT = Path("output")

HINDI_NUMBERS = ["", "एक", "दो", "तीन", "चार", "पाँच", "छह", "सात", "आठ", "नौ", "दस",
                 "ग्यारह", "बारह", "तेरह", "चौदह", "पंद्रह", "सोलह", "सत्रह", "अठारह", "उन्नीस", "बीस",
                 "इक्कीस", "बाईस", "तेईस", "चौबीस", "पच्चीस", "छब्बीस", "सत्ताईस", "अट्ठाईस", "उनतीस", "तीस",
                 "इकतीस", "बत्तीस", "तैंतीस", "चौंतीस", "पैंतीस", "छत्तीस", "सैंतीस", "अड़तीस", "उनतालीस", "चालीस"]


def hindi_number(n):
    return HINDI_NUMBERS[n] if 0 < n < len(HINDI_NUMBERS) else str(n)


def story_frame(item):
    """Fixed spoken intro/outro (Hindi) and on-screen labels (Roman Hinglish) for an episode."""
    ep, total = item["episode"], item["total_episodes"]
    if total == 1:
        return {"intro_hi": "सहीह बुख़ारी की एक हदीस।", "intro_roman": "Sahih Bukhari ki ek Hadith.",
                "outro_hi": "", "outro_roman": "", "episode_label": "", "next_label": ""}
    intro = f"सहीह बुख़ारी की हदीस, हिस्सा {hindi_number(ep)}।"
    intro_roman = f"Sahih Bukhari ki Hadith, hissa {ep}."
    if ep > 1:
        intro, intro_roman = f"पिछले हिस्से से आगे। {intro}", f"Pichhle hisse se aage. {intro_roman}"
    if ep < total:
        outro = "अगला हिस्सा अगली वीडियो में। फ़ॉलो कीजिए, ताकि यह हदीस अधूरी न रहे।"
        outro_roman = "Agla hissa agli video mein. Follow kijiye, taaki yeh Hadith adhoori na rahe."
        next_label = f"Agla hissa ({ep + 1}/{total}) agli video mein"
    else:
        outro, outro_roman, next_label = "यह हदीस यहाँ पूरी हुई।", "Yeh Hadith yahan poori hui.", "Hadith mukammal"
    return {"intro_hi": intro, "intro_roman": intro_roman, "outro_hi": outro, "outro_roman": outro_roman,
            "episode_label": f"Hissa {ep} / {total}", "next_label": next_label}


def main():
    item = json.loads((OUT / "hadith_queue.json").read_text(encoding="utf-8"))[0]
    cid, number = item["content_id"], item["hadith_number"]
    wording = wording_for(cid)
    if wording is None:
        print(f"::error title=No translation stored::{cid} (Hadith {number}) has no stored wording yet. "
              "Publishing pauses here until the next translation batch is added to data/translations/.")
        sys.exit(1)
    hindi, roman, status = wording
    if status == AI_STORED:
        note = ("AI translation (Claude) from the English text of the source. It is NOT a scholar-verified "
                "translation and may contain errors. Refer to the original source.")
        screen_note = "AI anuvaad · scholar-verified nahi"
    else:
        note = "Hindi and Roman Hinglish wording approved by the channel owner. It is not a scholar-verified translation."
        screen_note = ""

    frame = story_frame(item)
    ep, total = item["episode"], item["total_episodes"]
    reference = f"Sahih al-Bukhari | Hadith {number}"
    part = f" | Hissa {ep}/{total}" if total > 1 else ""
    narration = "\n\n".join(x for x in [frame["intro_hi"], hindi, frame["outro_hi"]] if x)
    result = {
        "content_id": cid, "hadith_number": number, "episode": ep, "total_episodes": total,
        "topic": item.get("topic", ""), "narrator": item.get("narrator", ""),
        "english": item["episode_english"],
        "hindi_devanagari": hindi, "roman_hinglish_text": roman, "narration_hindi": narration,
        "intro_hi": frame["intro_hi"], "intro_roman": frame["intro_roman"],
        "outro_hi": frame["outro_hi"], "outro_roman": frame["outro_roman"],
        "episode_label": frame["episode_label"], "next_label": frame["next_label"], "screen_note": screen_note,
        "reference": reference, "source": item["source"], "slot": item["slot"],
        "skipped_no_text": item.get("skipped_no_text", []),
        "translation_status": status, "translation_note": note,
        "youtube_title": f"{item.get('topic') or 'Hadith Reminder'} | Bukhari #{number}{part} #Shorts",
        "youtube_description": (
            f"{reference}{part}\n"
            f"Original English{' (this part)' if total > 1 else ''}: {item['episode_english']}\n"
            f"Translation note: {note}\n"
            f"Source: {item['source']}\n\n"
            "DEENIFY — Every Hadith. A Timeless Reminder.\n"
            "#Hadith #SahihAlBukhari #IslamicReminder #Shorts"
        ),
    }
    (OUT / "daily_scripts.json").write_text(json.dumps([result], ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Script ready: {cid} ({status}).")


if __name__ == "__main__":
    main()
