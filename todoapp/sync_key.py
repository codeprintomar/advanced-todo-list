"""The phone key, kept out of the exe and out of every log.

The exe gets copied, uploaded and passed around, so the key to the phone list
is never compiled into it. On Windows it is sealed with DPAPI, which ties the
sealed blob to the signed-in Windows account; anywhere else it falls back to a
file only the owner can read, and the page says which of the two is in use.
"""
import ctypes
import os

from . import config

SEALED_NAME = "phone_key.bin"
PLAIN_NAME = "phone_key.txt"


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.c_void_p)]


def _windows():
    return os.name == "nt"


def _blob(data):
    """A DATA_BLOB over a buffer that stays alive as long as the blob does."""
    buffer = ctypes.create_string_buffer(data, len(data))
    return buffer, _Blob(len(data), ctypes.cast(buffer, ctypes.c_void_p))


def _protect(data):
    _buffer, source = _blob(data)
    sealed = _Blob()
    ok = ctypes.windll.crypt32.CryptProtectData(
        ctypes.byref(source), None, None, None, None, 0, ctypes.byref(sealed))
    if not ok:
        raise OSError("CryptProtectData refused the key")
    try:
        return ctypes.string_at(sealed.pbData, sealed.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(sealed.pbData)


def _unprotect(data):
    _buffer, source = _blob(data)
    opened = _Blob()
    ok = ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(source), None, None, None, None, 0, ctypes.byref(opened))
    if not ok:
        raise OSError("CryptUnprotectData refused the blob")
    try:
        return ctypes.string_at(opened.pbData, opened.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(opened.pbData)


def path():
    return config.data_file(SEALED_NAME if _windows() else PLAIN_NAME)


def storage_kind():
    """How the key is kept on this machine, so the page can say it plainly."""
    return "sealed" if _windows() else "plain"


def load_key():
    where = path()
    if not os.path.exists(where):
        return ""
    try:
        if _windows():
            with open(where, "rb") as handle:
                return _unprotect(handle.read()).decode("utf-8").strip()
        with open(where, "r", encoding="utf-8") as handle:
            return handle.read().strip()
    except (OSError, UnicodeDecodeError, ValueError):
        return ""


def has_key():
    return bool(load_key())


def save_key(key):
    key = (key or "").strip()
    if not key:
        clear_key()
        return ""
    where = path()
    if _windows():
        with open(where, "wb") as handle:
            handle.write(_protect(key.encode("utf-8")))
        return where
    with open(where, "w", encoding="utf-8") as handle:
        handle.write(key)
    try:  # only this account should be able to read it
        os.chmod(where, 0o600)
    except OSError:
        pass
    return where


def clear_key():
    for name in (SEALED_NAME, PLAIN_NAME):
        try:
            os.unlink(config.data_file(name))
        except OSError:
            pass
