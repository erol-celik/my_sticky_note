import gc
import os
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


@pytest.fixture
def data_dir(tmp_path):
    d = tmp_path / "my_sticky_data"
    d.mkdir()
    return str(d)


@pytest.fixture(autouse=True)
def name_answers(monkeypatch):
    """Zorunlu isim penceresini (modal, testi bloklar) taklit eder. Liste
    bossa 'Sayfa 1' doner; testler siradaki yanitlari (ya da iptal icin None)
    listeye ekleyebilir. Cagrilari `name_answers.calls` kaydeder."""
    from sticky_note_app.app import StickyNoteApp

    class Answers(list):
        calls = 0

    answers = Answers()

    def fake_ask(self, *args, **kwargs):
        answers.calls += 1
        return answers.pop(0) if answers else "Sayfa 1"

    monkeypatch.setattr(StickyNoteApp, "ask_page_name", fake_ask)
    return answers


def make_app(base_dir, attempts=4):
    """StickyNoteApp olusturur. Bu makinede Tk baslatmasi (init.tcl okuma)
    nadiren ve rastgele basarisiz olabiliyor; ayni islem duz bir donguyle 300
    kez denendiginde hic basarisiz olmadi, yani kod hatasi degil ortam
    kaynakli. Bu yuzden testi atlamadan once kisa araliklarla tekrar denenir."""
    import tkinter as tk
    from sticky_note_app.app import StickyNoteApp

    last = None
    for _ in range(attempts):
        try:
            return StickyNoteApp(base_dir=str(base_dir))
        except tk.TclError as exc:
            last = exc
            gc.collect()
            time.sleep(0.3)
    pytest.skip(f"Tk kullanilamiyor: {last}")


@pytest.fixture
def no_global_hotkeys(monkeypatch):
    import keyboard

    monkeypatch.setattr(keyboard, "add_hotkey", lambda *a, **k: None)
    monkeypatch.setattr(keyboard, "unhook_all", lambda *a, **k: None, raising=False)


@pytest.fixture
def app(tmp_path, no_global_hotkeys):
    """Gercek StickyNoteApp, gecici dizinde. Global klavye hook'u devre disi,
    mainloop calistirilmaz (testler update() ile ilerler)."""
    pytest.importorskip("tkinter")
    instance = make_app(tmp_path)
    instance.app.update()
    yield instance
    try:
        instance.app.destroy()
    except Exception:
        pass
