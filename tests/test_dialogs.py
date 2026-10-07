import os

from sticky_note_app.platform_win.hotkey import (
    MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, describe_key, format_hotkey, is_valid_combo,
)
from sticky_note_app.ui.dialogs import GlobalSearchDialog, HotkeyDialog, ListDialog


def _run(app, dialog, action, delay=150):
    app.app.after(delay, lambda: action(dialog))
    return dialog.show()


def _w(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


# ---- ListDialog -------------------------------------------------------------
def test_list_dialog_shows_preview_and_returns_choice(app):
    d = ListDialog(app.app, "t", "p", [("bir", "ONIZLEME-1"), ("iki", "ONIZLEME-2")])
    seen = {}

    def act(dlg):
        seen["first"] = dlg.preview.get("1.0", "end-1c")
        dlg.listbox.selection_clear(0, "end")
        dlg.listbox.selection_set(1)
        dlg._on_select()
        seen["second"] = dlg.preview.get("1.0", "end-1c")
        dlg.submit()
    assert _run(app, d, act) == 1
    assert seen == {"first": "ONIZLEME-1", "second": "ONIZLEME-2"}


def test_list_dialog_cancel_returns_none(app):
    d = ListDialog(app.app, "t", "p", [("bir", "x")])
    assert _run(app, d, lambda dlg: dlg.cancel()) is None


def test_list_dialog_empty_preview_is_labeled(app):
    d = ListDialog(app.app, "t", "p", [("bos", "")])
    seen = {}

    def act(dlg):
        seen["p"] = dlg.preview.get("1.0", "end-1c")
        dlg.cancel()
    _run(app, d, act)
    assert seen["p"] == "(boş)"


# ---- GlobalSearchDialog -------------------------------------------------------
def test_global_search_dialog_finds_and_returns_hit(app):
    _w(os.path.join(app.DATA_DIR, "Liste.txt"), "elma\narmut\nbir elma daha")
    d = GlobalSearchDialog(app.app, app.DATA_DIR)

    def act(dlg):
        dlg.var.set("ELMA")
        dlg.run_search()
        assert [h.line_no for h in dlg.hits] == [1, 3]
        dlg.listbox.selection_clear(0, "end")
        dlg.listbox.selection_set(1)
        dlg.submit()
    hit, query = _run(app, d, act)
    assert (hit.page, hit.line_no, query) == ("Liste", 3, "ELMA")


def test_global_search_dialog_no_results_and_empty_query(app):
    d = GlobalSearchDialog(app.app, app.DATA_DIR)
    seen = {}

    def act(dlg):
        dlg.var.set("hicbirsey_yok_xyz")
        dlg.run_search()
        seen["none"] = dlg.info.cget("text")
        dlg.submit()           # secili sonuc yok: kapanmamali
        seen["open"] = bool(dlg.top.winfo_exists())
        dlg.cancel()
    assert _run(app, d, act) is None
    assert seen == {"none": "Sonuç yok", "open": True}


def test_global_search_enter_runs_pending_search(app):
    _w(os.path.join(app.DATA_DIR, "N.txt"), "kelime")
    d = GlobalSearchDialog(app.app, app.DATA_DIR)

    def act(dlg):
        dlg.var.set("kelime")     # debounce henuz dolmadi
        dlg.submit()
    hit, _ = _run(app, d, act, delay=50)
    assert hit.page == "N"


# ---- HotkeyDialog ---------------------------------------------------------------
def test_hotkey_dialog_captures_valid_combo(app):
    d = HotkeyDialog(app.app, 'Alt+"')
    seen = {}

    def act(dlg):
        dlg.capture("q", 81, MOD_CONTROL | MOD_ALT)
        seen["label"] = dlg.display.cget("text")
        seen["enabled"] = "disabled" not in dlg.save_btn.state()
        dlg.submit()
    result = _run(app, d, act)
    assert result == {"mods": MOD_CONTROL | MOD_ALT, "vk": 81, "label": "Ctrl+Alt+Q"}
    assert seen == {"label": "Ctrl+Alt+Q", "enabled": True}


def test_hotkey_dialog_rejects_combo_without_ctrl_alt_win(app):
    d = HotkeyDialog(app.app, 'Alt+"')
    seen = {}

    def act(dlg):
        dlg.capture("q", 81, 0)
        dlg.capture("q", 81, MOD_SHIFT)
        seen["disabled"] = "disabled" in dlg.save_btn.state()
        dlg.submit()           # aday yok: kapanmamali
        seen["open"] = bool(dlg.top.winfo_exists())
        dlg.cancel()
    assert _run(app, d, act) is None
    assert seen == {"disabled": True, "open": True}


def test_hotkey_dialog_ignores_pure_modifier_press(app):
    d = HotkeyDialog(app.app, 'Alt+"')

    def act(dlg):
        dlg.capture("Control_L", 17, MOD_CONTROL)
        assert dlg.candidate is None
        dlg.cancel()
    _run(app, d, act)


def test_hotkey_dialog_default_button(app):
    d = HotkeyDialog(app.app, "Ctrl+Alt+Q")
    assert _run(app, d, lambda dlg: dlg.use_default()) == "default"


def test_describe_and_validate_helpers():
    assert describe_key("quotedbl") == '"'
    assert describe_key("q") == "Q"
    assert describe_key("F2") == "F2"
    assert format_hotkey(MOD_WIN | MOD_SHIFT, "A") == "Shift+Win+A"
    assert is_valid_combo(MOD_ALT, "x") and is_valid_combo(MOD_WIN, "x")
    assert not is_valid_combo(MOD_SHIFT, "x") and not is_valid_combo(0, "x")
    assert not is_valid_combo(MOD_ALT, "Shift_L")
