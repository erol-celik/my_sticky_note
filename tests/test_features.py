import os
import time

import pytest
from PIL import Image

from sticky_note_app.storage.backups import list_backups, snapshot_now
from sticky_note_app.storage.search import SearchHit
from sticky_note_app.ui import menu_mixin, notes_mixin


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def _bump_mtime(path):
    st = os.stat(path)
    os.utime(path, (st.st_atime, st.st_mtime + 5))


def _page(app, name=None):
    return os.path.join(app.DATA_DIR, f"{name or app.current_page}.txt")


# ---- gereksiz yazma yok ----------------------------------------------------
def test_unchanged_note_is_not_rewritten(app):
    app.text_area.insert("1.0", "sabit")
    app.save_notes()
    before = os.stat(_page(app)).st_mtime_ns
    time.sleep(0.05)
    app.save_notes()
    app.save_notes()
    assert os.stat(_page(app)).st_mtime_ns == before


def test_changed_note_is_written(app):
    app.text_area.insert("1.0", "bir")
    app.save_notes()
    app.text_area.insert("end-1c", " iki")
    app.save_notes()
    assert _read(_page(app)) == "bir iki"


def test_visiting_notes_does_not_touch_their_mtime(app, name_answers):
    name_answers.append("Ikinci")
    app.text_area.insert("1.0", "x")
    app.create_new_page()
    app.save_notes()
    t1 = os.stat(_page(app, "Sayfa 1")).st_mtime_ns
    app.switch_to_page("Sayfa 1")
    app.switch_to_page("Ikinci")
    app.switch_to_page("Sayfa 1")
    assert os.stat(_page(app, "Sayfa 1")).st_mtime_ns == t1


# ---- dis degisiklik --------------------------------------------------------
def test_external_edit_is_loaded_when_no_local_changes(app):
    app.text_area.insert("1.0", "eski")
    app.save_notes()
    _write(_page(app), "disaridan gelen")
    _bump_mtime(_page(app))
    app.check_external_change()
    assert app.text_area.get("1.0", "end-1c") == "disaridan gelen"


def test_external_touch_without_content_change_is_ignored(app):
    app.text_area.insert("1.0", "ayni")
    app.save_notes()
    _bump_mtime(_page(app))
    app.check_external_change()
    assert app.text_area.get("1.0", "end-1c") == "ayni"


def test_conflict_keep_mine_backs_up_external_version(app, monkeypatch):
    monkeypatch.setattr(notes_mixin.messagebox, "askyesno", lambda *a, **k: False)
    app.text_area.insert("1.0", "ilk")
    app.save_notes()
    app.text_area.insert("end-1c", " + benim yazdigim")      # henuz kaydedilmedi
    _write(_page(app), "baskasinin yazdigi")
    _bump_mtime(_page(app))
    app.check_external_change()
    assert app.text_area.get("1.0", "end-1c") == "ilk + benim yazdigim"
    from sticky_note_app.storage.backups import read_backup
    assert "baskasinin yazdigi" in [read_backup(b.path) for b in list_backups(app.DATA_DIR, app.current_page)]
    app.save_notes()
    assert _read(_page(app)) == "ilk + benim yazdigim"


def test_conflict_use_disk_backs_up_my_version(app, monkeypatch):
    monkeypatch.setattr(notes_mixin.messagebox, "askyesno", lambda *a, **k: True)
    app.text_area.insert("1.0", "ilk")
    app.save_notes()
    app.text_area.insert("end-1c", " + benim")
    _write(_page(app), "disk surumu")
    _bump_mtime(_page(app))
    app.check_external_change()
    assert app.text_area.get("1.0", "end-1c") == "disk surumu"
    from sticky_note_app.storage.backups import read_backup
    assert "ilk + benim" in [read_backup(b.path) for b in list_backups(app.DATA_DIR, app.current_page)]


def test_external_check_survives_deleted_file(app):
    app.text_area.insert("1.0", "x")
    app.save_notes()
    os.remove(_page(app))
    app.check_external_change()  # hata vermemeli
    app.text_area.insert("end-1c", "y")
    app.save_notes()
    assert _read(_page(app)) == "xy"


