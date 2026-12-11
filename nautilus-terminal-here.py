#!/usr/bin/env python3
# Extensão nautilus-python: "Abrir Terminal aqui"
# Aparece só ao clicar em área vazia ou em UM diretório selecionado.
# Instalar em: /usr/share/nautilus-python/extensions/ (ou ~/.local/share/nautilus-python/extensions/)

import os
import shutil
import subprocess
from urllib.parse import unquote, urlparse

import gi

try:
    gi.require_version("Nautilus", "4.0")   # Nautilus 43+
except ValueError:
    gi.require_version("Nautilus", "3.0")   # Nautilus 42 ou anterior
from gi.repository import GObject, Nautilus

LABEL = "Abrir Terminal aqui"

# Flags de diretório para terminais que não respeitam o cwd do processo
WORKDIR_FLAGS = {
    "gnome-terminal": ["--working-directory={dir}"],
    "ptyxis": ["--new-window", "--working-directory={dir}"],
    "kgx": ["--working-directory={dir}"],
    "konsole": ["--workdir", "{dir}"],
    "xfce4-terminal": ["--working-directory={dir}"],
    "tilix": ["--working-directory={dir}"],
    "terminator": ["--working-directory={dir}"],
    "kitty": ["--directory", "{dir}"],
    "alacritty": ["--working-directory", "{dir}"],
    "foot": ["--working-directory={dir}"],
    "wezterm": ["start", "--cwd", "{dir}"],
}

FALLBACKS = ["kitty", "alacritty", "foot", "wezterm", "ptyxis", "kgx",
             "gnome-terminal", "konsole", "xfce4-terminal", "tilix", "xterm"]


def _gnome_default_terminal():
    """Terminal configurado no GNOME (org.gnome.desktop.default-applications.terminal)."""
    try:
        out = subprocess.run(
            ["gsettings", "get", "org.gnome.desktop.default-applications.terminal", "exec"],
            capture_output=True, text=True, timeout=2,
        ).stdout.strip().strip("'\"")
        return out or None
    except Exception:
        return None


def _build_command(path):
    # 1) xdg-terminal-exec: o "xdg-open" dos terminais (padrão do sistema)
    if shutil.which("xdg-terminal-exec"):
        return ["xdg-terminal-exec"]

    # 2) Variável $TERMINAL, 3) gsettings do GNOME, 4) alternativas do Debian/Ubuntu
    candidates = [os.environ.get("TERMINAL"), _gnome_default_terminal(), "x-terminal-emulator"]
    candidates += FALLBACKS

    for term in candidates:
        if not term:
            continue
        exe = shutil.which(term)
        if not exe:
            continue
        real = os.path.basename(os.path.realpath(exe))
        name = os.path.basename(term)
        flags = WORKDIR_FLAGS.get(name) or WORKDIR_FLAGS.get(real) or []
        return [exe] + [f.format(dir=path) for f in flags]
    return None


def _open_terminal(path):
    cmd = _build_command(path)
    if not cmd:
        return
    subprocess.Popen(cmd, cwd=path, start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL)


def _local_path(file_info):
    if file_info.get_uri_scheme() != "file":
        return None
    path = unquote(urlparse(file_info.get_uri()).path)
    return path if os.path.isdir(path) else None


class OpenTerminalHereExtension(GObject.GObject, Nautilus.MenuProvider):

    def _item(self, name, path):
        item = Nautilus.MenuItem(name=name, label=LABEL, tip=f"Abrir terminal em {path}")
        item.connect("activate", lambda *_: _open_terminal(path))
        return [item]

    # Nautilus 4.0: get_file_items(files) | 3.0: get_file_items(window, files)
    def get_file_items(self, *args):
        files = args[-1]
        if len(files) != 1 or not files[0].is_directory():
            return []
        path = _local_path(files[0])
        return self._item("OpenTerminalHere::Dir", path) if path else []

    # Nautilus 4.0: get_background_items(folder) | 3.0: get_background_items(window, folder)
    def get_background_items(self, *args):
        path = _local_path(args[-1])
        return self._item("OpenTerminalHere::Background", path) if path else []

# https://claude.ai/share/0a980ed5-7f09-4697-a6db-56d636ecc764
