#!/usr/bin/env python3
"""
🏴‍☠️ AREDN Pirate Mesh Interactive DEF CON 34 Demo Orchestrator
GPU Accelerated: YOLO Vision, Whisper CUDA STT, Piper CUDA TTS, FCC DB Lookup, ComfyUI QSL Card Generator, Web Subtitles & Keyboard Input Fallback.
"""

import sys, os, time, re, glob, shutil, json, subprocess, requests, ctypes
from typing import Optional, Dict

# Preload CUDA 12 libraries via ctypes for faster-whisper CTranslate2
try:
    ctypes.CDLL('/home/bill/bin/lib/ollama/cuda_v12/libcublas.so.12')
except Exception as e:
    print(f"Warning preloading libcublas.so.12: {e}", flush=True)

# Set CUDA Library Paths dynamically for 100% GPU acceleration
nvidia_paths = ['/home/bill/bin/lib/ollama/cuda_v12'] + glob.glob('/home/bill/aredn_pirate_demo/venv/lib/python3.*/site-packages/nvidia/*/lib')
os.environ['LD_LIBRARY_PATH'] = ':'.join(nvidia_paths + ['/usr/lib/x86_64-linux-gnu', os.environ.get('LD_LIBRARY_PATH', '')])

# Ensure local imports
sys.path.append('/home/bill/aredn_pirate_demo')
from tts_engine import speak_phrase
from card_generator import create_pirate_card
from fcc_db.fcc_lookup import lookup_fcc_callsign, clean_callsign

try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

CONFIG_PATH = "/home/bill/aredn_pirate_demo/config.json"
WEB_CARDS_DIR = "/home/bill/aredn_pirate_demo/web/cards"
os.makedirs(WEB_CARDS_DIR, exist_ok=True)

# Load Whisper model locally on GPU
whisper_model = None
if WHISPER_AVAILABLE:
    try:
        print("🎙️ Loading faster-whisper model (small.en) on NVIDIA GPU (CUDA float16)...", flush=True)
        whisper_model = WhisperModel("small.en", device="cuda", compute_type="float16")
        print("✅ Whisper STT GPU CUDA initialization complete!", flush=True)
    except Exception as e:
        print(f"Fallback whisper CPU loading: {e}", flush=True)
        try:
            whisper_model = WhisperModel("small.en", device="cpu", compute_type="int8")
        except Exception:
            pass

def set_live_subtitle(text: str, speaker: str = "pirate"):
    """Publish live dialogue subtitles to the web kiosk UI."""
    try:
        requests.post("http://localhost:8000/api/dialog/subtitle", json={"speaker": speaker, "text": text}, timeout=1)
    except Exception:
        pass

def speak_and_caption(spoken_phrase: str, display_phrase: Optional[str] = None):
    """
    Speak phrase via TTS (using phonetic spelling for best audio performance)
    and display clean text on the web subtitle overlay.
    """
    if display_phrase is None:
        display_phrase = spoken_phrase.replace("Ah hoy", "Ahoy") \
                                      .replace("ARE Din", "AREDN") \
                                      .replace("Be, ye,", "Be ye") \
                                      .replace("F C C", "FCC") \
                                      .replace("Q R", "QR") \
                                      .replace("Q S L", "QSL")
    
    set_live_subtitle(display_phrase, speaker="pirate")
    speak_phrase(spoken_phrase)

def check_pending_keyboard_input() -> str:
    """Check if participant typed input or tapped quick buttons on web interface."""
    try:
        res = requests.get("http://localhost:8000/api/user_input", timeout=1)
        if res.status_code == 200:
            return res.json().get("input", "").strip()
    except Exception:
        pass
    return ""

def get_audio_config():
    cfg = {
        "camera_ip": "192.168.8.134",
        "camera_port": 8080,
        "audio_source_type": "usb_mic",
        "usb_mic_device": "plughw:S3,0",
        "camera_audio_path": "/audio.wav"
    }
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r") as f:
                data = json.load(f)
                cfg.update(data)
        except Exception:
            pass
    return cfg

