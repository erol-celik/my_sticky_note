import os
import time

from sticky_note_app.storage import backups
from sticky_note_app.storage.backups import (
    maybe_snapshot, rename_backup_dir, backup_dir_for_page, MAX_BACKUPS_PER_PAGE,
)


def _page(data_dir, name="p", text="icerik"):
    path = os.path.join(data_dir, f"{name}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def _files(data_dir, name="p"):
    d = backup_dir_for_page(data_dir, name)
    return sorted(os.listdir(d)) if os.path.isdir(d) else []


def test_no_backup_when_page_missing(data_dir):
    times = {}
    maybe_snapshot(data_dir, "p", os.path.join(data_dir, "p.txt"), times)
    assert _files(data_dir) == [] and times == {}


def test_first_snapshot_created(data_dir):
    path = _page(data_dir)
    maybe_snapshot(data_dir, "p", path, {})
    files = _files(data_dir)
    assert len(files) == 1
    with open(os.path.join(backup_dir_for_page(data_dir, "p"), files[0]), encoding="utf-8") as f:
        assert f.read() == "icerik"


def test_interval_respected(data_dir):
    path = _page(data_dir)
    times = {}
    maybe_snapshot(data_dir, "p", path, times)
    maybe_snapshot(data_dir, "p", path, times)
    assert len(_files(data_dir)) == 1


def _freeze_clock(monkeypatch, start=1_700_000_000.0):
    """backups.time ile ayni 'time' modulunu paylastigimiz icin gercek
    strftime/localtime once yakalanir; yoksa yama kendini cagirir."""
    real_strftime, real_localtime = time.strftime, time.localtime
    now = [start]
    monkeypatch.setattr(backups.time, "time", lambda: now[0])
    monkeypatch.setattr(backups.time, "strftime",
                        lambda fmt, *a: real_strftime(fmt, *(a or (real_localtime(now[0]),))))
    return now


def test_snapshot_after_interval(data_dir, monkeypatch):
    path = _page(data_dir)
    times = {}
    fake_now = _freeze_clock(monkeypatch)
    maybe_snapshot(data_dir, "p", path, times)
    fake_now[0] += backups.MIN_BACKUP_INTERVAL_SECONDS + 1
    maybe_snapshot(data_dir, "p", path, times)
    assert len(_files(data_dir)) == 2


def test_prune_keeps_newest(data_dir, monkeypatch):
    path = _page(data_dir)
    times = {}
    fake_now = _freeze_clock(monkeypatch)
    for _ in range(MAX_BACKUPS_PER_PAGE + 5):
        maybe_snapshot(data_dir, "p", path, times)
        fake_now[0] += backups.MIN_BACKUP_INTERVAL_SECONDS + 1
    files = _files(data_dir)
    assert len(files) == MAX_BACKUPS_PER_PAGE
    assert files == sorted(files)


def test_rename_moves_dir(data_dir):
    path = _page(data_dir, "eski")
    maybe_snapshot(data_dir, "eski", path, {})
    rename_backup_dir(data_dir, "eski", "yeni")
    assert _files(data_dir, "eski") == []
    assert len(_files(data_dir, "yeni")) == 1


def test_rename_without_backups_is_noop(data_dir):
    rename_backup_dir(data_dir, "yok", "yeni")
    assert _files(data_dir, "yeni") == []


def test_rename_does_not_clobber_existing(data_dir):
    p1, p2 = _page(data_dir, "a"), _page(data_dir, "b")
    maybe_snapshot(data_dir, "a", p1, {})
    maybe_snapshot(data_dir, "b", p2, {})
    rename_backup_dir(data_dir, "a", "b")
    assert len(_files(data_dir, "a")) == 1
    assert len(_files(data_dir, "b")) == 1
