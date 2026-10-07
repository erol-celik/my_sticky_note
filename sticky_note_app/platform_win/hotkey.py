"""Genel (global) kisayol - Win32 RegisterHotKey ile.

Eski `keyboard` kutuphanesi tum klavyeyi dusuk seviyede dinler (bazi
antivirusler bunu keylogger davranisi sayar) ve kisayolu klavye
duzenine gore metin olarak cozer. RegisterHotKey ise yalnizca istenen tek
tus kombinasyonu icin sistemden bildirim ister; ayri bir thread'de mesaj
dongusu calistirir. Geri cagirma BU thread'de calisir; Tkinter'a asla
dogrudan dokunulmamali (UI tarafi bir kuyruga mesaj birakir).
"""
import ctypes
import threading
from ctypes import wintypes

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
WM_USER = 0x0400
PM_NOREMOVE = 0x0000

VK_OEM_7 = 0xDE  # ABD duzeninde ' / "
_HOTKEY_ID = 1


def _user32():
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.RegisterHotKey.restype = wintypes.BOOL
    u.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    u.UnregisterHotKey.restype = wintypes.BOOL
    u.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    u.GetMessageW.restype = ctypes.c_int
    u.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    u.PeekMessageW.restype = wintypes.BOOL
    u.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
    u.PostThreadMessageW.restype = wintypes.BOOL
    u.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    u.VkKeyScanW.restype = ctypes.c_short
    u.VkKeyScanW.argtypes = [wintypes.WCHAR]
    return u


def default_hotkey():
    """Eski varsayilan olan Alt + '"' kisayolunun GECERLI klavye duzenindeki karsiligi:
    (mods, vk, etiket). Turkce Q'da '"' Shift+2'dir, ABD'de Shift+'; bu yuzden
    VkKeyScan ile cozulur."""
    label = 'Alt+"'
    try:
        scan = _user32().VkKeyScanW('"')
    except Exception:
        scan = -1
    if scan == -1:
        return MOD_ALT | MOD_SHIFT, VK_OEM_7, label
    vk, state = scan & 0xFF, (scan >> 8) & 0xFF
    if state & ~0x01:  # Ctrl/Alt (AltGr) gerektiren duzenlerde guvenli geri donus
        return MOD_ALT | MOD_SHIFT, VK_OEM_7, label
    return MOD_ALT | (MOD_SHIFT if state & 0x01 else 0), vk, label


def format_hotkey(mods, key_name):
    parts = []
    if mods & MOD_CONTROL:
        parts.append("Ctrl")
    if mods & MOD_ALT:
        parts.append("Alt")
    if mods & MOD_SHIFT:
        parts.append("Shift")
    if mods & MOD_WIN:
        parts.append("Win")
    parts.append(key_name)
    return "+".join(parts)


_KEY_NAMES = {
    "quotedbl": '"', "apostrophe": "'", "space": "Space", "comma": ",", "period": ".",
    "slash": "/", "backslash": "\\", "semicolon": ";", "minus": "-", "plus": "+",
    "equal": "=", "grave": "`", "bracketleft": "[", "bracketright": "]",
    "Return": "Enter", "Escape": "Esc", "BackSpace": "Backspace", "Prior": "PageUp",
    "Next": "PageDown", "Delete": "Del", "Insert": "Ins",
}
MODIFIER_KEYSYMS = frozenset({
    "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
    "Win_L", "Win_R", "Super_L", "Super_R", "Caps_Lock", "Num_Lock", "Meta_L", "Meta_R",
})


def describe_key(keysym):
    """Tk keysym'ini kullaniciya gosterilecek tus adina cevirir ('quotedbl' -> '"')."""
    if keysym in _KEY_NAMES:
        return _KEY_NAMES[keysym]
    return keysym.upper() if len(keysym) == 1 else keysym


def is_valid_combo(mods, keysym):
    """Genel kisayol olabilmesi icin: degistirici olmayan bir tus ve en az bir
    Ctrl/Alt/Win (yalnizca Shift ile yazi yazmayi bozar)."""
    return keysym not in MODIFIER_KEYSYMS and bool(mods & (MOD_CONTROL | MOD_ALT | MOD_WIN))


def current_modifiers():
    """O an basili olan Ctrl/Alt/Shift/Win tuslarini MOD_* bayraklari olarak okur."""
    u = ctypes.WinDLL("user32")
    u.GetAsyncKeyState.restype = ctypes.c_short
    u.GetAsyncKeyState.argtypes = [ctypes.c_int]

    def down(vk):
        return bool(u.GetAsyncKeyState(vk) & 0x8000)

    mods = 0
    if down(0x11):
        mods |= MOD_CONTROL
    if down(0x12):
        mods |= MOD_ALT
    if down(0x10):
        mods |= MOD_SHIFT
    if down(0x5B) or down(0x5C):
        mods |= MOD_WIN
    return mods


class GlobalHotkey:
    def __init__(self, on_trigger):
        self._on_trigger = on_trigger
        self._thread = None
        self._thread_id = None
        self._registered = False

    @property
    def registered(self):
        return self._registered

    def register(self, mods, vk):
        """Kisayolu (eskisi varsa onu birakarak) kaydeder. Basarisizsa
        (baska bir uygulama ayni kombinasyonu tutuyor) False doner."""
        self.unregister()
        ready = threading.Event()
        outcome = {}

        def run():
            user32 = _user32()
            self._thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
            msg = wintypes.MSG()
            user32.PeekMessageW(ctypes.byref(msg), None, WM_USER, WM_USER, PM_NOREMOVE)  # mesaj kuyrugunu olustur
            outcome["ok"] = bool(user32.RegisterHotKey(None, _HOTKEY_ID, mods | MOD_NOREPEAT, vk))
            ready.set()
            if not outcome["ok"]:
                return
            try:
                while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                    if msg.message == WM_HOTKEY:
                        try:
                            self._on_trigger()
                        except Exception:
                            pass
            finally:
                user32.UnregisterHotKey(None, _HOTKEY_ID)

        self._thread = threading.Thread(target=run, name="GlobalHotkey", daemon=True)
        self._thread.start()
        ready.wait(2.0)
        self._registered = bool(outcome.get("ok"))
        if not self._registered:
            self._thread = None
        return self._registered

    def unregister(self):
        thread, self._thread = self._thread, None
        self._registered = False
        if thread is not None and thread.is_alive() and self._thread_id:
            _user32().PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
            thread.join(2.0)
