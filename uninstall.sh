#!/bin/bash
# Removes Label Printer. Your saved labels stay in /var/lib/label-printer. Run it with: sudo bash uninstall.sh
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Please run it with sudo."; exit 1; }
systemctl disable --now label-printer 2>/dev/null || true
rm -f /etc/systemd/system/label-printer.service /etc/label-printer.conf
rm -rf /opt/label-printer
systemctl daemon-reload || true
echo "Label Printer is removed. Saved labels are still in /var/lib/label-printer, and the printers stay in Ubuntu's settings."
