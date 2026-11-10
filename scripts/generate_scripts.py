"""Machine-translate selected source English to Hindi and transliterate to Roman Hinglish.

Translations are machine-generated drafts, not scholarly-verified translations.
The source English and reference are retained in every output record.
"""
import json, re
from datetime import datetime
from pathlib import Path
from transformers import MarianMTModel, MarianTokenizer
from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate

OUT=Path("output")
MODEL_NAME="Helsinki-NLP/opus-mt-en-hi"

def translate_batch(texts):
    tokenizer=MarianTokenizer.from_pretrained(MODEL_NAME)
    model=MarianMTModel.from_pretrained(MODEL_NAME)
    results=[]
    for text in texts:
        chunks=[text[i:i+450] for i in range(0,len(text),450)]
        translated=[]
        for chunk in chunks:
            batch=tokenizer([chunk],return_tensors="pt",padding=True,truncation=True,max_length=512)
            generated=model.generate(**batch,max_new_tokens=512)
            translated.append(tokenizer.decode(generated[0],skip_special_tokens=True))
        results.append(" ".join(translated).strip())
    return results

def main():
    today=datetime.now().astimezone().date()
    queue_path=OUT/f"hadith_queue_{today:%Y_%m_%d}.json"
    queue=json.loads(queue_path.read_text(encoding="utf-8"))
    hindi=translate_batch([x["english"] for x in queue])
    results=[]
    for item,hi in zip(queue,hindi):
        if not hi:
            raise RuntimeError(f"Empty Hindi translation for Hadith {item['hadith_number']}")
        roman=transliterate(hi,sanscript.DEVANAGARI,sanscript.ITRANS)
        ref=f"Sahih al-Bukhari | Hadith {item['hadith_number']}"
        results.append({
            "content_id":f"bukhari-{item['hadith_number']}",
            "hadith_number":item["hadith_number"],
            "topic":item["topic"],
            "narrator":item["narrator"],
            "english":item["english"],
            "hindi_devanagari":hi,
            "roman_hinglish_text":roman,
            "reference":ref,
            "source":item["source"],
            "translation_status":"AI_MACHINE_TRANSLATION_NOT_SCHOLARLY_VERIFIED",
            "youtube_title":f"{item['topic'] or 'Hadith Reminder'} | Sahih al-Bukhari #{item['hadith_number']} #Shorts",
            "youtube_description":f"{ref}.\nHindi narration and Roman text are AI machine translations and have not been scholarly verified.\nOriginal English: {item['english']}\nSource: {item['source']}\n\nDEENIFY — Every Hadith. A Timeless Reminder.\n#Hadith #SahihAlBukhari #IslamicReminder #Shorts"
        })
    (OUT/"daily_scripts.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Translated {len(results)} Hadiths to Hindi and Roman transliteration.")

if __name__=="__main__":
    main()
