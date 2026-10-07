import os

import pytest
from PIL import Image

from sticky_note_app.storage.pages import list_pages
from sticky_note_app.storage.search import search_notes
from sticky_note_app.storage.transfer import export_page, import_page, find_exported_note


def _w(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def _png(path, color):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.new("RGB", (8, 8), color).save(path)


# ---- arama -----------------------------------------------------------------
def test_search_finds_lines_across_notes_case_insensitive(data_dir):
    _w(os.path.join(data_dir, "a.txt"), "Elma\narmut\nBir ELMA daha")
    _w(os.path.join(data_dir, "b.txt"), "portakal")
    hits = search_notes(data_dir, "elma")
    assert [(h.page, h.line_no) for h in hits] == [("a", 1), ("a", 3)]


def test_search_turkish_and_note_name(data_dir):
    _w(os.path.join(data_dir, "Çalışma.txt"), "ŞEKER al")
    assert [h.line_no for h in search_notes(data_dir, "çalışma")] == [0]
    assert [h.line_no for h in search_notes(data_dir, "şeker")] == [1]


def test_search_ignores_image_tags_and_blank_query(data_dir):
    _w(os.path.join(data_dir, "a.txt"), "x [RESIM:elma.png|1.0] y")
    assert search_notes(data_dir, "elma") == []
    assert search_notes(data_dir, "   ") == []
    assert search_notes(data_dir, "") == []


def test_search_skips_subfolders_and_limits(data_dir):
    _w(os.path.join(data_dir, "_backups", "a", "1.txt"), "gizli kelime")
    _w(os.path.join(data_dir, "a.txt"), "\n".join(["kelime"] * 50))
    hits = search_notes(data_dir, "kelime", max_hits=10)
    assert len(hits) == 10 and all(h.page == "a" for h in hits)


# ---- siralama --------------------------------------------------------------
def test_recent_sort_orders_by_mtime(data_dir):
    for i, n in enumerate(("a", "b", "c")):
        p = os.path.join(data_dir, f"{n}.txt")
        _w(p)
        os.utime(p, (1_700_000_000 + i * 100, 1_700_000_000 + i * 100))
    assert list_pages(data_dir, "recent") == ["c", "b", "a"]
    assert list_pages(data_dir, "alpha") == ["a", "b", "c"]


# ---- disa / ice aktarma ----------------------------------------------------
def test_export_bundles_note_with_its_images(data_dir, tmp_path):
    img_dir = os.path.join(data_dir, "images")
    _png(os.path.join(img_dir, "1.png"), "red")
    _png(os.path.join(img_dir, "kullanilmayan.png"), "blue")
    _w(os.path.join(data_dir, "not.txt"), "a[RESIM:1.png|1.5]b[RESIM:yok.png|1.0]")
    os.makedirs(tmp_path / "out")
    folder, missing = export_page(data_dir, img_dir, "not", str(tmp_path / "out"))
    assert sorted(os.listdir(os.path.join(folder, "images"))) == ["1.png"]
    assert missing == ["yok.png"]
    assert find_exported_note(folder).endswith("not.txt")


def test_export_twice_does_not_overwrite(data_dir, tmp_path):
    _w(os.path.join(data_dir, "n.txt"), "1")
    os.makedirs(tmp_path / "out")
    f1, _ = export_page(data_dir, os.path.join(data_dir, "images"), "n", str(tmp_path / "out"))
    f2, _ = export_page(data_dir, os.path.join(data_dir, "images"), "n", str(tmp_path / "out"))
    assert f1 != f2 and os.path.isdir(f1) and os.path.isdir(f2)


def test_roundtrip_into_another_data_dir(data_dir, tmp_path):
    img_dir = os.path.join(data_dir, "images")
    _png(os.path.join(img_dir, "1.png"), "red")
    _w(os.path.join(data_dir, "not.txt"), "merhaba [RESIM:1.png|2.0] dunya")
    os.makedirs(tmp_path / "out")
    folder, _ = export_page(data_dir, img_dir, "not", str(tmp_path / "out"))

    other = str(tmp_path / "baska" / "my_sticky_data")
    os.makedirs(other)
    dest, missing = import_page(folder, other, os.path.join(other, "images"), "tasinan")
    assert missing == []
    with open(dest, encoding="utf-8") as f:
        assert f.read() == "merhaba [RESIM:1.png|2.0] dunya"
    assert os.path.isfile(os.path.join(other, "images", "1.png"))


def test_import_clash_with_different_image_renames_instead_of_overwriting(data_dir, tmp_path):
    src_data = str(tmp_path / "src")
    _png(os.path.join(src_data, "images", "1.png"), "red")
    _w(os.path.join(src_data, "n.txt"), "[RESIM:1.png|1.0]")
    os.makedirs(tmp_path / "out")
    folder, _ = export_page(src_data, os.path.join(src_data, "images"), "n", str(tmp_path / "out"))
    # hedefte ayni adli FARKLI bir gorsel var
    img_dir = os.path.join(data_dir, "images")
    _png(os.path.join(img_dir, "1.png"), "green")
    with open(os.path.join(img_dir, "1.png"), "rb") as f:
        original = f.read()

    dest, _ = import_page(folder, data_dir, img_dir, "yeni")
    with open(os.path.join(img_dir, "1.png"), "rb") as f:
        assert f.read() == original                      # ezilmedi
    with open(dest, encoding="utf-8") as f:
        tag = f.read()
    new_name = tag[len("[RESIM:"):tag.index("|")]
    assert new_name != "1.png" and os.path.isfile(os.path.join(img_dir, new_name))


def test_import_identical_image_is_reused(data_dir, tmp_path):
    img_dir = os.path.join(data_dir, "images")
    _png(os.path.join(img_dir, "1.png"), "red")
    _w(os.path.join(data_dir, "n.txt"), "[RESIM:1.png|1.0]")
    os.makedirs(tmp_path / "out")
    folder, _ = export_page(data_dir, img_dir, "n", str(tmp_path / "out"))
    dest, _ = import_page(folder, data_dir, img_dir, "kopya")
    with open(dest, encoding="utf-8") as f:
        assert f.read() == "[RESIM:1.png|1.0]"
    assert os.listdir(img_dir) == ["1.png"]


def test_import_refuses_existing_name_and_empty_folder(data_dir, tmp_path):
    _w(os.path.join(data_dir, "n.txt"), "1")
    os.makedirs(tmp_path / "out")
    folder, _ = export_page(data_dir, os.path.join(data_dir, "images"), "n", str(tmp_path / "out"))
    with pytest.raises(FileExistsError):
        import_page(folder, data_dir, os.path.join(data_dir, "images"), "n")
    empty = tmp_path / "bos"
    empty.mkdir()
    with pytest.raises(FileNotFoundError):
        import_page(str(empty), data_dir, os.path.join(data_dir, "images"), "x")
