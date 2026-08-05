#!/usr/bin/env python3
import os, socket, qrcode

WEB_DIR = '/home/bill/aredn_pirate_demo/web'
os.makedirs(WEB_DIR, exist_ok=True)
os.makedirs(os.path.join(WEB_DIR, 'cards'), exist_ok=True)

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

local_ip = get_local_ip()

# 1. Wi-Fi QR Code (WPA/WPA2 Network format)
wifi_str = "WIFI:T:WPA;S:Defcon34AREDN;P:Defcon34AREDN;;"
qr_wifi = qrcode.make(wifi_str)
wifi_path = os.path.join(WEB_DIR, "qr_wifi.png")
qr_wifi.save(wifi_path)
print(f"Generated Wi-Fi QR code: {wifi_path} ({wifi_str})")

# 2. Card Download QR Code
card_url = f"http://{local_ip}:8080/cards/latest.png"
qr_card = qrcode.make(card_url)
card_qr_path = os.path.join(WEB_DIR, "qr_card.png")
qr_card.save(card_qr_path)
print(f"Generated Card Download QR code: {card_qr_path} ({card_url})")
