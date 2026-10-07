"""Windows'a ozgu pano (clipboard) islemleri.

ctypes.windll kullanan tum kod bilerek burada, tek bir dosyada izole.

Onemli: Win32 fonksiyonlarinin restype/argtypes degerleri acikca
tanimlanmali. Varsayilan olarak ctypes donus degerini 32 bit `int` kabul
eder; 64 bit Windows'ta GlobalAlloc/GlobalLock'un dondurdugu isaretciler
kirpilir ve memmove erisim ihlaliyle sureci cokertebilir.
"""
import ctypes
import io
import time
from ctypes import wintypes

from PIL import Image

GMEM_MOVEABLE = 0x0002
CF_DIB = 8
OPEN_CLIPBOARD_RETRIES = 10
OPEN_CLIPBOARD_DELAY = 0.05  # saniye; pano baska bir uygulama tarafindan tutuluyor olabilir


def _bind_win32():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalLock.restype = wintypes.LPVOID
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.restype = wintypes.HGLOBAL
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]

    user32.OpenClipboard.restype = wintypes.BOOL
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.argtypes = []
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.CloseClipboard.restype = wintypes.BOOL
    user32.CloseClipboard.argtypes = []
    return user32, kernel32


def _image_to_dib(img_path):
    """Gorseli BMP'ye cevirip 14 baytlik dosya basligini atar (CF_DIB bunu istemez)."""
    with Image.open(img_path) as opened:
        img = opened.convert("RGB")
    output = io.BytesIO()
    img.save(output, "BMP")
    return output.getvalue()[14:]


def copy_image_to_windows_clipboard(img_path):
    """Verilen gorsel dosyasini Windows panosuna DIB olarak yazar. Hata
    durumunda exception firlatir; cagiran taraf (ImageMixin) yakalayip
    loglar ve kullaniciya mesaj gosterir."""
    data = _image_to_dib(img_path)
    user32, kernel32 = _bind_win32()

    handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            ctypes.memmove(pointer, data, len(data))
        finally:
            kernel32.GlobalUnlock(handle)

        for _ in range(OPEN_CLIPBOARD_RETRIES):
            if user32.OpenClipboard(None):
                break
            time.sleep(OPEN_CLIPBOARD_DELAY)
        else:
            raise ctypes.WinError(ctypes.get_last_error())

        try:
            user32.EmptyClipboard()
            if not user32.SetClipboardData(CF_DIB, handle):
                raise ctypes.WinError(ctypes.get_last_error())
            handle = None  # basarili: bellegin sahibi artik panodur, serbest birakilmaz
        finally:
            user32.CloseClipboard()
    finally:
        if handle:
            kernel32.GlobalFree(handle)
