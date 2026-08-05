#!/usr/bin/env python3
"""
Official FCC ULS Amateur Radio Database Importer.
Parses EN.dat from l_amat.zip into SQLite database /home/bill/aredn_pirate_demo/fcc_amateur.db
"""

import zipfile, sqlite3, os, sys

DB_PATH = "/home/bill/aredn_pirate_demo/fcc_amateur.db"
ZIP_PATH = "/tmp/fcc/l_amat.zip"

def import_fcc_db():
    if not os.path.exists(ZIP_PATH):
        print(f"Zip file not found at {ZIP_PATH}")
        return

    print("📦 Extracting EN.dat from official FCC ULS archive...")
    with zipfile.ZipFile(ZIP_PATH, 'r') as z:
        z.extract("EN.dat", "/tmp/fcc/")

    en_path = "/tmp/fcc/EN.dat"
    if not os.path.exists(en_path):
        print("EN.dat not found in archive.")
        return

    print("🗄️ Initializing SQLite database schema...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS callsigns (callsign TEXT PRIMARY KEY, name TEXT, city TEXT, state TEXT)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_callsign ON callsigns(callsign)")
    
    count = 0
    records = []

    print("⚡ Parsing official FCC Entity records (EN.dat)...")
    with open(en_path, 'r', encoding='latin-1', errors='ignore') as f:
        for line in f:
            parts = line.split('|')
            if len(parts) > 16:
                # EN record layout: parts[4] = Callsign, parts[7] = First Name, parts[8] = Last Name, parts[13] = City, parts[14] = State
                call = parts[4].strip().upper()
                first = parts[7].strip()
                last = parts[8].strip()
                city = parts[13].strip()
                state = parts[14].strip()

                if call and (first or last):
                    full_name = f"{first} {last}".strip()
                    records.append((call, full_name, city, state))
                    count += 1

                if len(records) >= 20000:
                    cursor.executemany("INSERT OR REPLACE INTO callsigns VALUES (?, ?, ?, ?)", records)
                    conn.commit()
                    records = []
                    print(f"Processed {count} callsigns...")

    if records:
        cursor.executemany("INSERT OR REPLACE INTO callsigns VALUES (?, ?, ?, ?)", records)
        conn.commit()

    conn.close()
    print(f"✅ Successfully imported {count} official FCC licensed amateur callsigns into {DB_PATH}!")

if __name__ == "__main__":
    import_fcc_db()
