#!/bin/bash
# Installs or updates Label Printer on Ubuntu. Run it with: sudo bash install.sh
# Options: --port 8420   --backup-dir /folder/that/syncs   --no-printer
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP=/opt/label-printer DATA=/var/lib/label-printer CONF=/etc/label-printer.conf UNIT=/etc/systemd/system/label-printer.service
port="" backup="" printer=1
say() { printf '%s\n' "$*"; }
die() { say "Stopped: $*" >&2; exit 1; }

while [ $# -gt 0 ]; do case "$1" in
  --port) port="${2:-}"; shift 2 || die "--port needs a number";;
  --backup-dir) backup="${2:-}"; shift 2 || die "--backup-dir needs a folder";;
  --no-printer) printer=0; shift;;
  *) die "I don't know the option $1";;
esac; done

[ "$(id -u)" = 0 ] || die "please run it with sudo: sudo bash install.sh"
[ -f "$here/labelprinter/server.py" ] || die "the app's files aren't next to install.sh. Unpack the whole package first."
command -v apt-get >/dev/null || die "this is made for Ubuntu."

# 1. What it needs from Ubuntu. Skipped when it's all there, so updating works offline.
need=()
for p in cups cups-client printer-driver-dymo python3 python3-pil; do
  dpkg-query -W -f '${Status}' "$p" 2>/dev/null | grep -q "install ok installed" || need+=("$p")
done
if [ ${#need[@]} -gt 0 ]; then
  say "Installing from Ubuntu: ${need[*]}"
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq || die "Ubuntu's package list couldn't be refreshed. This first install needs the internet."
  apt-get install -y -qq "${need[@]}" >/dev/null || die "Ubuntu couldn't install: ${need[*]}"
fi

# 2. Settings: keep what's there, and find a free port the first time.
old() { [ -f "$CONF" ] && sed -n "s/^$1=//p" "$CONF" | tail -1 || true; }
busy() { ss -Hltn "sport = :$1" 2>/dev/null | grep -q .; }
oldport="$(old LABEL_PORT)"
if [ -z "$port" ]; then
  port="$oldport"
  if [ -z "$port" ]; then port=8420; while busy "$port"; do port=$((port + 1)); done; fi
fi
[[ "$port" =~ ^[0-9]+$ ]] && [ "$port" -ge 1024 ] && [ "$port" -le 65535 ] || die "the port has to be a number from 1024 to 65535."
[ "$port" = "$oldport" ] || ! busy "$port" || die "port $port is already used by something else on this computer."
[ -n "$backup" ] || backup="$(old LABEL_BACKUP_DIR)"
if [ -n "$backup" ]; then [ -d "$backup" ] || die "the backup folder $backup isn't there."; backup="$(cd "$backup" && pwd)"; fi

# 3. It runs as you, so the backup folder can be one of yours. Without sudo it gets an account of its own.
who="${SUDO_USER:-}"
if [ -z "$who" ] || [ "$who" = root ]; then
  who=labelprinter
  id "$who" >/dev/null 2>&1 || useradd --system --no-create-home --home-dir "$DATA" --shell /usr/sbin/nologin "$who"
fi

# 4. Put the files in place, swapping the old version out in one go.
mkdir -p "$APP" "$DATA"
rm -rf /opt/label-printer/new
mkdir /opt/label-printer/new
cp -r "$here/labelprinter" "$here/add-printer.sh" "$here/uninstall.sh" /opt/label-printer/new/
chown -R root:root /opt/label-printer/new
chmod -R u=rwX,go=rX /opt/label-printer/new
rm -rf /opt/label-printer/old
[ ! -d "$APP/app" ] || mv "$APP/app" "$APP/old"
mv "$APP/new" "$APP/app"
rm -rf /opt/label-printer/old
chown -R "$who": "$DATA"
chmod 750 "$DATA"
python3 -m compileall -q "$APP/app/labelprinter" || true

cat > "$CONF" <<CONFIG
# Label Printer settings. After a change: sudo systemctl restart label-printer
LABEL_PORT=$port
LABEL_DATA=$DATA
LABEL_BACKUP_DIR=$backup
CONFIG
cat > "$UNIT" <<SERVICE
[Unit]
Description=Label Printer (design and print Dymo labels from a web page)
After=network.target cups.service
Wants=cups.service

[Service]
User=$who
EnvironmentFile=$CONF
Environment=PYTHONDONTWRITEBYTECODE=1
WorkingDirectory=$APP/app
ExecStart=/usr/bin/python3 -m labelprinter
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full

[Install]
WantedBy=multi-user.target
SERVICE
systemctl daemon-reload
systemctl enable -q label-printer
systemctl restart label-printer

# 5. Make sure it really answers.
up=0
for _ in $(seq 40); do
  if python3 - "$port" <<'PY' 2>/dev/null
import sys, urllib.request
urllib.request.urlopen(f"http://127.0.0.1:{sys.argv[1]}/healthz", timeout=2).read()
PY
  then up=1; break; fi
  sleep .25
done
[ "$up" = 1 ] || die "the app was installed but isn't answering. See: journalctl -u label-printer -n 30"
say "Label Printer is running and will start by itself after a restart."

# 6. The printer itself.
if [ "$printer" = 1 ]; then bash "$APP/app/add-printer.sh" || true; fi

say ""
say "Open it from any computer or phone on your home network:"
say "  http://$(hostname).local:$port"
for ip in $(hostname -I 2>/dev/null); do case "$ip" in *:*|172.1[7-9].*) ;; *) say "  http://$ip:$port";; esac; done
if command -v ufw >/dev/null && ufw status 2>/dev/null | grep -q "Status: active"; then
  say "Ubuntu's firewall is on. Let your home network in with: sudo ufw allow $port/tcp"
fi
