"""Sayfa dosyalarinin (.txt) metin+gorsel formatini ayristirma/olusturma.

Bu modul kasitli olarak Tkinter'a hic dokunmuyor - sadece duz metin ve
sozlukler uzerinde calisiyor. Boylece GUI acmadan (pytest ile) test
edilebiliyor.

Dosya bicimi: duz metin + `[RESIM:dosya|olcek]` etiketleri.
"""
import math
import re

IMAGE_TAG_PATTERN = re.compile(r"(\[RESIM:.*?\])")

MIN_IMAGE_SCALE = 0.05
MAX_IMAGE_SCALE = 20.0


def sanitize_scale(value):
    """Bozuk/sonsuz/NaN/negatif olcekleri guvenli araliga ceker."""
    try:
        scale = float(value)
    except (TypeError, ValueError):
        return 1.0
    if not math.isfinite(scale) or scale <= 0:
        return 1.0
    return max(MIN_IMAGE_SCALE, min(scale, MAX_IMAGE_SCALE))


def parse_segments(content):
    """Sayfa metnini sirali (tur, ...) parcalarina ayirir:
      ("text", metin)
      ("image", dosya_adi, olcek)
    Cagiran taraf (NotesMixin.load_notes) bu listeyi gezip metni/gorselleri
    text_area'ya ekler.
    """
    segments = []
    for part in IMAGE_TAG_PATTERN.split(content):
        if part.startswith("[RESIM:") and part.endswith("]"):
            img_tag = part[7:-1]
            if "|" in img_tag:
                filename, scale_str = img_tag.split("|", 1)
                scale = sanitize_scale(scale_str)
            else:
                filename, scale = img_tag, 1.0
            segments.append(("image", filename, scale))
        elif part:
            segments.append(("text", part))
    return segments


def serialize_dump(dump_items, image_info):
    """text_area.dump(...) ciktisini (key, value, index) uclulerinden
    olusan bir liste/iterable olarak alir ve image_info sozlugunu kullanarak
    diske yazilacak duz metni uretir: [RESIM:dosya|olcek] etiketleri.
    """
    out = []
    for key, value, _index in dump_items:
        if key == "text":
            out.append(value)
        elif key == "image":
            info = image_info.get(value, {})
            filename = info.get("filename", "")
            if filename:
                out.append(f"[RESIM:{filename}|{info.get('scale', 1.0)}]")
    return "".join(out)
