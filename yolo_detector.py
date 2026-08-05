#!/usr/bin/env python3
import multiprocessing as mp
try:
    mp.set_start_method("spawn", force=True)
except RuntimeError:
    pass

import os
import sys
import time
import json
import requests

CONFIG_PATH = "/home/bill/aredn_pirate_demo/config.json"
KIOSK_API = os.getenv("KIOSK_API", "http://localhost:8000/api/trigger_person")
STATE_API = "http://localhost:8000/api/state"

def get_camera_urls():
    ip = "192.168.8.134"
    port = 8080
    path = "/video"
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r") as f:
                cfg = json.load(f)
                ip = cfg.get("camera_ip", ip).strip()
                port = cfg.get("camera_port", port)
                path = str(cfg.get("camera_path", path)).strip()
        except Exception as e:
            print(f"[YOLO] Error reading config.json: {e}", flush=True)
    
    if not path.startswith("/"):
        path = "/" + path
    
    primary_url = f"http://{ip}:{port}{path}"
    fallback_url = f"http://{ip}:{port}/mjpeg"
    base_url = f"http://{ip}:{port}"
    return [primary_url, fallback_url, base_url]

def notify_kiosk(detected: bool):
    try:
        requests.post(KIOSK_API, params={"detected": detected}, timeout=2)
        print(f"[YOLO -> Kiosk] Updated person_detected state -> {detected}", flush=True)
    except Exception as e:
        print(f"[YOLO] Kiosk notification failed: {e}", flush=True)

def is_kiosk_person_detected():
    try:
        res = requests.get(STATE_API, timeout=2)
        if res.status_code == 200:
            return res.json().get("person_detected", False)
    except Exception:
        pass
    return False

def run_yolo():
    try:
        import cv2
        from ultralytics import YOLO
    except ImportError as e:
        print(f"[YOLO] OpenCV/Ultralytics import error ({e}). Retrying...", flush=True)
        time.sleep(5)
        return

    print("[YOLO] Loading YOLOv8n model...", flush=True)
    try:
        model = YOLO("yolov8n.pt")
    except Exception as e:
        print(f"[YOLO] Could not load YOLO model: {e}", flush=True)
        time.sleep(5)
        return

    cap = None
    print("[YOLO] Starting IP camera person detection monitor loop...", flush=True)

    consecutive_person_count = 0

    while True:
        candidate_urls = get_camera_urls()
        
        if cap is None or not cap.isOpened():
            connected = False
            for url in candidate_urls:
                print(f"[YOLO] Attempting connection to camera stream: {url}", flush=True)
                try:
                    cap = cv2.VideoCapture(url)
                    if cap.isOpened():
                        ret, frame = cap.read()
                        if ret and frame is not None:
                            print(f"[YOLO] Connected to camera stream at {url} (Frame: {frame.shape})", flush=True)
                            connected = True
                            break
                        else:
                            cap.release()
                except Exception as ex:
                    print(f"[YOLO] Connection attempt to {url} failed: {ex}", flush=True)
            
            if not connected:
                print(f"[YOLO] Camera at {candidate_urls[0]} not responding. Retrying in 4s...", flush=True)
                time.sleep(4)
                continue

        try:
            ret, frame = cap.read()
            if not ret or frame is None:
                print("[YOLO] Stream frame read failed. Re-connecting...", flush=True)
                cap.release()
                cap = None
                time.sleep(1)
                continue

            h, w, _ = frame.shape
            min_person_area = (w * h) * 0.025  # Require person box to be at least 2.5% of frame area

            results = model(frame, classes=[0], verbose=False, conf=0.55)
            frame_person_found = False

            for r in results:
                for box in r.boxes:
                    xyxy = box.xyxy[0].tolist()
                    box_area = (xyxy[2] - xyxy[0]) * (xyxy[3] - xyxy[1])
                    if box_area >= min_person_area:
                        frame_person_found = True
                        break

            if frame_person_found:
                consecutive_person_count += 1
            else:
                consecutive_person_count = 0

            current_kiosk_state = is_kiosk_person_detected()

            # Require 3 consecutive frames (~0.5s) of sustained detection before triggering
            if consecutive_person_count >= 3 and not current_kiosk_state:
                print(f"[YOLO Event] Verified person standing at booth! Notifying kiosk...", flush=True)
                notify_kiosk(True)

            time.sleep(0.15)  # ~7 FPS detection loop
        except Exception as e:
            print(f"[YOLO Exception] Detection loop error: {e}", flush=True)
            if cap:
                cap.release()
            cap = None
            time.sleep(2)

if __name__ == "__main__":
    run_yolo()
