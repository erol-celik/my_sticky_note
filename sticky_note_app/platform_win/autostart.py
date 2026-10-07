"""Windows ile birlikte baslatma (HKCU\\...\\Run). Yonetici izni gerektirmez."""
import sys
import winreg

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "MyStickyNote"


def startup_command():
    """Kayit defterine yazilacak komut. Yalnizca paketlenmis (.exe) surumde
    anlamlidir; kaynak koddan calisirken None doner (ozellik sunulmaz)."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    return None


def is_enabled(name=VALUE_NAME):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, name)
        return True
    except FileNotFoundError:
        return False


def enable(command, name=VALUE_NAME):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, name, 0, winreg.REG_SZ, command)


def disable(name=VALUE_NAME):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, name)
    except FileNotFoundError:
        pass
