#!/usr/bin/env bash
set -euo pipefail

HOME_DIR="$HOME"
STATE_DIR="$HOME_DIR/.local/state"
PROFILE_STATE="$STATE_DIR/desktop-theme"
WALLPAPER_STATE="$STATE_DIR/desktop-wallpaper"
WAYBAR_DIR="$HOME_DIR/.config/waybar"
ROFI_DIR="$HOME_DIR/.config/rofi/themes"
WALL_DIR="$HOME_DIR/.local/share/wallpapers"
CLASSIFIER="$WAYBAR_DIR/scripts/classify-wallpaper.py"
GALLERY="$WAYBAR_DIR/scripts/wallpaper-gallery.py"
MONITOR="HDMI-A-1"
ACTION="${1:-select}"

profile_wallpaper() {
  case "$1" in
    mocha) printf '%s\n' "$WALL_DIR/mocha-orbit.png" ;;
    aurora-grove) printf '%s\n' "$WALL_DIR/aurora-grove.png" ;;
    rose-dusk) printf '%s\n' "$WALL_DIR/rose-dusk.png" ;;
    ember-horizon) printf '%s\n' "$WALL_DIR/ember-horizon.png" ;;
    *) return 1 ;;
  esac
}

waybar_pids() {
  # No NixOS o wrapper do waybar roda com comm ".waybar-wrapped", então
  # `pkill -x waybar` não casa. O argv começa com "waybar", então casamos por ele.
  pgrep -u "$(id -u)" -f '^waybar([[:space:]]|$)' || true
}

restart_waybar() {
  local pid
  for pid in $(waybar_pids); do
    kill "$pid" 2>/dev/null || true
  done
  for _ in {1..20}; do
    if [[ -z "$(waybar_pids)" ]]; then break; fi
    sleep 0.1
  done
  pkill -u "$(id -u)" -f 'cava-waybar\.py' 2>/dev/null || true
  pkill -u "$(id -u)" -f 'cava -p .*waybar-cava-' 2>/dev/null || true
  setsid -f waybar -c "$WAYBAR_DIR/config.jsonc" -s "$WAYBAR_DIR/style.css" \
    >/dev/null 2>&1 </dev/null
}

if [[ "$ACTION" == "--apply-current" ]]; then
  for _ in {1..30}; do
    if hyprctl hyprpaper listactive >/dev/null 2>&1; then break; fi
    sleep 0.2
  done
  profile="mocha"
  [[ -r "$PROFILE_STATE" ]] && IFS= read -r profile < "$PROFILE_STATE" || true
  wallpaper=""
  [[ -r "$WALLPAPER_STATE" ]] && IFS= read -r wallpaper < "$WALLPAPER_STATE" || true
  if [[ ! -f "$wallpaper" ]]; then wallpaper="$(profile_wallpaper "$profile" 2>/dev/null || profile_wallpaper mocha)"; fi
elif [[ "$ACTION" == "--set-profile" ]]; then
  profile="${2:-mocha}"
  wallpaper="$(profile_wallpaper "$profile")"
elif [[ "$ACTION" == "--apply-file" ]]; then
  wallpaper="${2:-}"
  [[ -f "$wallpaper" ]] || { printf 'Arquivo de wallpaper inválido: %s\n' "$wallpaper" >&2; exit 1; }
  wallpaper="$(realpath -- "$wallpaper")"
  profile="$(python3 "$CLASSIFIER" "$wallpaper")"
else
  exec python3 "$GALLERY"
fi

case "$profile" in
  mocha)        accent1="89b4fa"; accent2="94e2d5"; inactive="45475a" ;;
  aurora-grove) accent1="73dbc7"; accent2="a8e6a3"; inactive="385f56" ;;
  rose-dusk)    accent1="e0a4d4"; accent2="b8a2ff"; inactive="65445e" ;;
  ember-horizon) accent1="ffad66"; accent2="ffd166"; inactive="65404b" ;;
  *) profile="mocha"; accent1="89b4fa"; accent2="94e2d5"; inactive="45475a" ;;
esac

[[ -r "$wallpaper" ]] || { printf 'Wallpaper não encontrado: %s\n' "$wallpaper" >&2; exit 1; }
case "$wallpaper" in *,*) printf 'O caminho não pode conter vírgula: %s\n' "$wallpaper" >&2; exit 1 ;; esac
mkdir -p "$STATE_DIR"
printf '%s\n' "$profile" > "$PROFILE_STATE.tmp"
mv -f "$PROFILE_STATE.tmp" "$PROFILE_STATE"
printf '%s\n' "$wallpaper" > "$WALLPAPER_STATE.tmp"
mv -f "$WALLPAPER_STATE.tmp" "$WALLPAPER_STATE"
ln -sfn "$WAYBAR_DIR/palettes/$profile.css" "$WAYBAR_DIR/palette.css"
ln -sfn "$ROFI_DIR/$profile.rasi" "$ROFI_DIR/current.rasi"

hyprctl hyprpaper wallpaper "$MONITOR,$wallpaper,cover" >/dev/null
hyprctl eval "hl.config({ general = { col = { active_border = { colors = {'rgba(${accent1}ee)', 'rgba(${accent2}ee)'}, angle = 45 }, inactive_border = 'rgba(${inactive}aa)' } } })" >/dev/null

if [[ "$ACTION" != "--apply-current" ]]; then
  restart_waybar
fi
