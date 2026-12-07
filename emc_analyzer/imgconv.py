# -*- coding: utf-8 -*-
"""EMF/WMF/JPEG/BMP/TIFF -> PNG. Windowson GDI+ (ctypes), máshol BMP fallback."""
from __future__ import annotations

import ctypes
import os
import struct
import sys
import tempfile

from . import raster


class ConversionError(Exception):
    """A kép nem konvertálható."""


class _GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort),
                ("Data3", ctypes.c_ushort), ("Data4", ctypes.c_ubyte * 8)]


class _ImageCodecInfo(ctypes.Structure):
    _fields_ = [
        ("Clsid", _GUID), ("FormatID", _GUID),
        ("CodecName", ctypes.c_wchar_p), ("DllName", ctypes.c_wchar_p),
        ("FormatDescription", ctypes.c_wchar_p),
        ("FilenameExtension", ctypes.c_wchar_p), ("MimeType", ctypes.c_wchar_p),
        ("Flags", ctypes.c_uint), ("Version", ctypes.c_uint),
        ("SigCount", ctypes.c_uint), ("SigSize", ctypes.c_uint),
        ("SigPattern", ctypes.c_void_p), ("SigMask", ctypes.c_void_p),
    ]


class _StartupInput(ctypes.Structure):
    _fields_ = [("GdiplusVersion", ctypes.c_uint32),
                ("DebugEventCallback", ctypes.c_void_p),
                ("SuppressBackgroundThread", ctypes.c_int),
                ("SuppressExternalCodecs", ctypes.c_int)]


def _png_clsid(gdiplus):
    # type: (object) -> _GUID
    num = ctypes.c_uint()
    size = ctypes.c_uint()
    status = gdiplus.GdipGetImageEncodersSize(ctypes.byref(num), ctypes.byref(size))
    if status != 0 or not size.value:
        raise ConversionError("GDI+: nem érhető el PNG encoder.")
    buffer = (ctypes.c_ubyte * size.value)()
    status = gdiplus.GdipGetImageEncoders(num, size, buffer)
    if status != 0:
        raise ConversionError("GDI+: encoder lista hiba (%d)." % status)
    array = ctypes.cast(buffer, ctypes.POINTER(_ImageCodecInfo))
    for index in range(num.value):
        info = array[index]
        if info.MimeType and info.MimeType.lower() == "image/png":
            return info.Clsid
    raise ConversionError("GDI+: nincs PNG encoder.")


def _gdiplus_to_png(data, ext):
    # type: (bytes, str) -> bytes
    try:
        gdiplus = ctypes.windll.gdiplus
    except (AttributeError, OSError) as exc:
        raise ConversionError("GDI+ nem érhető el: %s" % exc)
    input_struct = _StartupInput(1, None, 0, 0)
    token = ctypes.c_ulonglong()
    status = gdiplus.GdiplusStartup(ctypes.byref(token),
                                    ctypes.byref(input_struct), None)
    if status != 0:
        raise ConversionError("GDI+ indítási hiba (%d)." % status)
    in_path = out_path = ""
    try:
        encoder = _png_clsid(gdiplus)
        handle = tempfile.NamedTemporaryFile(suffix="." + ext, delete=False)
        in_path = handle.name
        handle.write(data)
        handle.close()
        out_handle = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        out_path = out_handle.name
        out_handle.close()
        bitmap = ctypes.c_void_p()
        status = gdiplus.GdipCreateBitmapFromFile(
            ctypes.c_wchar_p(in_path), ctypes.byref(bitmap))
        if status != 0:
            raise ConversionError("GDI+: a kép nem olvasható (%d)." % status)
        width = ctypes.c_uint()
        height = ctypes.c_uint()
        gdiplus.GdipGetImageWidth(bitmap, ctypes.byref(width))
        gdiplus.GdipGetImageHeight(bitmap, ctypes.byref(height))
        target = ctypes.c_void_p()
        status = gdiplus.GdipCreateBitmapFromScan0(
            width.value, height.value, 0, 0x0026200A, None, ctypes.byref(target))
        if status != 0:
            gdiplus.GdipDisposeImage(bitmap)
            raise ConversionError("GDI+: célkép hiba (%d)." % status)
        graphics = ctypes.c_void_p()
        status = gdiplus.GdipGetImageGraphicsContext(target, ctypes.byref(graphics))
        if status == 0:
            gdiplus.GdipSetInterpolationMode(graphics, 7)
            gdiplus.GdipDrawImageRectI(graphics, bitmap, 0, 0,
                                       width.value, height.value)
            gdiplus.GdipDeleteGraphics(graphics)
        status = gdiplus.GdipSaveImageToFile(
            target, ctypes.c_wchar_p(out_path), ctypes.byref(encoder), None)
        gdiplus.GdipDisposeImage(target)
        gdiplus.GdipDisposeImage(bitmap)
        if status != 0:
            raise ConversionError("GDI+: PNG mentési hiba (%d)." % status)
        with open(out_path, "rb") as source:
            return source.read()
    finally:
        try:
            gdiplus.GdiplusShutdown(token)
        except Exception:
            pass
        for path in (in_path, out_path):
            if path:
                try:
                    os.unlink(path)
                except OSError:
                    pass


