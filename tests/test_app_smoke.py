import json
import os

import pytest
from PIL import Image


def _page_path(app, name=None):
    return os.path.join(app.DATA_DIR, f"{name or app.current_page}.txt")


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _make_png(app, name="t.png", size=(40, 30)):
    path = os.path.join(app.IMG_DIR, name)
    Image.new("RGB", size, (200, 30, 30)).save(path)
    return path


def test_startup_creates_initial_page(app):
    assert app.current_page == "Sayfa 1"
    assert os.path.exists(_page_path(app))


def test_save_and_reload(app):
    app.text_area.insert("1.0", "merhaba dünya")
    app.save_notes()
    assert _read(_page_path(app)) == "merhaba dünya"
    app.load_notes()
    assert app.text_area.get("1.0", "end-1c") == "merhaba dünya"


def test_save_does_not_grow_trailing_newlines(app):
    app.text_area.insert("1.0", "a")
    for _ in range(3):
        app.save_notes()
        app.load_notes()
    assert _read(_page_path(app)) == "a"


def test_create_and_switch_pages_keeps_content(app, name_answers):
    app.text_area.insert("1.0", "birinci")
    name_answers.append("Sayfa 2")
    app.create_new_page()
    assert app.current_page == "Sayfa 2"
    app.text_area.insert("1.0", "ikinci")
    app.switch_to_page("Sayfa 1")
    assert app.text_area.get("1.0", "end-1c") == "birinci"
    assert _read(_page_path(app, "Sayfa 2")) == "ikinci"


def test_rename_page(app):
    app.text_area.insert("1.0", "x")
    app.page_var.set("Yeni Ad")
    app.rename_current_page()
    assert app.current_page == "Yeni Ad"
    assert os.path.exists(_page_path(app, "Yeni Ad"))
    assert not os.path.exists(_page_path(app, "Sayfa 1"))


def test_rename_case_only_change_is_allowed(app):
    app.page_var.set("notlar")
    app.rename_current_page()
    app.page_var.set("NOTLAR")
    app.rename_current_page()
    assert app.current_page == "NOTLAR"
    assert "NOTLAR.txt" in os.listdir(app.DATA_DIR)
    assert "notlar.txt" not in os.listdir(app.DATA_DIR)


def test_rename_to_existing_is_rejected(app, name_answers):
    name_answers.append("Sayfa 2")
    app.create_new_page()
    app.save_notes()
    app.page_var.set("Sayfa 1")
    app.rename_current_page()
    assert app.current_page == "Sayfa 2"


def test_rename_reserved_name_is_rejected(app):
    app.page_var.set("CON")
    app.rename_current_page()
    assert app.current_page == "Sayfa 1"


def test_delete_page_archives_and_does_not_resurrect(app, monkeypatch, name_answers):
    from sticky_note_app.ui import page_mixin
    monkeypatch.setattr(page_mixin.messagebox, "askyesno", lambda *a, **k: True)
    app.text_area.insert("1.0", "sil beni")
    name_answers.append("Sayfa 2")
    app.create_new_page()
    app.text_area.insert("1.0", "kalsin")
    app.save_notes()
    app.switch_to_page("Sayfa 1")
    app.delete_current_page()
    assert app.current_page == "Sayfa 2"
    assert "Sayfa 1" not in app.get_pages()
    archived = os.listdir(os.path.join(app.DATA_DIR, "_deleted_pages"))
    assert len(archived) == 1


def test_deleting_last_page_asks_for_replacement_name(app, monkeypatch, name_answers):
    from sticky_note_app.ui import page_mixin
    monkeypatch.setattr(page_mixin.messagebox, "askyesno", lambda *a, **k: True)
    app.text_area.insert("1.0", "tek sayfa")
    name_answers.append("Yeni Defter")
    app.delete_current_page()
    assert app.current_page == "Yeni Defter"
    assert app.text_area.get("1.0", "end-1c") == ""
    assert app.get_pages() == ["Yeni Defter"]


def test_deleting_last_page_cancelled_name_deletes_nothing(app, monkeypatch, name_answers):
    from sticky_note_app.ui import page_mixin
    monkeypatch.setattr(page_mixin.messagebox, "askyesno", lambda *a, **k: True)
    app.text_area.insert("1.0", "kalmali")
    app.save_notes()
    name_answers.append(None)
    app.delete_current_page()
    assert app.current_page == "Sayfa 1"
    assert _read(_page_path(app)) == "kalmali"
    assert not os.path.exists(os.path.join(app.DATA_DIR, "_deleted_pages"))


def test_cancelled_new_page_creates_nothing(app, name_answers):
    name_answers.append(None)
    app.create_new_page()
    assert app.current_page == "Sayfa 1"
    assert app.get_pages() == ["Sayfa 1"]


