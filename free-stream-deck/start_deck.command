#!/bin/bash
cd "$(dirname "$0")"

echo "========================================================"
echo " Free Stream Deck - macOS Local Server"
echo "========================================================"
echo ""

if ! command -v python3 >/dev/null 2>&1; then
    echo "[!] python3 was not found."
    echo "    Install Python 3 from https://www.python.org/downloads/"
    echo "    or run: xcode-select --install"
    echo ""
    read -r -p "Press Enter to close..." _
    exit 1
fi

echo "Starting Free Stream Deck server..."
echo ""
python3 server.py
echo ""
echo "Server stopped."
read -r -p "Press Enter to close..." _
