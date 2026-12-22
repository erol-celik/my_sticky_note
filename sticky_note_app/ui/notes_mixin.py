"""Sayfa yukleme/kaydetme, dis degisiklik algilama ve gecici bilgi mesaji.

Ayristirma/serilestirme storage/note_format.py'deki saf fonksiyonlari kullanir;
kaydetme storage/atomic_io.py uzerinden atomik yapilir (self._atomic_write).

Disk durumu takibi: yuklenen/yazilan son icerik (_disk_raw) ve dosyanin
degisiklik zamani (_disk_mtime) hatirlanir. Boylece
  - icerik degismediyse diske hic yazilmaz (gereksiz yedek/mtime degisimi yok),
  - not baska bir programda duzenlenmisse bu fark edilir ve sessizce
    uzerine yazilmaz.
"""
import os
from tkinter import messagebox

from ..storage.note_format import parse_segments, serialize_dump
from ..storage.backups import maybe_snapshot, snapshot_text


class NotesMixin:
    def _page_path(self, page=None):
        return os.path.join(self.DATA_DIR, f"{page or self.current_page}.txt")

    def _serialize_widget(self):
        # end-1c ile kalici bosluk birikmesi engellenir
        return serialize_dump(self.text_area.dump("1.0", "end-1c"), self.image_info)

    def _remember_disk_state(self, page, raw):
        self._disk_page = page
        self._disk_raw = raw
        try:
            self._disk_mtime = os.path.getmtime(self._page_path(page))
        except OSError:
            self._disk_mtime = None

    def load_notes(self):
        self._unreadable_page = None
        self.text_area.config(state="normal")
        self.text_area.delete("1.0", "end")
        self.global_images.clear()
        self.image_info.clear()
        # Sayfa gecisinde ham gorsel onbellegi de temizlenir; aksi halde
        # uzun oturumlarda tum sayfalarin gorselleri bellekte birikirdi.
        # Gerekirse diskten (IMG_DIR) tekrar yuklenir, veri kaybi olmaz.
        self.image_cache.clear()

        file_path = self._page_path()
        if not os.path.exists(file_path):
            self._remember_disk_state(self.current_page, "")
            return

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                content = file.read()
        except Exception:
            self.logger.exception(f"Sayfa okunamadi: {self.current_page}")
            self.show_temp_message("Sayfa okunamadı!")
            # Dosya diskte oldugu gibi kalsin: bos ekran uzerine kaydedilmez, yazi da
            # yazilamaz (yazilan metin kaydedilemeyip kaybolurdu).
            self._unreadable_page = self.current_page
            self.text_area.edit_modified(False)
            self.text_area.config(state="disabled")
            return

        for segment in parse_segments(content):
            if segment[0] == "image":
                _, filename, scale = segment
                img_path = os.path.join(self.IMG_DIR, filename)
                if os.path.exists(img_path) and self._insert_image(img_path, filename, scale, at_index="end-1c"):
                    continue
                # Gorsel dosyasi eksik/acilamiyorsa etiket duz metin olarak
                # korunur; boylece sayfa kaydedilince [RESIM:...] referansi
                # sessizce silinmez (dosya geri gelirse tekrar gorunur).
                self.text_area.insert("end-1c", f"[RESIM:{filename}|{scale}]")
            else:
                _, part = segment
                self.text_area.insert("end-1c", part)

        self.highlight_links()
        self.text_area.edit_reset()
        self.text_area.edit_modified(False)
        self._remember_disk_state(self.current_page, content)

    def show_temp_message(self, text):
        # Onceki mesajin zamanlayicisi iptal edilir; yoksa eski zamanlayici
        # yeni mesaji erken siler.
        if getattr(self, "_message_job", None):
            self.app.after_cancel(self._message_job)
        self.save_label.config(text=text)
        self._message_job = self.app.after(1500, self._clear_temp_message)

    def _clear_temp_message(self):
        self._message_job = None
        self.save_label.config(text="")

    def save_notes_with_message(self, event=None):
        self.save_notes()
        self.highlight_links()
        self.show_temp_message("Kaydedildi")

    def save_notes(self, target_page=None):
        page_to_save = target_page if target_page else self.current_page
        if page_to_save == getattr(self, "_unreadable_page", None) or getattr(self, "_conflict_open", False):
            return
        file_path = self._page_path(page_to_save)
        content = self._serialize_widget()

        # Icerik diskteki son bilinen halle aynıysa yazmaya gerek yok.
        if (getattr(self, "_disk_page", None) == page_to_save
                and content == self._disk_raw and os.path.exists(file_path)):
            return

        self._keep_external_version(page_to_save, file_path)

        # Yeterince zaman gectiyse (varsayilan 5 dk), uzerine yazmadan ONCE
        # mevcut halini "_backups/" altina yedekler. Bu adim basarisiz olsa
        # bile asil kaydetme islemi asla etkilenmez (ayri try/except).
        try:
            maybe_snapshot(self.DATA_DIR, page_to_save, file_path, self._last_backup_times)
        except Exception:
            self.logger.exception(f"Otomatik surum yedegi alinamadi: {page_to_save}")

        try:
            self._atomic_write(file_path, content)
        except Exception:
            self.logger.exception(f"Sayfa kaydedilemedi: {page_to_save}")
            self.show_temp_message("Kaydetme hatası!")
            return
        if page_to_save == self.current_page:
            self._remember_disk_state(page_to_save, content)

    def _keep_external_version(self, page, file_path):
        """Not, son okumadan sonra baska bir programda degistiyse uzerine yazmadan once
        o surumu yedekler (2 saniyelik denetim henuz calismamis olabilir)."""
        if getattr(self, "_disk_page", None) != page:
            return
        try:
            if os.path.getmtime(file_path) == self._disk_mtime:
                return
            with open(file_path, "r", encoding="utf-8") as f:
                disk = f.read()
            if disk != self._disk_raw:
                snapshot_text(self.DATA_DIR, page, disk)
        except FileNotFoundError:
            pass
        except Exception:
            self.logger.exception(f"Dis surum yedeklenemedi: {page}")

    def auto_save_and_highlight(self):
        self._save_job = None
        self.save_notes()
        self.highlight_links()
        self.refresh_search()

    # ------------------------------------------------------------------
    # Dis degisiklik algilama
    # ------------------------------------------------------------------
    def check_external_change(self):
        """Gorunen not diskte baska bir programca degistirildiyse bunu fark eder.
        Yerelde kaydedilmemis degisiklik yoksa diskteki surum sessizce yuklenir;
        varsa kullaniciya sorulur ve kaybedilecek taraf yedek olarak saklanir."""
        if getattr(self, "_disk_page", None) != self.current_page:
            return
        path = self._page_path()
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            return  # dosya disaridan silindi: bir sonraki kayit yeniden olusturur
        if mtime == self._disk_mtime:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                disk = f.read()
        except Exception:
            self.logger.exception(f"Dis degisiklik okunamadi: {self.current_page}")
            return
        self._disk_mtime = mtime
        if disk == self._disk_raw:
            return  # sadece zaman damgasi degismis, icerik ayni

        local = self._serialize_widget()
        if local == self._disk_raw:
            # Yerelde bekleyen degisiklik yok: diskteki yeni surumu yukle
            self.load_notes()
            self.show_temp_message("Not dışarıdan değişmişti, yenilendi")
            return

        # Pencere acikken Tk dongusu calisir; bekleyen otomatik kayit diskteki surumu ezmesin.
        self._conflict_open = True
        try:
            use_disk = messagebox.askyesno(
                "Not Başka Yerde Değişti",
                f"'{self.current_page}' notu başka bir programda değiştirilmiş, "
                "sizde de kaydedilmemiş değişiklikler var.\n\n"
                "Evet: diskteki sürüm yüklensin (sizinkiler yedeklenir)\n"
                "Hayır: sizinki kalsın (diskteki sürüm yedeklenir)",
                parent=self.app,
            )
        finally:
            self._conflict_open = False
        try:
            if use_disk:
                snapshot_text(self.DATA_DIR, self.current_page, local)
                self.load_notes()
            else:
                snapshot_text(self.DATA_DIR, self.current_page, disk)
                self._disk_raw = disk  # sonraki kayit sizinkini yazabilsin
                self.schedule_save(100)
        except Exception:
            self.logger.exception("Cakisma cozumlenirken hata")
