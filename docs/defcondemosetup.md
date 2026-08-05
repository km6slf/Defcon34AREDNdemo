# 🏴‍☠️ DefCon 34 Demo Setup — Pirate AREDN Table & Local AI Kiosk
*NVIDIA RTX A5000 Workstation, 100% Offline — YOLO Vision Presence + Faster-Whisper CUDA STT + Pirate-Voice TTS + ComfyUI QSL Card Generator + Local FCC Database + Security Hardening*

---

## 1. 📖 The Demo Overview

A camera monitors the AREDN pirate booth. When YOLO vision detects a visitor standing at the table, the system initiates an interactive pirate dialogue:
1. **Greetings & Ham Verification**: The system speaks in a pirate voice ("*Ahoy, welcome to the AREDN Pirate Mesh! Be ye a ham?*") while displaying live subtitles on a monitor.
2. **STT & Keyboard Input Fallback**: Visitors can speak into an Anker PowerConf S3 speakerphone or type their callsign/name directly on screen if the venue floor is noisy.
3. **Local FCC Database Lookup**: For ham operators, the system validates the spoken/typed callsign against a 119 MB local SQLite database (`fcc_amateur.db`) containing active FCC licensed operators.
4. **QSL / Pirate Pass Card Rendering**: Generates a custom 800x500 px card combining local ComfyUI Stable Diffusion artwork, Dedicated Computing & Pirate Internet branding, translucent QSO overlays, and true UTC timestamps.
5. **Dynamic Presence & QR Codes**: Shows QR codes to join the local AREDN Wi-Fi AP and download the personalized card. The QR display stays active **continuously until the visitor leaves the camera's field of view**, automatically resetting to idle mode when they walk away.

**Everything runs 100% locally with zero internet dependency.**

---

## 2. 🖥️ Hardware Setup & Device Routing

- **GPU**: NVIDIA RTX A5000 (24 GB GDDR6 VRAM, CUDA 12 acceleration).
- **RAM**: 512 GB DDR5.
- **OS**: Ubuntu 26.04 LTS.
- **Camera**: IP Camera (RTSP/HTTP stream, default `http://192.168.8.134:8080/video`). Configurable via local admin site.
- **Audio Hardware**: Anker PowerConf S3 USB conference speakerphone (`plughw:S3,0`). Admin site supports switching input/output streams (USB Mic, IP Camera audio, RDP laptop audio).
- **Display**: Station kiosk monitor displaying live subtitles, interactive text entry, and QR card downloads.

---

## 3. 📂 Codebase & File Locations

