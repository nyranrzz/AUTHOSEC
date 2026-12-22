#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$HOME/Projects/AUTHOSEC"
unit_source=deploy/systemd/user
unit_dir="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
watch_dir="$HOME/.local/share/authosec/fim/watch"
baseline="$HOME/.local/state/authosec/fim/baseline.json"

if [[ -f "$baseline" && ! -d "$watch_dir" ]]; then
    echo "Missing watched directory for the existing baseline: $watch_dir" >&2
    exit 1
fi
mkdir -p "$watch_dir" "$(dirname "$baseline")" "$unit_dir"
if [[ ! -e "$baseline" ]]; then
    .venv/bin/python -m backend.tools.file_integrity init "$watch_dir" "$baseline"
fi
for unit in authosec-fim.service authosec-fim.timer; do
    install -m 0644 "$unit_source/$unit" "$unit_dir/$unit"
done
systemctl --user daemon-reload
systemctl --user start authosec-fim.service
systemctl --user enable --now authosec-fim.timer
systemctl --user list-timers authosec-fim.timer --all --no-pager