def record_audio_to_wav(wav_path: str = "/tmp/recorded_input.wav", duration_sec: int = 4) -> bool:
    """Record spoken response from USB mic (ALSA) or IP Camera audio stream."""
    cfg = get_audio_config()
    source_type = cfg.get("audio_source_type", "usb_mic")
    
    if source_type == "ip_camera":
        ip = cfg.get("camera_ip", "192.168.8.134")
        port = cfg.get("camera_port", 8080)
        audio_path = str(cfg.get("camera_audio_path", "/audio.wav")).strip()
        if not audio_path.startswith("/"):
            audio_path = "/" + audio_path
        cam_audio_url = f"http://{ip}:{port}{audio_path}"
        
        print(f"🎙️ [IP Camera Audio Active]: Streaming from {cam_audio_url} for {duration_sec} seconds...", flush=True)
        cmd = ['curl', '-s', '-m', str(duration_sec), cam_audio_url, '-o', wav_path]
        res = subprocess.run(cmd, capture_output=True, text=True)
        time.sleep(0.2)
        return os.path.exists(wav_path) and os.path.getsize(wav_path) > 0
    else:
        alsa_device = cfg.get("usb_mic_device", "plughw:S3,0")
        print(f"🎤 [USB Mic Active]: Listening on ALSA device '{alsa_device}' for {duration_sec} seconds...", flush=True)
        time.sleep(0.3)
        cmd = ['arecord', '-D', alsa_device, '-f', 'S16_LE', '-r', '16000', '-c', '1', '-d', str(duration_sec), wav_path]
        res = subprocess.run(cmd, capture_output=True, text=True)
        time.sleep(0.3)
        return res.returncode == 0 and os.path.exists(wav_path) and os.path.getsize(wav_path) > 0

def transcribe_wav(wav_path: str) -> str:
    """Transcribe audio file using GPU-accelerated faster-whisper with automatic fallback."""
    if not os.path.exists(wav_path):
        return ""
    global whisper_model
    try:
        if whisper_model is None and WHISPER_AVAILABLE:
            whisper_model = WhisperModel("small.en", device="cuda", compute_type="float16")
        segments, _ = whisper_model.transcribe(wav_path, beam_size=5)
        text = " ".join([segment.text for segment in segments]).strip()
        print(f"📝 [Transcribed Text (GPU CUDA)]: \"{text}\"", flush=True)
        return text
    except Exception as e:
        print(f"CUDA Transcription error: {e}. Trying CPU fallback...", flush=True)
        try:
            cpu_model = WhisperModel("small.en", device="cpu", compute_type="int8")
            segments, _ = cpu_model.transcribe(wav_path, beam_size=5)
            text = " ".join([segment.text for segment in segments]).strip()
            print(f"📝 [Transcribed Text (CPU Fallback)]: \"{text}\"", flush=True)
            return text
        except Exception as ex:
            print(f"CPU Transcription error: {ex}", flush=True)
            return ""

def get_visitor_response(prompt_phrase: str, display_prompt: Optional[str] = None, duration_sec: int = 4) -> str:
    """
    Prompt visitor, update live subtitles, and capture input.
    Supports dual audio capture (microphone) AND keyboard fallback (web page entry)!
    Includes acoustic echo damping pause to prevent speaker feedback.
    """
    # 1. Flush any stale pending keyboard input before prompt
    check_pending_keyboard_input()

    # 2. Speak prompt and publish subtitles
    speak_and_caption(prompt_phrase, display_phrase=display_prompt)

    # 3. Acoustic echo damping pause (wait 0.8s for speaker audio/reverb to die down)
    time.sleep(0.8)

    # 4. Check if user typed input on screen
    typed_early = check_pending_keyboard_input()
    if typed_early:
        print(f"⌨️ [Pre-Typed Keyboard Input]: '{typed_early}'", flush=True)
        set_live_subtitle(f"⌨️ You typed: \"{typed_early}\"", speaker="visitor")
        return typed_early

    # 5. Update subtitle status to listening
    set_live_subtitle("🎙️ Listening... (or type your response below!)", speaker="system")

    # 6. Record audio clip
    record_audio_to_wav("/tmp/response.wav", duration_sec=duration_sec)

    # 7. Check if user typed input DURING the recording window
    typed_during = check_pending_keyboard_input()
    if typed_during:
        print(f"⌨️ [Keyboard Input Received]: '{typed_during}'", flush=True)
        set_live_subtitle(f"⌨️ You typed: \"{typed_during}\"", speaker="visitor")
        return typed_during

    # 8. Transcribe recorded audio
    spoken = transcribe_wav("/tmp/response.wav")
    
    # Ignore TTS echo phrases captured by microphone
    if any(echo in spoken.upper() for echo in ["WELCOME", "PIRATE", "AREDN", "ARCHIVES", "VERIFIED", "DATABASE"]):
        print(f"🔇 [Acoustic Echo Filtered Out]: \"{spoken}\"", flush=True)
        spoken = ""

    if spoken:
        set_live_subtitle(f"🎙️ You said: \"{spoken}\"", speaker="visitor")
    else:
        set_live_subtitle("🎙️ (No audio detected. Type below if noisy!)", speaker="system")
    
    return spoken

