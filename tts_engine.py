#!/usr/bin/env python3
import os, sys, wave, glob, json, subprocess

# Ensure CUDA GPU libraries are visible to ONNX Runtime / Piper TTS
nvidia_paths = glob.glob('/home/bill/aredn_pirate_demo/venv/lib/python3.*/site-packages/nvidia/*/lib')
os.environ['LD_LIBRARY_PATH'] = ':'.join(nvidia_paths + ['/usr/lib/x86_64-linux-gnu', os.environ.get('LD_LIBRARY_PATH', '')])

MODEL_PATH = '/home/bill/models/piper/en_US-lessac-medium.onnx'
CONFIG_PATH = '/home/bill/aredn_pirate_demo/config.json'

def get_audio_output_config():
    cfg = {
        "camera_ip": "192.168.8.134",
        "camera_port": 8080,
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

def add_leading_silence(wav_path, silence_duration_sec=0.6):
    """Prepend leading silence to simulate radio PTT keying delay so first word is never clipped."""
    try:
        with wave.open(wav_path, 'rb') as wf:
            params = wf.getparams()
            frames = wf.readframes(wf.getnframes())

        nchannels, sampwidth, framerate, nframes, comptype, compname = params
        silence_frames_count = int(framerate * silence_duration_sec)
        silence = b'\x00' * (silence_frames_count * nchannels * sampwidth)

        padded_wav = '/tmp/tts_padded.wav'
        with wave.open(padded_wav, 'wb') as wf:
            wf.setparams(params)
            wf.writeframes(silence)
            wf.writeframes(frames)
        return padded_wav
    except Exception as e:
        print(f"Warning adding silence pad: {e}")
        return wav_path

def speak_phrase(text, device=None, length_scale=1.35, ptt_delay_sec=0.6):
    """
    Synthesize text to speech 100% offline using GPU-accelerated Piper Neural TTS.
    Routes audio output to either ALSA Speaker (USB/Local) or IP Camera Speaker according to config.json.
    """
    if not os.path.exists(MODEL_PATH):
        print(f"Error: Piper model not found at {MODEL_PATH}")
        return False

    raw_wav = '/tmp/tts_raw.wav'
    print(f"🔊 [Piper TTS (GPU CUDA | Speed: 0.74x | PTT Delay: {ptt_delay_sec}s)]: Speaking \"{text}\"")
    piper_bin = '/home/bill/aredn_pirate_demo/venv/bin/piper'
    
    # Synthesize to wav
    cmd = f'echo "{text}" | {piper_bin} --model {MODEL_PATH} --length_scale {length_scale} --output_file {raw_wav}'
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True)

    # Prepend PTT leading silence pad
    final_wav = add_leading_silence(raw_wav, ptt_delay_sec)

    out_cfg = get_audio_output_config()
    out_type = out_cfg.get("audio_output_type", "usb_speaker")

    if out_type == "ip_camera":
        ip = out_cfg.get("camera_ip", "192.168.8.134")
        port = out_cfg.get("camera_port", 8080)
        out_path = str(out_cfg.get("camera_audio_output_path", "/audio.wav")).strip()
        if not out_path.startswith("/"):
            out_path = "/" + out_path
        target_url = f"http://{ip}:{port}{out_path}"
        print(f"📡 [IP Camera Speaker Output]: Streaming audio to {target_url}...")
        play_cmd = ['curl', '-s', '-X', 'POST', '--data-binary', f'@{final_wav}', target_url]
        subprocess.run(play_cmd, capture_output=True)
    else:
        speaker_dev = device or out_cfg.get("usb_speaker_device", "plughw:S3,0")
        print(f"🔊 [USB Speaker Output]: Playing audio on ALSA device '{speaker_dev}'...")
        play_cmd = ['aplay', '-D', speaker_dev, final_wav]
        play_res = subprocess.run(play_cmd, capture_output=True, text=True)
        if play_res.returncode != 0:
            subprocess.run(['aplay', final_wav], capture_output=True)

    return True

if __name__ == '__main__':
    phrase = ' '.join(sys.argv[1:]) if len(sys.argv) > 1 else 'Ahoy, be ye a ham?'
    speak_phrase(phrase)
