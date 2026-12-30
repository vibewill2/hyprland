#!/usr/bin/env python3
import os
import subprocess
import sys
from pathlib import Path

from gtk_runtime import ensure_gtk_runtime

ensure_gtk_runtime()

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

HOME = Path.home()
IMAGE_DIR = HOME / "Imagens"
WALL_DIR = HOME / ".local/share/wallpapers"
IMAGE_DIRS = [IMAGE_DIR, WALL_DIR]
SCRIPT = HOME / ".config/waybar/scripts/wallpaper-picker.sh"
STATE_PROFILE = HOME / ".local/state/desktop-theme"
for directory in IMAGE_DIRS:
    directory.mkdir(parents=True, exist_ok=True)

ACCENTS = {
    "mocha": "#89b4fa",
    "aurora-grove": "#73dbc7",
    "rose-dusk": "#e0a4d4",
    "ember-horizon": "#ffad66",
}
try:
    profile = STATE_PROFILE.read_text(encoding="utf-8").strip()
except OSError:
    profile = "mocha"
accent = ACCENTS.get(profile, ACCENTS["mocha"])

CSS = f"""
* {{ font-family: 'Source Sans Pro', 'Adwaita Sans', sans-serif; }}
window.gallery-window {{ background-color: #11111b; color: #cdd6f4; }}
.header {{ background-color: #181825; border-bottom: 1px solid #313244; padding: 20px 24px; }}
.title {{ color: #cdd6f4; font-size: 22px; font-weight: 700; }}
.subtitle {{ color: #a6adc8; font-size: 12px; }}
.folder-label {{ color: #6c7086; font-size: 11px; }}
.gallery-area {{ background-color: #11111b; padding: 20px 22px; }}
.wall-card {{ background-color: #181825; border: 1px solid #313244; border-radius: 14px; padding: 10px; }}
.wall-card:hover {{ background-color: #1e1e2e; border-color: {accent}; }}
.wall-name {{ color: #cdd6f4; font-size: 13px; font-weight: 600; }}
.wall-meta {{ color: #6c7086; font-size: 11px; }}
button {{ color: #cdd6f4; background-color: #313244; border: 1px solid #45475a; border-radius: 9px; padding: 8px 14px; }}
button:hover {{ background-color: #45475a; border-color: {accent}; }}
button.preview-button {{ color: #11111b; background-color: {accent}; border-color: {accent}; font-weight: 700; }}
button.preview-button:hover {{ background-color: #cdd6f4; border-color: #cdd6f4; }}
.footer {{ background-color: #181825; border-top: 1px solid #313244; padding: 12px 20px; }}
.footer-label {{ color: #a6adc8; font-size: 11px; }}
.preview-toolbar {{ background-color: rgba(17, 17, 27, 0.94); border: 1px solid #45475a; border-radius: 14px; padding: 12px 16px; }}
.preview-title {{ color: #cdd6f4; font-size: 13px; font-weight: 700; }}
"""
provider = Gtk.CssProvider()
provider.load_from_data(CSS.encode("utf-8"))
Gtk.StyleContext.add_provider_for_screen(
    Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
)


