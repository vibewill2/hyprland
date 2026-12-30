#!/usr/bin/env bash
set -euo pipefail

options=(
  "Bloquear tela"
  "Suspender"
  "Reiniciar"
  "Desligar"
  "Sair do Hyprland"
)

choice="$(printf '%s\n' "${options[@]}" | rofi -dmenu -theme "$HOME/.config/rofi/themes/current.rasi" -p "Energia" -i)"

case "$choice" in
  "Bloquear tela")    hyprlock ;;
  "Suspender")        loginctl suspend ;;
  "Reiniciar")        systemctl reboot ;;
  "Desligar")         systemctl poweroff ;;
  "Sair do Hyprland") hyprctl dispatch exit ;;
esac
