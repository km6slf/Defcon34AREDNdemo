# 🤖 DEF CON 34 AREDN Pirate Mesh & Offline Agentic AI Guide

Comprehensive reference guide for the **RAG-Enabled Terminal Agent (`local_agent`)**, the **AREDN Pirate Mesh Demo Infrastructure**, vision-based presence state machine, hardware routing, security controls, and session configurations.

---

## 1. 📖 RAG-Enabled Terminal Agent (`local_agent`)

Your terminal environment includes a **Retrieval-Augmented Generation (RAG) Engine** designed for off-grid operations at DEF CON 34. It automatically indexes and retrieves technical documentation and python source code before executing instructions or answering queries.

### ⚡ Enabling & Testing `local_agent` Demo Launch

Because `local_agent` relies on the local Ollama LLM backend to run inference, **Ollama must be started before launching `local_agent`**.

#### Step 1: Start Ollama Backend (Required Pre-requisite)
```bash
bash /home/bill/aredn_pirate_demo/start_ollama.sh
```

#### Step 2: Launch `local_agent` Interactive Shell
```bash
local_agent --model qwen2.5-coder:14b --chat
```
*(Displays `📖 Indexed XX codebase documentation chunks for instant RAG retrieval` on startup)*

#### Step 3: Prompt the Agent to Start Demo Stack
Inside the `Agentic-AI>` prompt, type:
> `"Please start up all demo services and ComfyUI"`

