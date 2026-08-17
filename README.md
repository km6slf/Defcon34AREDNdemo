# 🏴‍☠️ DEF CON 34 AREDN Pirate Mesh & Local AI Kiosk

An offline, GPU-accelerated AI booth kiosk built for **DEF CON 34**. It features continuous YOLO vision presence detection, GPU Faster-Whisper Speech-to-Text (STT), pirate-voice Text-to-Speech (TTS), an offline FCC amateur radio database lookup, custom QSL card generation, and live interactive subtitles designed for noisy exhibition environments.

---

## 🌟 Key Features

* **100% Off-Grid & Offline**: Zero internet or cloud dependencies. Runs entirely on local GPU/CPU hardware.
* **YOLO Vision Presence State Machine**: Monitors IP camera video stream with YOLOv8n. Automatically triggers dialogue when a visitor approaches and holds QR code downloads **until the visitor leaves the camera's field of view**.
* **GPU-Accelerated Speech-to-Text (STT)**: Faster-Whisper running on CUDA (`small.en`, float16) with automatic callsign extraction, NATO phonetics parsing, and colloquial word fallback.
* **Noisy Environment Live Subtitles**: Real-time web display (`http://localhost:8080/`) streams clean dialogue subtitles and provides a keyboard input fallback for noisy event floors.
* **Offline FCC Ham Database Lookup**: Instant offline lookup against a 119 MB local SQLite database (`fcc_amateur.db`) containing all active FCC licensed ham radio operators.
* **QSL & Pirate Pass Card Generation**: Dynamically composes 800x500 px high-resolution cards using Pillow (PIL) and local ComfyUI Stable Diffusion backgrounds, complete with Dedicated Computing and Pirate Internet logos, translucent QSO detail boxes, and true UTC timestamps.
* **Privacy Isolation**: Multi-page web layout ensures previous visitors' cards are never exposed on idle or script screens.
* **RAG-Enabled Terminal Assistant (`local_agent`)**: Off-grid terminal assistant powered by Ollama (`qwen2.5-coder:14b`) that automatically indexes codebase documentation and architectural runbooks.
* **Security & Port Hardening**: Kiosk user isolation, boot autologin suppression, local-only admin interface (`http://localhost/admin`), and dynamic USB/Ethernet port locking (`lock_kiosk_ports.sh`).

---

## 🏗️ Hardware Requirements

* **GPU**: NVIDIA RTX A5000 (24 GB VRAM recommended, with smaller models should work with 10 or 12, CUDA 12 support).
* **RAM**: 32 GB+ (512 GB on primary workstation).
* **OS**: Ubuntu 26.04 LTS (or compatible Linux distribution).
* **Audio Hardware**: Anker PowerConf S3 USB conference speakerphone (`plughw:S3,0`) or IP camera audio input.
* **Camera**: RTSP/HTTP IP Camera (e.g. `http://192.168.8.134:8080/video`). Can be adapted to use USB camera.
* **Display**: Station kiosk monitor/TV.

---

## 📂 Codebase Overview

```text
aredn_pirate_demo/
├── demo_orchestrator.py      # Core dialogue state machine, audio I/O & vision event handler
├── yolo_detector.py          # YOLOv8n IP camera continuous person detection monitor
├── test_mic_whisper.py       # Faster-Whisper GPU CUDA speech recognition script
├── tts_engine.py             # Local TTS engine with pre-phonetic audio tuning
├── card_generator.py         # PIL card rendering & ComfyUI background compositor
├── fcc_db/
│   └── fcc_lookup.py         # SQLite FCC database lookup & callsign regex cleaner
├── web/                      # FastAPI web server, live subtitles UI, and card links
├── docs/                     # Architectural guides and RAG documentation base
│   └── system_architecture.md
├── lock_kiosk_ports.sh       # Hardware port lockdown script for kiosk security
├── setup_kiosk_security.sh   # Kiosk user hardening script
├── start_services.sh         # Launch script for background services
└── config.example.json       # Configuration template for camera and audio devices
```

---

## 🚀 Quickstart & Setup Guide

### 1. Clone & Set Up Environment
```bash
git clone https://github.com/km6slf/Defcon34AREDNdemo.git
cd Defcon34AREDNdemo

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt
```

### 2. Prepare Configuration
Copy the configuration template and set your camera IP and audio device:
```bash
cp config.example.json config.json
```

### 3. Obtain & Build Assets (Pre-Event)
* **FCC Database**: Download `l_amat.zip` from the FCC ULS Public Access site and build `fcc_amateur.db` using SQLite into `fcc_db/fcc_amateur.db`.
* **YOLO Model**: Place `yolov8n.pt` in the project root directory (auto-downloads on first internet-connected run).
* **ComfyUI Backgrounds**: Ensure ComfyUI is installed locally with `dreamshaper_8.safetensors` for SD background rendering.

### 4. Running the Demo Services
```bash
# Start background web server, orchestrator, and YOLO detector
bash start_services.sh

# Start Ollama LLM engine (for RAG agent)
bash start_ollama.sh

# Launch interactive RAG terminal agent
local_agent --model qwen2.5-coder:14b --chat
```

---

## 🔐 Security & Maintenance

To unlock hardware ports when logged in as administrator (`bill`):
```bash
sudo bash lock_kiosk_ports.sh unlock
```

---

## 📜 License

This project is licensed under the **GNU Affero General Public License v3.0 (GNU AGPLv3)** — see the [LICENSE](LICENSE) file for details.
