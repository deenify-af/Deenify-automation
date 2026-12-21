"""Create a clearly labeled Hindi/Roman Hinglish translation for one sourced Sunnah Short."""
import json
import os
import re
import urllib.error
import urllib.request
import time
from pathlib import Path

OUT = Path("output")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
API = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

RETRYABLE_HTTP_CODES = {408, 429, 500, 502, 503, 504}
MAX_GEMINI_ATTEMPTS = 5


def request_json(body, key):
    for attempt in range(1, MAX_GEMINI_ATTEMPTS + 1):
        req = urllib.request.Request(
            API,
            data=body,
            method="POST",
            headers={"Content-Type": "application/json", "x-goog-api-key": key},
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace").replace(key, "[REDACTED]")
            if error.code not in RETRYABLE_HTTP_CODES or attempt == MAX_GEMINI_ATTEMPTS:
                raise RuntimeError(f"Gemini API returned HTTP {error.code}: {detail[:500]}") from None
            retry_after = (error.headers or {}).get("Retry-After", "")
            try:
                delay = min(60, max(1, int(float(retry_after))))
            except (TypeError, ValueError):
                delay = min(30, 2 ** attempt)
            print(f"Gemini temporarily returned HTTP {error.code}; retrying in {delay}s ({attempt + 1}/{MAX_GEMINI_ATTEMPTS}).")
            time.sleep(delay)
        except urllib.error.URLError as error:
            if attempt == MAX_GEMINI_ATTEMPTS:
                raise RuntimeError(f"Could not reach the Gemini API after {attempt} attempts: {error.reason}") from None
            delay = min(30, 2 ** attempt)
            print(f"Gemini connection failed; retrying in {delay}s ({attempt + 1}/{MAX_GEMINI_ATTEMPTS}).")
            time.sleep(delay)
    raise RuntimeError("Gemini request failed after retries.")




def translate(key, item):
    source_language = "Arabic" if item["collection"] == "muslim" else "English"
    prompt = (
        f"Translate the supplied {source_language} Sahih hadith passage into natural Hindi in "
        "Devanagari and everyday Roman Hinglish. Translation only: do not add a lesson, ruling, "
        "explanation, authenticity claim, or words that are not in the source. Preserve every "
        "condition, narrator, number, and uncertainty. For the Prophet, retain the honorific "
        "Sallallahu Alaihi Wasallam. Return only JSON with exactly two string fields: "
        "hindi_devanagari and roman_hinglish_text. No markdown.\n\n"
        f"Reference: {item['reference']}\nSource text:\n{item['source_text']}"
    )
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
    }).encode("utf-8")
    result = request_json(body, key)
    candidates = result.get("candidates") or []
    if not candidates:
        raise RuntimeError("Gemini returned no translation candidate.")
    raw = "".join(x.get("text", "") for x in candidates[0].get("content", {}).get("parts", [])).strip()
    fence = chr(96) * 3
    if raw.startswith(fence):
        raw = re.sub(r"^" + re.escape(fence) + r"(?:json)?\s*|\s*" + re.escape(fence) + r"$", "", raw, flags=re.I)
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"Gemini did not return valid JSON: {error}") from None
    hindi = str(payload.get("hindi_devanagari", "")).strip()
    roman = str(payload.get("roman_hinglish_text", "")).strip()
    if not hindi or not roman:
        raise RuntimeError("Gemini returned an empty Hindi or Roman Hinglish translation.")
    if len(hindi.split()) > 110:
        raise RuntimeError("Gemini translation is too long for a Short; refusing to render it.")
    return hindi, roman


def main():
    path = OUT / "daily_scripts.json"
    items = json.loads(path.read_text(encoding="utf-8"))
    if len(items) != 1 or items[0].get("series") != "sunnah-hadith":
        raise RuntimeError("Expected exactly one prepared Sunnah hadith.")
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("Add the GitHub Actions secret GEMINI_API_KEY before Sunnah translation can run.")
    item = items[0]
    hindi, roman = translate(key, item)
    item["hindi_devanagari"] = hindi
    item["roman_hinglish_text"] = roman
    item["translation_status"] = "AI_TRANSLATION_GEMINI_NOT_SCHOLAR_VERIFIED"
    item["translation_note"] = "Gemini AI translation from the cited source text; not scholar-verified."
    item["screen_note"] = "AI tarjuma · scholar-verified nahi"
    item["youtube_description"] = (
        f"{item['reference']}\n"
        "AI Hindi/Roman Hinglish translation from the source; not scholar-verified.\n"
        f"Source text: {item['source_api']}\n"
        f"Reference: {item['source']}\n\n"
        "DEENIFY SUNNAH — sourced reminders for everyday life.\n"
        "#Sunnah #Hadith #IslamicReminder #DeenifySunnah #Shorts"
    )
    item["youtube_title"] = f"{item['slot']} Sunnah | {item['reference']} #Shorts"
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Translated {item['content_id']} with an AI/non-scholar-verified label.")


if __name__ == "__main__":
    main()
