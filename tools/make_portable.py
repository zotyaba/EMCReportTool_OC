# -*- coding: utf-8 -*-
"""Opcionális hordozható csomag (Python 3.12 + alkalmazás) készítése.

Hálózat nélkül nem fut le; a céges proxy miatt kézi letöltés is használható:
tegye a python.tar.gz-et a dist/portable mappába, majd futtassa újra.
"""
from __future__ import annotations

import os
import shutil
import sys
import tarfile
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(ROOT, "dist", "portable")
URL = ("https://github.com/astral-sh/python-build-standalone/releases/download/"
       "20241206/cpython-3.12.8+20241206-x86_64-pc-windows-msvc-shared-install_only.tar.gz")


def copy_app():
    source = os.path.join(ROOT, "emc_analyzer")
    target = os.path.join(TARGET, "emc_analyzer")
    os.makedirs(target, exist_ok=True)
    for name in sorted(os.listdir(source)):
        if name.endswith(".py"):
            shutil.copy2(os.path.join(source, name), os.path.join(target, name))
    for name in ("README_HU.md",):
        path = os.path.join(ROOT, name)
        if os.path.exists(path):
            shutil.copy2(path, os.path.join(TARGET, name))
    launcher = os.path.join(TARGET, "run.bat")
    with open(launcher, "w", encoding="ascii", newline="\r\n") as handle:
        handle.write("@echo off\r\nchcp 65001 >nul\r\ncd /d \"%~dp0\"\r\n"
                     "python\\python.exe -m emc_analyzer\r\n"
                     "if errorlevel 1 pause\r\n")


def main():
    os.makedirs(TARGET, exist_ok=True)
    archive = os.path.join(TARGET, "python.tar.gz")
    if not os.path.exists(archive):
        print("Letöltés: %s" % URL)
        try:
            request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=180) as response:
                with open(archive, "wb") as output:
                    shutil.copyfileobj(response, output)
        except Exception as exc:
            print("Nem sikerült letölteni: %s: %s" % (type(exc).__name__, exc))
            print("Tegye kézzel a python.tar.gz-et ide: %s" % TARGET)
            copy_app()
            return 1
    with tarfile.open(archive, "r:gz") as tar:
        try:
            tar.extractall(TARGET, filter="data")
        except TypeError:
            tar.extractall(TARGET)
    copy_app()
    print(TARGET)
    return 0


if __name__ == "__main__":
    sys.exit(main())
