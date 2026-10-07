"""Tum notlarda arama - Tkinter'dan bagimsiz saf mantik."""
import os
from dataclasses import dataclass

from .note_format import IMAGE_TAG_PATTERN
from .pages import page_names

MAX_SNIPPET = 140


@dataclass(frozen=True)
class SearchHit:
    page: str
    line_no: int    # 1 tabanli; 0 = eslesme not adinda
    text: str


def _snippet(line):
    line = IMAGE_TAG_PATTERN.sub("", line).strip()
    return line if len(line) <= MAX_SNIPPET else line[:MAX_SNIPPET - 1] + "…"


def search_notes(data_dir, query, max_hits=500):
    """Her notun adinda ve satirlarinda buyuk/kucuk harfe duyarsiz arar.
    Sonuclar not sirasina gore (alfabetik), not icinde satir sirasina gore doner."""
    needle = (query or "").strip().casefold()
    if not needle:
        return []
    hits = []
    for page in page_names(data_dir):
        if needle in page.casefold():
            hits.append(SearchHit(page, 0, page))
        path = os.path.join(data_dir, f"{page}.txt")
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        for line_no, line in enumerate(content.splitlines(), start=1):
            visible = IMAGE_TAG_PATTERN.sub("", line)
            if needle in visible.casefold():
                hits.append(SearchHit(page, line_no, _snippet(line)))
                if len(hits) >= max_hits:
                    return hits
    return hits
