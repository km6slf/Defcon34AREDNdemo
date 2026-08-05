#!/usr/bin/env python3
import os
import io
import time
import json
import requests
import subprocess
import qrcode
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import sys

# Add parent directory to python path
sys.path.append("/home/bill/aredn_pirate_demo")
from card_generator import create_pirate_card, CARDS_DIR
from fcc_db.fcc_lookup import lookup_callsign

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Pirate AREDN Kiosk")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve card images
app.mount("/static/cards", StaticFiles(directory=CARDS_DIR), name="cards")

CONFIG_PATH = "/home/bill/aredn_pirate_demo/config.json"

def read_camera_config():
    cfg = {
        "camera_ip": "192.168.8.134",
        "camera_port": 8080,
        "camera_path": "/video",
        "audio_source_type": "usb_mic",
        "usb_mic_device": "plughw:S3,0",
        "camera_audio_path": "/audio.wav",
        "audio_output_type": "usb_speaker",
        "usb_speaker_device": "plughw:S3,0",
        "camera_audio_output_path": "/audio.wav"
    }
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r") as f:
                data = json.load(f)
                cfg.update(data)
        except Exception:
            pass
    return cfg

def write_camera_config(
    ip: str, port: int, path: str,
    audio_source_type: str = "usb_mic", usb_mic_device: str = "plughw:S3,0", camera_audio_path: str = "/audio.wav",
    audio_output_type: str = "usb_speaker", usb_speaker_device: str = "plughw:S3,0", camera_audio_output_path: str = "/audio.wav"
):
    cfg = {
        "camera_ip": str(ip).strip(),
        "camera_port": int(port),
        "camera_path": str(path).strip(),
        "audio_source_type": str(audio_source_type).strip(),
        "usb_mic_device": str(usb_mic_device).strip(),
        "camera_audio_path": str(camera_audio_path).strip(),
        "audio_output_type": str(audio_output_type).strip(),
        "usb_speaker_device": str(usb_speaker_device).strip(),
        "camera_audio_output_path": str(camera_audio_output_path).strip()
    }
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg, f, indent=4)
    return cfg

def verify_localhost(request: Request):
    client_host = request.client.host if request.client else ""
    if client_host not in ["127.0.0.1", "::1", "localhost"]:
        raise HTTPException(
            status_code=403,
            detail="Access Denied: The /admin panel is strictly restricted to localhost (127.0.0.1)."
        )

# WiFi configuration (QR 1) as specified in defcondemosetup.md
WIFI_SSID = "Defcon34AREDN"
WIFI_SECURITY = "WPA"
WIFI_PASSWORD = "Defcon34AREDN"
WIFI_QR_STRING = f"WIFI:T:{WIFI_SECURITY};S:{WIFI_SSID};P:{WIFI_PASSWORD};;"

# Global State
global_state = {
    "person_detected": False,
    "current_stage": "idle", # idle, greeting, asking_ham, asking_callsign, asking_name, completed
    "live_subtitle": "🏴‍☠️ Pirate Kiosk Ready. Walk up or type below to interact!",
    "dialog_history": [],
    "pending_input": "",
    "visitor": {
        "is_ham": True,
        "callsign": "W1AW",
        "name": "ARRL HQ OPERATOR",
        "city": "NEWINGTON",
        "state": "CT",
        "card_filename": ""
    },
    "last_activity": time.time(),
    "wifi_qr_string": WIFI_QR_STRING,
    "card_url": ""
}

class VisitorUpdate(BaseModel):
    is_ham: bool
    callsign: str = ""
    name: str = ""

class SubtitleModel(BaseModel):
    speaker: str = "pirate" # "pirate", "visitor", "system"
    text: str

class UserInputModel(BaseModel):
    input_text: str

class CameraConfigModel(BaseModel):
    camera_ip: str
    camera_port: int = 8080
    camera_path: str = "/video"
    audio_source_type: str = "usb_mic"
    usb_mic_device: str = "plughw:S3,0"
    camera_audio_path: str = "/audio.wav"
    audio_output_type: str = "usb_speaker"
    usb_speaker_device: str = "plughw:S3,0"
    camera_audio_output_path: str = "/audio.wav"

class ManualCardModel(BaseModel):
    card_type: str = "qsl" # "qsl" or "greeting"
    callsign: str = ""
    name: str = ""
    date_str: str = ""

@app.get("/api/state")
def get_state():
    return global_state

@app.post("/api/trigger_person")
def trigger_person(detected: bool = True):
    global_state["person_detected"] = detected
    global_state["last_activity"] = time.time()
    if detected and global_state["current_stage"] == "idle":
        global_state["current_stage"] = "greeting"
    elif not detected:
        global_state["current_stage"] = "idle"
    return {"status": "ok", "state": global_state}

@app.post("/api/update_visitor")
def update_visitor(v: VisitorUpdate):
    if v.is_ham and v.callsign:
        fcc_info = lookup_callsign(v.callsign)
        visitor_data = {
            "is_ham": True,
            "callsign": fcc_info["callsign"],
            "name": fcc_info["name"],
            "city": fcc_info["city"],
            "state": fcc_info["state"]
        }
    else:
        visitor_data = {
            "is_ham": False,
            "callsign": "",
            "name": v.name or "Honorary Pirate Mate",
            "city": "Port Royal",
            "state": "NV"
        }

    # Generate card PNG
    card_fn = create_pirate_card(visitor_data, is_ham=visitor_data["is_ham"])
    visitor_data["card_filename"] = card_fn
    
    global_state["visitor"] = visitor_data
    global_state["card_url"] = f"/static/cards/{card_fn}"
    global_state["current_stage"] = "completed"
    global_state["last_activity"] = time.time()
    
    return {"status": "ok", "visitor": visitor_data, "card_url": global_state["card_url"]}