All demo components reside in [`/home/bill/aredn_pirate_demo/`](file:///home/bill/aredn_pirate_demo/):

| Component | Path | Function |
| :--- | :--- | :--- |
| **Demo Orchestrator** | [`demo_orchestrator.py`](file:///home/bill/aredn_pirate_demo/demo_orchestrator.py) | Controls state machine, dialogue, audio I/O, and vision events |
| **YOLO Vision Monitor** | [`yolo_detector.py`](file:///home/bill/aredn_pirate_demo/yolo_detector.py) | YOLOv8n continuous person detection & presence tracking |
| **STT Engine** | [`test_mic_whisper.py`](file:///home/bill/aredn_pirate_demo/test_mic_whisper.py) | Faster-Whisper GPU CUDA speech recognition |
| **TTS Engine** | [`tts_engine.py`](file:///home/bill/aredn_pirate_demo/tts_engine.py) | Local TTS with pre-phonetic audio tuning & subtitle output |
| **QSL Card Generator** | [`card_generator.py`](file:///home/bill/aredn_pirate_demo/card_generator.py) | PIL card compositor with ComfyUI artwork integration |
| **FCC Database** | [`fcc_amateur.db`](file:///home/bill/aredn_pirate_demo/fcc_amateur.db) & [`fcc_db/fcc_lookup.py`](file:///home/bill/aredn_pirate_demo/fcc_db/fcc_lookup.py) | SQLite local ham operator lookup |
| **Terminal RAG Agent** | `local_agent` | Off-grid terminal assistant with automatic codebase indexing |
| **Security Scripts** | [`lock_kiosk_ports.sh`](file:///home/bill/aredn_pirate_demo/lock_kiosk_ports.sh) & [`setup_kiosk_security.sh`](file:///home/bill/aredn_pirate_demo/setup_kiosk_security.sh) | Port lockdown & kiosk user security controls |

---

## 4. ⚙️ Software Stack & Technical Architecture

| Component | Choice | Processing Unit | Details |
| :--- | :--- | :--- | :--- |
| **Person Detection** | YOLOv8n (`yolov8n.pt`) | GPU | Min 2.5% frame area threshold, 3 consecutive frame verification (~0.5s) to avoid false triggers |
| **Speech-to-Text (STT)** | Faster-Whisper (`small.en`) | GPU CUDA float16 | On-demand transcription with CPU int8 fallback. NATO & colloquial callsign parsing |
| **Text-to-Speech (TTS)** | Local TTS / Coqui | CPU / Audio | Phonetic text tuning ("*Ah hoy*", "*ARE Din*", "*F C C*") paired with clean display text subtitles |
| **Local LLM & RAG** | Ollama (`qwen2.5-coder:14b`) | GPU | Drives `local_agent` interactive terminal shell and off-grid documentation indexing |
| **Card Generation** | PIL + ComfyUI (`dreamshaper_8`) | CPU + GPU | 800x500 px PNG canvas, Dedicated Computing & Pirate logos, translucent QSO box |
| **FCC Database** | SQLite (`fcc_amateur.db`) | CPU | 119 MB database pre-loaded with full active FCC amateur license records |
| **Web Kiosk UI** | FastAPI + Static Web App | CPU | Live subtitles, pre-typed keyboard input, QR codes, and multi-page privacy protection |

---

## 5. 🔄 Core Workflow & Presence State Machine

```mermaid
flowchart TD
    A[Camera Feed Monitor yolo_detector.py] -->|Person Detected in FOV| B[Trigger Kiosk Backend API]
    B --> C[Orchestrator Starts Visitor Flow]
    C --> D[Speak Pirate Greeting & Stream Live Subtitles]
    D --> E{Visitor Response STT or Keyboard}
    E -->|Ham Radio Operator| F[Lookup Callsign in fcc_amateur.db]
    E -->|Guest / Non-Ham| G[Extract Visitor Name]
    F --> H[Generate Official QSL Card]
    G --> I[Generate Honorary Pirate Pass]
    H --> J[Display QR Codes & Card Download Link]
    I --> J
    J --> K{Person Still in Camera FOV?}
    K -->|Yes| J
    K -->|No Person Left FOV| L[Reset State to Idle Script Page]
```

### Key Refinements:
- **Presence-Based QR Display**: Fixed 30-second post-dialogue timer removed. QR code screen stays active until visitor walks away from camera view.
- **Noisy Environment Live Subtitles**: Real-time subtitles and input boxes remain visible during idle and active demo states to ensure seamless operation in noisy venue environments.
- **Privacy Protections**: Two-page layout ensures previous visitors' cards are never shown on the idle or main script pages.

---

## 6. 🔐 Security Controls, Port Hardening & Boot Config

1. **Unprivileged Kiosk Account**:
   - User `kiosk` runs demo elements automatically without sudo or administrative rights.
2. **GDM Display Manager Boot Behavior**:
   - Boot autologin is disabled. System stays idle at the login screen until an account is chosen.
3. **Dynamic Port Lockdown**:
   - [`lock_kiosk_ports.sh`](file:///home/bill/aredn_pirate_demo/lock_kiosk_ports.sh) disables unused USB, Ethernet, and management ports when `kiosk` is active.
   - Automatically unlocks hardware ports when user `bill` logs in directly or over RDP.
4. **Localhost-Restricted Admin Site**:
   - Admin page (`http://localhost/admin`) is restricted to `localhost` to prevent unauthorized network access over LAN/AREDN.

---

## 7. 🚀 Operational Command Reference

### Launching Background Services
```bash
# Start all demo services (Web server, Orchestrator, YOLO vision)
bash /home/bill/aredn_pirate_demo/start_services.sh

# Start Ollama LLM server
bash /home/bill/aredn_pirate_demo/start_ollama.sh

# Start ComfyUI server
bash /home/bill/aredn_pirate_demo/start_comfyui.sh
```

### Terminal RAG Agent
```bash
# Launch interactive terminal RAG agent
local_agent --model qwen2.5-coder:14b --chat
```

### Security & Port Commands
```bash
# Manually unlock hardware ports for maintenance (bill user)
sudo bash /home/bill/aredn_pirate_demo/lock_kiosk_ports.sh unlock

# Execute kiosk security hardening
bash /home/bill/aredn_pirate_demo/setup_kiosk_security.sh
```

---

## 📋 Pre-Con Verification Checklist

- [x] Full offline dry run executed with network interfaces disabled.
- [x] `nvidia-smi` confirms RTX A5000 GPU, 24 GB VRAM, and CUDA 12 driver initialization.
- [x] YOLO person detection operates continuously with zero VRAM contention against STT/LLM.
- [x] Local SQLite FCC lookup ([`fcc_amateur.db`](file:///home/bill/aredn_pirate_demo/fcc_amateur.db)) resolves callsigns offline instantly.
- [x] Dual audio I/O selectors verified on Anker PowerConf S3 speakerphone.
- [x] QR code display remains visible until visitor steps out of camera field of view.
- [x] Kiosk port locking ([`lock_kiosk_ports.sh`](file:///home/bill/aredn_pirate_demo/lock_kiosk_ports.sh)) verified under `kiosk` user.
