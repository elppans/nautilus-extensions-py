#!/usr/bin/env python3
"""
nautilus-baobab
Adiciona ao menu de contexto do Nautilus (ao clicar em área vazia de uma pasta)
uma opção para abrir o Baobab (Analisador de Uso de Disco) naquele diretório.

Instalação:
  Copie este arquivo para:
    ~/.local/share/nautilus-python/extensions/nautilus-baobab.py
  (crie o diretório se não existir) e reinicie o Nautilus:
    nautilus -q

Dependências:
  - python3-nautilus (nautilus-python)
  - baobab (gnome-disk-usage-analyzer / org.gnome.baobab)
"""

import gi

# O próprio Nautilus geralmente já carrega o namespace GI 'Nautilus' antes de
# executar as extensões (ex: versão 4.1 em versões recentes). Nesse caso,
# gi.require_version() levanta ValueError mesmo a versão sendo compatível.
# Por isso só tentamos declarar a versão; se já estiver carregada, seguimos
# em frente e deixamos o import normal resolver.
try:
    gi.require_version("Nautilus", "4.0")
except ValueError:
    pass

from gi.repository import Nautilus, GObject

import os
import locale
import subprocess
from urllib.parse import urlparse, unquote


# --- Traduções (rótulo e dica do item de menu) ---------------------------

TRANSLATIONS = {
    "en": {
        "label": "Open with Disk Usage Analyzer",
        "tip": "Open this folder in Disk Usage Analyzer (Baobab)",
    },
    "pt": {
        "label": "Abrir com Analisador de Uso de Disco",
        "tip": "Abrir esta pasta no Analisador de Uso de Disco (Baobab)",
    },
    "es": {
        "label": "Abrir con Analizador de Uso de Disco",
        "tip": "Abrir esta carpeta en el Analizador de Uso de Disco (Baobab)",
    },
    "fr": {
        "label": "Ouvrir avec l'analyseur d'utilisation des disques",
        "tip": "Ouvrir ce dossier dans l'analyseur d'utilisation des disques (Baobab)",
    },
    "de": {
        "label": "Mit Festplattenbelegungsanalyse öffnen",
        "tip": "Diesen Ordner in der Festplattenbelegungsanalyse (Baobab) öffnen",
    },
    "it": {
        "label": "Apri con Analizzatore di utilizzo del disco",
        "tip": "Apri questa cartella in Analizzatore di utilizzo del disco (Baobab)",
    },
    "ru": {
        "label": "Открыть в анализаторе использования диска",
        "tip": "Открыть эту папку в анализаторе использования диска (Baobab)",
    },
    "zh": {
        "label": "用磁盘用量分析器打开",
        "tip": "在磁盘用量分析器 (Baobab) 中打开此文件夹",
    },
    "ja": {
        "label": "ディスク使用量アナライザーで開く",
        "tip": "このフォルダーをディスク使用量アナライザー (Baobab) で開く",
    },
}

DEFAULT_LANG = "en"


def get_strings():
    """Detecta o idioma do ambiente e retorna o dicionário de textos correspondente."""
    lang_code = None

    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(var)
        if value:
            lang_code = value.split(".")[0].split("_")[0].lower()
            break

    if not lang_code:
        try:
            loc = locale.getlocale()[0]
            if loc:
                lang_code = loc.split("_")[0].lower()
        except Exception:
            lang_code = None

    return TRANSLATIONS.get(lang_code, TRANSLATIONS[DEFAULT_LANG])


# --- Extensão --------------------------------------------------------------


class BaobabMenuProvider(GObject.GObject, Nautilus.MenuProvider):
    """Adiciona 'Abrir com Baobab' ao menu de contexto da área vazia de uma pasta."""

    def __init__(self):
        super().__init__()

    @staticmethod
    def _uri_to_path(uri):
        parsed = urlparse(uri)
        if parsed.scheme != "file":
            return None
        return unquote(parsed.path)

    def _open_baobab(self, menu_item, path):
        try:
            subprocess.Popen(["baobab", path])
        except FileNotFoundError:
            # baobab não está instalado no sistema
            pass

    def get_background_items(self, *args):
        # Compatível com as duas assinaturas possíveis:
        #   Nautilus 3.x: get_background_items(self, window, current_folder)
        #   Nautilus 4.x: get_background_items(self, current_folder)
        current_folder = args[-1]

        path = self._uri_to_path(current_folder.get_uri())
        if not path or not os.path.isdir(path):
            return []

        s = get_strings()

        item = Nautilus.MenuItem(
            name="BaobabMenuProvider::OpenBaobab",
            label=s["label"],
            tip=s["tip"],
        )
        item.connect("activate", self._open_baobab, path)

        return [item]

    def get_file_items(self, *args):
        # Não adiciona itens ao clicar em arquivos/pastas específicos,
        # apenas na área vazia (ver get_background_items).
        return []
