from sticky_note_app.storage.note_format import parse_segments, serialize_dump


def test_plain_text():
    assert parse_segments("merhaba") == [("text", "merhaba")]


def test_empty():
    assert parse_segments("") == []


def test_image_with_scale():
    assert parse_segments("a[RESIM:x.png|1.5]b") == [
        ("text", "a"), ("image", "x.png", 1.5), ("text", "b")
    ]


def test_image_without_scale():
    assert parse_segments("[RESIM:x.png]") == [("image", "x.png", 1.0)]


def test_consecutive_images():
    segs = parse_segments("[RESIM:a.png|1.0][RESIM:b.png|2.0]")
    assert segs == [("image", "a.png", 1.0), ("image", "b.png", 2.0)]


def test_bad_scale_falls_back():
    assert parse_segments("[RESIM:x.png|abc]") == [("image", "x.png", 1.0)]


def test_nonfinite_or_nonpositive_scale_is_sanitized():
    for bad in ("nan", "inf", "-inf", "0", "-2", "0.0"):
        (_, _, scale), = parse_segments(f"[RESIM:x.png|{bad}]")
        assert 0.05 <= scale <= 20, bad


def test_huge_scale_is_clamped():
    (_, _, scale), = parse_segments("[RESIM:x.png|9999]")
    assert scale <= 20


def test_roundtrip():
    info = {"I1": {"filename": "a.png", "scale": 1.25}}
    dump = [("text", "x ", "1.0"), ("image", "I1", "1.2"), ("text", " y", "1.3")]
    out = serialize_dump(dump, info)
    assert out == "x [RESIM:a.png|1.25] y"
    assert parse_segments(out) == [
        ("text", "x "), ("image", "a.png", 1.25), ("text", " y")
    ]


def test_serialize_skips_unknown_image():
    assert serialize_dump([("image", "nope", "1.0")], {}) == ""


def test_serialize_ignores_other_dump_keys():
    dump = [("tagon", "sel", "1.0"), ("text", "a", "1.0"), ("tagoff", "sel", "1.1")]
    assert serialize_dump(dump, {}) == "a"