def test_rename_keeps_external_tracking_working(app):
    app.text_area.insert("1.0", "x")
    app.save_notes()
    app.page_var.set("YeniAd")
    app.rename_current_page()
    _write(_page(app), "disaridan")
    _bump_mtime(_page(app))
    app.check_external_change()
    assert app.text_area.get("1.0", "end-1c") == "disaridan"


# ---- eski surum / silinen not geri yukleme --------------------------------
def test_restore_old_version_from_menu(app, monkeypatch):
    app.text_area.insert("1.0", "ESKI")
    app.save_notes()
    snapshot_now(app.DATA_DIR, app.current_page, _page(app))
    app.text_area.delete("1.0", "end")
    app.text_area.insert("1.0", "YENI")
    app.save_notes()
    monkeypatch.setattr(menu_mixin.ListDialog, "show", lambda self: 0)
    app.open_backup_restore()
    assert app.text_area.get("1.0", "end-1c") == "ESKI"
    assert _read(_page(app)) == "ESKI"


def test_restore_old_version_cancel_changes_nothing(app, monkeypatch):
    app.text_area.insert("1.0", "ESKI")
    app.save_notes()
    snapshot_now(app.DATA_DIR, app.current_page, _page(app))
    monkeypatch.setattr(menu_mixin.ListDialog, "show", lambda self: None)
    app.open_backup_restore()
    assert _read(_page(app)) == "ESKI"


def test_restore_with_no_backups_just_informs(app):
    app.open_backup_restore()
    assert "eski sürümü yok" in app.save_label.cget("text")


def test_restore_deleted_note_from_menu(app, monkeypatch, name_answers):
    from tkinter import messagebox
    monkeypatch.setattr("sticky_note_app.ui.page_mixin.messagebox.askyesno", lambda *a, **k: True)
    name_answers.append("Ikinci")
    app.text_area.insert("1.0", "silinecek")
    app.create_new_page()
    app.switch_to_page("Sayfa 1")
    app.delete_current_page()
    assert "Sayfa 1" not in app.get_pages()
    monkeypatch.setattr(menu_mixin.ListDialog, "show", lambda self: 0)
    app.open_archive_restore()
    assert app.current_page == "Sayfa 1"
    assert app.text_area.get("1.0", "end-1c") == "silinecek"


def test_restore_deleted_note_with_taken_name_asks_for_new_name(app, monkeypatch, name_answers):
    monkeypatch.setattr("sticky_note_app.ui.page_mixin.messagebox.askyesno", lambda *a, **k: True)
    app.text_area.insert("1.0", "eski icerik")
    name_answers.append("Diger")
    app.create_new_page()
    app.switch_to_page("Sayfa 1")
    app.delete_current_page()
    app.switch_to_page("Diger")
    # ayni ada sahip yeni bir not olustur
    name_answers.append("Sayfa 1")
    app.create_new_page()
    app.text_area.insert("1.0", "yeni sayfa 1")
    app.save_notes()
    monkeypatch.setattr(menu_mixin.ListDialog, "show", lambda self: 0)
    name_answers.append("Kurtarilan")
    app.open_archive_restore()
    assert app.current_page == "Kurtarilan"
    assert app.text_area.get("1.0", "end-1c") == "eski icerik"
    assert _read(_page(app, "Sayfa 1")) == "yeni sayfa 1"


# ---- tum notlarda arama ------------------------------------------------------
def test_global_search_opens_note_and_jumps_to_line(app, monkeypatch, name_answers):
    app.text_area.insert("1.0", "bos satir")
    name_answers.append("Liste")
    app.create_new_page()
    app.text_area.insert("1.0", "elma\narmut\nkiraz\nelma tekrar")
    app.save_notes()
    app.switch_to_page("Sayfa 1")
    monkeypatch.setattr(menu_mixin.GlobalSearchDialog, "show",
                        lambda self: (SearchHit("Liste", 4, "elma tekrar"), "elma"))
    app.open_global_search()
    assert app.current_page == "Liste"
    assert app.search_entry.get() == "elma"
    assert len(app._search_matches) == 2
    assert app._search_current_idx == 1   # 4. satirdaki eslesme


