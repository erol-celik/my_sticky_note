import os

import pytest

from sticky_note_app.storage.backups import (
    list_backups, restore_from_backup, snapshot_now, snapshot_text, read_backup,
    backup_dir_for_page, MAX_BACKUPS_PER_PAGE,
)
from sticky_note_app.storage.page_delete import (
    archive_page, list_archived_pages, read_archived_page, restore_archived_page,
)


def _w(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def _r(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def test_list_backups_newest_first_with_labels(data_dir):
    d = backup_dir_for_page(data_dir, "n")
    _w(os.path.join(d, "20260101_100000.txt"), "a")
    _w(os.path.join(d, "20260102_110000.txt"), "bb")
    infos = list_backups(data_dir, "n")
    assert [i.label for i in infos] == ["2026-01-02 11:00:00", "2026-01-01 10:00:00"]
    assert infos[0].size == 2


def test_list_backups_empty(data_dir):
    assert list_backups(data_dir, "yok") == []


def test_snapshot_now_ignores_interval_and_never_collides(data_dir):
    page = os.path.join(data_dir, "n.txt")
    _w(page, "v")
    a = snapshot_now(data_dir, "n", page)
    b = snapshot_now(data_dir, "n", page)
    assert a != b and len(list_backups(data_dir, "n")) == 2


def test_snapshot_now_missing_file(data_dir):
    assert snapshot_now(data_dir, "n", os.path.join(data_dir, "yok.txt")) is None


def test_snapshot_text(data_dir):
    p = snapshot_text(data_dir, "n", "diskte olmayan metin")
    assert _r(p) == "diskte olmayan metin"


def test_restore_replaces_content_and_keeps_current_as_backup(data_dir):
    page = os.path.join(data_dir, "n.txt")
    _w(page, "ESKI")
    old = snapshot_now(data_dir, "n", page)
    _w(page, "YENI")
    restore_from_backup(data_dir, "n", old)
    assert _r(page) == "ESKI"
    # geri yukleme geri alinabilir: onceki hal de yedeklendi
    assert "YENI" in [read_backup(i.path) for i in list_backups(data_dir, "n")]


def test_restore_of_oldest_backup_survives_pruning(data_dir):
    page = os.path.join(data_dir, "n.txt")
    _w(page, "EN-ESKI")
    oldest = snapshot_now(data_dir, "n", page)
    for i in range(MAX_BACKUPS_PER_PAGE - 1):
        _w(page, f"v{i}")
        snapshot_now(data_dir, "n", page)
    _w(page, "SU-AN")
    # restore, mevcut hali yedekleyip budama yaparken en eski yedegi silebilir
    restore_from_backup(data_dir, "n", oldest)
    assert _r(page) == "EN-ESKI"


def test_archived_pages_listing_and_restore(data_dir):
    page = os.path.join(data_dir, "silinen.txt")
    _w(page, "icerik")
    snapshot_now(data_dir, "silinen", page)
    archive_page(data_dir, "silinen")
    (entry,) = list_archived_pages(data_dir)
    assert entry.name == "silinen" and read_archived_page(entry) == "icerik"

    dest = restore_archived_page(data_dir, entry, "geri geldi")
    assert _r(dest) == "icerik"
    assert list_backups(data_dir, "geri geldi")      # yedekleri de geldi
    assert list_archived_pages(data_dir) == []       # arsiv klasoru temizlendi


def test_restore_archived_refuses_to_overwrite(data_dir):
    _w(os.path.join(data_dir, "a.txt"), "1")
    archive_page(data_dir, "a")
    _w(os.path.join(data_dir, "a.txt"), "2")
    (entry,) = list_archived_pages(data_dir)
    with pytest.raises(FileExistsError):
        restore_archived_page(data_dir, entry, "a")
    assert _r(os.path.join(data_dir, "a.txt")) == "2"
    assert len(list_archived_pages(data_dir)) == 1


def test_archived_listing_ignores_junk(data_dir):
    os.makedirs(os.path.join(data_dir, "_deleted_pages", "bos_klasor"))
    _w(os.path.join(data_dir, "_deleted_pages", "dosya.txt"))
    assert list_archived_pages(data_dir) == []
