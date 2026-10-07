import os

from sticky_note_app.storage.pages import (
    list_pages, sanitize_page_name, is_reserved_name, MAX_PAGE_NAME_LENGTH,
)


def _touch(d, name):
    with open(os.path.join(d, name), "w", encoding="utf-8") as f:
        f.write("")


def test_missing_dir_gives_default(tmp_path):
    assert list_pages(str(tmp_path / "yok")) == ["Sayfa 1"]


def test_empty_dir_gives_default(data_dir):
    assert list_pages(data_dir) == ["Sayfa 1"]


def test_lists_sorted(data_dir):
    _touch(data_dir, "b.txt")
    _touch(data_dir, "a.txt")
    assert list_pages(data_dir) == ["a", "b"]


def test_does_not_invent_default_page_when_others_exist(data_dir):
    """Kullanici 'Sayfa 1'i sildiyse (arsivlediyse) hayalet olarak geri gelmemeli."""
    _touch(data_dir, "notlar.txt")
    assert list_pages(data_dir) == ["notlar"]


def test_txt_inside_name_is_kept(data_dir):
    _touch(data_dir, "a.txt b.txt")
    assert list_pages(data_dir) == ["a.txt b"]


def test_ignores_directories_and_non_txt(data_dir):
    os.makedirs(os.path.join(data_dir, "x.txt"))
    os.makedirs(os.path.join(data_dir, "_backups"))
    _touch(data_dir, "settings.json")
    _touch(data_dir, "gercek.txt")
    assert list_pages(data_dir) == ["gercek"]


def test_ignores_tmp_files(data_dir):
    _touch(data_dir, "a.txt.tmp")
    _touch(data_dir, "a.txt")
    assert list_pages(data_dir) == ["a"]


def test_sanitize_keeps_turkish_letters():
    assert sanitize_page_name("Çalışma Notları-1_a") == "Çalışma Notları-1_a"


def test_sanitize_strips_illegal_chars():
    assert sanitize_page_name('a/b\\c:d*e?f"g<h>i|j') == "abcdefghij"


def test_sanitize_trims_dots_and_spaces():
    assert sanitize_page_name("  ad. . ") == "ad"


def test_sanitize_truncates():
    assert len(sanitize_page_name("a" * 500)) == MAX_PAGE_NAME_LENGTH


def test_sanitize_empty_result():
    assert sanitize_page_name("???") == ""


def test_reserved_names():
    assert is_reserved_name("con")
    assert is_reserved_name("COM1")
    assert not is_reserved_name("console")


from sticky_note_app.storage.pages import has_pages, validate_new_page_name


def test_has_pages(data_dir):
    assert not has_pages(data_dir)
    _touch(data_dir, "a.txt")
    assert has_pages(data_dir)


def test_has_pages_missing_dir(tmp_path):
    assert not has_pages(str(tmp_path / "yok"))


def test_validate_ok():
    assert validate_new_page_name("  Notlarım ", ["Baska"]) == ("Notlarım", None)


def test_validate_requires_name():
    assert validate_new_page_name("", [])[0] is None
    assert validate_new_page_name("   ", [])[0] is None
    assert validate_new_page_name(None, [])[0] is None


def test_validate_only_illegal_chars():
    name, err = validate_new_page_name("???", [])
    assert name is None and err


def test_validate_reserved():
    assert validate_new_page_name("con", [])[0] is None


def test_validate_duplicate_is_case_insensitive():
    name, err = validate_new_page_name("NOTLAR", ["notlar"])
    assert name is None and "zaten" in err


def test_validate_sanitizes():
    assert validate_new_page_name("a/b", [])[0] == "ab"
