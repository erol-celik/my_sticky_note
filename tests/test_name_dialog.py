import pytest

from sticky_note_app.ui.name_dialog import NameDialog


def _run(app, existing, actions, **kw):
    dialog = NameDialog(app.app, existing, **kw)
    app.app.after(150, lambda: actions(dialog))
    return dialog, dialog.show()


def test_valid_name_is_returned(app):
    def act(d):
        d.var.set("Defterim")
        assert "disabled" not in d.confirm_btn.state()
        d.submit()
    _, result = _run(app, [], act)
    assert result == "Defterim"


def test_ok_is_disabled_until_valid_and_submit_is_ignored(app):
    seen = {}

    def act(d):
        seen["empty_disabled"] = "disabled" in d.confirm_btn.state()
        d.submit()  # bos isimle kapanmamali
        seen["still_open"] = bool(d.top.winfo_exists())
        d.var.set("x")
        d.submit()
    _, result = _run(app, [], act)
    assert seen == {"empty_disabled": True, "still_open": True}
    assert result == "x"


def test_duplicate_name_is_blocked_with_message(app):
    seen = {}

    def act(d):
        d.var.set("notlar")
        seen["disabled"] = "disabled" in d.confirm_btn.state()
        seen["hint"] = d.hint.cget("text")
        d.cancel()
    _, result = _run(app, ["Notlar"], act)
    assert seen["disabled"] and "zaten" in seen["hint"]
    assert result is None


def test_reserved_name_is_blocked(app):
    seen = {}

    def act(d):
        d.var.set("NUL")
        seen["disabled"] = "disabled" in d.confirm_btn.state()
        d.cancel()
    _run(app, [], act)
    assert seen["disabled"]


def test_cancel_returns_none(app):
    _, result = _run(app, [], lambda d: d.cancel())
    assert result is None


def test_sanitized_name_is_previewed(app):
    seen = {}

    def act(d):
        d.var.set("a/b")
        seen["hint"] = d.hint.cget("text")
        d.submit()
    _, result = _run(app, [], act)
    assert result == "ab" and "ab" in seen["hint"]
