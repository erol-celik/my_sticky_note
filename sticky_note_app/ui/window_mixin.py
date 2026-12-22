"""Pencere govdesi: baslik cubugu, kapatma dugmesi, surukleme, yeniden
boyutlandirma. Sayfa secici (combobox) ve metin alani kurulumu kendi
mixin'lerine devredildi (setup_page_selector / setup_text_area), ama
cagirilma sirasi orijinal setup_gui() ile BIREBIR AYNI korundu.
"""
import os
import tkinter as tk

from PIL import Image, ImageTk

from ..config import resource_path
from ..platform_win.screen import virtual_screen
from ..storage.settings import DEFAULT_SETTINGS, clamp_geometry, save_settings


LOGO_SIZE = 22


class WindowMixin:
    def setup_gui(self):
        self.app = tk.Tk()
        self.app.title("My Sticky Note")

        self.app.overrideredirect(True)
        self.app.attributes("-topmost", True)
        self.app.attributes("-alpha", 0.95)
        # Kaydedilmis konum/boyut geri yuklenir; monitor degisikligi vb. ile
        # ekran disinda kalmissa gorunur bolgeye cekilir.
        vx, vy, vw, vh = virtual_screen(self.app.winfo_screenwidth(), self.app.winfo_screenheight())
        self.app.geometry(clamp_geometry(
            getattr(self, "_initial_geometry", DEFAULT_SETTINGS["geometry"]), vw, vh, vx, vy))
        self.app.configure(bg=self.RENK_ALT)

        # Baslik Cubugu
        self.title_bar = tk.Frame(self.app, bg=self.RENK_UST, relief="flat", bd=0, height=32)
        self.title_bar.pack(fill="x", side="top")
        self.title_bar.bind("<Button-1>", self.start_drag)
        self.title_bar.bind("<B1-Motion>", self.do_drag)

        # Kapatma Butonu
        self.close_button = tk.Label(
            self.title_bar,
            text="✕",
            bg=self.RENK_UST,
            fg="#FFFFFF",
            font=("Segoe UI", 11, "bold"),
            cursor="hand2",
            padx=10
        )
        self.close_button.pack(side="right", fill="y")
        self.close_button.bind("<Button-1>", self.close_app)
        self.close_button.bind("<Enter>", lambda e: self.close_button.config(bg="#EF4444", fg="#FFFFFF"))
        self.close_button.bind("<Leave>", lambda e: self.close_button.config(bg=self.RENK_UST, fg="#FFFFFF"))

        self.setup_menu_button()     # MenuMixin (sag ustteki ☰ menusu)

        # Bilgi Mesaji
        self.save_label = tk.Label(
            self.title_bar,
            text="",
            bg=self.RENK_UST,
            fg="#10B981",
            font=("Segoe UI", 9, "bold")
        )
        self.save_label.pack(side="right", padx=8)

        self.setup_logo()
        self.setup_page_selector()   # PageMixin (combobox + '+' dugmesi)
        self.setup_text_area()       # TextEditorMixin (metin alani + kisayollar)
        self.setup_search_bar()      # SearchMixin (Ctrl+F, henuz gorunmez)

        # Boyutlandirma Tutamaci
        self.resize_grip = tk.Label(
            self.app,
            text="◢",
            bg=self.RENK_ALT,
            fg="#94A3B8",
            font=("Segoe UI", 12),
            cursor="bottom_right_corner",
        )
        self.resize_grip.place(relx=1.0, rely=1.0, anchor="se")
        self.resize_grip.bind("<Button-1>", self.start_resize)
        self.resize_grip.bind("<B1-Motion>", self.do_resize)

    def setup_logo(self):
        """Pencere ikonu ve baslik cubugunun solundaki kucuk logo. Ikon dosyasi
        yoksa/acilamazsa uygulama logosuz acilmaya devam eder."""
        try:
            with Image.open(resource_path(os.path.join("assets", "icon.png"))) as icon:
                icon = icon.convert("RGBA")
            self._icon_photo = ImageTk.PhotoImage(icon, master=self.app)
            self.app.iconphoto(True, self._icon_photo)

            small = icon.resize((LOGO_SIZE, LOGO_SIZE), Image.Resampling.LANCZOS)
            self._logo_photo = ImageTk.PhotoImage(small, master=self.app)
            logo = tk.Label(self.title_bar, image=self._logo_photo, bg=self.RENK_UST, bd=0)
            logo.pack(side="left", padx=(8, 0))
            logo.bind("<Button-1>", self.start_drag)
            logo.bind("<B1-Motion>", self.do_drag)
        except Exception:
            self.logger.exception("Logo yuklenemedi")

    def start_drag(self, event):
        self.app.x = event.x
        self.app.y = event.y

    def do_drag(self, event):
        deltax = event.x - self.app.x
        deltay = event.y - self.app.y
        x = self.app.winfo_x() + deltax
        y = self.app.winfo_y() + deltay
        self.app.geometry(f"+{x}+{y}")

    def start_resize(self, event):
        self.app.start_x = event.x_root
        self.app.start_y = event.y_root
        self.app.start_w = self.app.winfo_width()
        self.app.start_h = self.app.winfo_height()

    def do_resize(self, event):
        new_w = max(350, self.app.start_w + (event.x_root - self.app.start_x))
        new_h = max(250, self.app.start_h + (event.y_root - self.app.start_y))
        self.app.geometry(f"{new_w}x{new_h}")

    def save_current_settings(self):
        try:
            save_settings(self.DATA_DIR, {
                "geometry": self.app.geometry(),
                "zoom_level": self.zoom_level,
                "last_page": self.current_page,
                "sort": self.sort_mode,
                "hotkey": self._hotkey_setting,
            })
        except Exception:
            self.logger.exception("Ayarlar kaydedilemedi")

    def close_app(self, event=None):
        """X dugmesi: tepsi simgesi varsa pencere tepsiye gizlenir (uygulama arka
        planda calismaya devam eder), yoksa uygulama kapanir."""
        if getattr(self, "tray", None) is not None:
            self.save_notes()
            self.save_current_settings()
            self.hide_to_tray()
            return
        self.quit_app()

    def quit_app(self, event=None):
        for job_attr in ("_save_job", "_message_job"):
            job = getattr(self, job_attr, None)
            if job:
                self.app.after_cancel(job)
                setattr(self, job_attr, None)
        self.shutdown_hotkeys()
        self.shutdown_tray()
        self.save_notes()
        self.save_current_settings()
        self._closed = True
        self.app.destroy()
