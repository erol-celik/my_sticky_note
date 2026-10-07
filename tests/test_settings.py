import json
import os

import pytest

from sticky_note_app.storage.settings import (
    DEFAULT_SETTINGS, load_settings, save_settings, settings_path,
    clamp_geometry,
)


def _write(data_dir, text):
    with open(settings_path(data_dir), "w", encoding="utf-8") as f:
        f.write(text)


def test_defaults_when_missing(data_dir):
    assert load_settings(data_dir) == DEFAULT_SETTINGS


def test_roundtrip(data_dir):
    s = {"geometry": "600x500+10+20", "zoom_level": 1.5, "last_page": "Notlar",
         "sort": "alpha", "hotkey": {"mods": 3, "vk": 81, "label": "Ctrl+Alt+Q"}}
    save_settings(data_dir, s)
    assert load_settings(data_dir) == s


def test_corrupt_json(data_dir):
    _write(data_dir, "{bozuk")
    assert load_settings(data_dir) == DEFAULT_SETTINGS


def test_non_dict_json(data_dir):
    _write(data_dir, "[1, 2]")
    assert load_settings(data_dir) == DEFAULT_SETTINGS


@pytest.mark.parametrize("bad", ['"abc"', "null", "[]", "true", "NaN", "Infinity"])
def test_bad_zoom_type_uses_default(data_dir, bad):
    _write(data_dir, '{"zoom_level": %s}' % bad)
    assert load_settings(data_dir)["zoom_level"] == DEFAULT_SETTINGS["zoom_level"]


@pytest.mark.parametrize("raw,expected", [(0.01, 0.5), (99, 3.0), (2, 2.0)])
def test_zoom_is_clamped(data_dir, raw, expected):
    _write(data_dir, json.dumps({"zoom_level": raw}))
    assert load_settings(data_dir)["zoom_level"] == expected


@pytest.mark.parametrize("bad", ['"yok"', "123", "null", '"10x10"', '"axb+1+1"'])
def test_bad_geometry_uses_default(data_dir, bad):
    _write(data_dir, '{"geometry": %s}' % bad)
    assert load_settings(data_dir)["geometry"] == DEFAULT_SETTINGS["geometry"]


def test_bad_last_page_type(data_dir):
    _write(data_dir, '{"last_page": 5}')
    assert load_settings(data_dir)["last_page"] == DEFAULT_SETTINGS["last_page"]


def test_save_leaves_no_tmp(data_dir):
    save_settings(data_dir, DEFAULT_SETTINGS)
    assert not os.path.exists(settings_path(data_dir) + ".tmp")


def test_clamp_keeps_visible_window():
    assert clamp_geometry("560x420+150+120", 1920, 1080) == "560x420+150+120"


def test_clamp_offscreen_window_is_pulled_back():
    out = clamp_geometry("560x420+5000+4000", 1920, 1080)
    w, h, x, y = [int(v) for v in out.replace("x", "+").split("+")]
    assert 0 <= x <= 1920 - 100 and 0 <= y <= 1080 - 50


def test_clamp_negative_position_partially_visible_ok():
    """Cok monitorlu kurulumda sol monitor negatif x kullanir; yeterince
    gorunen pencere oldugu gibi birakilmali."""
    assert clamp_geometry("560x420+-300+10", 1920, 1080) == "560x420+-300+10"


def test_clamp_oversized_window_shrinks():
    out = clamp_geometry("9000x9000+0+0", 1920, 1080)
    w, h = [int(v) for v in out.split("+")[0].split("x")]
    assert w <= 1920 and h <= 1080
