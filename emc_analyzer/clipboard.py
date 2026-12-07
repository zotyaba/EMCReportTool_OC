# -*- coding: utf-8 -*-
"""Windows vágólap: CF_HTML és CF_DIB (ctypes)."""
from __future__ import annotations

import ctypes
import html as html_module
import re
import sys

from . import raster

CF_UNICODETEXT = 13
CF_DIB = 8
GMEM_MOVEABLE = 0x0042


def build_cf_html(fragment_html, title="EMC"):
    # type: (str, str) -> bytes
    """CF_HTML bájtok pontos Start/End offsetekkel (UTF-8)."""
    fragment_html = fragment_html or ""
    title = title or "EMC"
    template = ("Version:0.9\r\nStartHTML:{0:010d}\r\nEndHTML:{1:010d}\r\n"
                "StartFragment:{2:010d}\r\nEndFragment:{3:010d}\r\n")
    prefix = ('<html><head><meta charset="utf-8"><title>%s</title></head><body>'
              % title)
    suffix = "</body></html>"
    start_marker = "<!--StartFragment-->"
    end_marker = "<!--EndFragment-->"
    fragment = start_marker + fragment_html + end_marker
    header_len = len(template.format(0, 0, 0, 0).encode("utf-8"))
    start_html = header_len
    start_fragment = (start_html + len(prefix.encode("utf-8")) +
                      len(start_marker.encode("utf-8")))
    end_fragment = start_fragment + len(fragment_html.encode("utf-8"))
    end_html = start_html + len((prefix + fragment + suffix).encode("utf-8"))
    header = template.format(start_html, end_html, start_fragment, end_fragment)
    return (header + prefix + fragment + suffix).encode("utf-8")


def html_to_text(html):
    # type: (str) -> str
    text = re.sub(r"(?is)<(script|style).*?</\1>", "", html or "")
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</(p|tr|h[1-6])>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    return html_module.unescape(text)


def _set_clipboard_bytes(user32, kernel32, fmt, data):
    # type: (object, object, int, bytes) -> bool
    handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
    if not handle:
        return False
    pointer = kernel32.GlobalLock(handle)
    if not pointer:
        kernel32.GlobalFree(handle)
        return False
    try:
        ctypes.memmove(pointer, data, len(data))
    finally:
        kernel32.GlobalUnlock(handle)
    if not user32.SetClipboardData(fmt, handle):
        kernel32.GlobalFree(handle)
        return False
    return True


def copy_html(html, plain_text=None):
    # type: (str, str) -> bool
    if sys.platform != "win32":
        return False
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.RegisterClipboardFormatW.restype = ctypes.c_uint
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    if not user32.OpenClipboard(0):
        return False
    try:
        user32.EmptyClipboard()
        html_format = user32.RegisterClipboardFormatW("HTML Format")
        data = build_cf_html(html)
        ok = _set_clipboard_bytes(user32, kernel32, html_format, data)
        text = plain_text if plain_text is not None else html_to_text(html)
        text_data = (text + "\x00").encode("utf-16-le")
        _set_clipboard_bytes(user32, kernel32, CF_UNICODETEXT, text_data)
        return ok
    finally:
        user32.CloseClipboard()


def copy_image(png_bytes):
    # type: (bytes) -> bool
    if sys.platform != "win32":
        return False
    try:
        dib = raster.png_to_dib(png_bytes)
    except Exception:
        return False
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    if not user32.OpenClipboard(0):
        return False
    try:
        user32.EmptyClipboard()
        return _set_clipboard_bytes(user32, kernel32, CF_DIB, dib)
    finally:
        user32.CloseClipboard()
