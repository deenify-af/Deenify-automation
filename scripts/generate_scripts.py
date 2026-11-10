""""Create Hindi narration and natural Roman Hinglish for the selected Hadith."""
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from transformers import MarianMTModel, MarianTokenizer
from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate

OUT = Path("output")
MODEL_NAME = "Helsinki-NLP/opus-mt-en-hi"

# Channel-owner-approved wording. Add further Hadiths only after reviewing both versions.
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

def translate_batch(texts):
    tokenizer = MarianTokenizer.from_pretrained(MODEL_NAME)
    model = MarianMTModel.from_pretrained(MODEL_NAME)
    results = []
    for text in texts:
        chunks = [text[i:i + 450] for i in range(0, len(text), 450)]
        translated = []
        for chunk in chunks:
            batch = tokenizer([chunk], return_tensors="pt", padding=True, truncation=True, max_length=512)
            generated = model.generate(**batch, max_new_tokens=512)
            translated.append(tokenizer.decode(generated[0], skip_special_tokens=True))
        results.append(" ".join(translated).strip())
    return results

def main():
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    queue_path = OUT / f"hadith_queue_{today:%Y_%m_%d}.json"
    queue = json.loads(queue_path.read_text(encoding="utf-8"))
    unapproved = [x for x in queue if str(x["hadith_number"]) not in APPROVED_TRANSLATIONS]
    machine_hindi = translate_batch([x["english"] for x in unapproved]) if unapproved else []
    fallback_by_number = {
        str(item["hadith_number"]): hi for item, hi in zip(unapproved, machine_hindi)
    }
    results = []
    for item in queue:
        hadith_number = str(item["hadith_number"])
        approved = APPROVED_TRANSLATIONS.get(hadith_number)
        if approved:
            hi = approved["hindi_devanagari"]
            roman = approved["roman_hinglish_text"]
            status = "APPROVED_BY_CHANNEL_OWNER_NOT_SCHOLAR_VERIFIED"
        else:
            hi = fallback_by_number[hadith_number]
            if not hi:
                raise RuntimeError(f"Empty Hindi translation for Hadith {hadith_number}")
            # ITRANS is only a temporary draft; it is not the channel's approved Hinglish style.
            roman = transliterate(hi, sanscript.DEVANAGARI, sanscript.ITRANS)
            status = "AI_MACHINE_TRANSLATION_REVIEW_REQUIRED"
        ref = f"Sahih al-Bukhari | Hadith {hadith_number}"
        review_note = (
            "Hindi and Roman Hinglish wording approved by the channel owner; not independently scholar-verified."
            if approved else
            "AI-generated Hindi and transliteration draft. Review and approve both versions before publishing."
        )
        results.append({
            "content_id": f"bukhari-{hadith_number}",
            "hadith_number": item["hadith_number"],
            "topic": item["topic"],
            "narrator": item["narrator"],
            "english": item["english"],
            "hindi_devanagari": hi,
            "roman_hinglish_text": roman,
            "reference": ref,
            "source": item["source"],
            "slot": item["slot"],
            "translation_status": status,
            "translation_review_note": review_note,
            "youtube_title": f"{item['topic'] or 'Hadith Reminder'} | Sahih al-Bukhari #{hadith_number} #Shorts",
            "youtube_description": (
                f"{ref}.\\n{review_note}\\nOriginal English: {item['english']}\\n"
                f"Source: {item['source']}\\n\\nDEENIFY — Every Hadith. A Timeless Reminder.\\n"
                "#Hadith #SahihAlBukhari #IslamicReminder #Shorts"
            )
        })
    (OUT / "daily_scripts.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Prepared {len(results)} Hadith script(s) for {queue[0]['slot']}.")

if __name__ == "__main__":
    main()