`local_agent` will retrieve [`service_startup_runbook.md`](file:///home/bill/aredn_pirate_demo/docs/service_startup_runbook.md) from its RAG knowledge base and execute the startup scripts.

---

### 💡 Additional Execution Commands
* **Single Task Query**:
  ```bash
  local_agent --model qwen2.5-coder:14b "how is the QSL card layout defined in card_generator.py?"
  ```

* **One-Line Master Terminal Startup (Without RAG Agent)**:
  ```bash
  bash /home/bill/aredn_pirate_demo/start_ollama.sh && bash /home/bill/aredn_pirate_demo/start_comfyui.sh && bash /home/bill/aredn_pirate_demo/start_services.sh
  ```

### 🧠 RAG Indexing & Knowledge Base
The RAG engine automatically monitors and indexes:
1. Architectural runbooks and guides in [`/home/bill/aredn_pirate_demo/docs/`](file:///home/bill/aredn_pirate_demo/docs/)
2. Python codebase files in [`/home/bill/aredn_pirate_demo/`](file:///home/bill/aredn_pirate_demo/)

> [!TIP]
> **Adding Operational Runbooks**: Drop any new markdown `.md` files into [`/home/bill/aredn_pirate_demo/docs/`](file:///home/bill/aredn_pirate_demo/docs/). The RAG engine will index them automatically on the next query.

---

## 2. 🏴‍☠️ AREDN Pirate Mesh Demo Architecture & Components

The DEF CON 34 demo runs 100% offline without external cloud dependencies.

### 📂 Primary Codebase Structure
* **Demo Root**: [`/home/bill/aredn_pirate_demo/`](file:///home/bill/aredn_pirate_demo/)
* **Orchestrator**: [`demo_orchestrator.py`](file:///home/bill/aredn_pirate_demo/demo_orchestrator.py) (Manages dialogue state machine, audio I/O, YOLO vision state, and web server streaming)
* **Vision & Presence Detection**: [`yolo_detector.py`](file:///home/bill/aredn_pirate_demo/yolo_detector.py) (YOLOv8n model analyzing IP camera RTSP/HTTP stream)
* **STT Speech Recognition**: [`test_mic_whisper.py`](file:///home/bill/aredn_pirate_demo/test_mic_whisper.py) (Faster-Whisper with CUDA acceleration on host GPU)
* **TTS Speech Engine**: [`tts_engine.py`](file:///home/bill/aredn_pirate_demo/tts_engine.py) (Local TTS with tuned rate and initial audio start delay)
* **QSL Card Generator**: [`card_generator.py`](file:///home/bill/aredn_pirate_demo/card_generator.py) (PIL rendering with ComfyUI background support)
* **FCC Ham Database**: [`fcc_amateur.db`](file:///home/bill/aredn_pirate_demo/fcc_amateur.db) & [`fcc_db/fcc_lookup.py`](file:///home/bill/aredn_pirate_demo/fcc_db/fcc_lookup.py) (Official FCC license records & lookup)
* **Security & Port Hardening**: [`lock_kiosk_ports.sh`](file:///home/bill/aredn_pirate_demo/lock_kiosk_ports.sh) & [`setup_kiosk_security.sh`](file:///home/bill/aredn_pirate_demo/setup_kiosk_security.sh)

---

## 3. 🛠️ Key State Machine & Interface Flow Refinements

### 👁️ Vision-Based Presence vs. QR Code Display Duration
* **Elimination of Fixed 30s Timer**: The fixed 30-second post-dialogue timer was removed.
* **Camera Field-of-View Presence Tracking**: After the dialogue completes, the **QR codes and downloadable card remain displayed on screen continuously as long as the visitor remains in the camera's field of view**.
* **Automatic Reset**: When [`yolo_detector.py`](file:///home/bill/aredn_pirate_demo/yolo_detector.py) detects that the visitor has walked out of view, the interface automatically resets to the idle script page.

### 📜 Live Script Page (Idle & Demo States) for Noisy Environments
* **Idle State Display**: While waiting for a visitor to approach, the web UI displays the live script page and input fields, allowing users to pre-enter their callsign or name if desired.
* **Active Demo Subtitles**: During the live dialogue, the live script updates in real time with clean text subtitles (separate from phonetic TTS pronunciations) to assist participants when DEF CON floor noise degrades STT performance.
* **Keyboard & Button Fallbacks**: Participants can type their callsign or name directly on screen at any point.

### 🎨 QSL Card Generation & Privacy Protections
* **Canvas Layout**: 800 x 500 px canvas with translucent QSO detail overlay (`15, 15, 30, 185`).
* **Branding & Timestamps**: Dedicated Computing logo (Dark/Bright Silver), Pirate Internet logo, and true UTC timestamping.
* **Privacy Isolation**: Two-page layout ensures previous visitors' cards are never shown on the main script or idle pages.

### 🔐 Security, Kiosk Hardening & Boot Behavior
* **Restricted Admin Interface (`http://localhost/admin`)**: Restricted exclusively to `localhost` access to prevent LAN attacks. Features camera IP/port configuration, dual audio I/O selectors, and manual card generation.
* **Kiosk User Restrictions**: User `kiosk` runs demo elements automatically upon login with no permission to view/modify system files or settings.
* **System Boot Behavior**: Boot autologin is disabled; the system remains idle at the GDM account selection screen until a user logs in.
* **Dynamic Hardware Port Locking**: Running [`lock_kiosk_ports.sh`](file:///home/bill/aredn_pirate_demo/lock_kiosk_ports.sh) blocks unused USB, Ethernet, and management ports when `kiosk` user is active, while automatically unlocking ports when `bill` logs in directly or over RDP.

---

## 4. 🚀 Operational Commands & Service Management

| Component | Command / Script Path |
| :--- | :--- |
| **Start All Demo Services** | `bash /home/bill/aredn_pirate_demo/start_services.sh` |
| **Start Local Ollama LLM** | `bash /home/bill/aredn_pirate_demo/start_ollama.sh` |
| **Start ComfyUI Server** | `bash /home/bill/aredn_pirate_demo/start_comfyui.sh` |
| **Unlock Hardware Ports** | `sudo bash /home/bill/aredn_pirate_demo/lock_kiosk_ports.sh unlock` |
| **Run Kiosk Security Hardening** | `bash /home/bill/aredn_pirate_demo/setup_kiosk_security.sh` |

---

## 📂 System Knowledge Base Location
To add documentation or runbooks for DEF CON 34, drop markdown files into:
```text
/home/bill/aredn_pirate_demo/docs/
```
The RAG engine will automatically pick them up on the next query!
