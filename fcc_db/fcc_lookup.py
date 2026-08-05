#!/usr/bin/env python3
import sqlite3
import os
import re

DB_PATH = "/home/bill/aredn_pirate_demo/fcc_amateur.db"

PHONETIC_MAP = {
    'ALPHA': 'A', 'ALFA': 'A',
    'BRAVO': 'B',
    'CHARLIE': 'C',
    'DELTA': 'D',
    'ECHO': 'E',
    'FOXTROT': 'F',
    'GOLF': 'G',
    'HOTEL': 'H',
    'INDIA': 'I',
    'JULIET': 'J', 'JULIETT': 'J',
    'KILO': 'K',
    'LIMA': 'L',
    'MIKE': 'M',
    'NOVEMBER': 'N',
    'OSCAR': 'O',
    'PAPA': 'P',
    'QUEBEC': 'Q',
    'ROMEO': 'R',
    'SIERRA': 'S',
    'TANGO': 'T',
    'UNIFORM': 'U',
    'VICTOR': 'V',
    'WHISKEY': 'W',
    'XRAY': 'X', 'X-RAY': 'X',
    'YANKEE': 'Y',
    'ZULU': 'Z',
    'ZERO': '0', 'ONE': '1', 'TWO': '2', 'THREE': '3', 'FOUR': '4',
    'FIVE': '5', 'SIX': '6', 'SEVEN': '7', 'EIGHT': '8', 'NINE': '9', 'NINER': '9'
}

DIGIT_MAP = {
    'ZERO': '0', 'ONE': '1', 'TWO': '2', 'THREE': '3', 'FOUR': '4',
    'FIVE': '5', 'SIX': '6', 'SEVEN': '7', 'EIGHT': '8', 'NINE': '9', 'NINER': '9'
}

def parse_phonetic_words(spoken_text: str) -> str:
    """Convert ITU NATO & colloquial phonetic words (e.g. King Mary Six Sugar Lemon Florida) to callsign string."""
    clean_text = re.sub(r'\b(?:THIS IS|MY CALLSIGN IS|CALLSIGN|OVER|OUT|STATION|RADIO)\b', '', spoken_text.upper())
    words = re.findall(r'[A-Za-z0-9]+', clean_text)
    
    parsed = []
    for w in words:
        if w in DIGIT_MAP:
            parsed.append(DIGIT_MAP[w])
        elif w.isdigit():
            parsed.append(w)
        elif w in PHONETIC_MAP:
            parsed.append(PHONETIC_MAP[w])
        elif len(w) == 1 and w.isalpha():
            parsed.append(w)
        elif len(w) > 1 and w.isalpha():
            # Universal First-Letter Extraction (e.g., Adam -> A, King -> K, Mary -> M, Sugar -> S)
            parsed.append(w[0])

    return ''.join(parsed)

def clean_callsign(raw_input: str) -> str:
    """
    Extract and validate US Amateur Radio callsign (e.g. KM6SLF, W1AW, N6AAA).
    Supports direct alphanumeric (KM6SLF), Whisper STT with commas/dots ("K, M6, SLF."),
    ITU Phonetic (Kilo Mike Six...), and Colloquial Phonetic (King Mary Six...).
    Filters out TTS speaker echo phrases.
    """
    if not raw_input:
        return ""

    raw_upper = raw_input.upper()
    # Filter out TTS speaker echo phrases
    if any(echo in raw_upper for echo in ["AREDN", "ARCHIVES", "VERIFIED", "PIRATE", "WELCOME", "OPERATOR CLUB"]):
        return ""

    # 1. Strip non-alphanumeric punctuation except spaces for phonetic check
    cleaned_input = re.sub(r'[^A-Za-z0-9\s]', ' ', raw_input)

    # 2. Try parsing ITU & Colloquial First-Letter Phonetic words
    phonetic_candidate = parse_phonetic_words(cleaned_input)
    match_phonetic = re.search(r'([AKNW][A-Z]?\d[A-Z]{1,3})', phonetic_candidate)
    if match_phonetic:
        return match_phonetic.group(1)

    # 3. Strip ALL spaces and punctuation to form a single alphanumeric string
    # e.g., 'K, M6, SLF.' -> 'KM6SLF', 'W, 1, A, W' -> 'W1AW'
    pure_alphanumeric = re.sub(r'[^A-Za-z0-9]', '', raw_input).upper()

    # 4. Strict US FCC Callsign Regex (Prefix A/K/N/W + optional 2nd letter + 1 digit + 1-3 letter suffix)
    match = re.search(r'([AKNW][A-Z]?\d[A-Z]{1,3})', pure_alphanumeric)
    if match:
        return match.group(1)

    return ""

def format_fcc_name(raw_name: str) -> str:
    if not raw_name:
        return "PIRATE HAM"
    if ',' in raw_name:
        parts = raw_name.split(',', 1)
        last = parts[0].strip()
        first_middle = parts[1].strip()
        fm_words = first_middle.split()
        first = fm_words[0] if fm_words else ""
        return f"{first} {last}".upper()
    return raw_name.upper()

def lookup_callsign(callsign: str, db_path: str = DB_PATH) -> dict:
    cleaned = clean_callsign(callsign)
    if not cleaned or not os.path.exists(db_path):
        return {"callsign": cleaned, "found": False, "name": "Unknown Pirate", "city": "Unknown", "state": "XX"}

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT callsign, name, city, state FROM callsigns WHERE callsign = ?", (cleaned,))
        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                "callsign": row[0],
                "name": format_fcc_name(row[1]),
                "city": row[2] if row[2] else "LAS VEGAS",
                "state": row[3] if row[3] else "NV",
                "found": True
            }
    except Exception as e:
        print(f"Error querying FCC DB: {e}")

    return {
        "callsign": cleaned,
        "found": False,
        "name": f"Operator {cleaned}" if cleaned else "Unknown Pirate",
        "city": "7 Seas",
        "state": "XX"
    }

lookup_fcc_callsign = lookup_callsign

if __name__ == "__main__":
    import sys
    test_call = sys.argv[1] if len(sys.argv) > 1 else "W1AW"
    res = lookup_callsign(test_call)
    print("Lookup result:", res)
