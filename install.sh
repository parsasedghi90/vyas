#!/bin/bash
# VYAS OSINT v2.0.0 — Installer
# Developer: Mr.GB | @imxnito | @imxnito666

echo ""
echo "  ██╗   ██╗██╗   ██╗ █████╗ ███████╗"
echo "  ██║   ██║╚██╗ ██╔╝██╔══██╗██╔════╝"
echo "  ██║   ██║ ╚████╔╝ ███████║███████╗"
echo "  ╚██╗ ██╔╝  ╚██╔╝  ██╔══██║╚════██║"
echo "   ╚████╔╝    ██║   ██║  ██║███████║"
echo "    ╚═══╝     ╚═╝   ╚═╝  ╚═╝╚══════╝"
echo ""
echo "  VYAS OSINT v2.0.0  |  NOT OPEN SOURCE"
echo "  Developer: Mr.GB | @imxnito | @imxnito666"
echo "  ─────────────────────────────────────────"

# Detect Termux vs Linux
if [ -d "/data/data/com.termux" ]; then
    ENV="termux"; echo "  [*] Termux detected"
else
    ENV="linux";  echo "  [*] Linux detected"
fi

# Python
if ! command -v python3 &>/dev/null; then
    [ "$ENV" = "termux" ] && pkg install python -y || sudo apt-get install python3 python3-pip -y
fi
echo "  [+] Python: $(python3 --version)"

# pip
if ! command -v pip3 &>/dev/null; then
    [ "$ENV" = "termux" ] && pkg install python -y || sudo apt-get install python3-pip -y
fi

# Nmap
echo ""
read -p "  Install nmap? (y/N): " inst_nmap
if [[ "$inst_nmap" =~ ^[Yy]$ ]]; then
    [ "$ENV" = "termux" ] && pkg install nmap -y || sudo apt-get install nmap -y
fi

# Hydra
read -p "  Install hydra? (y/N): " inst_hydra
if [[ "$inst_hydra" =~ ^[Yy]$ ]]; then
    [ "$ENV" = "termux" ] && pkg install hydra -y || sudo apt-get install hydra -y
fi

echo ""
echo "  [*] Installing Python packages..."
pip3 install -r requirements.txt --quiet

chmod +x osint.py
echo ""
echo "  ✓ Done!"
echo ""
echo "  Run:  python3 osint.py"
echo "  Help: python3 osint.py --help"
echo ""
echo "  Contact: @imxnito | @imxnito666 on Telegram"
