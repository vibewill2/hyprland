"""Garante PyGObject/GTK3 utilizável antes de importar `gi` neste NixOS.

O ambiente da sessão define GI_TYPELIB_PATH com apenas gtk3 e gdk-pixbuf,
deixando de fora as dependências (cairo, Pango, xlib, HarfBuzz, glib...).
Além disso, o `python3` do PATH do usuário não tem pygobject3; quem tem é
/run/current-system/sw/bin/python3.
"""


def ensure_gtk_runtime():
    import os
    import shutil
    import subprocess
    import sys
    from pathlib import Path

    check = (
        "import gi; gi.require_version('Gtk', '3.0'); "
        "from gi.repository import Gtk, Gdk, GdkPixbuf"
    )

    def interpreter_ok(path):
        try:
            subprocess.check_call(
                [path, "-c", check],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except (OSError, subprocess.CalledProcessError):
            return False

    if interpreter_ok(sys.executable):
        return

    # Reconstrói GI_TYPELIB_PATH a partir do fecho (closure) do gtk3 do sistema.
    try:
        target = Path(
            "/run/current-system/sw/lib/girepository-1.0/Gtk-3.0.typelib"
        ).resolve(strict=True)
        gtk_pkg = target.parents[2]
        if str(gtk_pkg).startswith("/nix/store/"):
            refs = subprocess.check_output(
                ["nix-store", "-q", "--requisites", str(gtk_pkg)], text=True
            ).splitlines()
            dirs = [
                str(Path(ref) / "lib/girepository-1.0")
                for ref in refs
                if (Path(ref) / "lib/girepository-1.0").is_dir()
            ]
            if dirs:
                os.environ["GI_TYPELIB_PATH"] = os.pathsep.join(dirs)
    except (OSError, subprocess.CalledProcessError, ValueError):
        pass

    if interpreter_ok(sys.executable):
        return

    # Troca para um interpretador que tenha gi, mantendo o GI_TYPELIB_PATH corrigido.
    for candidate in ("/run/current-system/sw/bin/python3", "/usr/bin/python3", "python3"):
        resolved = shutil.which(candidate)
        if resolved and interpreter_ok(resolved):
            os.execv(resolved, [resolved, *sys.argv])

    raise SystemExit(
        "PyGObject/GTK3 indisponível: verifique pygobject3 e GI_TYPELIB_PATH no sistema."
    )
