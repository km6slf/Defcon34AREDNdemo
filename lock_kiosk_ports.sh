#!/usr/bin/env bash
# ==============================================================================
# 🏴‍☠️ AREDN PIRATE MESH KIOSK — PHYSICAL USB & ETHERNET PORT HARDENING SCRIPT
# ==============================================================================

set -e

ACTION="${1:-lock}" # "lock" or "unlock"

# Needed Network Interfaces to keep UP & accessible
NEEDED_IFACES=("enp45s0f0" "wls2" "lo")

echo "========================================================="
echo "🏴‍☠️ Port Security Enforcement Mode: [${ACTION^^}]"
echo "========================================================="

if [ "$ACTION" = "lock" ]; then
    echo "🔒 [1/2] USB Port Protection: Whitelisting currently connected USB devices..."
    
    # Whitelist all currently connected USB devices
    for dev in /sys/bus/usb/devices/*; do
        if [ -f "$dev/authorized" ]; then
            echo 1 > "$dev/authorized" 2>/dev/null || true
        fi
    done
    
    # Set default authorization for NEW USB devices to Unauthorized (0)
    for bus in /sys/bus/usb/devices/usb*; do
        if [ -f "$bus/authorized_default" ]; then
            echo 0 > "$bus/authorized_default" 2>/dev/null || true
            echo "   ✅ Set $(basename $bus) default USB authorization -> Unauthorized (0)"
        fi
    done
    echo "🛡️ Any NEW USB device plugged in from now on will be BLOCKED by the kernel!"

    echo "🌐 [2/2] Network Interface Hardening: Locking down unused ports..."
    ALL_IFACES=$(ip -o link show | awk -F': ' '{print $2}')
    
    for iface in $ALL_IFACES; do
        # Check if iface is in NEEDED_IFACES list
        IS_NEEDED=0
        for needed in "${NEEDED_IFACES[@]}"; do
            if [ "$iface" = "$needed" ]; then
                IS_NEEDED=1
                break
            fi
        done
        
        if [ $IS_NEEDED -eq 1 ]; then
            echo "   ✅ Keeping needed network interface UP & accessible: $iface"
            ip link set "$iface" up 2>/dev/null || true
        else
            echo "   🚫 Disabling unused physical network port: $iface"
            ip link set "$iface" down 2>/dev/null || true
            iptables -A INPUT -i "$iface" -j DROP 2>/dev/null || true
            iptables -A OUTPUT -o "$iface" -j DROP 2>/dev/null || true
        fi
    done

    # Block IPMI / Lights-Out Management UDP ports (623 / 624)
    iptables -A INPUT -p udp --dport 623 -j DROP 2>/dev/null || true
    iptables -A INPUT -p udp --dport 624 -j DROP 2>/dev/null || true
    echo "🛡️ IPMI / Lights-Out Management ports blocked."

elif [ "$ACTION" = "unlock" ]; then
    echo "🔓 Restoring normal USB & Network Port access for Admin 'bill'..."
    
    # Re-enable default USB authorization
    for bus in /sys/bus/usb/devices/usb*; do
        if [ -f "$bus/authorized_default" ]; then
            echo 1 > "$bus/authorized_default" 2>/dev/null || true
        fi
    done
    
    for dev in /sys/bus/usb/devices/*; do
        if [ -f "$dev/authorized" ]; then
            echo 1 > "$dev/authorized" 2>/dev/null || true
        fi
    done
    
    # Flush port drop rules
    iptables -D INPUT -p udp --dport 623 -j DROP 2>/dev/null || true
    iptables -D INPUT -p udp --dport 624 -j DROP 2>/dev/null || true
    echo "✅ Port access unlocked for Admin 'bill'."
fi

echo "========================================================="
