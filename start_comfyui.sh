#!/usr/bin/env bash
mkdir -p /home/bill/logs
nohup /home/bill/aredn_pirate_demo/venv/bin/python3 /home/bill/ComfyUI/main.py --listen 127.0.0.1 --port 8188 >> /home/bill/logs/comfyui.log 2>&1 &
echo "ComfyUI started with PID $!"
