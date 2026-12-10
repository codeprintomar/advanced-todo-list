"""The phone key, kept out of the exe and out of every log.

The exe gets copied, uploaded and passed around, so the key to the phone list
is never compiled into it. On Windows it is sealed with DPAPI, which ties the
sealed blob to the signed-in Windows account. If sealing is refused for any
reason the key goes to a file only the owner can read instead, and the page
says which of the two is in use.
"""
import ctypes
import os

from . import config

SEALED_NAME = "phone_key.bin"
PLAIN_NAME = "phone_key.txt"

_crypt32 = None
_kernel32 = None


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.c_void_p)]


def _windows():
    return os.name == "nt"


def _api():
    """The two Win32 calls, with their argument types spelled out.

    Without argtypes a pointer is handed over as a 32-bit int, which truncates
    it on 64-bit Windows and makes LocalFree free the wrong address.
    """
    global _crypt32, _kernel32
    if _crypt32 is None:
        _crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
        _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        for name in ("CryptProtectData", "CryptUnprotectData"):
            entry = getattr(_crypt32, name)
            entry.argtypes = [ctypes.POINTER(_Blob), ctypes.c_wchar_p,
                              ctypes.POINTER(_Blob), ctypes.c_void_p,
                              ctypes.c_void_p, ctypes.c_uint32,
                              ctypes.POINTER(_Blob)]
            entry.restype = ctypes.c_int
        _kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        _kernel32.LocalFree.restype = ctypes.c_void_p
    return _crypt32, _kernel32


def _blob(data):
    """A DATA_BLOB over a buffer that outlives the blob."""
    buffer = ctypes.create_string_buffer(data, len(data))
    return buffer, _Blob(len(data), ctypes.cast(buffer, ctypes.c_void_p))


def _seal(data):
    crypt32, kernel32 = _api()
    _buffer, source = _blob(data)
    sealed = _Blob()
    if not crypt32.CryptProtectData(ctypes.byref(source), None, None, None,
                                    None, 0, ctypes.byref(sealed)):
        raise OSError("CryptProtectData refused the key")
    try:
        return ctypes.string_at(sealed.pbData, sealed.cbData)
    finally:
        kernel32.LocalFree(sealed.pbData)


def _open(data):
    crypt32, kernel32 = _api()
    _buffer, source = _blob(data)
    opened = _Blob()
    if not crypt32.CryptUnprotectData(ctypes.byref(source), None, None, None,
                                      None, 0, ctypes.byref(opened)):
        raise OSError("CryptUnprotectData refused the blob")
    try:
        return ctypes.string_at(opened.pbData, opened.cbData)
    finally:
        kernel32.LocalFree(opened.pbData)


def sealed_path():
    return config.data_file(SEALED_NAME)


def plain_path():
    return config.data_file(PLAIN_NAME)


def storage_kind():
    """How the key is kept here, so the page can say it plainly."""
    if _windows() and os.path.exists(sealed_path()):
        return "sealed"
    return "plain"


def _read_plain():
    try:
        with open(plain_path(), "r", encoding="utf-8") as handle:
            return handle.read().strip()
    except (OSError, UnicodeDecodeError):
        return ""


def load_key():
    if _windows() and os.path.exists(sealed_path()):
        try:
            with open(sealed_path(), "rb") as handle:
                sealed = handle.read()
            return _open(sealed).decode("utf-8").strip()
        except (OSError, AttributeError, ValueError, UnicodeDecodeError):
            pass  # a blob from another Windows account: fall back to the file
    return _read_plain()


def has_key():
    return bool(load_key())


def _write_plain(key):
    with open(plain_path(), "w", encoding="utf-8") as handle:
        handle.write(key)
    try:  # only this account should be able to read it
        os.chmod(plain_path(), 0o600)
    except OSError:
        pass


def save_key(key):
    key = (key or "").strip()
    if not key:
        clear_key()
        return ""
    if _windows():
        try:
            with open(sealed_path(), "wb") as handle:
                handle.write(_seal(key.encode("utf-8")))
            try:
                os.unlink(plain_path())
            except OSError:
                pass
            return sealed_path()
        except (OSError, AttributeError, ValueError):
            pass  # no DPAPI on this machine: the plain file still works
    _write_plain(key)
    return plain_path()


def clear_key():
    for name in (SEALED_NAME, PLAIN_NAME):
        try:
            os.unlink(config.data_file(name))
        except OSError:
            pass
