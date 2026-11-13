"""Guard for the Quran text before any surah video is built.

The Hinglish in data/quran/quran_maududi.json was rebuilt word for word from the Maududi Urdu and
passed the full audit in tools/quran_text_audit (report: data/quran/hinglish_verification_report.json).
This quick check runs on every build:
  - the file is byte-for-byte the verified version (any edit must be re-audited first);
  - 114 surahs, 6,236 ayat, no empty Arabic/Urdu/Hinglish;
  - per ayah: every negation (نہ / نہیں / مت / نا-) is in the Hinglish, numbers and brackets match.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

DATA = Path("data/quran/quran_maududi.json")
SHA = Path("data/quran/VERIFIED_SHA256")
U_NEG = re.compile(r"(?<![ء-ۿ])(نہ|نہیں|مت|نا)(?![ء-ۿ])")
R_NEG = re.compile(r"(?<![A-Za-z'-])(na|nahin|nahi|mat)(?![A-Za-z'-])", re.I)
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")


def main():
    problems = []
    digest = hashlib.sha256(DATA.read_bytes()).hexdigest()
    if digest != SHA.read_text().strip():
        problems.append("quran_maududi.json changed since it was verified; re-run tools/quran_text_audit and update VERIFIED_SHA256")
    surahs = json.loads(DATA.read_text(encoding="utf-8"))
    ayat = [(s["surah"], a) for s in surahs for a in s["ayat"]]
    if len(surahs) != 114 or len(ayat) != 6236:
        problems.append(f"expected 114 surahs / 6236 ayat, found {len(surahs)} / {len(ayat)}")
    for n, a in ayat:
        k = f"{n}:{a['ayah']}"
        if not all(a.get(f, "").strip() for f in ("arabic", "urdu", "roman_urdu")):
            problems.append(f"{k}: empty text")
            continue
        u, r = a["urdu"], a["roman_urdu"]
        if len(U_NEG.findall(u)) != len(R_NEG.findall(r)):
            problems.append(f"{k}: negation count differs (Urdu {len(U_NEG.findall(u))}, Hinglish {len(R_NEG.findall(r))})")
        if re.findall(r"\d+", u.translate(DIGITS)) != re.findall(r"\d+", r):
            problems.append(f"{k}: numbers differ")
        if u.count("(") != r.count("(") or u.count(")") != r.count(")"):
            problems.append(f"{k}: brackets differ")
    if problems:
        for p in problems[:50]:
            print(f"::error title=Quran text check::{p}")
        sys.exit(1)
    print(f"Quran text OK: 6,236 ayat, verified version {digest[:12]}.")


if __name__ == "__main__":
    main()
