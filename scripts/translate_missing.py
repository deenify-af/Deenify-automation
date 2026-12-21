"""Translate only the next missing DEENIFY hadith episode using the Gemini API.

Generated wording is machine translated, checked for required script/fields, and labelled
not scholar-verified. It never creates a religious ruling or adds content to the source.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deenify_queue import TRANSLATIONS, load_approved, load_hadith, load_state, load_translations, upcoming, wording_for  # noqa: E402

OUT = Path("output")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
API = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

RETRYABLE_HTTP_CODES = {408, 429, 500, 502, 503, 504}
MAX_GEMINI_ATTEMPTS = 5


def request_json(body, api_key):
    for attempt in range(1, MAX_GEMINI_ATTEMPTS + 1):
        req = urllib.request.Request(
            API, data=body, method="POST",
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace").replace(api_key, "[REDACTED]")
            if error.code not in RETRYABLE_HTTP_CODES or attempt == MAX_GEMINI_ATTEMPTS:
                raise RuntimeError(f"Gemini API returned HTTP {error.code}: {detail[:700]}") from None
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




def request_translation(api_key, item):
    prompt = (
        "Translate the supplied Sahih al-Bukhari English passage faithfully into two forms: "
        "natural Hindi in Devanagari and everyday Roman Hinglish. This is translation only. "
        "Do not add explanations, rulings, claims, context, narrator wording, or any words not "
        "needed to translate the exact English. Preserve every condition, person, number, and "
        "meaning. Translate Allah's Messenger (ﷺ) as Allah ke Rasool / अल्लाह के रसूल and "
        "preserve the full honorific as (Sallallahu Alaihi Wasallam) / "
        "(सल्लल्लाहु अलैहि वसल्लम). Use familiar Hindustani Islamic vocabulary. "
        "Return only a JSON object with exactly these string fields: "
        "hindi_devanagari and roman_hinglish_text. Do not include markdown.\n\n"
        f"Hadith reference: Sahih al-Bukhari {item['hadith_number']}, "
        f"episode {item['episode']} of {item['total_episodes']}\n"
        f"Exact source text:\n{item['episode_english']}"
    )
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
    }).encode("utf-8")
    payload = request_json(body, api_key)
    candidates = payload.get("candidates") or []
    if not candidates:
        raise RuntimeError("Gemini returned no translation candidate.")
    parts = candidates[0].get("content", {}).get("parts", [])
    raw = "".join(part.get("text", "") for part in parts).strip()
    fence = chr(96) * 3
    if raw.startswith(fence):
        raw = raw[len(fence):].lstrip()
        if raw.lower().startswith("json"):
            raw = raw[4:].lstrip()
        if raw.endswith(fence):
            raw = raw[:-len(fence)].rstrip()
    try:
        result = json.loads(raw)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"Gemini did not return valid JSON: {error}") from None
    hi = str(result.get("hindi_devanagari", "")).strip()
    roman = str(result.get("roman_hinglish_text", "")).strip()
    if not hi or not roman:
        raise RuntimeError("Gemini returned an empty Hindi or Roman translation.")
    return hi, roman


def main():
    queued = OUT / "hadith_queue.json"
    if not queued.exists():
        raise RuntimeError("Run scripts/prepare.py before scripts/translate_missing.py.")
    item = json.loads(queued.read_text(encoding="utf-8"))[0]
    cid = item["content_id"]
    if wording_for(cid):
        print(f"Stored wording already exists for {cid}; no Gemini request needed.")
        return

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            f"{cid} has no saved translation. Add GitHub Actions secret GEMINI_API_KEY "
            "to let the workflow create a clearly labelled AI translation."
        )

    hi, roman = request_translation(api_key, item)
    TRANSLATIONS.mkdir(parents=True, exist_ok=True)
    record = {
        cid: {
            "hadith_number": item["hadith_number"],
            "episode": item["episode"],
            "total_episodes": item["total_episodes"],
            "english": item["episode_english"],
            "hindi_devanagari": hi,
            "roman_hinglish_text": roman,
            "translator": "Gemini (AI), not scholar-verified",
            "translated_on": datetime.now(timezone.utc).date().isoformat(),
            "source": item["source"],
        }
    }
    path = TRANSLATIONS / f"gemini-{cid}.json"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated wording for {cid}; it is AI translated and not scholar-verified.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"::error title=Translation generation stopped::{error}")
        sys.exit(1)
