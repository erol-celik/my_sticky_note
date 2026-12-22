"""Not kaybına yol açan durumlar (2026-12-22 incelemesi)."""

import os
import time

from PIL import Image


def _path(app, name):
    return os.path.join(app.DATA_DIR, f"{name}.txt")


def _write(path, data):
    with open(path, "wb") as f:
        f.write(data)


def _pump(app, seconds):
    end = time.time() + seconds
    while time.time() < end:
        app.app.update()
        time.sleep(0.02)


def _open(app, name):
    app.current_page = name
    app.load_notes()


def test_unreadable_note_is_not_overwritten(app, monkeypatch):
    monkeypatch.setattr("tkinter.messagebox.showerror", lambda *a, **k: None)
    app.text_area.insert("1.0", "A notu")
    app.save_notes()
    original = "çok önemli not".encode("cp1254")
    _write(_path(app, "B"), original)

    _open(app, "B")
    _pump(app, 0.8)
    app.save_notes()

    with open(_path(app, "B"), "rb") as f:
        assert f.read() == original


def _add_image(app, name, index):
    path = os.path.join(app.IMG_DIR, name)
    Image.new("RGB", (40, 30), "red").save(path)
    assert app._insert_image(path, name, at_index=index)


def test_loaded_image_keeps_its_tag(app):
    _add_image(app, "img_1.png", "1.0")
    app.save_notes()

    app.load_notes()

    (info,) = app.image_info.values()
    assert app.text_area.tag_ranges(info["tag"])
    assert app._selection_contains_image("1.0", "end")


def test_external_change_survives_an_open_question(app, monkeypatch):
    app.text_area.insert("1.0", "ilk")
    app.save_notes()
    app.text_area.insert("end-1c", " yerel")
    app.app.update()
    _write(_path(app, app.current_page), "dışarıdan gelen".encode())
    os.utime(_path(app, app.current_page), (time.time() + 5, time.time() + 5))

    def ask(*_a, **_k):
        _pump(app, 0.8)  # kullanıcı düşünürken Tk döngüsü çalışır
        return True

    monkeypatch.setattr("tkinter.messagebox.askyesno", ask)
    app.check_external_change()

    assert "dışarıdan gelen" in app.text_area.get("1.0", "end")


def test_unseen_external_version_is_backed_up_before_saving(app):
    app.text_area.insert("1.0", "ilk")
    app.save_notes()
    path = _path(app, app.current_page)
    _write(path, "dışarıdan gelen".encode())
    os.utime(path, (time.time() + 5, time.time() + 5))

    app.text_area.insert("end-1c", " yerel")
    app.save_notes()

    kept = [
        open(os.path.join(root, f), encoding="utf-8").read()
        for root, _, files in os.walk(os.path.join(app.DATA_DIR, "_backups"))
        for f in files
    ]
    assert "dışarıdan gelen" in kept


def test_ctrl_backspace_next_to_an_image(app):
    text = app.text_area
    text.insert("1.0", "merhaba")
    _add_image(app, "img_2.png", "1.7")
    text.insert("end-1c", " ")
    text.mark_set("insert", "end-1c")

    app.on_ctrl_backspace(None)

    assert text.get("1.0", "end-1c") == "merhaba"
    assert len(text.dump("1.0", "end", image=True)) == 1


def test_ctrl_delete_stops_at_an_image(app):
    text = app.text_area
    text.insert("1.0", " dünya")
    _add_image(app, "img_3.png", "1.1")
    text.mark_set("insert", "1.0")

    app.on_ctrl_delete(None)

    assert text.get("1.0", "end-1c") == "dünya"
    assert len(text.dump("1.0", "end", image=True)) == 1


def test_quit_request_does_not_touch_the_destroyed_window(app):
    app.post_request("quit")
    app._poll_requests()  # TclError vermemeli
