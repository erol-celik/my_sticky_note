import pytest

from sticky_note_app.storage.links import find_links


def spans(text):
    return [text[s:e] for s, e in find_links(text)]


def test_simple_http():
    assert spans("bak https://example.com/a?b=1 tamam") == ["https://example.com/a?b=1"]


def test_www():
    assert spans("www.example.com") == ["www.example.com"]


@pytest.mark.parametrize("tail", [".", ",", ";", ":", "!", "?"])
def test_trailing_punctuation_excluded(tail):
    assert spans(f"git https://example.com/x{tail} sonra") == ["https://example.com/x"]


def test_unbalanced_closing_paren_excluded():
    assert spans("(bkz https://example.com/x)") == ["https://example.com/x"]


def test_balanced_parens_kept():
    url = "https://en.wikipedia.org/wiki/Python_(programming_language)"
    assert spans(f"{url} yazisi") == [url]


def test_multiple_links():
    assert spans("https://a.com ve http://b.com.") == ["https://a.com", "http://b.com"]


def test_no_links():
    assert find_links("link yok burada") == []


def test_stops_at_angle_and_quote():
    assert spans('<a href="https://a.com/x">') == ["https://a.com/x"]


def test_offsets_are_character_offsets():
    text = "ğüş https://a.com"
    (s, e), = find_links(text)
    assert text[s:e] == "https://a.com"