def test_global_search_cancel_does_nothing(app, monkeypatch):
    monkeypatch.setattr(menu_mixin.GlobalSearchDialog, "show", lambda self: None)
    app.open_global_search()
    assert app.current_page == "Sayfa 1"


# ---- disa / ice aktarma ------------------------------------------------------
def test_export_then_import_roundtrip_with_image(app, monkeypatch, tmp_path, name_answers):
    img = os.path.join(app.IMG_DIR, "t.png")
    Image.new("RGB", (30, 20), (1, 2, 3)).save(img)
    app.text_area.insert("1.0", "basla ")
    app._insert_image(img, "t.png", scale=1.5, at_index="end-1c")
    app.save_notes()

    out = tmp_path / "disari"
    out.mkdir()
    shown = []
    monkeypatch.setattr(menu_mixin.filedialog, "askdirectory", lambda **k: str(out))
    monkeypatch.setattr(menu_mixin.messagebox, "showinfo", lambda *a, **k: shown.append(a))
    app.export_current_page()
    assert shown and (out / "Sayfa 1" / "images" / "t.png").is_file()

    # baska bir "bilgisayara" tasi: yeni uygulama, bos veri klasoru
    from conftest import make_app
    name_answers.append("Ilk")
    other_base = tmp_path / "baska"
    other_base.mkdir()
    other = make_app(other_base)
    try:
        monkeypatch.setattr(menu_mixin.filedialog, "askdirectory", lambda **k: str(out / "Sayfa 1"))
        other.import_page_from_folder()
        assert other.current_page == "Sayfa 1"
        assert len(other.image_info) == 1
        assert next(iter(other.image_info.values()))["scale"] == 1.5
        assert os.path.isfile(os.path.join(other.IMG_DIR, "t.png"))
    finally:
        other.app.destroy()


def test_import_from_folder_without_note_shows_error(app, monkeypatch, tmp_path):
    errors = []
    monkeypatch.setattr(menu_mixin.filedialog, "askdirectory", lambda **k: str(tmp_path))
    monkeypatch.setattr(menu_mixin.messagebox, "showerror", lambda *a, **k: errors.append(a))
    app.import_page_from_folder()
    assert errors and app.get_pages() == ["Sayfa 1"]


def test_export_cancel_does_nothing(app, monkeypatch):
    monkeypatch.setattr(menu_mixin.filedialog, "askdirectory", lambda **k: "")
    app.export_current_page()  # hata vermemeli


# ---- siralama ayari ------------------------------------------------------------
def test_sort_mode_changes_list_order_and_persists(app, name_answers):
    name_answers.append("Zzz")
    app.create_new_page()                       # Zzz en son degisen
    os.utime(_page(app, "Sayfa 1"), (1_700_000_000, 1_700_000_000))
    app.set_sort_mode("recent")
    assert app.get_pages()[0] == "Zzz"
    app.set_sort_mode("alpha")
    assert app.get_pages() == ["Sayfa 1", "Zzz"]
    assert app.page_combo["values"][0] == "Sayfa 1"
    from sticky_note_app.storage.settings import load_settings
    assert load_settings(app.DATA_DIR)["sort"] == "alpha"


# ---- kisayol degistirme ----------------------------------------------------------
class _FakeHotkey:
    def __init__(self, accept=True):
        self.accept = accept
        self.calls = []

    def register(self, mods, vk):
        self.calls.append(("register", mods, vk))
        return self.accept

    def unregister(self):
        self.calls.append(("unregister",))


def test_change_hotkey_saves_new_one(app, monkeypatch):
    app.hotkey = _FakeHotkey()
    new = {"mods": 3, "vk": 81, "label": "Ctrl+Alt+Q"}
    monkeypatch.setattr(menu_mixin.HotkeyDialog, "show", lambda self: new)
    app.change_hotkey()
    assert app.hotkey_label == "Ctrl+Alt+Q" and app._hotkey_setting == new
    from sticky_note_app.storage.settings import load_settings
    assert load_settings(app.DATA_DIR)["hotkey"] == new


