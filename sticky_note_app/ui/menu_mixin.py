"""Sag ustteki ☰ menusu ve menudeki ozelliklerin akislari: eski surumleri /
silinen notlari geri getirme, tum notlarda arama, disa/ice aktarma, siralama,
kisayol degistirme, Windows ile baslatma, hakkinda.
"""
import os
import tkinter as tk
from tkinter import Menu, filedialog, messagebox

from .. import __version__
from ..platform_win import autostart
from ..storage import transfer
from ..storage.backups import list_backups, read_backup, restore_from_backup
from ..storage.page_delete import list_archived_pages, read_archived_page, restore_archived_page
from ..storage.pages import has_pages, validate_new_page_name
from ..storage.pages import SORT_ALPHA, SORT_RECENT
from .dialogs import GlobalSearchDialog, HotkeyDialog, ListDialog


class MenuMixin:
    def setup_menu_button(self):
        self.menu_button = tk.Label(
            self.title_bar, text="☰", bg=self.RENK_UST, fg="#93C5FD",
            font=("Segoe UI", 12, "bold"), cursor="hand2", padx=8,
        )
        self.menu_button.pack(side="right", fill="y")
        self.menu_button.bind("<Button-1>", self.show_main_menu)
        self.menu_button.bind("<Enter>", lambda e: self.menu_button.config(fg="#FFFFFF"))
        self.menu_button.bind("<Leave>", lambda e: self.menu_button.config(fg="#93C5FD"))

    def _dialog_kwargs(self):
        return {"colors": (self.RENK_UST, self.RENK_ALT, self.YAZI_RENGI),
                "icon": getattr(self, "_icon_photo", None)}

    def show_main_menu(self, event=None):
        menu = Menu(self.app, tearoff=0)
        menu.add_command(label="Yeni not", accelerator="Ctrl+N", command=self.create_new_page)
        menu.add_command(label="Notu yeniden adlandır", command=self.begin_rename)
        menu.add_command(label="Notu sil", command=self.delete_current_page)
        menu.add_separator()
        menu.add_command(label="Tüm notlarda ara…", accelerator="Ctrl+Shift+F", command=self.open_global_search)
        menu.add_command(label="Bu notun eski sürümleri…", command=self.open_backup_restore)
        menu.add_command(label="Silinen notları geri getir…", command=self.open_archive_restore)
        menu.add_separator()
        menu.add_command(label="Notu klasör olarak dışa aktar…", command=self.export_current_page)
        menu.add_command(label="Klasörden not içe aktar…", command=self.import_page_from_folder)
        menu.add_command(label="Kullanılmayan görselleri temizle", command=self.clean_unused_images)
        menu.add_separator()

        sort_menu = Menu(menu, tearoff=0)
        self._sort_var = tk.StringVar(value=self.sort_mode)
        sort_menu.add_radiobutton(label="Son değiştirilen üstte", value=SORT_RECENT,
                                  variable=self._sort_var, command=lambda: self.set_sort_mode(SORT_RECENT))
        sort_menu.add_radiobutton(label="Alfabetik", value=SORT_ALPHA,
                                  variable=self._sort_var, command=lambda: self.set_sort_mode(SORT_ALPHA))
        menu.add_cascade(label="Not sıralaması", menu=sort_menu)

        menu.add_command(label=f"Kısayol: {self.hotkey_label}  (değiştir…)", command=self.change_hotkey)
        if autostart.startup_command():
            self._autostart_var = tk.BooleanVar(value=autostart.is_enabled())
            menu.add_checkbutton(label="Windows ile başlat", variable=self._autostart_var,
                                 command=self.toggle_autostart)
        menu.add_separator()
        menu.add_command(label=f"Hakkında (v{__version__})", command=self.show_about)
        menu.add_command(label="Çıkış", command=self.quit_app)

        x = event.x_root if event is not None else self.app.winfo_rootx() + 20
        y = event.y_root if event is not None else self.app.winfo_rooty() + 30
        try:
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()
        return "break"

    # ------------------------------------------------------------------
    def begin_rename(self):
        self.page_combo.focus_set()
        self.page_combo.select_range(0, "end")
        self.show_temp_message("Yeni adı yazıp Enter'a basın")

    def set_sort_mode(self, mode):
        self.sort_mode = mode
        self.refresh_page_list()
        self.save_current_settings()

    # ------------------------------------------------------------------
    # Eski surumler / silinen notlar
    # ------------------------------------------------------------------
    def _reload_after_disk_change(self):
        if self._save_job:
            self.app.after_cancel(self._save_job)
            self._save_job = None
        self.load_notes()
        self.text_area.focus_set()

    def open_backup_restore(self):
        self.save_notes()
        backups = list_backups(self.DATA_DIR, self.current_page)
        if not backups:
            self.show_temp_message("Bu notun eski sürümü yok")
            return
        items = [(f"{b.label}  ·  {b.size} bayt", read_backup(b.path)) for b in backups]
        choice = ListDialog(
            self.app, "Eski Sürümler",
            f"'{self.current_page}' için bir sürüm seçin.\nGeri yüklemeden önceki hali de yedeklenir.",
            items, confirm_text="Geri Yükle", **self._dialog_kwargs(),
        ).show()
        if choice is None:
            return
        try:
            restore_from_backup(self.DATA_DIR, self.current_page, backups[choice].path)
        except Exception:
            self.logger.exception("Yedekten geri yukleme basarisiz")
            self.show_temp_message("Geri yükleme başarısız")
            return
        self._reload_after_disk_change()
        self.show_temp_message("Eski sürüm geri yüklendi")

    def open_archive_restore(self):
        archived = list_archived_pages(self.DATA_DIR)
        if not archived:
            self.show_temp_message("Silinmiş not yok")
            return
        items = [(f"{a.name}  ·  silindi: {a.label}", read_archived_page(a)) for a in archived]
        choice = ListDialog(
            self.app, "Silinen Notlar", "Geri getirmek istediğiniz notu seçin.",
            items, confirm_text="Geri Getir", **self._dialog_kwargs(),
        ).show()
        if choice is None:
            return
        entry = archived[choice]
        existing = self.get_pages() if has_pages(self.DATA_DIR) else []
        target, error = validate_new_page_name(entry.name, existing)
        if error:
            target = self.ask_page_name(
                title="Geri Getir", prompt=f"'{entry.name}' adı kullanılamıyor, yeni bir ad verin:",
                confirm_text="Geri Getir", initial=entry.name,
            )
            if target is None:
                return
        try:
            restore_archived_page(self.DATA_DIR, entry, target)
        except Exception:
            self.logger.exception(f"Silinen not geri getirilemedi: {entry.name}")
            self.show_temp_message("Geri getirme başarısız")
            return
        self.switch_to_page(target)
        self.show_temp_message("Not geri getirildi")

    # ------------------------------------------------------------------
    # Tum notlarda arama
    # ------------------------------------------------------------------
    def open_global_search(self, event=None):
        self.save_notes()
        picked = GlobalSearchDialog(self.app, self.DATA_DIR, **self._dialog_kwargs()).show()
        if picked is None:
            return "break"
        hit, query = picked
        if hit.page != self.current_page:
            self.switch_to_page(hit.page)
        self.search_for(query, hit.line_no)
        return "break"

    # ------------------------------------------------------------------
    # Disa / ice aktarma (klasor olarak; zip/bulut yok)
    # ------------------------------------------------------------------
    def export_current_page(self):
        self.save_notes()
        dest_root = filedialog.askdirectory(title="Notun aktarılacağı klasörü seçin", parent=self.app)
        if not dest_root:
            return
        try:
            folder, missing = transfer.export_page(self.DATA_DIR, self.IMG_DIR, self.current_page, dest_root)
        except Exception:
            self.logger.exception(f"Not disa aktarilamadi: {self.current_page}")
            self.show_temp_message("Dışa aktarma başarısız")
            return
        text = f"Not, görselleriyle birlikte şu klasöre aktarıldı:\n{folder}"
        if missing:
            text += f"\n\nUyarı: {len(missing)} görsel dosyası bulunamadığı için eklenemedi."
        messagebox.showinfo("Dışa Aktarıldı", text, parent=self.app)

    def import_page_from_folder(self):
        folder = filedialog.askdirectory(title="İçe aktarılacak not klasörünü seçin", parent=self.app)
        if not folder:
            return
        txt = transfer.find_exported_note(folder)
        if txt is None:
            messagebox.showerror("İçe Aktarılamadı",
                                 "Seçilen klasörde bir not (.txt) bulunamadı.", parent=self.app)
            return
        stem = os.path.splitext(os.path.basename(txt))[0]
        existing = self.get_pages() if has_pages(self.DATA_DIR) else []
        name, error = validate_new_page_name(stem, existing)
        if error:
            name = self.ask_page_name(
                title="İçe Aktar", prompt=f"'{stem}' için kullanılacak notun adı:",
                confirm_text="İçe Aktar", initial=stem,
            )
            if name is None:
                return
        self.save_notes()
        try:
            _dest, missing = transfer.import_page(folder, self.DATA_DIR, self.IMG_DIR, name)
        except Exception:
            self.logger.exception(f"Not ice aktarilamadi: {folder}")
            self.show_temp_message("İçe aktarma başarısız")
            return
        self.switch_to_page(name)
        if missing:
            messagebox.showwarning(
                "Eksik Görseller",
                f"{len(missing)} görsel klasörde bulunamadı; notta etiket olarak görünecekler.",
                parent=self.app)
        else:
            self.show_temp_message("Not içe aktarıldı")

    # ------------------------------------------------------------------
    # Kisayol / baslangic / hakkinda
    # ------------------------------------------------------------------
    def change_hotkey(self):
        # Yeni kisayol secilirken eskisi tetiklenip pencereyi gizlemesin
        previous = self._hotkey_setting
        self.hotkey.unregister()
        result = HotkeyDialog(self.app, self.hotkey_label, **self._dialog_kwargs()).show()
        if result is None:
            self.apply_hotkey(previous)
            return
        new_setting = None if result == "default" else result
        if self.apply_hotkey(new_setting):
            self._hotkey_setting = new_setting
            self.save_current_settings()
            self.show_temp_message(f"Kısayol: {self.hotkey_label}")
        else:
            self.apply_hotkey(previous)  # kullanilamayan kombinasyon: eskisine don

    def toggle_autostart(self):
        try:
            if self._autostart_var.get():
                autostart.enable(autostart.startup_command())
                self.show_temp_message("Windows ile başlayacak")
            else:
                autostart.disable()
                self.show_temp_message("Otomatik başlatma kapatıldı")
        except Exception:
            self.logger.exception("Otomatik baslatma ayari degistirilemedi")
            self.show_temp_message("Ayar değiştirilemedi")

    def show_about(self):
        messagebox.showinfo(
            "My Sticky Note",
            f"Sürüm {__version__}\n\nKısayol: {self.hotkey_label}\nVeri klasörü:\n{self.DATA_DIR}",
            parent=self.app,
        )