@app.post("/api/dialog/subtitle")
def update_subtitle(sub: SubtitleModel):
    global_state["live_subtitle"] = sub.text
    global_state["dialog_history"].append({"speaker": sub.speaker, "text": sub.text, "time": time.time()})
    if len(global_state["dialog_history"]) > 20:
        global_state["dialog_history"] = global_state["dialog_history"][-20:]
    return {"status": "ok", "live_subtitle": sub.text}

@app.post("/api/user_input")
def set_user_input(inp: UserInputModel):
    text = inp.input_text.strip()
    if text:
        global_state["pending_input"] = text
        global_state["dialog_history"].append({"speaker": "visitor", "text": f"⌨️ User Input: {text}", "time": time.time()})
        global_state["last_activity"] = time.time()
        # If currently idle, trigger person detection so demo starts immediately!
        if global_state["current_stage"] == "idle":
            global_state["person_detected"] = True
            global_state["current_stage"] = "greeting"
    return {"status": "ok", "input": text}

@app.get("/api/user_input")
def pop_user_input():
    val = global_state.get("pending_input", "")
    global_state["pending_input"] = ""
    return {"input": val}

# Admin API Endpoints (Restricted to localhost)
@app.get("/api/admin/config")
def get_admin_config(request: Request):
    verify_localhost(request)
    cfg = read_camera_config()
    url = f"http://{cfg['camera_ip']}:{cfg['camera_port']}{cfg['camera_path']}"
    online = False
    try:
        res = requests.get(url, stream=True, timeout=2)
        if res.status_code in [200, 206, 301, 302]:
            online = True
        res.close()
    except Exception:
        online = False
    return {"config": cfg, "camera_url": url, "camera_online": online}

@app.post("/api/admin/config")
def set_admin_config(c: CameraConfigModel, request: Request):
    verify_localhost(request)
    cfg = write_camera_config(
        c.camera_ip, c.camera_port, c.camera_path,
        c.audio_source_type, c.usb_mic_device, c.camera_audio_path,
        c.audio_output_type, c.usb_speaker_device, c.camera_audio_output_path
    )
    return {"status": "ok", "config": cfg}

@app.post("/api/admin/test_audio")
def test_audio_recording(request: Request):
    verify_localhost(request)
    try:
        from demo_orchestrator import record_audio_to_wav
        test_wav = "/tmp/admin_test_audio.wav"
        success = record_audio_to_wav(test_wav, duration_sec=2)
        size = os.path.getsize(test_wav) if (success and os.path.exists(test_wav)) else 0
        return {"status": "ok" if (success and size > 0) else "error", "file_size_bytes": size, "path": test_wav}
    except Exception as e:
        return {"status": "error", "detail": str(e)}

@app.post("/api/admin/test_speaker")
def test_speaker_output(request: Request):
    verify_localhost(request)
    try:
        from tts_engine import speak_phrase
        success = speak_phrase("Ahoy matey! Testing audio speaker output.")
        return {"status": "ok" if success else "error"}
    except Exception as e:
        return {"status": "error", "detail": str(e)}

@app.post("/api/admin/manual_card")
def generate_manual_card(m: ManualCardModel, request: Request):
    verify_localhost(request)
    is_ham = (m.card_type.lower() == "qsl")
    callsign = m.callsign.upper().strip() if m.callsign else "KM6SLF"
    name = m.name.strip() if m.name else ("Honorary Pirate Mate" if not is_ham else "DEF CON Operator")
    
    if is_ham:
        fcc_info = lookup_callsign(callsign)
        visitor_data = {
            "is_ham": True,
            "callsign": fcc_info["callsign"],
            "name": name if (name and name != "Honorary Pirate Mate") else fcc_info["name"],
            "city": fcc_info["city"],
            "state": fcc_info["state"]
        }
    else:
        visitor_data = {
            "is_ham": False,
            "callsign": "",
            "name": name,
            "city": "Port Royal",
            "state": "NV"
        }

    date_str = m.date_str.strip() if m.date_str else None
    card_fn = create_pirate_card(visitor_data, is_ham=is_ham, date_str=date_str)
    visitor_data["card_filename"] = card_fn

    global_state["visitor"] = visitor_data
    global_state["card_url"] = f"/static/cards/{card_fn}"
    global_state["current_stage"] = "completed"
    global_state["last_activity"] = time.time()

    return {
        "status": "ok",
        "card_filename": card_fn,
        "card_url": f"/static/cards/{card_fn}",
        "visitor": visitor_data
    }

@app.get("/qr/wifi.png")
def get_wifi_qr():
    """Generates QR Code 1: AREDN WiFi AP Join String"""
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(WIFI_QR_STRING)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")

