# 🏴‍☠️ AREDN Pirate Mesh & Local QSL Card System Architecture
**DEF CON 34 Offline Demo Documentation**

---

## 1. System Overview
The AREDN Pirate Mesh demo operates 100% off-grid without internet. It uses an Anker PowerConf S3 microphone, local Whisper STT, SQLite FCC license lookup, local ComfyUI Stable Diffusion image generation, PIL card rendering, and local Ollama LLMs.

---

## 2. File Locations & Structure
- **Demo Root Directory**: `/home/bill/aredn_pirate_demo/`
- **Card Generator**: `/home/bill/aredn_pirate_demo/card_generator.py`
- **Orchestrator Script**: `/home/bill/aredn_pirate_demo/demo_orchestrator.py`
- **FCC Database & Lookup**: `/home/bill/aredn_pirate_demo/fcc_db/fcc_lookup.py` & `fcc_amateur.db`
- **ComfyUI Directory**: `/home/bill/ComfyUI/`
- **ComfyUI Start Script**: `/home/bill/aredn_pirate_demo/start_comfyui.sh`
- **Generated Cards Output**: `/home/bill/aredn_pirate_demo/static/cards/`
- **Downloads & Logos**:
  - Pirate Internet Logo: `/home/bill/Downloads/PirateInternet-TranspBG.jpg`
  - Dedicated Computing Logo (Dark): `/home/bill/Downloads/DC_Logo Black.jpg`

---

## 3. Card Generator (`card_generator.py`)
- **Dimensions**: `800 x 500 px` canvas.
- **Two-Column Layout**:
  - **Left Column (`x <= 180`)**:
    - Pirate Internet Logo: `x = 22, y = 135`, thumbnail `(165, 250)`.
    - Dedicated Computing Logo: `x = 15, y = 405`, thumbnail `(210, 75)` in bright metallic silver.
  - **Right Column (`x >= 200`)**:
    - Callsign: `x = 480, y = 160` (Gold bold font, size 40).
    - Operator Name: `x = 480, y = 210` (Primary bold font, size 20).
    - QSO Details Box: `x1 = 200, y1 = 250, x2 = 760, y2 = 375` (translucent fill `15, 15, 30, 185`).
    - Greeting Line 1 (`y = 408`): `Ahoy KM6SLF!` (Gold bold font).
    - Verification Line 2 (`y = 436`): `Ye be verified in the FCC Archives & signed into the AREDN Log!`.
    - Motto Line 3 (`y = 466`): `When all else fails, Amateur Radio Emergency Data Network`.
- **Backgrounds**: Loaded from ComfyUI outputs (`/home/bill/ComfyUI/output/`) generated with `dreamshaper_8.safetensors`.

---

## 4. Voice STT & Audio Pipeline (`demo_orchestrator.py`)
- **Audio Device**: Anker PowerConf S3 USB conference microphone (`plughw:S3,0`).
- **STT Engine**: `faster-whisper` running locally on host GPU.
- **Callsign Extraction**: Regex in `fcc_lookup.py` matches callsigns inside spoken audio (e.g., *"This is KM6 SLF, KM"* -> `KM6SLF`).

---

## 5. FCC Database Lookup (`fcc_lookup.py`)
- **Database**: SQLite database at `/home/bill/aredn_pirate_demo/fcc_db/fcc_amateur.db`.
- **Lookup Function**: `lookup_fcc_callsign(callsign)` returns `{callsign, name, city, state}`.
- **Preloaded Test Callsigns**:
  - `KM6SLF` -> Bill, San Clemente, CA
  - `KI6IZD` -> Drew Holtz, Tri-Cities, CA

---

## 6. ComfyUI Local Background Generation
- **Server URL**: `http://127.0.0.1:8188`
- **Model Checkpoint**: `dreamshaper_8.safetensors` stored in `/home/bill/ComfyUI/models/checkpoints/`.
- **Start Command**: `bash /home/bill/aredn_pirate_demo/start_comfyui.sh`

---

## 7. How to Make Common Adjustments
- **To change card font size or layout**: Edit `/home/bill/aredn_pirate_demo/card_generator.py`.
- **To add new callsigns to FCC DB**: Run sqlite3 queries against `/home/bill/aredn_pirate_demo/fcc_db/fcc_amateur.db`.
- **To change audio input device**: Modify `AUDIO_IN_DEVICE` in `/home/bill/aredn_pirate_demo/demo_orchestrator.py`.
