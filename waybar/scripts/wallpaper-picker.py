#!/usr/bin/env python3
"""Seletor de papel de parede (awww) + temas do Waybar/Rofi."""
import colorsys
import os
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
STATE = HOME / ".local/state"
WAYBAR = HOME / ".config/waybar"
ROFI = HOME / ".config/rofi/themes"
WALL_DIR = HOME / ".local/share/wallpapers"
IMAGES = HOME / "Imagens"
THEME_STATE = STATE / "desktop-theme"
WALL_STATE = STATE / "desktop-wallpaper"
PROFILES = {
    "mocha": ("mocha-orbit.png", "89b4fa", "94e2d5", "45475a"),
    "aurora-grove": ("aurora-grove.png", "73dbc7", "a8e6a3", "385f56"),
    "rose-dusk": ("rose-dusk.png", "e0a4d4", "b8a2ff", "65445e"),
    "ember-horizon": ("ember-horizon.png", "ffad66", "ffd166", "65404b"),
}


def ensure_gtk():
    """NixOS: recompõe GI_TYPELIB_PATH e usa o python com PyGObject."""
    check = "import gi; gi.require_version('Gtk','3.0'); from gi.repository import Gtk, Gdk, GdkPixbuf"

    def ok(exe):
        return subprocess.call([exe, "-c", check], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0

    if not ok(sys.executable):
        try:
            pkg = Path("/run/current-system/sw/lib/girepository-1.0/Gtk-3.0.typelib").resolve(strict=True).parents[2]
            refs = subprocess.check_output(["nix-store", "-q", "--requisites", str(pkg)], text=True).splitlines()
            dirs = [str(Path(r) / "lib/girepository-1.0") for r in refs if (Path(r) / "lib/girepository-1.0").is_dir()]
            if dirs:
                os.environ["GI_TYPELIB_PATH"] = os.pathsep.join(dirs)
        except (OSError, subprocess.CalledProcessError, ValueError):
            pass
        if not ok(sys.executable):
            for exe in ("/run/current-system/sw/bin/python3", "/usr/bin/python3"):
                if Path(exe).is_file() and ok(exe):
                    os.execv(exe, [exe, *sys.argv])
            raise SystemExit("PyGObject/GTK3 indisponível")
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, GdkPixbuf, Gtk
    return Gdk, GdkPixbuf, Gtk


def run(*args):
    return subprocess.call(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def save(path, text):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def link(src, dst):
    tmp = dst.with_name(dst.name + ".tmp")
    tmp.unlink(missing_ok=True)
    tmp.symlink_to(src)
    tmp.replace(dst)


def ensure_daemon():
    if run("awww", "query") == 0:
        return
    subprocess.Popen(["awww-daemon"], start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(30):
        if run("awww", "query") == 0:
            return
        time.sleep(0.1)
    raise SystemExit("awww-daemon não iniciou")


def restart_waybar():
    uid = str(os.getuid())
    for _ in range(20):
        pids = subprocess.run(["pgrep", "-u", uid, "-f", "^waybar([[:space:]]|$)"],
                              text=True, capture_output=True).stdout.split()
        if not pids:
            break
        for pid in pids:
            run("kill", pid)
        time.sleep(0.1)
    run("pkill", "-u", uid, "-f", r"cava-waybar\.py")
    run("pkill", "-u", uid, "-f", r"cava -p .*waybar-cava-")
    subprocess.Popen(["setsid", "-f", "waybar", "-c", str(WAYBAR / "config.jsonc"),
                      "-s", str(WAYBAR / "style.css")], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def apply(path, profile, immediate=False):
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        raise SystemExit(f"Wallpaper não encontrado: {path}")
    profile = profile if profile in PROFILES else "mocha"
    STATE.mkdir(parents=True, exist_ok=True)
    save(THEME_STATE, profile + "\n")
    save(WALL_STATE, str(path) + "\n")
    link(WAYBAR / "palettes" / f"{profile}.css", WAYBAR / "palette.css")
    link(ROFI / f"{profile}.rasi", ROFI / "current.rasi")
    ensure_daemon()
    cmd = ["awww", "img", "--resize", "crop"]
    cmd += ["--transition-type", "none"] if immediate else ["--transition-type", "fade", "--transition-duration", "0.4"]
    subprocess.run([*cmd, str(path)], check=True)
    a1, a2, inactive = PROFILES[profile][1:]
    eval_cfg = ("hl.config({ general = { col = { active_border = { colors = "
                "{'rgba(%see)', 'rgba(%see)'}, angle = 45 }, "
                "inactive_border = 'rgba(%saa)' } } })") % (a1, a2, inactive)
    run("hyprctl", "eval", eval_cfg)
    if not immediate:
        restart_waybar()


def classify(path, GdkPixbuf):
    pix = GdkPixbuf.Pixbuf.new_from_file(str(path)).scale_simple(48, 48, GdkPixbuf.InterpType.BILINEAR)
    data, stride, channels = pix.get_pixels(), pix.get_rowstride(), pix.get_n_channels()
    scores = dict.fromkeys(PROFILES, 0.0)
    for y in range(48):
        for x in range(48):
            i = y * stride + x * channels
            r, g, b = data[i] / 255, data[i + 1] / 255, data[i + 2] / 255
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            if s < 0.18 or v < 0.20:
                continue
            deg = h * 360
            key = ("ember-horizon" if 12 <= deg < 70 else "aurora-grove" if 70 <= deg < 188
                   else "mocha" if 188 <= deg < 265 else "rose-dusk")
            scores[key] += s * (v ** 0.7)
    return max(scores, key=scores.get) if any(scores.values()) else "mocha"


def cover(path, width, height, GdkPixbuf):
    src = GdkPixbuf.Pixbuf.new_from_file(str(path))
    scale = max(width / src.get_width(), height / src.get_height())
    w, h = max(width, int(src.get_width() * scale)), max(height, int(src.get_height() * scale))
    return src.scale_simple(w, h, GdkPixbuf.InterpType.BILINEAR).new_subpixbuf(
        max(0, (w - width) // 2), max(0, (h - height) // 2), width, height)


def gallery(Gdk, GdkPixbuf, Gtk):
    accent = "#89b4fa"
    try:
        accent = {"mocha": "#89b4fa", "aurora-grove": "#73dbc7",
                  "rose-dusk": "#e0a4d4", "ember-horizon": "#ffad66"}.get(
                      THEME_STATE.read_text(encoding="utf-8").strip(), accent)
    except OSError:
        pass
    css = f"""
* {{ font-family: 'Source Sans Pro', 'Adwaita Sans', sans-serif; }}
window {{ background: #11111b; color: #cdd6f4; }}
.header {{ background: #181825; border-bottom: 1px solid #313244; padding: 14px 20px; }}
.title {{ font-size: 18px; font-weight: 700; }}
.subtitle, .folder-label, .wall-meta, .footer-label {{ color: #a6adc8; font-size: 11px; }}
.folder-label {{ color: #6c7086; }}
.gallery-area, .footer {{ background: #11111b; padding: 14px 18px; }}
.footer {{ background: #181825; border-top: 1px solid #313244; padding: 10px 16px; }}
.wall-card {{ background: #181825; border: 1px solid #313244; border-radius: 12px; padding: 8px; }}
.wall-card:hover {{ background: #1e1e2e; border-color: {accent}; }}
.wall-name {{ font-size: 12px; font-weight: 600; }}
button {{ color: #cdd6f4; background: #313244; border: 1px solid #45475a; border-radius: 8px; padding: 6px 12px; }}
button:hover {{ background: #45475a; border-color: {accent}; }}
button.preview-button {{ color: #11111b; background: {accent}; border-color: {accent}; font-weight: 700; }}
.preview-toolbar {{ background: rgba(17,17,27,.94); border: 1px solid #45475a; border-radius: 12px; padding: 10px 14px; }}
"""
    provider = Gtk.CssProvider()
    provider.load_from_data(css.encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    window = Gtk.Window(title="Papel de parede")
    window.set_default_size(900, 620)
    window.set_position(Gtk.WindowPosition.CENTER)
    window.connect("destroy", Gtk.main_quit)
    root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    window.add(root)

    header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    header.get_style_context().add_class("header")
    text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
    for label, cls in (("Escolha seu papel de parede", "title"),
                       ("Pré-visualize em tela cheia e aplique só quando gostar.", "subtitle"),
                       (" • ".join(str(d) for d in (IMAGES, WALL_DIR)), "folder-label")):
        w = Gtk.Label(label=label, xalign=0)
        w.get_style_context().add_class(cls)
        text.pack_start(w, False, False, 0)
    header.pack_start(text, True, True, 0)
    open_dir = Gtk.Button(label="Abrir pasta Imagens")
    open_dir.connect("clicked", lambda _b: subprocess.Popen(["xdg-open", str(IMAGES)]))
    header.pack_end(open_dir, False, False, 0)
    root.pack_start(header, False, False, 0)

    flow = Gtk.FlowBox()
    flow.set_selection_mode(Gtk.SelectionMode.NONE)
    flow.set_min_children_per_line(3)
    flow.set_max_children_per_line(3)
    flow.set_homogeneous(True)
    flow.set_row_spacing(12)
    flow.set_column_spacing(12)
    scroll = Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroll.add(flow)
    root.pack_start(scroll, True, True, 0)

    def do_apply(path, preview):
        try:
            apply(path, classify(path, GdkPixbuf))
            Gtk.main_quit()
        except (OSError, subprocess.CalledProcessError, SystemExit) as exc:
            preview.destroy()
            window.show_all()
            dialog = Gtk.MessageDialog(transient_for=window, flags=Gtk.DialogFlags.MODAL,
                                       message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE,
                                       text="Falha ao aplicar wallpaper")
            dialog.format_secondary_text(str(exc) or "Não foi possível aplicar este wallpaper.")
            dialog.run()
            dialog.destroy()

    def preview(path):
        window.hide()
        win = Gtk.Window(title="Pré-visualização do wallpaper")
        win.set_decorated(False)
        win.set_keep_above(True)
        win.fullscreen()
        display = Gdk.Display.get_default()
        monitor = (display.get_primary_monitor() if display else None) or (display.get_monitor(0)
                   if display and display.get_n_monitors() > 0 else None)
        geo = monitor.get_geometry() if monitor else None
        w, h = (geo.width, geo.height) if geo else (1600, 900)
        overlay = Gtk.Overlay()
        overlay.add(Gtk.Image.new_from_pixbuf(cover(path, w, h, GdkPixbuf)))
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        bar.get_style_context().add_class("preview-toolbar")
        bar.pack_start(Gtk.Label(label=Path(path).name), False, False, 4)
        back = Gtk.Button(label="Voltar à galeria")
        ok = Gtk.Button(label="Aplicar wallpaper")
        ok.get_style_context().add_class("preview-button")
        bar.pack_start(back, False, False, 0)
        bar.pack_start(ok, False, False, 0)
        bar.set_halign(Gtk.Align.CENTER)
        bar.set_valign(Gtk.Align.END)
        bar.set_margin_bottom(20)
        overlay.add_overlay(bar)
        win.add(overlay)

        def close(_w=None):
            win.destroy()
            window.show_all()
        back.connect("clicked", close)
        ok.connect("clicked", lambda _b: do_apply(path, win))
        win.connect("key-press-event", lambda _w, e: close() if e.keyval == Gdk.KEY_Escape else False)
        win.connect("destroy", lambda _w: window.show_all() if not window.get_visible() else None)
        win.show_all()
        win.fullscreen()

    for directory in (IMAGES, WALL_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    exts = {".png", ".jpg", ".jpeg", ".webp"}
    images = sorted({p.resolve() for d in (IMAGES, WALL_DIR) for p in d.iterdir()
                     if p.is_file() and p.suffix.lower() in exts},
                    key=lambda p: (p.parent != IMAGES, p.name.casefold()))
    if not images:
        empty = Gtk.Label(label="Nenhuma imagem encontrada. Adicione PNG, JPEG ou WebP em ~/Imagens.")
        empty.get_style_context().add_class("subtitle")
        flow.add(empty)
    for path in images:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        card.get_style_context().add_class("wall-card")
        card.pack_start(Gtk.Image.new_from_pixbuf(cover(path, 240, 135, GdkPixbuf)), False, False, 0)
        name = Gtk.Label(label=path.name, xalign=0)
        name.get_style_context().add_class("wall-name")
        card.pack_start(name, False, False, 0)
        btn = Gtk.Button(label="Pré-visualizar")
        btn.get_style_context().add_class("preview-button")
        btn.connect("clicked", lambda _b, p=path: preview(p))
        card.pack_start(btn, False, False, 0)
        flow.add(card)

    footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    footer.get_style_context().add_class("footer")
    lbl = Gtk.Label(label=f"{len(images)} imagem(ns) • 3 por linha • prévia não aplica até confirmar", xalign=0)
    lbl.get_style_context().add_class("footer-label")
    footer.pack_start(lbl, True, True, 0)
    close = Gtk.Button(label="Fechar")
    close.connect("clicked", lambda _b: Gtk.main_quit())
    footer.pack_end(close, False, False, 0)
    root.pack_end(footer, False, False, 0)
    window.show_all()
    Gtk.main()


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else "select"
    if action == "--apply-current":
        for _ in range(30):
            if run("awww", "query") == 0:
                break
            time.sleep(0.2)
        profile = THEME_STATE.read_text().strip() if THEME_STATE.is_file() else "mocha"
        wallpaper = WALL_STATE.read_text().strip() if WALL_STATE.is_file() else ""
        if not Path(wallpaper).is_file():
            wallpaper = WALL_DIR / PROFILES.get(profile, PROFILES["mocha"])[0]
        apply(wallpaper, profile, immediate=True)
    elif action == "--set-profile":
        profile = sys.argv[2] if len(sys.argv) > 2 else "mocha"
        if profile not in PROFILES:
            raise SystemExit(f"Perfil inválido: {profile}")
        apply(WALL_DIR / PROFILES[profile][0], profile)
    elif action == "--apply-file":
        if len(sys.argv) < 3:
            raise SystemExit("uso: --apply-file ARQUIVO")
        path = Path(sys.argv[2]).expanduser().resolve()
        if not path.is_file():
            raise SystemExit(f"Arquivo de wallpaper inválido: {path}")
        Gdk, GdkPixbuf, _Gtk = ensure_gtk()
        apply(path, classify(path, GdkPixbuf))
    else:
        gallery(*ensure_gtk())


if __name__ == "__main__":
    main()
