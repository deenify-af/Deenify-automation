"""Devanagari Hindi -> natural Roman Hinglish (e.g. "करता है" -> "karta hai", not "karataa hai").

Hand-written transliteration with Hindi schwa deletion, everyday spelling conventions and
a dictionary of familiar Islamic spellings. No external service or model.
"""
import re

CONS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh",
    "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d",
    "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r",
    "ल": "l", "व": "w", "श": "sh", "ष": "sh", "स": "s", "ह": "h",
}
NUKTA = {"क": "q", "ख": "kh", "ग": "gh", "ज": "z", "फ": "f", "ड": "d", "ढ": "dh"}
PRECOMPOSED = {"क़": "क़", "ख़": "ख़", "ग़": "ग़", "ज़": "ज़", "ड़": "ड़",
               "ढ़": "ढ़", "फ़": "फ़"}
VOWELS = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ऋ": "ri", "ए": "e",
          "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o"}
MATRAS = {"ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri",
          "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o"}
VIRAMA, NUKTA_SIGN, ANUSVARA, CHANDRA, VISARGA = "्", "़", "ं", "ँ", "ः"

# Familiar spellings win over letter-by-letter transliteration.
TERMS = {
    "अल्लाह": "Allah", "रसूल": "Rasool", "रसूलुल्लाह": "Rasoolullah", "नबी": "Nabi",
    "पैगंबर": "Paigambar", "पैग़म्बर": "Paigambar", "पैगम्बर": "Paigambar", "हदीस": "Hadith",
    "नियत": "niyyat", "नीयत": "niyyat", "निय्यत": "niyyat", "नियतों": "niyyaton", "हिजरत": "hijrat",
    "निकाह": "nikah", "ईमान": "Imaan", "दुआ": "Dua", "जन्नत": "Jannat", "जहन्नम": "Jahannam",
    "नमाज़": "namaz", "नमाज": "namaz", "रोज़ा": "roza", "ज़कात": "zakat", "हज": "Hajj",
    "क़ुरआन": "Quran", "कुरान": "Quran", "क़ुरान": "Quran", "मस्जिद": "masjid", "फ़रिश्ता": "farishta",
    "फरिश्ता": "farishta", "इस्लाम": "Islam", "मुसलमान": "musalman", "सहाबा": "Sahaba",
    "सहीह": "Sahih", "बुख़ारी": "Bukhari", "बुखारी": "Bukhari", "बुख़ारी": "Bukhari",
    "सल्लल्लाहु": "Sallallahu", "अलैहि": "Alaihi", "वसल्लम": "Wasallam", "है": "hai", "हैं": "hain",
    "में": "mein", "मैं": "main", "नहीं": "nahin", "यह": "yeh", "वह": "woh", "कहा": "kaha",
    "और": "aur", "उन्होंने": "unhone", "उसने": "usne", "उसकी": "uski", "उसका": "uska", "उसके": "uske",
}


def _units(word):
    """Split a Devanagari word into [consonant/vowel, vowel-sound] units."""
    for k, v in PRECOMPOSED.items():
        word = word.replace(k, v)
    units, i = [], 0
    while i < len(word):
        ch = word[i]
        if ch in CONS:
            sound = CONS[ch]
            if i + 1 < len(word) and word[i + 1] == NUKTA_SIGN:
                sound = NUKTA.get(ch, sound)
                i += 1
            vowel = "a"   # inherent schwa
            if i + 1 < len(word):
                nxt = word[i + 1]
                if nxt == VIRAMA:
                    vowel, i = "", i + 1
                elif nxt in MATRAS:
                    vowel, i = MATRAS[nxt], i + 1
            if ch == "व" and (vowel == "" or (i >= 1 and word[i - 1] == VIRAMA) or (units and units[-1][1] == "" and units[-1][2])):
                sound = "v"                             # "व्यक्ति" -> vyakti
            units.append([sound, vowel, True])
        elif ch in VOWELS:
            v = VOWELS[ch]
            if ch == "ए" and units and units[-1][1]:
                v = "ye"                                # "लिए" -> liye, "आए" -> aaye
            units.append(["", v, False])
        elif ch in (ANUSVARA, CHANDRA):
            nxt_c = word[i + 1] if i + 1 < len(word) else ""
            if nxt_c and nxt_c in "नम":
                pass                                    # "मैंने" -> maine, not mainne
            else:
                units.append(["m" if nxt_c and nxt_c in "पबभ" else "n", "", None])
        elif ch == VISARGA:
            units.append(["h", "", None])
        else:
            units.append([ch, "", None])
        i += 1
    return units


def _word(word):
    if word in TERMS:
        return TERMS[word]
    u = _units(word)
    cons_idx = [k for k, x in enumerate(u) if x[2] is True]
    # Final schwa deletion: "कर" -> "kar" (but keep one-letter words like "न" -> "na").
    if len(u) > 1 and u[-1][2] is True and u[-1][1] == "a":
        u[-1][1] = ""
    # Medial schwa deletion (V C a C V -> V C C V), right to left: "करता" -> "karta".
    for k in reversed([c for c in cons_idx if 0 < c < len(u) - 1]):
        prev, nxt = u[k - 1], u[k + 1]
        if u[k][1] == "a" and prev[1] and nxt is not None and nxt[2] is True and nxt[1]:
            u[k][1] = ""
    out = []
    for k, (c, v, _) in enumerate(u):
        last = k == len(u) - 1 or (k == len(u) - 2 and u[-1][2] is None)
        if last and v in ("aa", "ee", "oo") and (c or k > 0):
            v = v[0] if v != "ee" else "i"          # "करता" -> karta, "की" -> ki
        out.append(c + v)
    return "".join(out)


def to_hinglish(text):
    text = text.replace("।", ".").replace("॥", ".")
    result = re.sub(r"[ऀ-ॿ]+", lambda m: _word(m.group()), text)
    result = re.sub(r"[ \t]+", " ", result)
    # Capitalise the start of each sentence.
    return re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), result.strip())
