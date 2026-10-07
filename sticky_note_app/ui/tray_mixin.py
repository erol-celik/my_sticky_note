"""Sistem tepsisi simgesi (pystray).

Tepsi simgesi, Alt+" ile ya da X ile gizlenen pencereyi geri bulmanin
tek garantili yoludur (pencere gorev cubugunda gorunmez). Tepsi menusu
geri cagirmalari pystray'in thread'inde calisir; bu yuzden yalnizca
kuyruga istek birakirlar.
"""
import os

from PIL import Image

from ..config import resource_path


class TrayMixin:
    def setup_tray(self):
        self.tray = None
        self._tray_notified = False
        if not self.system_integration:
            return
        try:
            import pystray

            with Image.open(resource_path(os.path.join("assets", "icon.png"))) as icon:
                image = icon.convert("RGBA")
            menu = pystray.Menu(
                pystray.MenuItem("Göster / Gizle", lambda icon, item: self.post_request("toggle"), default=True),
                pystray.MenuItem("Yeni not", lambda icon, item: self.post_request("new")),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Çıkış", lambda icon, item: self.post_request("quit")),
            )
            self.tray = pystray.Icon("MyStickyNote", image, "My Sticky Note", menu)
            self.tray.run_detached()
        except Exception:
            self.logger.exception("Sistem tepsisi simgesi olusturulamadi")
            self.tray = None

    def hide_to_tray(self):
        """X'e basilinca pencere kapanmaz, tepsiye gizlenir (notlar kaydedilmis olur)."""
        self.app.withdraw()
        self.is_visible = False
        if not self._tray_notified and self.tray is not None:
            self._tray_notified = True
            try:
                self.tray.notify(f"Tepside çalışmaya devam ediyor. Açmak için {self.hotkey_label}.",
                                 "My Sticky Note")
            except Exception:
                pass  # bildirim desteklenmiyorsa sorun degil

    def shutdown_tray(self):
        if getattr(self, "tray", None) is not None:
            try:
                self.tray.stop()
            except Exception:
                self.logger.exception("Tepsi simgesi kapatilamadi")
            self.tray = None
