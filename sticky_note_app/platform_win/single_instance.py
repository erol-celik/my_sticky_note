"""Tek ornek (single instance) kilidi.

Uygulama iki kez acilirsa iki pencere ayni sayfa dosyalarini birbirinin
uzerine yazip veri kaybettirebilir. Bu sinif adli bir Windows mutex'i ile
ikinci acilisi tespit eder; adli bir olay (event) ile de calisan ilk
ornege "kendini goster" sinyali gonderilir.

Ad, veri klasorunun yoluna gore uretilir: farkli veri klasorlerini
kullanan kopyalar (ornegin test klasoru) birbirini engellemez.
"""
import ctypes
import hashlib
import os
from ctypes import wintypes

ERROR_ALREADY_EXISTS = 183
WAIT_OBJECT_0 = 0


def _kernel32():
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = wintypes.HANDLE
    k32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    k32.CreateEventW.restype = wintypes.HANDLE
    k32.CreateEventW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    k32.SetEvent.restype = wintypes.BOOL
    k32.SetEvent.argtypes = [wintypes.HANDLE]
    k32.WaitForSingleObject.restype = wintypes.DWORD
    k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k32.CloseHandle.restype = wintypes.BOOL
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    return k32


class SingleInstance:
    def __init__(self, data_dir):
        digest = hashlib.sha1(os.path.normcase(os.path.abspath(data_dir)).encode("utf-8")).hexdigest()[:16]
        self._k32 = _kernel32()
        self._mutex = self._k32.CreateMutexW(None, False, f"Local\\MyStickyNote_{digest}")
        # GetLastError, CreateMutexW'dan hemen sonra okunmali
        self.already_running = bool(self._mutex) and ctypes.get_last_error() == ERROR_ALREADY_EXISTS
        # Otomatik sifirlanan olay: sinyali ilk bekleyen tuketir
        self._show_event = self._k32.CreateEventW(None, False, False, f"Local\\MyStickyNote_show_{digest}")

    def signal_existing(self):
        """Calisan ilk ornege 'pencereni goster' istegi gonderir."""
        if self._show_event:
            self._k32.SetEvent(self._show_event)

    def consume_show_request(self):
        """Baska bir ornek acilmaya calistiysa True doner (istegi tuketir)."""
        if not self._show_event:
            return False
        return self._k32.WaitForSingleObject(self._show_event, 0) == WAIT_OBJECT_0

    def release(self):
        for attr in ("_show_event", "_mutex"):
            handle = getattr(self, attr, None)
            if handle:
                self._k32.CloseHandle(handle)
                setattr(self, attr, None)
