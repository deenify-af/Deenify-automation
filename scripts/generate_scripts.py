"""Automatically translate each selected Hadith to Hindi and Roman Hinglish.

Uses the public Helsinki-NLP English-to-Hindi model (no API key or account token).
Roman text is generated locally from Devanagari and normalized with common Islamic terms.
"""
import json
import re
from pathlib import Path
from transformers import MarianMTModel, MarianTokenizer
from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate

OUT = Path("output")
MODEL_NAME = "Helsinki-NLP/opus-mt-en-hi"

# Preserve the exact wording the channel owner previously approved for Bukhari 1.
OWNER_WORDING = {
    "1": {
        "hindi_devanagari": (
            "कर्मों का फल नियतों पर निर्भर करता है, और हर व्यक्ति को वही मिलेगा "
            "जिसकी उसने नियत की है।\n\n"
            "इसलिए जिसकी हिजरत दुनिया का कोई फ़ायदा हासिल करने या किसी औरत से "
            "निकाह करने के लिए थी, उसकी हिजरत उसी मक़सद के लिए होगी जिसके लिए "
            "उसने हिजरत की।"
        ),
        "roman_hinglish_text": (
            "Aamaal ka daromadar niyyaton par hai, aur har shakhs ko wahi milega "
            "jiski usne niyyat ki.\n\n"
            "Isliye jiski hijrat duniya ka koi faayda haasil karne ya kisi aurat "
            "se nikah karne ke liye thi, uski hijrat usi maqsad ke liye hogi "
            "jis ke liye usne hijrat ki."
        ),
    }
}

# Common Islamic terms are normalized to familiar Roman spellings after transliteration.
ISLAMIC_TERMS = {
    "नियत": "niyyat", "नियतों": "niyyaton", "निय्यत": "niyyat",
    "हिजरत": "hijrat", "निकाह": "nikaah", "अमल": "amal",
    "अमलों": "aamaal", "कर्मों": "aamaal", "अल्लाह": "Allah",
    "रसूल": "Rasool", "नबी": "Nabi", "ईमान": "imaan",
    "दुआ": "dua", "नमाज़": "namaaz", "रोज़ा": "roza",
    "ज़कात": "zakaat", "जन्नत": "Jannat", "जहन्नम": "Jahannam",
    "सवाब": "sawaab", "गुनाह": "gunaah", "मक़सद": "maqsad",
    "फ़ायदा": "faayda", "फायदा": "faayda", "औरत": "aurat",
}

def romanize_hindi(text):
    pieces = re.findall(r"[\u0900-\u097F]+|[^\u0900-\u097F]+", text)
    output = []
    for piece in pieces:
        if not re.fullmatch(r"[\u0900-\u097F]+", piece):
            output.append(piece)
            continue
        if piece in ISLAMIC_TERMS:
            output.append(ISLAMIC_TERMS[piece])
            continue
        roman = transliterate(piece, sanscript.DEVANAGARI, sanscript.ITRANS)
        # Convert ITRANS long-vowel notation to readable everyday Roman Hindi.
        roman = (roman.replace("A", "aa").replace("I", "ee")
                      .replace("U", "oo").replace("RRi", "ri")
                      .replace("Sh", "sh").replace("Ch", "ch"))
        roman = roman.replace("~N", "n").replace("JN", "gy")
        roman = re.sub(r"\bH", "h", roman)
        output.append(roman)
    result = "".join(output)
    result = re.sub(r"[ \t]+", " ", result)
    result = re.sub(r" *\n *", "\n", result)
    return result.strip()

def split_text(text, limit=420):
    sentences = re.split(r"(?<=[.!?।])\s+", text.strip())
    chunks, current = [], ""
    for sentence in sentences:
        if len(sentence) > limit:
            words = sentence.split()
            for word in words:
                if current and len(current) + len(word) + 1 > limit:
                    chunks.append(current)
                    current = word
                else:
                    current = (current + " " + word).strip()
            continue
        if current and len(current) + len(sentence) + 1 > limit:
            chunks.append(current)
            current = sentence
        else:
            current = (current + " " + sentence).strip()
    if current:
        chunks.append(current)
    return chunks

def translate_batch(texts):
    tokenizer = MarianTokenizer.from_pretrained(MODEL_NAME)
    model = MarianMTModel.from_pretrained(MODEL_NAME)
    results = []
    for source in texts:
        translated = []
        for chunk in split_text(source):
            batch = tokenizer([chunk], return_tensors="pt", padding=True,
                              truncation=True, max_length=512)
            generated = model.generate(**batch, num_beams=4, max_new_tokens=512)
            translated.append(tokenizer.decode(generated[0], skip_special_tokens=True))
        results.append(" ".join(translated).strip())
    return results

def main():
    queue_files = sorted(OUT.glob("hadith_queue_*.json"))
    if not queue_files:
        raise FileNotFoundError("No Hadith queue file found in output/")
    queue_path = queue_files[-1]
    queue = json.loads(queue_path.read_text(encoding="utf-8"))
    pending = [item for item in queue if str(item["hadith_number"]) not in OWNER_WORDING]
    hindi_by_number = {}
    if pending:
        translations = translate_batch([item["english"] for item in pending])
        hindi_by_number = {
            str(item["hadith_number"]): hindi
            for item, hindi in zip(pending, translations)
        }

    results = []
    for item in queue:
        number = str(item["hadith_number"])
        if number in OWNER_WORDING:
            hindi = OWNER_WORDING[number]["hindi_devanagari"]
            roman = OWNER_WORDING[number]["roman_hinglish_text"]
            status = "OWNER_WORDING_PRESERVED"
        else:
            hindi = hindi_by_number[number]
            if not hindi.strip():
                raise RuntimeError(f"Empty Hindi translation for Hadith {number}")
            roman = romanize_hindi(hindi)
            status = "AUTOMATIC_LOCAL_MODEL_TRANSLATION"
        reference = f"Sahih al-Bukhari | Hadith {number}"
        results.append({
            "content_id": f"bukhari-{number}",
            "hadith_number": item["hadith_number"],
            "topic": item.get("topic", ""),
            "narrator": item.get("narrator", ""),
            "english": item["english"],
            "hindi_devanagari": hindi,
            "roman_hinglish_text": roman,
            "reference": reference,
            "source": item["source"],
            "slot": item["slot"],
            "translation_status": status,
            "translation_note": (
                "Automatically generated locally. Machine translation can make errors; "
                "this is not a scholarly verification."
            ),
            "youtube_title": f"{item.get('topic') or 'Hadith Reminder'} | Sahih al-Bukhari #{number} #Shorts",
            "youtube_description": (
                f"{reference}\nOriginal English: {item['english']}\n"
                f"Translation note: Machine-generated Hindi; not scholarly verified.\n"
                f"Source: {item['source']}\n\n"
                "DEENIFY — Every Hadith. A Timeless Reminder.\n"
                "#Hadith #SahihAlBukhari #IslamicReminder #Shorts"
            ),
        })
    (OUT / "daily_scripts.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Generated {len(results)} Hindi + Roman Hinglish script(s) automatically.")

if __name__ == "__main__":
    main()
