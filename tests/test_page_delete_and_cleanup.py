import os

from sticky_note_app.storage.backups import maybe_snapshot, backup_dir_for_page
from sticky_note_app.storage.image_cleanup import (
    find_referenced_images, move_unused_images, UNUSED_SUBDIR,
)
from sticky_note_app.storage.page_delete import archive_page, DELETED_PAGES_SUBDIR


def _write(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def test_archive_missing_page_returns_none(data_dir):
    assert archive_page(data_dir, "yok") is None


def test_archive_moves_page_and_backups(data_dir):
    page = os.path.join(data_dir, "n.txt")
    _write(page, "merhaba")
    maybe_snapshot(data_dir, "n", page, {})
    dest = archive_page(data_dir, "n")
    assert dest and os.path.isfile(os.path.join(dest, "n.txt"))
    assert os.path.isdir(os.path.join(dest, "_backups"))
    assert not os.path.exists(page)
    assert not os.path.exists(backup_dir_for_page(data_dir, "n"))
    assert dest.startswith(os.path.join(data_dir, DELETED_PAGES_SUBDIR))


def test_archive_same_second_twice_does_not_lose_data(data_dir):
    """Ayni saniyede ayni adli iki sayfa arsivlenirse biri digerini ezmemeli."""
    _write(os.path.join(data_dir, "n.txt"), "bir")
    d1 = archive_page(data_dir, "n")
    _write(os.path.join(data_dir, "n.txt"), "iki")
    d2 = archive_page(data_dir, "n")
    assert d1 != d2
    with open(os.path.join(d1, "n.txt"), encoding="utf-8") as f:
        assert f.read() == "bir"


def test_find_referenced_in_active_and_archived(data_dir):
    _write(os.path.join(data_dir, "a.txt"), "x[RESIM:1.png|1.0]y")
    _write(os.path.join(data_dir, DELETED_PAGES_SUBDIR, "b_1", "b.txt"), "[RESIM:2.png|2.0]")
    _write(os.path.join(data_dir, "_backups", "a", "old.txt"), "[RESIM:3.png|1.0]")
    assert find_referenced_images(data_dir) == {"1.png", "2.png"}


def test_move_unused_images(data_dir):
    img_dir = os.path.join(data_dir, "images")
    for n in ("keep.png", "drop.png"):
        _write(os.path.join(img_dir, n))
    moved = move_unused_images(img_dir, {"keep.png"})
    assert moved == ["drop.png"]
    assert os.path.exists(os.path.join(img_dir, "keep.png"))
    assert os.path.exists(os.path.join(img_dir, UNUSED_SUBDIR, "drop.png"))


def test_move_unused_is_idempotent(data_dir):
    img_dir = os.path.join(data_dir, "images")
    _write(os.path.join(img_dir, "drop.png"))
    move_unused_images(img_dir, set())
    assert move_unused_images(img_dir, set()) == []


def test_move_unused_name_collision_does_not_lose_file(data_dir):
    img_dir = os.path.join(data_dir, "images")
    _write(os.path.join(img_dir, UNUSED_SUBDIR, "a.png"), "eski")
    _write(os.path.join(img_dir, "a.png"), "yeni")
    move_unused_images(img_dir, set())
    # iki icerikten biri de kaybolmamali
    remaining = []
    for root, _d, files in os.walk(img_dir):
        for fn in files:
            with open(os.path.join(root, fn), encoding="utf-8") as f:
                remaining.append(f.read())
    assert sorted(remaining) == ["eski", "yeni"]
