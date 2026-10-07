"""Kullanici ayarlarinin (pencere konumu/boyutu, son sayfa, zoom) kalici
olarak saklanmasi.

JSON dosyasi bozuksa, eksikse, yanlis tipte deger iceriyorsa ya da hic
yoksa guvenli varsayilanlara donulur - uygulama ASLA bu yuzden acilmayi
reddetmez ya da hata vermez.
"""
import json
import math
import os
import re

from .atomic_io import atomic_write

SETTINGS_FILENAME = "settings.json"

MIN_ZOOM = 0.5
MAX_ZOOM = 3.0
MIN_WINDOW_W, MIN_WINDOW_H = 350, 250
VISIBLE_MARGIN_X = 100  # pencerenin en az bu kadar genisligi ekranda kalmali
VISIBLE_MARGIN_Y = 50

SORT_MODES = ("recent", "alpha")

DEFAULT_SETTINGS = {
    "geometry": "560x420+150+120",
    "zoom_level": 1.0,
    "last_page": "Sayfa 1",
    "sort": "recent",   # "recent": son degistirilen basta, "alpha": alfabetik
    "hotkey": None,     # None = varsayilan (Alt + '"'); {"mods": int, "vk": int, "label": str}
}

# Tk "560x420+150+120" ya da cok monitorde "560x420+-300+10" uretir.
_GEOMETRY_RE = re.compile(r"^(\d+)x(\d+)([+-]-?\d+)([+-]-?\d+)$")


def settings_path(data_dir):
    return os.path.join(data_dir, SETTINGS_FILENAME)


def _offset(token):
    """"+150" -> 150, "+-300" -> -300, "-5" -> -5"""
    sign, rest = token[0], int(token[1:])
    return -rest if sign == "-" else rest


def _parse_geometry(value):
    if not isinstance(value, str):
        return None
    m = _GEOMETRY_RE.match(value.strip())
    if not m:
        return None
    w, h = int(m.group(1)), int(m.group(2))
    if w <= 0 or h <= 0:
        return None
    return w, h, _offset(m.group(3)), _offset(m.group(4))


def clamp_geometry(geometry, screen_w, screen_h, origin_x=0, origin_y=0):
    """Pencereyi (sanal) ekrana sigdirir: asiri buyukse kucultur, tamamen
    ekran disinda kalmissa (monitor degisikligi vb.) gorunur bolgeye ceker.
    Cok monitorlu kurulumlarda (origin_x/origin_y negatif olabilir) ikincil
    monitordeki konum yeterince gorunuyorsa korunur. Gecersiz girdide
    varsayilan geometri doner."""
    parsed = _parse_geometry(geometry)
    if parsed is None:
        return DEFAULT_SETTINGS["geometry"]
    w, h, x, y = parsed
    w = max(MIN_WINDOW_W, min(w, screen_w))
    h = max(MIN_WINDOW_H, min(h, screen_h))
    x = max(origin_x + VISIBLE_MARGIN_X - w, min(x, origin_x + screen_w - VISIBLE_MARGIN_X))
    y = max(origin_y, min(y, origin_y + screen_h - VISIBLE_MARGIN_Y))
    return f"{w}x{h}+{x}+{y}"


def _valid_zoom(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value):
        return None
    return float(max(MIN_ZOOM, min(value, MAX_ZOOM)))


def _valid_hotkey(value):
    """{"mods": 0-15 (Alt=1, Ctrl=2, Shift=4, Win=8), "vk": 1-254, "label": str} ya da None."""
    if not isinstance(value, dict):
        return None
    mods, vk, label = value.get("mods"), value.get("vk"), value.get("label")
    ints_ok = all(isinstance(v, int) and not isinstance(v, bool) for v in (mods, vk))
    if not ints_ok or not (0 <= mods <= 15) or not (1 <= vk <= 254):
        return None
    if not isinstance(label, str) or not label.strip():
        return None
    return {"mods": mods, "vk": vk, "label": label.strip()}


def _validated(data):
    settings = dict(DEFAULT_SETTINGS)
    if data.get("sort") in SORT_MODES:
        settings["sort"] = data["sort"]
    settings["hotkey"] = _valid_hotkey(data.get("hotkey"))
    if _parse_geometry(data.get("geometry")) is not None:
        settings["geometry"] = data["geometry"].strip()
    zoom = _valid_zoom(data.get("zoom_level"))
    if zoom is not None:
        settings["zoom_level"] = zoom
    last_page = data.get("last_page")
    if isinstance(last_page, str) and last_page.strip():
        settings["last_page"] = last_page
    return settings


def load_settings(data_dir):
    path = settings_path(data_dir)
    if not os.path.exists(path):
        return dict(DEFAULT_SETTINGS)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return dict(DEFAULT_SETTINGS)  # bozuk/okunamayan dosya
    if not isinstance(data, dict):
        return dict(DEFAULT_SETTINGS)
    return _validated(data)


def save_settings(data_dir, settings):
    payload = _validated(settings)
    atomic_write(settings_path(data_dir), json.dumps(payload, ensure_ascii=False, indent=2))
