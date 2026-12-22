"""Genel (global) kisayol, ikinci-acilis istegi ve pencere gorunurlugu.

Kisayol (platform_win.hotkey.GlobalHotkey), tepsi simgesi (TrayMixin) ve
ikinci uygulama ornegi KENDI thread'lerinde calisir; Tkinter ise
thread-guvenli degildir. Hepsi `_ui_queue` kuyruguna bir istek birakir,
istekler Tk ana thread'inde periyodik `after` yoklamasiyla islenir.
"""
import queue

from ..platform_win.hotkey import GlobalHotkey, default_hotkey

POLL_INTERVAL_MS = 100
EXTERNAL_CHECK_EVERY = 20  # yoklama turu: 20 x 100 ms = 2 sn


class HotkeysMixin:
    def setup_hotkeys(self):
        self._ui_queue = queue.SimpleQueue()
        self._hotkey_poll_job = None
        self._poll_ticks = 0
        self.hotkey = GlobalHotkey(lambda: self.post_request("toggle"))
        self.hotkey_label = default_hotkey()[2]
        if self.system_integration:
            self.apply_hotkey(self._hotkey_setting)
        self._poll_requests()

    def post_request(self, name):
        """Herhangi bir thread'den guvenle cagrilabilir."""
        self._ui_queue.put(name)

    def apply_hotkey(self, setting=None):
        """Verilen kisayolu (None = varsayilan Alt+") kaydeder. Basarisizsa (baska bir
        uygulama ayni kombinasyonu tutuyor) False doner ve kullaniciya bildirir."""
        if setting:
            mods, vk, label = setting["mods"], setting["vk"], setting["label"]
        else:
            mods, vk, label = default_hotkey()
        if self.hotkey.register(mods, vk):
            self.hotkey_label = label
            return True
        self.logger.error(f"Genel kisayol ({label}) kaydedilemedi")
        self.show_temp_message(f"Kısayol kullanılamıyor: {label}")
        return False

    def _poll_requests(self):
        try:
            while True:
                request = self._ui_queue.get_nowait()
                self._handle_request(request)
        except queue.Empty:
            pass
        except Exception:
            self.logger.exception("Istek islenirken hata")
        if getattr(self, "_closed", False):
            return  # "Cikis" istegi pencereyi yok etti
        try:
            guard = getattr(self, "instance_guard", None)
            if guard is not None and guard.consume_show_request():
                self.show_window()
        except Exception:
            self.logger.exception("Ikinci acilis istegi islenirken hata")

        self._poll_ticks += 1
        if self._poll_ticks % EXTERNAL_CHECK_EVERY == 0:
            try:
                self.check_external_change()
            except Exception:
                self.logger.exception("Dis degisiklik denetimi basarisiz")
        self._hotkey_poll_job = self.app.after(POLL_INTERVAL_MS, self._poll_requests)

    def _handle_request(self, request):
        if request == "toggle":
            self.toggle_visibility()
        elif request == "show":
            self.show_window()
        elif request == "new":
            self.show_window()
            self.create_new_page()
        elif request == "quit":
            self.quit_app()

    def shutdown_hotkeys(self):
        if getattr(self, "_hotkey_poll_job", None):
            self.app.after_cancel(self._hotkey_poll_job)
            self._hotkey_poll_job = None
        try:
            self.hotkey.unregister()
        except Exception:
            self.logger.exception("Kisayol birakilamadi")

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
        self.check_external_change()
