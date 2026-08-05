#!/usr/bin/env bash
# Real-time System & GPU Monitoring Dashboard for Pirate AREDN Table

while true; do
    clear
    echo "================================================================================"
    echo " 🏴‍☠️ PIRATE INTERNET AREDN MESH — REAL-TIME GPU & SYSTEM MONITORING 🏴‍☠️"
    echo "================================================================================"
    echo " Local Time: $(date)"
    echo "--------------------------------------------------------------------------------"
    echo " [1] GPU MONITORING (NVIDIA RTX PRO 5000 Blackwell - 48GB VRAM)"
    nvidia-smi --query-gpu=name,temperature.gpu,utilization.gpu,utilization.memory,memory.used,memory.total --format=csv,noheader | awk -F', ' '{print "     GPU Model: " $1 "\n     Temp: " $2 "°C | GPU Util: " $3 " | Mem Util: " $4 "\n     VRAM Usage: " $5 " / " $6}'
    echo "--------------------------------------------------------------------------------"
    echo " [2] CPU & MEMORY LOAD (Kokoro TTS on CPU)"
    uptime | awk -F'load average:' '{ print "     CPU Load Average:" $2 }'
    free -h | grep "Mem:" | awk '{print "     System RAM Used: " $3 " / " $2 " (Free: " $4 ")"}'
    echo "--------------------------------------------------------------------------------"
    echo " [3] KIOSK & ORCHESTRATOR STATE"
    STATE_RESP=$(curl -s http://localhost:8000/api/state 2>/dev/null)
    if [ -n "$STATE_RESP" ]; then
        echo "     Kiosk State: $STATE_RESP"
    else
        echo "     Kiosk State: [Offline / Starting...]"
    fi
    echo "--------------------------------------------------------------------------------"
    echo " [4] ACTIVE BACKGROUND SERVICES"
    ps aux | grep -E "(yolo_detector|demo_orchestrator|ollama|uvicorn)" | grep -v grep | awk '{print "     PID " $2 " -> " $11 " " $12 " " $13}'
    echo "================================================================================"
    echo " Press Ctrl+C to exit monitoring dashboard."
    sleep 2
done