def cover_pixbuf(path, width, height):
    source = GdkPixbuf.Pixbuf.new_from_file(str(path))
    scale = max(width / source.get_width(), height / source.get_height())
    scaled_w = max(width, int(source.get_width() * scale))
    scaled_h = max(height, int(source.get_height() * scale))
    scaled = source.scale_simple(scaled_w, scaled_h, GdkPixbuf.InterpType.BILINEAR)
    x = max(0, (scaled_w - width) // 2)
    y = max(0, (scaled_h - height) // 2)
    return scaled.new_subpixbuf(x, y, width, height)


def apply_wallpaper(path, preview_window):
    result = subprocess.run(
        [str(SCRIPT), "--apply-file", str(path)],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode == 0:
        Gtk.main_quit()
        return
    preview_window.destroy()
    main_window.show_all()
    message = result.stderr.strip() or result.stdout.strip() or "Não foi possível aplicar este wallpaper."
    dialog = Gtk.MessageDialog(
        transient_for=main_window,
        flags=Gtk.DialogFlags.MODAL,
        message_type=Gtk.MessageType.ERROR,
        buttons=Gtk.ButtonsType.CLOSE,
        text="Falha ao aplicar wallpaper",
    )
    dialog.format_secondary_text(message)
    dialog.run()
    dialog.destroy()


def open_preview(path):
    main_window.hide()
    preview = Gtk.Window(title="Pré-visualização do wallpaper")
    preview.set_decorated(False)
    preview.set_keep_above(True)
    preview.fullscreen()

    display = Gdk.Display.get_default()
    monitor = display.get_primary_monitor() if display is not None else None
    if monitor is None and display is not None and display.get_n_monitors() > 0:
        monitor = display.get_monitor(0)
    if monitor is None:
        width, height = 1600, 900
    else:
        geometry = monitor.get_geometry()
        width, height = geometry.width, geometry.height
    image = Gtk.Image.new_from_pixbuf(cover_pixbuf(path, width, height))
    image.set_halign(Gtk.Align.FILL)
    image.set_valign(Gtk.Align.FILL)
    overlay = Gtk.Overlay()
    overlay.add(image)

    toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
    toolbar.get_style_context().add_class("preview-toolbar")
    name = Gtk.Label(label=Path(path).name)
    name.get_style_context().add_class("preview-title")
    back = Gtk.Button(label="Voltar à galeria")
    apply = Gtk.Button(label="Aplicar wallpaper")
    apply.get_style_context().add_class("preview-button")
    toolbar.pack_start(name, False, False, 4)
    toolbar.pack_start(back, False, False, 0)
    toolbar.pack_start(apply, False, False, 0)
    toolbar.set_halign(Gtk.Align.CENTER)
    toolbar.set_valign(Gtk.Align.END)
    toolbar.set_margin_bottom(24)
    overlay.add_overlay(toolbar)
    preview.add(overlay)

    def go_back(_button=None):
        preview.destroy()
        main_window.show_all()

    back.connect("clicked", go_back)
    apply.connect("clicked", lambda _button: apply_wallpaper(path, preview))
    preview.connect("key-press-event", lambda _window, event: go_back() if event.keyval == Gdk.KEY_Escape else False)
    preview.connect("destroy", lambda _window: main_window.show_all() if main_window.get_visible() is False else None)
    preview.show_all()
    preview.fullscreen()


main_window = Gtk.Window(title="Papel de parede")
main_window.set_default_size(1180, 790)
main_window.set_position(Gtk.WindowPosition.CENTER)
main_window.get_style_context().add_class("gallery-window")
main_window.connect("destroy", Gtk.main_quit)

root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
main_window.add(root)
header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
header.get_style_context().add_class("header")
text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
title = Gtk.Label(label="Escolha seu papel de parede", xalign=0)
title.get_style_context().add_class("title")
subtitle = Gtk.Label(label="Abra uma prévia em tela cheia e aplique só quando gostar.", xalign=0)
subtitle.get_style_context().add_class("subtitle")
folder = Gtk.Label(label=" • ".join(str(d) for d in IMAGE_DIRS), xalign=0)
folder.get_style_context().add_class("folder-label")
text_box.pack_start(title, False, False, 0)
text_box.pack_start(subtitle, False, False, 0)
text_box.pack_start(folder, False, False, 2)
header.pack_start(text_box, True, True, 0)
open_folder = Gtk.Button(label="Abrir pasta Imagens")
open_folder.connect("clicked", lambda _button: subprocess.Popen(["xdg-open", str(IMAGE_DIR)]))
header.pack_end(open_folder, False, False, 0)
root.pack_start(header, False, False, 0)

scroll = Gtk.ScrolledWindow()
scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
scroll.get_style_context().add_class("gallery-area")
flow = Gtk.FlowBox()
flow.set_selection_mode(Gtk.SelectionMode.NONE)
flow.set_min_children_per_line(3)
flow.set_max_children_per_line(3)
flow.set_homogeneous(True)
flow.set_row_spacing(16)
flow.set_column_spacing(16)
flow.set_activate_on_single_click(False)
scroll.add(flow)
root.pack_start(scroll, True, True, 0)

extensions = {".png", ".jpg", ".jpeg", ".webp"}
images = sorted(
    {
        p.resolve()
        for directory in IMAGE_DIRS
        for p in directory.iterdir()
        if p.is_file() and p.suffix.lower() in extensions
    },
    key=lambda p: (p.parent != IMAGE_DIR, p.name.casefold()),
)
if not images:
    empty = Gtk.Label(label="Nenhuma imagem encontrada. Adicione PNG, JPEG ou WebP em ~/Imagens.")
    empty.get_style_context().add_class("subtitle")
    flow.add(empty)
else:
    for path in images:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.get_style_context().add_class("wall-card")
        thumbnail = Gtk.Image.new_from_pixbuf(cover_pixbuf(path, 320, 180))
        card.pack_start(thumbnail, False, False, 0)
        name = Gtk.Label(label=path.name, xalign=0)
        name.get_style_context().add_class("wall-name")
        card.pack_start(name, False, False, 2)
        button = Gtk.Button(label="Pré-visualizar")
        button.get_style_context().add_class("preview-button")
        button.connect("clicked", lambda _button, selected=path: open_preview(selected))
        card.pack_start(button, False, False, 0)
        flow.add(card)

footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
footer.get_style_context().add_class("footer")
footer_label = Gtk.Label(label=f"{len(images)} imagem(ns) • 3 por linha • prévia não aplica até você confirmar", xalign=0)
footer_label.get_style_context().add_class("footer-label")
footer.pack_start(footer_label, True, True, 0)
close = Gtk.Button(label="Fechar")
close.connect("clicked", lambda _button: Gtk.main_quit())
footer.pack_end(close, False, False, 0)
root.pack_end(footer, False, False, 0)

main_window.show_all()
if len(sys.argv) > 2 and sys.argv[1] == "--preview":
    preview_path = Path(sys.argv[2]).expanduser().resolve()
    if preview_path.is_file():
        GLib.idle_add(open_preview, preview_path)
Gtk.main()
