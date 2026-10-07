"""Giris noktasi.

my_sticky_note.spec (PyInstaller) bu dosyayi referans aliyor, bu yuzden
dosya adi/konumu KORUNDU. Gercek uygulama kodu sticky_note_app/ paketi
altinda, ozellige gore modullere ayrilmis halde duruyor (bkz.
sticky_note_app/app.py ve altindaki storage/ , ui/ , platform_win/).
"""
import os
import sys

from sticky_note_app.app import StickyNoteApp
from sticky_note_app.platform_win.single_instance import SingleInstance


def _resolve_base_dir():
    # PyInstaller ile paketlenmisse .exe'nin bulundugu klasor, degilse bu
    # script'in bulundugu klasor baz alinir. my_sticky_data/ klasoru boylece
    # her zaman uygulamanin yaninda kalir.
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def main():
    base_dir = _resolve_base_dir()
    guard = SingleInstance(os.path.join(base_dir, "my_sticky_data"))
    if guard.already_running:
        # Zaten calisan bir pencere var: ona "kendini goster" deyip cik.
        # Iki ornek ayni dosyalari ezerek veri kaybettirebilir.
        guard.signal_existing()
        return
    try:
        StickyNoteApp(base_dir=base_dir, instance_guard=guard, system_integration=True).run()
    finally:
        guard.release()


if __name__ == "__main__":
    main()
