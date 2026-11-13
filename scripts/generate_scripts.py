"""Build the narration and on-screen script for the selected episode. Fully automatic.

Wording, in order of preference:
  1. Owner-approved wording from data/approved_translations.json (e.g. Hadith 1).
  2. Automatic local translation (auto_translate.py) with a quality check.
     Passed  -> may be posted publicly, labelled "AI translation, not scholar-verified".
     Failed  -> the uploader posts it as Private and lists it for review; the queue moves on.

Story framing (episode intro / "next episode" hook) uses the fixed lines below. They are
channel narration around the Hadith, never part of the Hadith wording itself.
"""
import json
from pathlib import Path

from deenify_queue import AUTO_FAILED, AUTO_PASSED, approval_status, is_publishable, load_approved
from hinglish import to_hinglish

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
        return {"intro_hi": "सहीह बुख़ारी की एक हदीस।", "outro_hi": "", "episode_label": "", "next_label": ""}
    intro = f"सहीह बुख़ारी की हदीस, हिस्सा {hindi_number(ep)}।"
    if ep > 1:
        intro = f"पिछले हिस्से से आगे। {intro}"
    if ep < total:
        outro = "अगला हिस्सा अगली वीडियो में। फ़ॉलो कीजिए, ताकि यह हदीस अधूरी न रहे।"
        next_label = f"Agla hissa ({ep + 1}/{total}) agli video mein"
    else:
        outro, next_label = "यह हदीस यहाँ पूरी हुई।", "Hadith mukammal"
    return {"intro_hi": intro, "outro_hi": outro, "episode_label": f"Hissa {ep} / {total}", "next_label": next_label}


def main():
    item = json.loads((OUT / "hadith_queue.json").read_text(encoding="utf-8"))[0]
    cid, number = item["content_id"], item["hadith_number"]
    approval = load_approved().get(cid)
    checks = None
    if is_publishable(approval):
        hindi, roman, status = approval["hindi_devanagari"], approval["roman_hinglish_text"], approval_status(approval)
        note = "Hindi and Roman Hinglish wording approved by the channel owner. It is not a scholar-verified translation."
        screen_note = ""
    else:
        from auto_translate import translate_checked
        hindi, passed, checks = translate_checked(item["episode_english"])
        roman = to_hinglish(hindi)
        status = AUTO_PASSED if passed else AUTO_FAILED
        note = ("Automatic AI translation from the English text, checked by software only. "
                "It is NOT a scholar-verified translation and may contain errors. Refer to the original source.")
        screen_note = "AI anuvaad · scholar-verified nahi"
        print(f"Automatic translation {'PASSED' if passed else 'FAILED'} the quality check: "
              + json.dumps({k: v for k, v in checks.items() if k != 'back_translation'}))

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
        "episode_label": frame["episode_label"], "next_label": frame["next_label"], "screen_note": screen_note,
        "reference": reference, "source": item["source"], "slot": item["slot"],
        "skipped_no_text": item.get("skipped_no_text", []),
        "translation_status": status, "translation_note": note, "quality_checks": checks,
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
