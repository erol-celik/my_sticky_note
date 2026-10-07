import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


@pytest.fixture
def data_dir(tmp_path):
    d = tmp_path / "my_sticky_data"
    d.mkdir()
    return str(d)


@pytest.fixture
def app(tmp_path, monkeypatch):
    """Gercek StickyNoteApp, gecici dizinde. Global klavye hook'u devre disi,
    mainloop calistirilmaz (testler update() ile ilerler)."""
    tk = pytest.importorskip("tkinter")
    import keyboard

    monkeypatch.setattr(keyboard, "add_hotkey", lambda *a, **k: None)
    monkeypatch.setattr(keyboard, "unhook_all", lambda *a, **k: None, raising=False)

    from sticky_note_app.app import StickyNoteApp

    try:
        instance = StickyNoteApp(base_dir=str(tmp_path))
    except tk.TclError as exc:
        pytest.skip(f"Tk kullanilamiyor: {exc}")
    instance.app.update()
    yield instance
    try:
        instance.app.destroy()
    except Exception:
        pass