def test_new_page_is_named_by_user_and_created_on_disk(app, name_answers):
    name_answers.append("Market Listesi")
    app.create_new_page()
    assert app.current_page == "Market Listesi"
    assert os.path.exists(_page_path(app, "Market Listesi"))


def test_first_launch_asks_for_a_name_instead_of_sayfa_1(tmp_path, name_answers):
    from conftest import make_app
    name_answers.append("Günlük")
    a = make_app(tmp_path)
    try:
        assert name_answers.calls == 1
        assert a.current_page == "Günlük"
        assert os.listdir(a.DATA_DIR).count("Günlük.txt") == 1
        assert "Sayfa 1.txt" not in os.listdir(a.DATA_DIR)
        assert a.get_pages() == ["Günlük"]
    finally:
        a.app.destroy()


def test_first_launch_cancel_quits_without_creating_files(tmp_path, name_answers):
    from conftest import make_app
    name_answers.append(None)
    a = make_app(tmp_path)
    assert a.aborted
    a.run()  # mainloop'a girmeden donmeli
    assert not [f for f in os.listdir(a.DATA_DIR) if f.endswith(".txt")]


def test_existing_notes_do_not_trigger_first_launch_prompt(tmp_path, name_answers):
    from conftest import make_app
    data = tmp_path / "my_sticky_data"
    data.mkdir()
    (data / "Eski Not.txt").write_text("var", encoding="utf-8")
    a = make_app(tmp_path)
    try:
        assert name_answers.calls == 0
        assert a.current_page == "Eski Not"
        assert a.text_area.get("1.0", "end-1c") == "var"
    finally:
        a.app.destroy()


def test_image_roundtrip(app):
    _make_png(app, "t.png")
    app.text_area.insert("1.0", "önce ")
    app._insert_image(os.path.join(app.IMG_DIR, "t.png"), "t.png", scale=1.5, at_index="end-1c")
    app.text_area.insert("end-1c", " sonra")
    app.save_notes()
    assert _read(_page_path(app)) == "önce [RESIM:t.png|1.5] sonra"
    app.load_notes()
    assert len(app.image_info) == 1
    assert next(iter(app.image_info.values()))["scale"] == 1.5


def test_missing_image_file_does_not_crash_load(app):
    with open(_page_path(app), "w", encoding="utf-8") as f:
        f.write("a[RESIM:yok.png|1.0]b")
    app.load_notes()
    assert app.image_info == {}
    # etiket gorunur metin olarak korunur (asagidaki teste bkz.)
    assert app.text_area.get("1.0", "end-1c") == "a[RESIM:yok.png|1.0]b"


def test_missing_image_is_not_lost_from_disk_text_on_resave(app):
    """Gorsel dosyasi eksikse sayfayi acip kaydetmek [RESIM:..] etiketini kalici silmemeli."""
    with open(_page_path(app), "w", encoding="utf-8") as f:
        f.write("a[RESIM:yok.png|1.0]b")
    app.load_notes()
    app.save_notes()
    assert _read(_page_path(app)) == "a[RESIM:yok.png|1.0]b"


def test_missing_image_reappears_when_file_returns(app):
    with open(_page_path(app), "w", encoding="utf-8") as f:
        f.write("a[RESIM:geri.png|1.0]b")
    app.load_notes()
    app.save_notes()
    _make_png(app, "geri.png")
    app.load_notes()
    assert len(app.image_info) == 1


def test_link_highlight_after_image_is_on_the_link(app):
    _make_png(app, "t.png")
    app.text_area.insert("1.0", "bas ")
    app._insert_image(os.path.join(app.IMG_DIR, "t.png"), "t.png", at_index="end-1c")
    app.text_area.insert("end-1c", " https://example.com/x son")
    app.highlight_links()
    ranges = app.text_area.tag_ranges("hyperlink")
    assert len(ranges) == 2
    assert app.text_area.get(ranges[0], ranges[1]) == "https://example.com/x"


def test_link_highlight_excludes_trailing_period(app):
    app.text_area.insert("1.0", "bkz https://example.com/x.")
    app.highlight_links()
    r = app.text_area.tag_ranges("hyperlink")
    assert app.text_area.get(r[0], r[1]) == "https://example.com/x"


def test_corrupt_settings_do_not_prevent_startup(tmp_path):
    from conftest import make_app
    data = tmp_path / "my_sticky_data"
    data.mkdir()
    (data / "settings.json").write_text(
        json.dumps({"zoom_level": "abc", "geometry": "bozuk", "last_page": 7}), encoding="utf-8")
    a = make_app(tmp_path)
    try:
        a.app.update()
        assert a.zoom_level == 1.0
    finally:
        a.app.destroy()


