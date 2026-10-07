import json

import pytest

from sticky_note_app.storage.settings import load_settings, settings_path


def _write(data_dir, text):
    with open(settings_path(data_dir), "w", encoding="utf-8") as f:
        f.write(text)


def test_sort_default_and_validation(data_dir):
    assert load_settings(data_dir)["sort"] == "recent"
    _write(data_dir, '{"sort": "rastgele"}')
    assert load_settings(data_dir)["sort"] == "recent"
    _write(data_dir, '{"sort": "alpha"}')
    assert load_settings(data_dir)["sort"] == "alpha"


@pytest.mark.parametrize("bad", [
    None, 5, "Alt+Q", {},
    {"mods": 99, "vk": 81, "label": "x"},
    {"mods": 1, "vk": 0, "label": "x"},
    {"mods": 1, "vk": 300, "label": "x"},
    {"mods": "1", "vk": 81, "label": "x"},
    {"mods": True, "vk": 81, "label": "x"},
    {"mods": 1, "vk": 81, "label": ""},
    {"mods": 1, "vk": 81},
])
def test_bad_hotkey_falls_back_to_default(data_dir, bad):
    _write(data_dir, json.dumps({"hotkey": bad}))
    assert load_settings(data_dir)["hotkey"] is None


def test_valid_hotkey_is_kept(data_dir):
    _write(data_dir, json.dumps({"hotkey": {"mods": 5, "vk": 113, "label": " Alt+Shift+F2 "}}))
    assert load_settings(data_dir)["hotkey"] == {"mods": 5, "vk": 113, "label": "Alt+Shift+F2"}