@app.get("/qr/card.png")
def get_card_qr(request: Request):
    """Generates QR Code 2: URL to download the visitor's personalized card"""
    card_path = global_state.get("card_url", "")
    if not card_path:
        card_path = "/static/cards/default.png"
    
    base_url = str(request.base_url).rstrip("/")
    full_card_url = f"{base_url}{card_path}"
    
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(full_card_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")

# Admin HTML Interface Page
@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    verify_localhost(request)
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DEF CON 34 — PIRATE MESH ADMIN CONTROL</title>
    <link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@700&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg: #0d0b18;
            --surface: #18142a;
            --surface-card: #221c3b;
            --border: #f6c177;
            --gold: #f6c177;
            --crimson: #eb6f92;
            --cyan: #9ccfd8;
            --green: #a6e3a1;
            --text: #e0def4;
            --muted: #6e6a86;
        }

        * { box-sizing: border-box; margin: 0; padding: 0; }

        body {
            background-color: var(--bg);
            color: var(--text);
            font-family: 'Inter', sans-serif;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            padding: 30px;
        }

        header {
            background: linear-gradient(135deg, #1f1a3a, #151126);
            border: 2px solid var(--border);
            border-radius: 12px;
            padding: 24px 32px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 4px 25px rgba(0,0,0,0.6);
            margin-bottom: 30px;
        }

        .header-title h1 {
            font-family: 'Cinzel', serif;
            color: var(--gold);
            font-size: 2rem;
            letter-spacing: 1.5px;
        }

        .header-title p {
            color: var(--cyan);
            font-size: 0.95rem;
            margin-top: 4px;
        }

        .badge-localhost {
            background: rgba(156, 207, 216, 0.15);
            border: 1px solid var(--cyan);
            padding: 8px 16px;
            border-radius: 20px;
            color: var(--cyan);
            font-weight: 700;
            font-size: 0.85rem;
            letter-spacing: 0.5px;
        }

        .grid-container {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
        }

        @media (max-width: 900px) {
            .grid-container { grid-template-columns: 1fr; }
        }

        .admin-card {
            background: var(--surface);
            border: 1px solid rgba(246, 193, 119, 0.3);
            border-radius: 12px;
            padding: 24px;
            box-shadow: 0 8px 30px rgba(0,0,0,0.4);
            display: flex;
            flex-direction: column;
            gap: 20px;
        }

        .admin-card h2 {
            font-family: 'Cinzel', serif;
            color: var(--gold);
            font-size: 1.4rem;
            border-bottom: 1px solid rgba(246, 193, 119, 0.2);
            padding-bottom: 12px;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .form-group {
            display: flex;
            flex-direction: column;
            gap: 8px;
        }

        .form-group label {
            color: var(--cyan);
            font-weight: 600;
            font-size: 0.9rem;
        }

        .form-group input[type="text"],
        .form-group input[type="number"],
        .form-group select {
            background: var(--surface-card);
            border: 1px solid rgba(246, 193, 119, 0.4);
            border-radius: 8px;
            padding: 12px 16px;
            color: #fff;
            font-size: 1rem;
            font-family: inherit;
            outline: none;
            transition: border-color 0.2s;
        }

        .form-group input:focus, .form-group select:focus {
            border-color: var(--gold);
            box-shadow: 0 0 10px rgba(246, 193, 119, 0.2);
        }

        .radio-group {
            display: flex;
            gap: 15px;
            margin-top: 4px;
        }

        .radio-option {
            flex: 1;
            background: var(--surface-card);
            border: 1px solid rgba(246, 193, 119, 0.3);
            border-radius: 8px;
            padding: 12px;
            display: flex;
            align-items: center;
            gap: 10px;
            cursor: pointer;
            transition: background 0.2s, border-color 0.2s;
        }

        .radio-option input[type="radio"] {
            accent-color: var(--gold);
            width: 18px;
            height: 18px;
        }

        .radio-option span {
            font-weight: 600;
            font-size: 0.9rem;
        }

        .btn-primary {
            background: linear-gradient(135deg, #f6c177, #ea9a97);
            color: #110f1d;
            border: none;
            border-radius: 8px;
            padding: 14px 24px;
            font-weight: 700;
            font-size: 1rem;
            cursor: pointer;
            transition: transform 0.1s, opacity 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
        }

        .btn-primary:hover {
            opacity: 0.9;
        }

        .btn-primary:active {
            transform: scale(0.98);
        }

        .btn-secondary {
            background: rgba(156, 207, 216, 0.15);
            border: 1px solid var(--cyan);
            color: var(--cyan);
            border-radius: 8px;
            padding: 10px 18px;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.2s;
        }

        .btn-secondary:hover {
            background: rgba(156, 207, 216, 0.25);
        }

        .status-box {
            background: var(--surface-card);
            border-radius: 8px;
            padding: 14px;
            border-left: 4px solid var(--gold);
            font-size: 0.9rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .preview-container {
            margin-top: 15px;
            text-align: center;
        }

        .preview-container img {
            max-width: 100%;
            border-radius: 8px;
            border: 2px solid var(--gold);
            box-shadow: 0 4px 20px rgba(0,0,0,0.5);
        }

        .msg-toast {
            padding: 10px 14px;
            border-radius: 6px;
            font-weight: 600;
            font-size: 0.9rem;
            display: none;
        }
        .msg-success { background: rgba(166, 227, 161, 0.15); color: var(--green); border: 1px solid var(--green); }
        .msg-error { background: rgba(235, 111, 146, 0.15); color: var(--crimson); border: 1px solid var(--crimson); }
    </style>
</head>
<body>

    <header>
        <div class="header-title">
            <h1>🏴‍☠️ PIRATE MESH DEMO — ADMIN CONTROL</h1>
            <p>DEF CON 34 Setup, Dual Audio Routing & Manual Card Dispatcher</p>
        </div>
        <div class="badge-localhost">🔒 LOCALHOST ACCESS ONLY</div>
    </header>

    <div class="grid-container">
        <!-- Section 1: Camera & Dual Audio Routing Configuration -->
        <div class="admin-card">
            <h2>📷 IP Camera & Dual Audio Selectors</h2>
            <p style="color: var(--muted); font-size: 0.9rem;">Configure video stream parameters and independent Audio Input / Output destinations.</p>
            
            <div id="camMsg" class="msg-toast"></div>

            <div class="form-group">
                <label for="camIp">Camera IP Address</label>
                <input type="text" id="camIp" placeholder="e.g. 192.168.8.134" value="192.168.8.134">
            </div>

            <div style="display: flex; gap: 15px;">
                <div class="form-group" style="flex: 1;">
                    <label for="camPort">Camera Port</label>
                    <input type="number" id="camPort" placeholder="8080" value="8080">
                </div>
                <div class="form-group" style="flex: 1;">
                    <label for="camPath">Video Path</label>
                    <input type="text" id="camPath" placeholder="/video" value="/video">
                </div>
            </div>

            <div class="status-box">
                <span>Camera Stream Status:</span>
                <strong id="camStatusText" style="color: var(--gold);">CHECKING...</strong>
            </div>

            <hr style="border: 0; border-top: 1px solid rgba(246, 193, 119, 0.2); margin: 5px 0;">

            <!-- 1. AUDIO INPUT SELECTOR -->
            <div class="form-group">
                <label>🎙️ AUDIO INPUT SELECTOR (Microphone / STT)</label>
                <div class="radio-group">
                    <label class="radio-option">
                        <input type="radio" name="audioSource" value="usb_mic" checked onchange="toggleAudioInputUI()">
                        <span>🎤 USB Mic (ALSA)</span>
                    </label>
                    <label class="radio-option">
                        <input type="radio" name="audioSource" value="ip_camera" onchange="toggleAudioInputUI()">
                        <span>📡 IP Camera Mic</span>
                    </label>
                </div>
            </div>

            <div class="form-group" id="usbMicGroup">
                <label for="usbMicDevice">ALSA USB Input Device</label>
                <input type="text" id="usbMicDevice" placeholder="e.g. plughw:S3,0" value="plughw:S3,0">
            </div>

            <div class="form-group" id="camAudioGroup" style="display: none;">
                <label for="camAudioPath">IP Camera Audio Input Stream Path</label>
                <input type="text" id="camAudioPath" placeholder="e.g. /audio.wav" value="/audio.wav">
            </div>

            <hr style="border: 0; border-top: 1px solid rgba(246, 193, 119, 0.2); margin: 5px 0;">

            <!-- 2. AUDIO OUTPUT SELECTOR -->
            <div class="form-group">
                <label>🔊 AUDIO OUTPUT SELECTOR (Speaker / TTS)</label>
                <div class="radio-group">
                    <label class="radio-option">
                        <input type="radio" name="audioOutput" value="usb_speaker" checked onchange="toggleAudioOutputUI()">
                        <span>🔊 USB / Local Speaker</span>
                    </label>
                    <label class="radio-option">
                        <input type="radio" name="audioOutput" value="ip_camera" onchange="toggleAudioOutputUI()">
                        <span>📡 IP Camera Speaker</span>
                    </label>
                </div>
            </div>

            <div class="form-group" id="usbSpeakerGroup">
                <label for="usbSpeakerDevice">ALSA USB Speaker Device</label>
                <input type="text" id="usbSpeakerDevice" placeholder="e.g. plughw:S3,0" value="plughw:S3,0">
            </div>

            <div class="form-group" id="camAudioOutGroup" style="display: none;">
                <label for="camAudioOutPath">IP Camera Speaker Output Path</label>
                <input type="text" id="camAudioOutPath" placeholder="e.g. /audio.wav" value="/audio.wav">
            </div>

            <div style="display: flex; gap: 10px;">
                <button class="btn-primary" style="flex: 1;" onclick="saveCameraConfig()">💾 Save All Configurations</button>
                <button class="btn-secondary" onclick="testAudioRecord()">🎙️ Test Input</button>
                <button class="btn-secondary" onclick="testSpeakerOutput()">🔊 Test Output</button>
            </div>
        </div>

        <!-- Section 2: Manual Card Generator -->
        <div class="admin-card">
            <h2>🎴 Manual Card Generator</h2>
            <p style="color: var(--muted); font-size: 0.9rem;">Manually generate custom QSL or Greeting cards on demand.</p>
            
            <div id="cardMsg" class="msg-toast"></div>

            <div class="form-group">
                <label>Card Type Selection</label>
                <div class="radio-group">
                    <label class="radio-option">
                        <input type="radio" name="cardType" value="qsl" checked onchange="toggleCardType()">
                        <span>📻 QSL Card (Ham)</span>
                    </label>
                    <label class="radio-option">
                        <input type="radio" name="cardType" value="greeting" onchange="toggleCardType()">
                        <span>🏴‍☠️ Greeting Card</span>
                    </label>
                </div>
            </div>

            <div class="form-group" id="callsignGroup">
                <label for="callsign">Amateur Radio Callsign</label>
                <input type="text" id="callsign" placeholder="e.g. KM6SLF" value="KM6SLF">
            </div>

            <div class="form-group">
                <label for="name">Operator / Visitor Name</label>
                <input type="text" id="name" placeholder="e.g. Bill" value="Bill">
            </div>

            <div class="form-group">
                <label for="dateStr">Time / Date Override (Optional)</label>
                <div style="display: flex; gap: 10px;">
                    <input type="text" id="dateStr" placeholder="e.g. 2026-08-04 19:30 UTC" style="flex: 1;">
                    <button class="btn-primary" style="padding: 10px 14px; font-size: 0.85rem;" onclick="setNowUtc()">Current UTC</button>
                </div>
            </div>

            <button class="btn-primary" onclick="generateManualCard()">⚡ Generate Card Now</button>

            <div class="preview-container" id="previewBox" style="display: none;">
                <p style="color: var(--cyan); margin-bottom: 8px; font-weight: 600;">Generated Card Preview:</p>
                <img id="previewImg" src="" alt="Generated Card Preview">
                <div style="margin-top: 10px;">
                    <a id="downloadLink" href="" target="_blank" style="color: var(--gold); text-decoration: underline; font-weight: 600;">Open / Download Full Image</a>
                </div>
            </div>
        </div>
    </div>

    <script>
        function toggleAudioInputUI() {
            const srcType = document.querySelector('input[name="audioSource"]:checked').value;
            document.getElementById('usbMicGroup').style.display = (srcType === 'usb_mic') ? 'flex' : 'none';
            document.getElementById('camAudioGroup').style.display = (srcType === 'ip_camera') ? 'flex' : 'none';
        }

        function toggleAudioOutputUI() {
            const outType = document.querySelector('input[name="audioOutput"]:checked').value;
            document.getElementById('usbSpeakerGroup').style.display = (outType === 'usb_speaker') ? 'flex' : 'none';
            document.getElementById('camAudioOutGroup').style.display = (outType === 'ip_camera') ? 'flex' : 'none';
        }

        async function loadCameraConfig() {
            try {
                const res = await fetch('/api/admin/config');
                if (res.status === 403) {
                    document.body.innerHTML = "<h1 style='color:red; text-align:center; margin-top:50px;'>403 FORBIDDEN: Admin interface is strictly restricted to localhost (127.0.0.1).</h1>";
                    return;
                }
                const data = await res.json();
                document.getElementById('camIp').value = data.config.camera_ip;
                document.getElementById('camPort').value = data.config.camera_port;
                document.getElementById('camPath').value = data.config.camera_path;
                
                // Audio Input
                document.getElementById('usbMicDevice').value = data.config.usb_mic_device || 'plughw:S3,0';
                document.getElementById('camAudioPath').value = data.config.camera_audio_path || '/audio.wav';
                const srcType = data.config.audio_source_type || 'usb_mic';
                const radioIn = document.querySelector(`input[name="audioSource"][value="${srcType}"]`);
                if (radioIn) radioIn.checked = true;
                toggleAudioInputUI();

                // Audio Output
                document.getElementById('usbSpeakerDevice').value = data.config.usb_speaker_device || 'plughw:S3,0';
                document.getElementById('camAudioOutPath').value = data.config.camera_audio_output_path || '/audio.wav';
                const outType = data.config.audio_output_type || 'usb_speaker';
                const radioOut = document.querySelector(`input[name="audioOutput"][value="${outType}"]`);
                if (radioOut) radioOut.checked = true;
                toggleAudioOutputUI();
                
                const statusEl = document.getElementById('camStatusText');
                if (data.camera_online) {
                    statusEl.innerText = "🟢 ONLINE (" + data.camera_url + ")";
                    statusEl.style.color = "#a6e3a1";
                } else {
                    statusEl.innerText = "🔴 UNREACHABLE (" + data.camera_url + ")";
                    statusEl.style.color = "#eb6f92";
                }
            } catch (err) {
                console.error("Error loading config:", err);
            }
        }

        async function saveCameraConfig() {
            const ip = document.getElementById('camIp').value;
            const port = parseInt(document.getElementById('camPort').value) || 8080;
            const path = document.getElementById('camPath').value;
            
            const audioSourceType = document.querySelector('input[name="audioSource"]:checked').value;
            const usbMicDevice = document.getElementById('usbMicDevice').value;
            const camAudioPath = document.getElementById('camAudioPath').value;

            const audioOutputType = document.querySelector('input[name="audioOutput"]:checked').value;
            const usbSpeakerDevice = document.getElementById('usbSpeakerDevice').value;
            const camAudioOutPath = document.getElementById('camAudioOutPath').value;

            const msgEl = document.getElementById('camMsg');

            try {
                const res = await fetch('/api/admin/config', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        camera_ip: ip,
                        camera_port: port,
                        camera_path: path,
                        audio_source_type: audioSourceType,
                        usb_mic_device: usbMicDevice,
                        camera_audio_path: camAudioPath,
                        audio_output_type: audioOutputType,
                        usb_speaker_device: usbSpeakerDevice,
                        camera_audio_output_path: camAudioOutPath
                    })
                });
                const data = await res.json();
                if (data.status === 'ok') {
                    msgEl.className = 'msg-toast msg-success';
                    msgEl.innerText = "✅ Camera & Dual Audio configurations saved successfully!";
                    msgEl.style.display = 'block';
                    setTimeout(loadCameraConfig, 1000);
                } else {
                    msgEl.className = 'msg-toast msg-error';
                    msgEl.innerText = "❌ Error saving configuration.";
                    msgEl.style.display = 'block';
                }
            } catch (err) {
                msgEl.className = 'msg-toast msg-error';
                msgEl.innerText = "❌ Network error: " + err;
                msgEl.style.display = 'block';
            }
        }

        async function testAudioRecord() {
            const msgEl = document.getElementById('camMsg');
            msgEl.className = 'msg-toast msg-success';
            msgEl.innerText = "🎙️ Recording 2 seconds of test audio from selected INPUT...";
            msgEl.style.display = 'block';

            try {
                const res = await fetch('/api/admin/test_audio', { method: 'POST' });
                const data = await res.json();
                if (data.status === 'ok') {
                    msgEl.className = 'msg-toast msg-success';
                    msgEl.innerText = `✅ Audio input test PASSED! (${data.file_size_bytes} bytes captured)`;
                } else {
                    msgEl.className = 'msg-toast msg-error';
                    msgEl.innerText = "❌ Audio input test FAILED! Check device string or IP stream.";
                }
            } catch (err) {
                msgEl.className = 'msg-toast msg-error';
                msgEl.innerText = "❌ Error testing input: " + err;
            }
        }

        async function testSpeakerOutput() {
            const msgEl = document.getElementById('camMsg');
            msgEl.className = 'msg-toast msg-success';
            msgEl.innerText = "🔊 Synthesizing and playing test speech to selected OUTPUT...";
            msgEl.style.display = 'block';

            try {
                const res = await fetch('/api/admin/test_speaker', { method: 'POST' });
                const data = await res.json();
                if (data.status === 'ok') {
                    msgEl.className = 'msg-toast msg-success';
                    msgEl.innerText = "✅ Audio output test PASSED! Speech sent to speaker destination.";
                } else {
                    msgEl.className = 'msg-toast msg-error';
                    msgEl.innerText = "❌ Audio output test FAILED! Check speaker settings.";
                }
            } catch (err) {
                msgEl.className = 'msg-toast msg-error';
                msgEl.innerText = "❌ Error testing output: " + err;
            }
        }

        function toggleCardType() {
            const cardType = document.querySelector('input[name="cardType"]:checked').value;
            const callsignGroup = document.getElementById('callsignGroup');
            if (cardType === 'qsl') {
                callsignGroup.style.display = 'flex';
            } else {
                callsignGroup.style.display = 'none';
            }
        }

        function setNowUtc() {
            const now = new Date();
            const year = now.getUTCFullYear();
            const month = String(now.getUTCMonth() + 1).padStart(2, '0');
            const day = String(now.getUTCDate()).padStart(2, '0');
            const hours = String(now.getUTCHours()).padStart(2, '0');
            const mins = String(now.getUTCMinutes()).padStart(2, '0');
            document.getElementById('dateStr').value = `${year}-${month}-${day} ${hours}:${mins} UTC`;
        }

        async function generateManualCard() {
            const cardType = document.querySelector('input[name="cardType"]:checked').value;
            const callsign = document.getElementById('callsign').value;
            const name = document.getElementById('name').value;
            const dateStr = document.getElementById('dateStr').value;
            const msgEl = document.getElementById('cardMsg');
            const previewBox = document.getElementById('previewBox');
            const previewImg = document.getElementById('previewImg');
            const downloadLink = document.getElementById('downloadLink');

            try {
                const res = await fetch('/api/admin/manual_card', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({card_type: cardType, callsign: callsign, name: name, date_str: dateStr})
                });
                const data = await res.json();
                if (data.status === 'ok') {
                    msgEl.className = 'msg-toast msg-success';
                    msgEl.innerText = "✅ Card generated successfully!";
                    msgEl.style.display = 'block';
                    
                    previewImg.src = data.card_url + '?t=' + new Date().getTime();
                    downloadLink.href = data.card_url;
                    previewBox.style.display = 'block';
                } else {
                    msgEl.className = 'msg-toast msg-error';
                    msgEl.innerText = "❌ Error generating card.";
                    msgEl.style.display = 'block';
                }
            } catch (err) {
                msgEl.className = 'msg-toast msg-error';
                msgEl.innerText = "❌ Network error: " + err;
                msgEl.style.display = 'block';
            }
        }

        loadCameraConfig();
    </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)

