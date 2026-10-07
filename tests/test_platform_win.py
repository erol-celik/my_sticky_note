import ctypes
import queue
import sys
import time
import uuid

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows'a ozgu")

from sticky_note_app.platform_win import autostart
from sticky_note_app.platform_win.hotkey import (
    GlobalHotkey, MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, default_hotkey, format_hotkey,
)

VK_F13 = 0x7C   # gercek klavyelerde yok; test sirasinda kullanicinin yazisina karismaz
VK_CONTROL, VK_MENU, VK_SHIFT = 0x11, 0x12, 0x10
KEYEVENTF_KEYUP = 0x0002


def _press_combo():
    k = ctypes.windll.user32.keybd_event
    order = [VK_CONTROL, VK_MENU, VK_SHIFT, VK_F13]
    for vk in order:
        k(vk, 0, 0, 0)
    for vk in reversed(order):
        k(vk, 0, KEYEVENTF_KEYUP, 0)


def test_default_hotkey_is_alt_plus_something_with_label():
    mods, vk, label = default_hotkey()
    assert mods & MOD_ALT and 1 <= vk <= 254 and label == 'Alt+"'


def test_format_hotkey():
    assert format_hotkey(MOD_CONTROL | MOD_ALT | MOD_SHIFT | MOD_WIN, "Q") == "Ctrl+Alt+Shift+Win+Q"
    assert format_hotkey(MOD_ALT, "F2") == "Alt+F2"


def test_hotkey_fires_callback_and_unregisters():
    got = queue.SimpleQueue()
    hk = GlobalHotkey(lambda: got.put(1))
    if not hk.register(MOD_CONTROL | MOD_ALT | MOD_SHIFT, VK_F13):
        pytest.skip("Bu oturumda kisayol kaydedilemedi (masaustu yok / kombinasyon dolu)")
    try:
        _press_combo()
        assert got.get(timeout=2) == 1
    finally:
        hk.unregister()
    assert not hk.registered
    _press_combo()
    time.sleep(0.3)
    assert got.empty()


def test_second_registration_of_same_combo_fails():
    a, b = GlobalHotkey(lambda: None), GlobalHotkey(lambda: None)
    if not a.register(MOD_CONTROL | MOD_ALT | MOD_SHIFT, VK_F13):
        pytest.skip("Kisayol kaydedilemedi")
    try:
        assert b.register(MOD_CONTROL | MOD_ALT | MOD_SHIFT, VK_F13) is False
    finally:
        a.unregister()
        b.unregister()


def test_register_can_be_changed_and_released_repeatedly():
    hk = GlobalHotkey(lambda: None)
    for _ in range(3):
        if not hk.register(MOD_CONTROL | MOD_ALT | MOD_SHIFT, VK_F13):
            pytest.skip("Kisayol kaydedilemedi")
        hk.unregister()
    assert not hk.registered


def test_autostart_roundtrip_with_private_value_name():
    name = f"MyStickyNoteTest_{uuid.uuid4().hex[:8]}"
    try:
        assert not autostart.is_enabled(name)
        autostart.enable('"C:\\x\\y.exe"', name)
        assert autostart.is_enabled(name)
        autostart.disable(name)
        assert not autostart.is_enabled(name)
        autostart.disable(name)  # olmayan degeri silmek hata vermemeli
    finally:
        autostart.disable(name)


def test_startup_command_only_for_frozen_builds():
    assert autostart.startup_command() is None  # testler kaynak koddan calisir