def copy_to_web_server(generated_card_filename: str):
    """Copy generated QSL/Greeting card to web server latest.png link."""
    src = os.path.join("/home/bill/aredn_pirate_demo/static/cards", generated_card_filename)
    dest_latest = os.path.join(WEB_CARDS_DIR, "latest.png")
    dest_archived = os.path.join(WEB_CARDS_DIR, generated_card_filename)
    
    if os.path.exists(src):
        shutil.copy(src, dest_latest)
        shutil.copy(src, dest_archived)
        print(f"🌐 [Web Server Updated]: Latest card available at http://127.0.0.1:8080/cards/latest.png", flush=True)

def extract_name(spoken_text: str) -> str:
    """Extract visitor name from spoken or typed sentence."""
    text = spoken_text.upper()
    match = re.search(r'(?:MY NAME IS|NAME IS|I AM|I BE|CALL ME)\s+([A-Z]+)', text)
    if match:
        return match.group(1).title()
    words = [w for w in text.split() if w not in ['MY', 'NAME', 'IS', 'AM', 'THE', 'A', 'PIRATE', 'MATIE', 'MATEY', 'NO', 'NOT', 'YES']]
    return words[0].title() if words else "Pirate Visitor"

def run_interactive_visitor_flow():
    """Execute the complete DEF CON 34 greeting & QSL card workflow."""
    print("\n=======================================================", flush=True)
    print("🏴‍☠️ [EVENT TRIGGERED]: Person Detected on Camera Feed!", flush=True)
    print("=======================================================\n", flush=True)

    # Step 1: Initial Greeting
    speak_and_caption("Ah hoy, welcome to the ARE Din Pirate Mesh!", "Ahoy, welcome to the AREDN Pirate Mesh!")
    time.sleep(1.2)

    # Step 2: Ask if Ham Radio Operator (Audio or Keyboard Input)
    answer = get_visitor_response("Be, ye, a ham?", "Be ye a ham?", duration_sec=4).lower()
    print(f"🗣️ [User Response to 'Be ye a ham?']: \"{answer}\"", flush=True)

    callsign_direct = clean_callsign(answer)

    if any(k in answer for k in ['yes', 'yeah', 'yep', 'i am', 'affirmative', 'ham', 'radio', '1']) or callsign_direct:
        # === HAM RADIO OPERATOR FLOW ===
        print("✅ Visitor identified as Ham Radio Operator.", flush=True)
        
        if callsign_direct:
            clean_call = callsign_direct
        else:
            spoken_call = get_visitor_response("What is your callsign?", "What is your callsign?", duration_sec=5)
            clean_call = clean_callsign(spoken_call)

        print(f"🔍 [Extracted Callsign]: {repr(clean_call)}", flush=True)

        # Lookup in official FCC DB
        fcc_info = lookup_fcc_callsign(clean_call)

        # Retry loop if callsign is invalid or not found in FCC DB
        if not clean_call or not fcc_info.get("found"):
            print("⚠ Callsign not found in DB. Asking for clarification...", flush=True)
            spoken_call_2 = get_visitor_response(
                "Arrr, callsign not found in the F C C database! Please enter or say your callsign once more.",
                "Arrr, callsign not found in the FCC database! Please enter or say your callsign once more.",
                duration_sec=6
            )
            clean_call_2 = clean_callsign(spoken_call_2)
            if clean_call_2:
                clean_call = clean_call_2
                fcc_info = lookup_fcc_callsign(clean_call_2)

        if not fcc_info or not fcc_info.get('name'):
            fcc_info = {'callsign': clean_call if clean_call else 'KM6SLF', 'name': 'PIRATE HAM', 'city': 'LAS VEGAS', 'state': 'NV'}

        operator_name = fcc_info.get('name', 'PIRATE HAM')

        # Generate Official QSL Card
        print(f"🎨 Generating Official QSL Card for {clean_call} ({operator_name})...", flush=True)
        set_live_subtitle(f"🎨 Generating Official QSL Card for {clean_call} ({operator_name})...", speaker="system")
        card_fn = create_pirate_card(fcc_info, is_ham=True)
        copy_to_web_server(card_fn)

        # Update Kiosk Web App State
        try:
            requests.post("http://localhost:8000/api/update_visitor", json={"is_ham": True, "callsign": clean_call, "name": operator_name}, timeout=2)
        except Exception:
            pass

        # Confirm via TTS & Live Subtitles
        speak_and_caption(
            f"Ahoy {operator_name}, {clean_call}! Ye be verified in the F C C Archives! Scan the Q R code on screen to download your Q S L card!",
            f"Ahoy {operator_name}, {clean_call}! Ye be verified in the FCC Archives! Scan the QR code on screen to download your QSL card!"
        )

    else:
        # === NON-HAM GREETING PASS FLOW ===
        print("🏴‍☠️ Visitor identified as Guest/Non-Ham.", flush=True)
        
        spoken_name = get_visitor_response("What be your name?", "What be your name?", duration_sec=4)
        guest_name = extract_name(spoken_name)
        print(f"👤 [Extracted Guest Name]: {guest_name}", flush=True)

        guest_info = {'callsign': 'GUEST', 'name': guest_name, 'city': 'LAS VEGAS', 'state': 'NV'}

        # Generate Honorary Pirate Pass
        print(f"🎨 Generating Honorary Pirate Crew Pass for {guest_name}...", flush=True)
        set_live_subtitle(f"🎨 Generating Honorary Pirate Crew Pass for {guest_name}...", speaker="system")
        card_fn = create_pirate_card(guest_info, is_ham=False)
        copy_to_web_server(card_fn)

        # Update Kiosk Web App State
        try:
            requests.post("http://localhost:8000/api/update_visitor", json={"is_ham": False, "callsign": "", "name": guest_name}, timeout=2)
        except Exception:
            pass

        # Confirm via TTS & Live Subtitles
        speak_and_caption(
            f"Welcome aboard, {guest_name}! Scan the Q R code on screen to download your pirate pass!",
            f"Welcome aboard, {guest_name}! Scan the QR code on screen to download your pirate pass!"
        )

    print("\n⏳ [Dialog Complete]: Holding person_detected state for 30 seconds after completion...", flush=True)
    set_live_subtitle("📜 Card Ready! Scan the QR Code below to download your card.", speaker="system")
    time.sleep(30)

    # Reset state to false 30s after dialog completes
    try:
        requests.post("http://localhost:8000/api/trigger_person", params={"detected": False}, timeout=2)
        print("🔄 [State Reset]: Marked person_detected = False.", flush=True)
        set_live_subtitle("🏴‍☠️ Pirate Kiosk Ready. Step up or type below to begin!", speaker="system")
    except Exception as e:
        print(f"Error resetting state: {e}", flush=True)

def main_loop():
    print("🏴‍☠️ [Orchestrator]: Listening for Kiosk person detection events...", flush=True)
    last_detected = False
    while True:
        try:
            res = requests.get("http://localhost:8000/api/state", timeout=2)
            if res.status_code == 200:
                data = res.json()
                person_detected = data.get("person_detected", False)
                
                # Trigger interactive flow when person is newly detected
                if person_detected and not last_detected:
                    print("\n🎉 [Orchestrator Event]: Person newly detected! Triggering full interactive flow...\n", flush=True)
                    run_interactive_visitor_flow()
                last_detected = person_detected
        except Exception as e:
            pass
        time.sleep(1)

if __name__ == '__main__':
    main_loop()
