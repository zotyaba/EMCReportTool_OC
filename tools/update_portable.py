# -*- coding: utf-8 -*-
"""Hordozható mappa frissítése a forrásból."""
from __future__ import annotations

import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def update(destination):
    destination = os.path.abspath(destination)
    package_target = os.path.join(destination, "emc_analyzer")
    os.makedirs(package_target, exist_ok=True)
    source_package = os.path.join(ROOT, "emc_analyzer")
    for name in sorted(os.listdir(source_package)):
        if name.endswith(".py"):
            shutil.copy2(os.path.join(source_package, name),
                         os.path.join(package_target, name))
    for name in ("run.bat", "README_HU.md"):
        source = os.path.join(ROOT, name)
        if os.path.exists(source):
            shutil.copy2(source, os.path.join(destination, name))
    docs = os.path.join(destination, "docs")
    os.makedirs(docs, exist_ok=True)
    source_spec = os.path.join(ROOT, "docs", "SPEC.md")
    if os.path.exists(source_spec):
        shutil.copy2(source_spec, os.path.join(docs, "SPEC.md"))
    print(destination)
    return 0


def main():
    if len(sys.argv) < 2:
        print("Használat: python tools/update_portable.py <hordozhato_mappa>")
        return 2
    return update(sys.argv[1])


if __name__ == "__main__":
    sys.exit(main())
