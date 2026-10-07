"""Metin icindeki baglantilari (URL) bulma - Tkinter'dan bagimsiz saf mantik.

Bir cumlenin sonundaki noktalama (nokta, virgul, kapanan parantez...)
baglantinin parcasi sayilmaz; ama Vikipedi tarzi dengeli parantezler
(.../Python_(programming_language)) korunur.
"""
import re

_URL_RE = re.compile(r'(?:https?://|www\.)[^\s<>"]+')
_TRAILING_PUNCT = ".,;:!?'"
_PAIRS = {")": "(", "]": "["}


def _trim_end(url):
    while url:
        last = url[-1]
        if last in _TRAILING_PUNCT:
            url = url[:-1]
        elif last in _PAIRS and url.count(last) > url.count(_PAIRS[last]):
            url = url[:-1]
        else:
            break
    return url


def find_links(text):
    """text icindeki baglantilarin (baslangic, bitis) karakter ofsetlerini
    sirayla dondurur."""
    spans = []
    for m in _URL_RE.finditer(text):
        url = _trim_end(m.group(0))
        # "http://" ya da "www." tek basina baglanti degildir
        if url.lower() in ("http://", "https://", "www."):
            continue
        spans.append((m.start(), m.start() + len(url)))
    return spans
