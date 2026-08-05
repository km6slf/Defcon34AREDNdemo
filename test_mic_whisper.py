#!/usr/bin/env python3
import subprocess
import os
import sys
from faster_whisper import WhisperModel

audio_in = os.getenv("AUDIO_IN_DEVICE", "plughw:S3,0")
audio_out = os.getenv("AUDIO_OUT_DEVICE", "plughw:S3,0")

print("=== MIC & STT TEST ===")
print(f"Input Device:  {audio_in}")
print(f"Output Device: {audio_out}")
print("\n1. Playing start chime...")

# Play chime
subprocess.run(["aplay", "-D", audio_out, "/tmp/pirate_chime.wav"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

wav_path = "/tmp/visitor_voice.wav"
print("2. Recording 4 seconds of audio... SPEAK NOW into your microphone!")

# Record 4s from mic
subprocess.run([
    "arecord",
    "-D", audio_in,
    "-f", "S16_LE",
    "-r", "16000",
    "-c", "1",
    "-d", "4",
    wav_path
])

print("\n3. Transcribing audio with Faster-Whisper...")
model = WhisperModel("tiny", device="cpu", compute_type="int8")
segments, info = model.transcribe(wav_path, beam_size=5)

transcribed_text = "".join([segment.text for segment in segments]).strip()
print(f"\nResult: \"{transcribed_text}\"\n")
