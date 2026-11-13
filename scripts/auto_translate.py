"""Automatic English -> Hindi translation with a quality check, fully local and free.

Models (public, no account or token): Helsinki-NLP/opus-mt-en-hi and Helsinki-NLP/opus-mt-hi-en.

Quality check (all must pass for public posting):
  1. Mostly Devanagari output, no garbled/looping text.
  2. Sensible length compared with the English.
  3. Key terms kept: "Allah" -> अल्लाह, the Prophet ﷺ honorific restored, numbers kept.
  4. Back-translation: Hindi is translated back to English and must keep enough of the
     original's meaningful words.
Every score is saved with the video's production record so thresholds can be tuned.
"""
import re
from functools import lru_cache

HONORIFIC_EN = re.compile(r"\s*\(?\s*ﷺ\s*\)?")
HONORIFIC_HI = "(सल्लल्लाहु अलैहि वसल्लम)"
PROPHET_HI = re.compile(r"(रसूल|पैगंबर|पैग़ंबर|पैगम्बर|पैग़म्बर|नबी|दूत)(\S*)")
STOP = set("""a an the of to and in on at for from by with as is was were be been are it its this that
these those he she they them his her their him i you we us our your me my who whom which what when
then there so not no or but if had has have did do does said say says will would shall should may
might can could upon one about into out up all any some such than also very only o""".split())

MIN_DEVANAGARI = 0.80
LENGTH_RATIO = (0.6, 2.2)          # Hindi words / English words
MIN_BACK_RECALL = 0.45             # share of meaningful English words recovered by back-translation


@lru_cache(maxsize=2)
def _model(name):
    from transformers import MarianMTModel, MarianTokenizer
    return MarianTokenizer.from_pretrained(name), MarianMTModel.from_pretrained(name)


def _translate(text, name, beams):
    tok, model = _model(name)
    sentences = [s for s in re.split(r"(?<=[.!?।])\s+", text.strip()) if s]
    out = []
    for s in sentences:
        batch = tok([s], return_tensors="pt", truncation=True, max_length=512)
        gen = model.generate(**batch, num_beams=beams, max_new_tokens=512,
                             no_repeat_ngram_size=4, repetition_penalty=1.15)
        out.append(tok.decode(gen[0], skip_special_tokens=True))
    return " ".join(out).strip()


def _content_words(text):
    return {w for w in re.findall(r"[a-z']+", text.lower()) if w not in STOP and len(w) > 2}


def quality(english, hindi, back):
    letters = re.findall(r"[^\W\d_]", hindi)
    deva = sum("ऀ" <= ch <= "ॿ" for ch in letters) / max(1, len(letters))
    hw, ew = hindi.split(), english.split()
    ratio = len(hw) / max(1, len(ew))
    trigrams = [" ".join(hw[i:i + 3]) for i in range(len(hw) - 2)]
    looping = any(trigrams.count(t) > 2 for t in set(trigrams))
    src = _content_words(english)
    recall = len(src & _content_words(back)) / max(1, len(src))
    numbers_ok = all(n in hindi or n in back for n in re.findall(r"\d+", english))
    allah_ok = ("Allah" not in english) or ("अल्लाह" in hindi)
    checks = {
        "devanagari_share": round(deva, 3), "length_ratio": round(ratio, 2), "looping": looping,
        "back_translation_recall": round(recall, 3), "numbers_kept": numbers_ok, "allah_kept": allah_ok,
    }
    passed = (deva >= MIN_DEVANAGARI and LENGTH_RATIO[0] <= ratio <= LENGTH_RATIO[1] and not looping
              and recall >= MIN_BACK_RECALL and numbers_ok and allah_ok)
    return passed, checks


def _restore_honorific(hindi, count):
    """Put the Prophet's honorific back after the first `count` mentions of the Prophet."""
    if count == 0:
        return hindi
    n = 0

    def add(m):
        nonlocal n
        if n >= count or HONORIFIC_HI in m.group(0):
            return m.group(0)
        n += 1
        return f"{m.group(0)} {HONORIFIC_HI}"
    return PROPHET_HI.sub(add, hindi)


def translate_checked(english):
    """Return (hindi, passed, checks). Tries twice with different settings; keeps the better one."""
    honorifics = len(re.findall("ﷺ", english))
    plain = re.sub(r"\s+", " ", HONORIFIC_EN.sub("", english)).strip()
    best = None
    for beams in (4, 8):
        hindi = _translate(plain, "Helsinki-NLP/opus-mt-en-hi", beams)
        back = _translate(hindi, "Helsinki-NLP/opus-mt-hi-en", 4)
        passed, checks = quality(plain, hindi, back)
        checks.update({"beams": beams, "back_translation": back})
        if best is None or (passed, checks["back_translation_recall"]) > (best[1], best[2]["back_translation_recall"]):
            best = (hindi, passed, checks)
        if passed:
            break
    hindi, passed, checks = best
    return _restore_honorific(hindi, honorifics), passed, checks
