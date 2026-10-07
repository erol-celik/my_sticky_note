"""Genel (global) klavye kisayolu ve gorunurluk acma/kapama.

`keyboard` kutuphanesi kisayol geri cagirmalarini KENDI thread'inde calistirir;
Tkinter ise thread-guvenli degildir. Bu yuzden geri cagirma yalnizca bir
kuyruga mesaj birakir, asil islem Tk ana thread'inde periyodik `after`
yoklamasiyla yapilir.
"""
import queue

import keyboard

HOTKEY = 'alt+"'
POLL_INTERVAL_MS = 100


class HotkeysMixin:
    def setup_hotkeys(self):
        self._hotkey_queue = queue.SimpleQueue()
        self._hotkey_poll_job = None
        try:
            keyboard.add_hotkey(HOTKEY, lambda: self._hotkey_queue.put("toggle"))
        except Exception:
            self.logger.exception(f"Genel kisayol ({HOTKEY}) kaydedilemedi")
        self._poll_hotkeys()

    def _poll_hotkeys(self):
        try:
            while True:
                self._hotkey_queue.get_nowait()
                self.toggle_visibility()
        except queue.Empty:
            pass
        except Exception:
            self.logger.exception("Kisayol islenirken hata")
        try:
            guard = getattr(self, "instance_guard", None)
            if guard is not None and guard.consume_show_request():
                self.show_window()
        except Exception:
            self.logger.exception("Ikinci acilis istegi islenirken hata")
        self._hotkey_poll_job = self.app.after(POLL_INTERVAL_MS, self._poll_hotkeys)

    def shutdown_hotkeys(self):
        if getattr(self, "_hotkey_poll_job", None):
            self.app.after_cancel(self._hotkey_poll_job)
            self._hotkey_poll_job = None
        try:
            keyboard.unhook_all()
        except Exception:
            self.logger.exception("Klavye kancalari kaldirilamadi")

    def toggle_visibility(self):
        if self.is_visible:
            self.app.withdraw()
            self.is_visible = False
        else:
            self.show_window()

    def show_window(self):
        """Pencereyi gosterir ve one getirir (zaten gorunuyorsa sadece one getirir)."""
        if not self.is_visible:
            self.app.deiconify()
            self.app.overrideredirect(True)
            self.is_visible = True
        self.app.attributes("-topmost", True)
        self.app.lift()
        self.text_area.focus_force()
