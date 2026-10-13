"""Masaustune "My Sticky Note" kisayolu olusturur/yeniler.

Kullanim:  python tools/make_shortcut.py

Kisayolun ikonu exe'nin icinden DEGIL, bagimsiz kucuk assets/icon.ico
dosyasindan okunur. 30 MB'lik exe'nin icinden ikon cikarmak antivirus
taramasi, exe'nin yeniden derlenmesi ya da oturum acilisindaki erken sorgu
yuzunden aksayabiliyor ve Explorer "bos beyaz kagit" ikonunu onbellege
yazip orada tutabiliyor. Ayri bir .ico dosyasi bu sorunlari yasamaz.
"""
import ctypes
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = os.path.join(ROOT, "dist", "my_sticky_note.exe")
ICON = os.path.join(ROOT, "assets", "icon.ico")
NAME = "My Sticky Note.lnk"

SHCNE_ASSOCCHANGED = 0x08000000
SHCNE_UPDATEITEM = 0x00002000
SHCNF_PATHW = 0x0005
SHCNF_FLUSH = 0x1000


def desktop_dir():
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
        capture_output=True, text=True, check=True,
    )
    return out.stdout.strip()


def create_shortcut(lnk_path):
    ps = (
        "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK_PATH);"
        "$s.TargetPath = $env:LNK_TARGET;"
        "$s.WorkingDirectory = Split-Path $env:LNK_TARGET;"
        "$s.IconLocation = $env:LNK_ICON + ',0';"
        "$s.Description = 'My Sticky Note';"
        "$s.Save()"
    )
    env = dict(os.environ, LNK_PATH=lnk_path, LNK_TARGET=EXE, LNK_ICON=ICON)
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=env, check=True)


def refresh_shell(lnk_path):
    """Explorer'a kisayolun degistigini bildirir (pencerelere dokunmaz)."""
    shell32 = ctypes.WinDLL("shell32")
    shell32.SHChangeNotify.argtypes = [ctypes.c_long, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
    shell32.SHChangeNotify(SHCNE_UPDATEITEM, SHCNF_PATHW | SHCNF_FLUSH, ctypes.c_wchar_p(lnk_path), None)
    shell32.SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_FLUSH, None, None)


def main():
    for path in (EXE, ICON):
        if not os.path.isfile(path):
            sys.exit(f"Bulunamadi: {path}\n(exe icin once: pyinstaller my_sticky_note.spec)")
    lnk = os.path.join(desktop_dir(), NAME)
    create_shortcut(lnk)
    refresh_shell(lnk)
    print("Kisayol hazir:", lnk)


if __name__ == "__main__":
    main()
