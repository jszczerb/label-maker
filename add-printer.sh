#!/bin/bash
# Finds a Dymo LabelWriter on USB and adds its label side and tape side to Ubuntu's printers.
# Safe to run again. Run it with: sudo bash add-printer.sh
set -euo pipefail
say() { printf '%s\n' "$*"; }
[ "$(id -u)" = 0 ] || { say "Please run it with sudo."; exit 1; }
for _ in $(seq 20); do LC_ALL=C lpstat -r 2>/dev/null | grep -q "is running" && break; systemctl start cups 2>/dev/null || true; sleep .5; done

mapfile -t uris < <(LC_ALL=C lpinfo --include-schemes usb -v 2>/dev/null | sed -n 's/^direct \(usb:\/\/DYMO\/.*\)$/\1/Ip')
if [ ${#uris[@]} -eq 0 ]; then
  say "No Dymo was found on USB. Plug it in, switch it on, then run: sudo bash /opt/label-printer/app/add-printer.sh"
  exit 1
fi
added=0
for uri in "${uris[@]}"; do
  name="${uri#*://*/}"; name="${name%%\?*}"; name="${name//%20/ }"
  # Take the driver whose name is exactly this printer's name.
  driver="$(LC_ALL=C lpinfo --make-and-model "DYMO $name" -m 2>/dev/null | awk -v n="dymo $name" 'BEGIN{n=tolower(n)} {d=$1; $1=""; sub(/^ /,""); t=tolower($0); sub(/,.*/,"",t); if (t==n) {print d; exit}}')"
  if [ -z "$driver" ]; then say "Found $name, but Dymo's Ubuntu driver doesn't list it."; continue; fi
  case "${name,,}" in *tape*) queue=Dymo_Tape;; *) queue=Dymo_Label;; esac
  lpadmin -p "$queue" -v "$uri" -m "$driver" -o printer-is-shared=false -o printer-error-policy=abort-job -E 2> >(grep -v "deprecated" >&2 || true)
  cupsenable "$queue" || true; cupsaccept "$queue" || true
  say "Added $name as $queue."
  added=$((added + 1))
done
[ "$added" -gt 0 ]
