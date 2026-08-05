#!/usr/bin/env bash
# Startup script for Pirate AREDN Table Demo background services
mkdir -p /home/bill/logs

echo "1. Initializing FCC SQLite database..."
/home/bill/aredn_pirate_demo/venv/bin/python3 /home/bill/aredn_pirate_demo/fcc_db/build_fcc_db.py

echo "2. Launching Kiosk Web Server (port 8000)..."
setsid bash -c "/home/bill/aredn_pirate_demo/venv/bin/python3 -m uvicorn kiosk.main:app --host 0.0.0.0 --port 8000 >> /home/bill/logs/kiosk.log 2>&1" & disown $!

echo "3. Launching Ollama LLM Service (if installed)..."
if command -v ollama >/dev/null 2>&1; then
    setsid bash -c "ollama serve >> /home/bill/logs/ollama.log 2>&1" & disown $!
else
    echo "   [Notice] Ollama binary not found in PATH. Orchestrator will use fallback responses."
fi

echo "4. Launching STT + LLM + TTS Orchestrator..."
setsid bash -c "/home/bill/aredn_pirate_demo/venv/bin/python3 /home/bill/aredn_pirate_demo/demo_orchestrator.py >> /home/bill/logs/orchestrator.log 2>&1" & disown $!

echo "5. Launching YOLO Person Detector (GPU)..."
setsid bash -c "/home/bill/aredn_pirate_demo/venv/bin/python3 /home/bill/aredn_pirate_demo/yolo_detector.py >> /home/bill/logs/yolo.log 2>&1" & disown $!

echo ""
echo "✅ All Pirate AREDN demo services launched in background!"
echo "   - Kiosk Web Interface: http://localhost:8000"
echo "   - Admin Panel (Localhost Only): http://localhost:8000/admin"
echo "   - Monitoring Dashboard: /home/bill/aredn_pirate_demo/monitor.sh"
echo "   - Logs Directory: /home/bill/logs/"
