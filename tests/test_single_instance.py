import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows'a ozgu")

from sticky_note_app.platform_win.single_instance import SingleInstance


def test_second_instance_is_detected(tmp_path):
    first = SingleInstance(str(tmp_path / "veri"))
    second = SingleInstance(str(tmp_path / "veri"))
    try:
        assert not first.already_running
        assert second.already_running
    finally:
        second.release()
        first.release()


def test_different_data_dirs_do_not_block_each_other(tmp_path):
    a = SingleInstance(str(tmp_path / "a"))
    b = SingleInstance(str(tmp_path / "b"))
    try:
        assert not a.already_running and not b.already_running
    finally:
        a.release()
        b.release()


def test_can_start_again_after_release(tmp_path):
    first = SingleInstance(str(tmp_path / "veri"))
    first.release()
    again = SingleInstance(str(tmp_path / "veri"))
    try:
        assert not again.already_running
    finally:
        again.release()


def test_show_request_roundtrip(tmp_path):
    first = SingleInstance(str(tmp_path / "veri"))
    second = SingleInstance(str(tmp_path / "veri"))
    try:
        assert not first.consume_show_request()
        second.signal_existing()
        assert first.consume_show_request()
        assert not first.consume_show_request()  # tek seferlik
    finally:
        second.release()
        first.release()
