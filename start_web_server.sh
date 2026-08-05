#!/usr/bin/env bash
mkdir -p /home/bill/aredn_pirate_demo/web/cards
pkill -f "python3 -m http.server 8080" 2>/dev/null || true
setsid bash -c "/home/bill/aredn_pirate_demo/venv/bin/python3 -m http.server -d /home/bill/aredn_pirate_demo/web 8080 >> /tmp/web_server.log 2>&1" & disown $!
echo "AREDN Pirate Web Server started on port 8080 (http://127.0.0.1:8080)."
