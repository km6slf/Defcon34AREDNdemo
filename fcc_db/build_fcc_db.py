#!/usr/bin/env python3
import os
import sqlite3
import zipfile
import sys

DB_PATH = "/home/bill/aredn_pirate_demo/fcc_amateur.db"
ZIP_PATH = "/home/bill/aredn_pirate_demo/l_amat.zip"

SAMPLE_CALLSIGNS = [
    ("W1AW", "ARRL HQ OPERATOR", "NEWINGTON", "CT"),
    ("K6OTA", "BLACK ROCK AMATEUR RADIO CLUB", "SAN FRANCISCO", "CA"),
    ("W6A", "DEFCON AMATEUR RADIO CLUB", "LAS VEGAS", "NV"),
    ("K6A", "PIRATE AREDN TABLE", "LAS VEGAS", "NV"),
    ("N6CALL", "BLACKBEARD THE HAM", "PORT ROYAL", "NC"),
    ("W2COP", "DEFCON PIRATE RADIO", "BROOKLYN", "NY"),
    ("K3JOK", "JOLLY ROGER", "TAMPA", "FL")
]

def init_db(db_path=DB_PATH):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS callsigns (
            callsign TEXT PRIMARY KEY,
            name TEXT,
            city TEXT,
            state TEXT
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_callsign ON callsigns(callsign);")
    conn.commit()
    return conn

def parse_fcc_files(zip_path, conn):
    if not os.path.exists(zip_path):
        print(f"Zip file {zip_path} not found. Populating DB with default sample test callsigns...")
        cursor = conn.cursor()
        cursor.executemany(
            "INSERT OR REPLACE INTO callsigns (callsign, name, city, state) VALUES (?, ?, ?, ?)",
            SAMPLE_CALLSIGNS
        )
        conn.commit()
        print(f"Inserted {len(SAMPLE_CALLSIGNS)} sample callsigns into {DB_PATH}")
        return

    print(f"Extracting and parsing {zip_path}...")
    with zipfile.ZipFile(zip_path, 'r') as z:
        z.extractall("/tmp/fcc_extract")

    hd_path = "/tmp/fcc_extract/HD.dat"
    en_path = "/tmp/fcc_extract/EN.dat"

    # Step 1: Parse HD.dat (Unique System Identifier -> Callsign)
    # Header format: Record Type | System ID | ... | Callsign at field index 4 (0-indexed)
    sys_to_call = {}
    if os.path.exists(hd_path):
        print("Parsing HD.dat...")
        with open(hd_path, "r", encoding="latin-1") as f:
            for line in f:
                parts = line.split("|")
                if len(parts) > 5 and parts[0] == "HD":
                    sys_id = parts[1].strip()
                    callsign = parts[4].strip().upper()
                    if sys_id and callsign:
                        sys_to_call[sys_id] = callsign

    # Step 2: Parse EN.dat (System ID -> Name, City, State)
    rows_to_insert = []
    if os.path.exists(en_path):
        print("Parsing EN.dat...")
        with open(en_path, "r", encoding="latin-1") as f:
            for line in f:
                parts = line.split("|")
                if len(parts) > 17 and parts[0] == "EN":
                    sys_id = parts[1].strip()
                    if sys_id in sys_to_call:
                        callsign = sys_to_call[sys_id]
                        entity_name = parts[6].strip()
                        first_name = parts[7].strip()
                        last_name = parts[9].strip()
                        city = parts[15].strip()
                        state = parts[16].strip()

                        if entity_name:
                            full_name = entity_name
                        elif first_name or last_name:
                            full_name = f"{first_name} {last_name}".strip()
                        else:
                            full_name = "AMATEUR OPERATOR"

                        rows_to_insert.append((callsign, full_name.upper(), city.upper(), state.upper()))

    cursor = conn.cursor()
    cursor.executemany(
        "INSERT OR REPLACE INTO callsigns (callsign, name, city, state) VALUES (?, ?, ?, ?)",
        rows_to_insert
    )
    conn.commit()
    print(f"Successfully loaded {len(rows_to_insert)} callsigns into SQLite DB.")

if __name__ == "__main__":
    conn = init_db()
    parse_fcc_files(ZIP_PATH, conn)
    conn.close()
