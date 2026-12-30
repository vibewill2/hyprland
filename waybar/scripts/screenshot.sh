#!/usr/bin/env bash
set -euo pipefail

mode="${1:-area}"
dir="$HOME/Pictures/Screenshots"
mkdir -p "$dir"
file="$dir/shot_$(date +%Y%m%d_%H%M%S).png"

if [[ "$mode" == "full" ]]; then
  grim "$file"
else
  selection="$(slurp)" || exit 0
  [[ -z "$selection" ]] && exit 0
  grim -g "$selection" "$file"
fi

hyprctl notify 1 4000 "rgb(89b4fa)" "Captura salva: $(basename "$file")"
