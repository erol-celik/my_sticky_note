import os

import pytest

from sticky_note_app.storage import atomic_io
from sticky_note_app.storage.atomic_io import atomic_write


def test_writes_utf8(tmp_path):
    p = tmp_path / "a.txt"
    atomic_write(str(p), "çğıöşü ✓")
    assert p.read_text(encoding="utf-8") == "çğıöşü ✓"


def test_overwrites_and_leaves_no_tmp(tmp_path):
    p = tmp_path / "a.txt"
    atomic_write(str(p), "bir")
    atomic_write(str(p), "iki")
    assert p.read_text(encoding="utf-8") == "iki"
    assert os.listdir(tmp_path) == ["a.txt"]


def test_newlines_are_not_translated(tmp_path):
    """Windows'ta '\\n' dosyaya '\\r\\n' yazilmamali; yoksa her kayitta satir sonlari sisiyor."""
    p = tmp_path / "a.txt"
    atomic_write(str(p), "a\nb")
    assert p.read_bytes() == b"a\nb"


def test_failure_keeps_original(tmp_path, monkeypatch):
    p = tmp_path / "a.txt"
    atomic_write(str(p), "orijinal")

    def boom(*a, **k):
        raise OSError("disk dolu")

    monkeypatch.setattr(atomic_io.os, "replace", boom)
    with pytest.raises(OSError):
        atomic_write(str(p), "yeni")
    assert p.read_text(encoding="utf-8") == "orijinal"
    assert sorted(os.listdir(tmp_path)) == ["a.txt"]  # .tmp temizlenmis olmali