def _bmp_to_png(data):
    # type: (bytes) -> bytes
    if len(data) < 54 or data[:2] != b"BM":
        raise ConversionError("Érvénytelen BMP fájl.")
    offset = struct.unpack_from("<I", data, 10)[0]
    header_size = struct.unpack_from("<I", data, 14)[0]
    if header_size < 40:
        raise ConversionError("Nem támogatott BMP fejléc.")
    width = struct.unpack_from("<i", data, 18)[0]
    height = struct.unpack_from("<i", data, 22)[0]
    bpp = struct.unpack_from("<H", data, 28)[0]
    compression = struct.unpack_from("<I", data, 30)[0]
    if compression != 0 or bpp not in (24, 32) or width <= 0 or height == 0:
        raise ConversionError("Nem támogatott BMP (tömörítés: %d, bpp: %d)."
                              % (compression, bpp))
    top_down = height < 0
    height = abs(height)
    stride = ((width * bpp + 31) // 32) * 4
    rows = []
    for y in range(height):
        source_y = y if top_down else height - 1 - y
        base = offset + source_y * stride
        row = bytearray(width * 4)
        for x in range(width):
            pos = base + x * (bpp // 8)
            if bpp == 24:
                b, g, r = data[pos], data[pos + 1], data[pos + 2]
                a = 255
            else:
                b, g, r, a = data[pos], data[pos + 1], data[pos + 2], data[pos + 3]
                if a == 0:
                    a = 255
            row[x * 4:x * 4 + 4] = bytes((r, g, b, a))
        rows.append(bytes(row))
    return raster.encode_png(width, height, rows)


def to_png(data, ext):
    # type: (bytes, str) -> bytes
    """Bemeneti képből PNG bájtok. Hiba esetén ConversionError."""
    ext = (ext or "").lower().lstrip(".")
    if ext == "png":
        return data
    if not data:
        raise ConversionError("Üres kép.")
    if ext == "bmp":
        if sys.platform == "win32":
            try:
                return _gdiplus_to_png(data, ext)
            except Exception:
                return _bmp_to_png(data)
        return _bmp_to_png(data)
    if sys.platform == "win32":
        return _gdiplus_to_png(data, ext)
    raise ConversionError(
        "A(z) %s kép konvertálása ezen az operációs rendszeren nem támogatott." % ext)


def supported(ext):
    # type: (str) -> bool
    return (ext or "").lower().lstrip(".") in (
        "png", "gif", "bmp", "jpg", "jpeg", "tif", "tiff", "emf", "wmf")
