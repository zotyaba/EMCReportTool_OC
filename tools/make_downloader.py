# -*- coding: utf-8 -*-
"""Hordozható Python letöltő szkript generálása (dist/letolto.py, csak ASCII)."""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")

SOURCE = r'''# -*- coding: utf-8 -*-
"""Portable Python downloader for EMC Test Report Analyzer (ASCII only)."""
import os
import shutil
import sys
import tarfile
import urllib.request

URL = ("https://github.com/astral-sh/python-build-standalone/releases/download/"
       "20241206/cpython-3.12.8+20241206-x86_64-pc-windows-msvc-shared-install_only.tar.gz")


def main():
    base = os.path.dirname(os.path.abspath(sys.argv[0]))
    archive = os.path.join(base, "python.tar.gz")
    target = os.path.join(base, "python")
    if not os.path.exists(archive):
        print("Downloading portable Python...")
        print(URL)
        try:
            opener = urllib.request.build_opener()
            request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
            with opener.open(request, timeout=180) as response:
                with open(archive, "wb") as output:
                    shutil.copyfileobj(response, output)
        except Exception as exc:
            print("ERROR: %s: %s" % (type(exc).__name__, exc))
            proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
            print("Proxy: %s" % (proxy or "(none)"))
            print("Tip: copy python.tar.gz next to this script and run it again.")
            print("Tip: the company proxy may block GitHub; download the archive")
            print("     manually on a machine with internet access.")
            return 1
    print("Extracting...")
    try:
        with tarfile.open(archive, "r:gz") as tar:
            try:
                tar.extractall(base, filter="data")
            except TypeError:
                tar.extractall(base)
    except Exception as exc:
        print("ERROR: %s: %s" % (type(exc).__name__, exc))
        return 1
    exe = os.path.join(target, "python.exe")
    if not os.path.exists(exe):
        print("ERROR: python.exe not found after extraction.")
        return 1
    print("Starting EMC Test Report Analyzer...")
    args = [exe, "-m", "emc_analyzer"] + sys.argv[1:]
    os.execv(exe, args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def main():
    os.makedirs(DIST, exist_ok=True)
    try:
        SOURCE.encode("ascii")
    except UnicodeEncodeError as exc:
        raise SystemExit("A letöltő forrása nem ASCII: %s" % exc)
    target = os.path.join(DIST, "letolto.py")
    with open(target, "w", encoding="ascii", newline="\n") as handle:
        handle.write(SOURCE)
    print(target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