def test_change_hotkey_rejected_by_system_restores_previous(app, monkeypatch):
    app.hotkey = _FakeHotkey()
    app.hotkey_label = 'Alt+"'
    monkeypatch.setattr(menu_mixin.HotkeyDialog, "show",
                        lambda self: {"mods": 3, "vk": 81, "label": "Ctrl+Alt+Q"})

    def register(mods, vk):
        app.hotkey.calls.append(("register", mods, vk))
        return (mods, vk) != (3, 81)           # yalnizca yeni kombinasyon reddedilir
    app.hotkey.register = register
    app.change_hotkey()
    assert app._hotkey_setting is None          # eski ayar korundu
    assert app.hotkey_label == 'Alt+"'


def test_change_hotkey_cancel_reregisters_old(app, monkeypatch):
    app.hotkey = _FakeHotkey()
    monkeypatch.setattr(menu_mixin.HotkeyDialog, "show", lambda self: None)
    app.change_hotkey()
    assert app.hotkey.calls[0] == ("unregister",)
    assert app.hotkey.calls[-1][0] == "register"


def test_change_hotkey_to_default(app, monkeypatch):
    app.hotkey = _FakeHotkey()
    app._hotkey_setting = {"mods": 3, "vk": 81, "label": "Ctrl+Alt+Q"}
    monkeypatch.setattr(menu_mixin.HotkeyDialog, "show", lambda self: "default")
    app.change_hotkey()
    assert app._hotkey_setting is None and app.hotkey_label == 'Alt+"'


# ---- tepsi / kapatma ----------------------------------------------------------------
class _FakeTray:
    def __init__(self):
        self.stopped = False
        self.notified = 0

    def notify(self, *a, **k):
        self.notified += 1

    def stop(self):
        self.stopped = True


def test_close_with_tray_hides_instead_of_quitting_and_saves(app):
    app.tray = _FakeTray()
    app.text_area.insert("1.0", "tepsiye gidiyor")
    app.close_app()
    assert not app.is_visible and app.app.winfo_exists()
    assert _read(_page(app)) == "tepsiye gidiyor"
    app.close_app()
    assert app.tray.notified == 1          # bildirim yalnizca bir kez


def test_close_without_tray_quits(app):
    app.tray = None
    app.close_app()
    with pytest.raises(Exception):
        app.app.winfo_exists() and app.app.update()


def test_quit_stops_tray(app):
    tray = _FakeTray()
    app.tray = tray
    app.quit_app()
    assert tray.stopped


def test_quit_request_from_tray_thread_queue_exits(app):
    tray = _FakeTray()
    app.tray = tray
    app.post_request("quit")
    end = time.time() + 1
    while time.time() < end and not tray.stopped:
        try:
            app.app.update()
        except Exception:
            break
        time.sleep(0.02)
    assert tray.stopped


def test_new_note_request_from_tray_opens_name_dialog(app, name_answers):
    name_answers.append("TepsidenNot")
    app.toggle_visibility()
    app.post_request("new")
    end = time.time() + 1
    while time.time() < end and app.current_page != "TepsidenNot":
        app.app.update()
        time.sleep(0.02)
    assert app.is_visible and app.current_page == "TepsidenNot"


# ---- kisayol kapsami ---------------------------------------------------------------------
def test_ctrl_n_only_acts_in_main_window(app, name_answers):
    name_answers.append("CtrlN")

    class Ev:
        widget = app.text_area
    app._new_page_shortcut(Ev())
    assert app.current_page == "CtrlN"

    import tkinter as tk
    top = tk.Toplevel(app.app)
    try:
        class Ev2:
            widget = top
        before = name_answers.calls
        app._new_page_shortcut(Ev2())
        assert name_answers.calls == before
    finally:
        top.destroy()


def test_main_menu_builds_without_errors(app, monkeypatch):
    posted = []
    monkeypatch.setattr(menu_mixin.Menu, "tk_popup", lambda self, x, y: posted.append((x, y)))
    monkeypatch.setattr(menu_mixin.Menu, "grab_release", lambda self: None)
    app.show_main_menu()
    assert posted
