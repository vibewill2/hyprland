#!/usr/bin/env python3
import os
import sys

from gtk_runtime import ensure_gtk_runtime

ensure_gtk_runtime()

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

start_dir = os.path.expanduser("~/Imagens")
os.makedirs(start_dir, exist_ok=True)

dialog = Gtk.FileChooserDialog(
    title="Escolher papel de parede",
    action=Gtk.FileChooserAction.OPEN,
    buttons=("Cancelar", Gtk.ResponseType.CANCEL, "Usar wallpaper", Gtk.ResponseType.ACCEPT),
)
dialog.set_default_size(900, 600)
dialog.set_current_folder(start_dir)
image_filter = Gtk.FileFilter()
image_filter.set_name("Imagens (PNG, JPEG, WebP)")
for pattern in ("*.png", "*.PNG", "*.jpg", "*.JPG", "*.jpeg", "*.JPEG", "*.webp", "*.WEBP"):
    image_filter.add_pattern(pattern)
dialog.add_filter(image_filter)

response = dialog.run()
if response == Gtk.ResponseType.ACCEPT:
    selected = dialog.get_filename()
    if selected:
        print(os.path.realpath(selected))
dialog.destroy()
