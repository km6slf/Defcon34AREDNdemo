#!/usr/bin/env bash
# ==============================================================================
# 🏴‍☠️ AREDN PIRATE MESH KIOSK — DEF CON 34 SYSTEM SECURITY & AUTO-LOGIN SETUP
# ==============================================================================

set -e

if [ "$EUID" -ne 0 ]; then
  echo "❌ Error: Please run this script with sudo: sudo bash /home/bill/aredn_pirate_demo/setup_kiosk_security.sh"
  exit 1
fi

echo "========================================================="
echo "🏴‍☠️ Setting up Restricted 'kiosk' User & System Security"
echo "========================================================="

# 1. Create 'kiosk' user without password
if ! id "kiosk" &>/dev/null; then
    echo "👤 Creating dedicated 'kiosk' Linux user..."
    useradd -m -s /bin/bash kiosk
else
    echo "👤 User 'kiosk' already exists."
fi

# Add kiosk to audio and video hardware groups
usermod -aG audio,video kiosk
passwd -d kiosk

# 2. Lock down File Permissions (Read-Only codebase for kiosk)
echo "🔒 Enforcing Read-Only application codebase permissions..."
chmod -R 755 /home/bill/aredn_pirate_demo
mkdir -p /home/bill/aredn_pirate_demo/static/cards
mkdir -p /home/bill/aredn_pirate_demo/web/cards
chmod -R 777 /home/bill/aredn_pirate_demo/static/cards
chmod -R 777 /home/bill/aredn_pirate_demo/web/cards

# 3. Apply 'noexec,nosuid,nodev' Security Flags to Output Folders
echo "🛡️ Applying 'noexec,nosuid,nodev' mount protections to card output folders..."
for dir in "/home/bill/aredn_pirate_demo/static/cards" "/home/bill/aredn_pirate_demo/web/cards"; do
    if ! mountpoint -q "$dir"; then
        mount --bind "$dir" "$dir"
    fi
    mount -o remount,bind,noexec,nosuid,nodev "$dir"
done

# 4. Enforce Physical USB & Ethernet Port Hardening
echo "🔒 Enforcing USB & Ethernet Port Lockdown..."
chmod +x /home/bill/aredn_pirate_demo/lock_kiosk_ports.sh
/home/bill/aredn_pirate_demo/lock_kiosk_ports.sh lock

# 5. Grant 'bill' NOPASSWD access for lock_kiosk_ports.sh
echo "🔑 Configuring passwordless sudo for 'bill' to unlock ports..."
cat << 'EOF' > /etc/sudoers.d/kiosk_ports
bill ALL=(ALL) NOPASSWD: /home/bill/aredn_pirate_demo/lock_kiosk_ports.sh
EOF
chmod 440 /etc/sudoers.d/kiosk_ports

# 6. Configure Direct Console Auto-Unlock vs RDP Lock in /home/bill/.bashrc
echo "📡 Configuring Direct Console Auto-Unlock detection in /home/bill/.bashrc..."
BASHRC="/home/bill/.bashrc"
if ! grep -q "lock_kiosk_ports.sh" "$BASHRC"; then
    cat << 'EOF' >> "$BASHRC"

# 🏴‍☠️ AREDN Kiosk Security: Direct Console Auto-Unlock vs. RDP Detection
if [ "$USER" = "bill" ]; then
    if [ -z "$XRDP_SESSION" ] && [ -z "$SSH_CLIENT" ] && [ -z "$SSH_TTY" ] && [[ "$DISPLAY" =~ ^:[0-9](\.0)?$ ]]; then
        sudo /home/bill/aredn_pirate_demo/lock_kiosk_ports.sh unlock 2>/dev/null || true
    else
        echo "📡 Remote / RDP Session Detected: Physical ports remain LOCKED for booth security."
        echo "   (To manually unlock ports over RDP, run: sudo /home/bill/aredn_pirate_demo/lock_kiosk_ports.sh unlock)"
    fi
fi
EOF
fi

# 7. Configure GDM Auto-Login for 'kiosk'
echo "🔑 Configuring GDM Automatic Login for 'kiosk'..."
GDM_CONF="/etc/gdm3/custom.conf"
if [ ! -f "$GDM_CONF" ]; then
    GDM_CONF="/etc/gdm3/daemon.conf"
fi

if [ -f "$GDM_CONF" ]; then
    cp "$GDM_CONF" "$GDM_CONF.bak"
    cat << 'EOF' > "$GDM_CONF"
[daemon]
AutomaticLoginEnable=True
AutomaticLogin=kiosk
EOF
    echo "✅ GDM Auto-Login set to 'kiosk' in $GDM_CONF."
fi

# 8. Create Firefox Kiosk Autostart Launcher for 'kiosk'
echo "🖥️ Creating Full-Screen Firefox Kiosk Autostart..."
KIOSK_AUTOSTART="/home/kiosk/.config/autostart"
mkdir -p "$KIOSK_AUTOSTART"
cat << 'EOF' > "$KIOSK_AUTOSTART/kiosk.desktop"
[Desktop Entry]
Type=Application
Name=AREDN Pirate Kiosk
Exec=firefox --kiosk http://localhost:8080
X-GNOME-Autostart-enabled=true
EOF

chown -R kiosk:kiosk /home/kiosk/.config

# 9. Create Systemd Service for Background Demo Pipeline (Runs under user 'bill')
echo "⚙️ Creating systemd service for demo backend pipeline..."
cat << 'EOF' > /etc/systemd/system/aredn-pirate-backend.service
[Unit]
Description=AREDN Pirate Mesh Kiosk Backend Services (Uvicorn, YOLO, Orchestrator)
After=network.target sound.target

[Service]
Type=simple
User=bill
WorkingDirectory=/home/bill/aredn_pirate_demo
ExecStart=/bin/bash /home/bill/aredn_pirate_demo/start_services.sh
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable aredn-pirate-backend.service

echo ""
echo "========================================================="
echo "✅ DEF CON KIOSK SECURITY & PORT HARDENING COMPLETE!"
echo "========================================================="
echo "1. 'kiosk' user created (passwordless, non-sudoer, audio/video allowed)."
echo "2. Demo codebase permissions set to READ-ONLY for kiosk."
echo "3. Output directories protected with 'noexec,nosuid,nodev' flags."
echo "4. Physical USB & Ethernet ports HARDENED for booth security."
echo "5. DIRECT CONSOLE LOGIN by 'bill' automatically UNLOCKS ports."
echo "6. RDP SESSIONS by 'bill' keep physical ports LOCKED unless manually unlocked."
echo "7. Auto-login configured for GDM3 to boot directly into user 'kiosk'."
echo "8. Full-screen Firefox kiosk mode autostarts on http://localhost:8080."
echo "9. Backend services auto-start under user 'bill' via systemd."
echo "========================================================="