@app.get("/", response_class=HTMLResponse)
def kiosk_page():
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🏴‍☠️ AREDN Pirate Mesh Kiosk | DEF CON 34</title>
    <style>
        :root {
            --bg-color: #0b0a12;
            --panel-bg: rgba(22, 20, 38, 0.88);
            --border-gold: #f6c177;
            --accent-cyan: #9ccfd8;
            --text-main: #e0def4;
            --pirate-red: #eb6f92;
            --pirate-green: #31748f;
        }

        body {
            margin: 0;
            padding: 0;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: var(--bg-color);
            background-image: radial-gradient(circle at 50% 20%, #1a162b 0%, #0b0a12 100%);
            color: var(--text-main);
            display: flex;
            flex-direction: column;
            align-items: center;
            min-height: 100vh;
        }

        header {
            width: 100%;
            text-align: center;
            padding: 18px 0;
            background: rgba(15, 14, 25, 0.95);
            border-bottom: 2px solid var(--border-gold);
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.6);
        }

        h1 {
            margin: 0;
            font-size: 2.2rem;
            color: var(--border-gold);
            letter-spacing: 2px;
            text-shadow: 0 0 10px rgba(246, 193, 119, 0.4);
        }

        .subtitle {
            margin-top: 5px;
            font-size: 1.1rem;
            color: var(--accent-cyan);
        }

        main {
            width: 90%;
            max-width: 1100px;
            margin: 25px auto;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 25px;
        }

        .kiosk-view {
            width: 100%;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 25px;
        }

        /* Live Subtitle & Conversation Panel */
        .live-dialogue-panel {
            background: rgba(30, 26, 48, 0.95);
            border: 2px solid var(--border-gold);
            border-radius: 14px;
            padding: 24px;
            width: 100%;
            max-width: 850px;
            box-shadow: 0 10px 30px rgba(246, 193, 119, 0.2);
            text-align: center;
            box-sizing: border-box;
        }

        .dialogue-title {
            font-size: 0.95rem;
            text-transform: uppercase;
            letter-spacing: 2px;
            color: var(--accent-cyan);
            margin-bottom: 12px;
            font-weight: bold;
        }

        .live-subtitle-box {
            font-size: 1.75rem;
            font-weight: bold;
            color: #ffffff;
            background: rgba(11, 10, 18, 0.7);
            border: 1px solid rgba(246, 193, 119, 0.6);
            border-radius: 10px;
            padding: 22px 24px;
            min-height: 70px;
            display: flex;
            align-items: center;
            justify-content: center;
            text-shadow: 0 2px 4px rgba(0, 0, 0, 0.9);
            line-height: 1.4;
        }

        /* Keyboard & Quick Input Section */
        .input-panel {
            background: var(--panel-bg);
            border: 1px solid var(--accent-cyan);
            border-radius: 14px;
            padding: 22px;
            width: 100%;
            max-width: 850px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
            box-sizing: border-box;
            display: flex;
            flex-direction: column;
            gap: 16px;
        }

        .input-panel-title {
            color: var(--border-gold);
            font-size: 1.2rem;
            font-weight: bold;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .quick-buttons {
            display: flex;
            gap: 12px;
            flex-wrap: wrap;
        }

        .btn-quick {
            flex: 1;
            min-width: 200px;
            padding: 14px 20px;
            border-radius: 8px;
            border: 1px solid var(--border-gold);
            background: rgba(246, 193, 119, 0.14);
            color: var(--border-gold);
            font-size: 1.1rem;
            font-weight: bold;
            cursor: pointer;
            transition: all 0.2s ease;
            text-align: center;
        }

        .btn-quick:hover {
            background: var(--border-gold);
            color: #0b0a12;
            transform: translateY(-2px);
        }

        .btn-quick.guest:hover {
            background: var(--accent-cyan);
            color: #0b0a12;
            border-color: var(--accent-cyan);
        }

        .input-row {
            display: flex;
            gap: 10px;
        }

        .text-input-field {
            flex: 1;
            padding: 15px 20px;
            border-radius: 8px;
            border: 1px solid rgba(246, 193, 119, 0.4);
            background: rgba(11, 10, 18, 0.85);
            color: #ffffff;
            font-size: 1.15rem;
            outline: none;
            transition: border-color 0.2s ease;
        }

        .text-input-field:focus {
            border-color: var(--border-gold);
            box-shadow: 0 0 12px rgba(246, 193, 119, 0.3);
        }

        .btn-submit {
            padding: 15px 26px;
            border-radius: 8px;
            border: none;
            background: var(--border-gold);
            color: #0b0a12;
            font-size: 1.1rem;
            font-weight: bold;
            cursor: pointer;
            transition: all 0.2s ease;
        }

        .btn-submit:hover {
            background: #f3b154;
            transform: translateY(-2px);
        }

        .input-feedback {
            font-size: 0.95rem;
            color: #ebbcba;
            min-height: 20px;
            font-style: italic;
        }

        /* Card Download & QR View Styles */
        .completed-banner {
            font-size: 1.5rem;
            color: var(--border-gold);
            font-weight: bold;
            text-align: center;
            letter-spacing: 1px;
        }

        .card-container {
            background: var(--panel-bg);
            border: 2px solid var(--border-gold);
            border-radius: 14px;
            padding: 22px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.6);
            backdrop-filter: blur(10px);
            text-align: center;
            width: 100%;
            max-width: 850px;
            box-sizing: border-box;
        }

        .card-container h2 {
            margin-top: 0;
            color: var(--border-gold);
            font-size: 1.4rem;
        }

        .card-img-wrapper {
            width: 100%;
            border-radius: 10px;
            overflow: hidden;
            border: 1px solid rgba(246, 193, 119, 0.4);
        }

        .card-img-wrapper img {
            width: 100%;
            height: auto;
            display: block;
        }

        .qr-section {
            display: flex;
            justify-content: center;
            gap: 30px;
            width: 100%;
            max-width: 850px;
            flex-wrap: wrap;
        }

        .qr-card {
            background: var(--panel-bg);
            border: 1px solid var(--accent-cyan);
            border-radius: 14px;
            padding: 22px;
            width: 290px;
            text-align: center;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
            transition: transform 0.2s ease, border-color 0.2s ease;
        }

        .qr-card:hover {
            transform: translateY(-4px);
            border-color: var(--border-gold);
        }

        .qr-card h3 {
            margin-top: 0;
            color: var(--border-gold);
            font-size: 1.2rem;
        }

        .qr-card img {
            width: 200px;
            height: 200px;
            background: #fff;
            padding: 8px;
            border-radius: 8px;
            margin: 12px 0;
        }

        .note-box {
            margin-top: 10px;
            padding: 10px 12px;
            background: rgba(246, 193, 119, 0.12);
            border: 1px dashed var(--border-gold);
            border-radius: 6px;
            font-size: 0.85rem;
            color: var(--border-gold);
            line-height: 1.4;
            text-align: left;
        }

        footer {
            margin-top: auto;
            padding: 20px;
            text-align: center;
            font-size: 0.9rem;
            color: #6e6a86;
        }
    </style>