def test_offscreen_geometry_is_pulled_back(tmp_path):
    from conftest import make_app
    data = tmp_path / "my_sticky_data"
    data.mkdir()
    (data / "settings.json").write_text(
        json.dumps({"geometry": "560x420+90000+90000"}), encoding="utf-8")
    a = make_app(tmp_path)
    try:
        a.app.update()
        assert a.app.winfo_x() < a.app.winfo_screenwidth()
        assert a.app.winfo_y() < a.app.winfo_screenheight()
    finally:
        a.app.destroy()


def test_close_saves_settings_and_text(tmp_path):
    from conftest import make_app
    a = make_app(tmp_path)
    a.text_area.insert("1.0", "kapanis")
    a.apply_zoom(1.5)
    a.quit_app()
    s = json.loads((tmp_path / "my_sticky_data" / "settings.json").read_text(encoding="utf-8"))
    assert s["zoom_level"] == 1.5
    assert (tmp_path / "my_sticky_data" / "Sayfa 1.txt").read_text(encoding="utf-8") == "kapanis"


def test_zoom_is_clamped(app):
    for _ in range(40):
        app.zoom_step(1.1)
    assert app.zoom_level <= 3.0
    for _ in range(80):
        app.zoom_step(0.9)
    assert app.zoom_level >= 0.5


def test_temp_message_not_cleared_early_by_older_timer(app):
    app.show_temp_message("ilk")
    app.show_temp_message("ikinci")
    assert app.save_label.cget("text") == "ikinci"
    # eski zamanlayici iptal edilmis olmali: tek bekleyen 'after' kalmali
    pending = [j for j in app.app.tk.call("after", "info") if "save_label" in str(app.app.tk.call("after", "info", j))]
    assert len(pending) <= 1


def test_navigation_keys_do_not_trigger_save(app, monkeypatch):
    calls = []
    monkeypatch.setattr(app, "save_notes", lambda *a, **k: calls.append(1))

    class Ev:
        keysym = "Left"
        state = 0

    app.on_key_release(Ev())
    app.app.after(600, lambda: None)
    app.app.update()
    import time
    time.sleep(0.7)
    app.app.update()
    assert calls == []


def _pump(app, seconds):
    import time
    end = time.time() + seconds
    while time.time() < end:
        app.app.update()
        time.sleep(0.02)


def test_hotkey_queue_toggles_visibility_on_main_thread(app):
    assert app.is_visible
    app.post_request("toggle")
    _pump(app, 0.3)
    assert not app.is_visible
    app.post_request("toggle")
    _pump(app, 0.3)
    assert app.is_visible


def test_second_launch_request_shows_hidden_window(tmp_path):
    from conftest import make_app
    from sticky_note_app.platform_win.single_instance import SingleInstance
    guard = SingleInstance(str(tmp_path / "my_sticky_data"))
    a = make_app(tmp_path)
    a.instance_guard = guard
    try:
        a.toggle_visibility()  # gizle
        assert not a.is_visible
        SingleInstance(str(tmp_path / "my_sticky_data")).signal_existing()
        _pump(a, 0.3)
        assert a.is_visible
    finally:
        a.app.destroy()
        guard.release()


def test_quit_releases_global_hotkey(tmp_path, monkeypatch):
    from conftest import make_app
    from sticky_note_app.ui import hotkeys_mixin

    class FakeHotkey:
        def __init__(self, cb):
            self.calls = []

        def register(self, mods, vk):
            self.calls.append("register")
            return True

        def unregister(self):
            self.calls.append("unregister")

    monkeypatch.setattr(hotkeys_mixin, "GlobalHotkey", FakeHotkey)
    a = make_app(tmp_path, system_integration=False)
    a.quit_app()
    assert a.hotkey.calls[-1] == "unregister"


def test_search_finds_and_counts(app):
    app.text_area.insert("1.0", "Elma armut elma")
    app.open_search_bar()
    app.search_entry.insert(0, "elma")
    app._on_search_key_release()
    assert len(app._search_matches) == 2
    assert app.search_count_label.cget("text") == "1/2"
    app.search_next()
    assert app.search_count_label.cget("text") == "2/2"
    app.search_next()
    assert app.search_count_label.cget("text") == "1/2"


def test_search_refreshes_when_text_is_edited(app):
    app.text_area.insert("1.0", "elma")
    app.open_search_bar()
    app.search_entry.insert(0, "elma")
    app._on_search_key_release()
    app.text_area.insert("1.0", "elma ")
    app.on_key_release(type("E", (), {"keysym": "a", "state": 0})())
    import time
    app.app.update()
    time.sleep(0.6)
    app.app.update()
    assert len(app._search_matches) == 2


def test_logo_is_loaded_into_title_bar(app):
    assert getattr(app, "_logo_photo", None) is not None
    assert getattr(app, "_icon_photo", None) is not None


def test_resource_path_points_to_existing_icon():
    from sticky_note_app.config import resource_path
    assert os.path.isfile(resource_path(os.path.join("assets", "icon.png")))
    assert os.path.isfile(resource_path(os.path.join("assets", "icon.ico")))