</head>
<body>
    <header>
        <h1>🏴‍☠️ AREDN PIRATE MESH STATION</h1>
        <div class="subtitle">DEF CON 34 — Off-Grid Emergency Data Network Demo</div>
    </header>

    <main>
        <!-- ========================================================= -->
        <!-- VIEW 1: SCRIPT & KEYBOARD INPUT PAGE (Active during idle & dialog) -->
        <!-- ========================================================= -->
        <div id="view-script" class="kiosk-view">
            <!-- 💬 Live Dialogue Subtitle Banner -->
            <div class="live-dialogue-panel">
                <div class="dialogue-title">🔊 LIVE AUDIO CAPTION & SUBTITLES</div>
                <div class="live-subtitle-box" id="live-subtitle">
                    🏴‍☠️ Pirate Kiosk Ready. Step up to the camera or type below!
                </div>
            </div>

            <!-- ⌨️ Participant Keyboard & Quick Choice Input Panel -->
            <div class="input-panel">
                <div class="input-panel-title">
                    ⌨️ NOISY ENVIRONMENT / KEYBOARD INPUT FALLBACK
                </div>
                
                <div class="quick-buttons">
                    <button class="btn-quick" onclick="submitQuick('yes')">📻 YES, I'M A HAM OPERATOR</button>
                    <button class="btn-quick guest" onclick="submitQuick('no')">🏴‍☠️ NO, I'M A GUEST</button>
                </div>

                <div class="input-row">
                    <input type="text" id="user-input-text" class="text-input-field" placeholder="Type Callsign (e.g. KE6RDK, KM6SLF, W1AW) or Name here..." onkeypress="handleKeyPress(event)">
                    <button class="btn-submit" onclick="submitTextInput()">SEND ↵</button>
                </div>
                <div class="input-feedback" id="input-feedback"></div>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- VIEW 2: DOWNLOAD CARD & QR CODE PAGE (Active ONLY after dialog completes) -->
        <!-- ========================================================= -->
        <div id="view-download" class="kiosk-view" style="display: none;">
            <div class="completed-banner">🎉 YOUR PIRATE PASS / QSL CARD IS READY!</div>
            
            <!-- Participant's Card Container -->
            <div class="card-container">
                <h2 id="card-owner-title">📜 YOUR PERSONALIZED CARD</h2>
                <div class="card-img-wrapper">
                    <img id="latest-card" src="/static/cards/latest.png" alt="AREDN Pirate Card">
                </div>
            </div>

            <!-- Dual QR Code Section -->
            <div class="qr-section">
                <div class="qr-card">
                    <h3>📶 MESH WI-FI ACCESS</h3>
                    <img src="/qr/wifi.png" alt="Wi-Fi QR Code">
                    <p>SSID: <strong>Defcon34AREDN</strong><br>Pass: <strong>Defcon34AREDN</strong></p>
                </div>

                <div class="qr-card">
                    <h3>📥 DOWNLOAD YOUR CARD</h3>
                    <img src="/qr/card.png" alt="Card Download QR Code">
                    <p>Scan to download your card directly!</p>
                    <div class="note-box">
                        ⚠️ <strong>Note:</strong> Long-press or tap <em>"Save Image"</em> to save the card to your phone's photo library.
                    </div>
                </div>
            </div>
        </div>
    </main>

    <footer>
        Pirate Radio Motto: "When all else fails, Amateur Radio Emergency Data Network"
    </footer>

    <script>
        function sendToKiosk(text) {
            if (!text || text.trim() === "") return;
            var feedback = document.getElementById('input-feedback');
            feedback.innerText = "Sending '" + text + "' to Pirate Station...";
            
            fetch('/api/user_input', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({input_text: text})
            }).then(function(res) {
                return res.json();
            }).then(function(data) {
                feedback.innerText = "✅ Sent '" + text + "' to Pirate Station!";
                setTimeout(function() { feedback.innerText = ""; }, 3000);
            }).catch(function(err) {
                feedback.innerText = "❌ Connection error.";
            });
        }

        function submitQuick(val) {
            sendToKiosk(val);
        }

        function submitTextInput() {
            var inputEl = document.getElementById('user-input-text');
            var val = inputEl.value;
            sendToKiosk(val);
            inputEl.value = "";
        }

        function handleKeyPress(e) {
            if (e.key === 'Enter') {
                submitTextInput();
            }
        }

        setInterval(function() {
            fetch('/api/state')
                .then(function(res) { return res.json(); })
                .then(function(state) {
                    if (state.live_subtitle) {
                        document.getElementById('live-subtitle').innerText = state.live_subtitle;
                    }

                    var viewScript = document.getElementById('view-script');
                    var viewDownload = document.getElementById('view-download');

                    if (state.current_stage === 'completed') {
                        viewScript.style.display = 'none';
                        viewDownload.style.display = 'flex';

                        if (state.card_url) {
                            document.getElementById('latest-card').src = state.card_url + '?t=' + new Date().getTime();
                        }
                        if (state.visitor && state.visitor.name) {
                            document.getElementById('card-owner-title').innerText = "📜 CARD CREATED FOR " + state.visitor.name.toUpperCase();
                        }
                    } else {
                        viewScript.style.display = 'flex';
                        viewDownload.style.display = 'none';
                    }
                }).catch(function(e) {});
        }, 500);
    </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
