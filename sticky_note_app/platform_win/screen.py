"""Sanal ekran (tum monitorlerin birlesimi) olculeri."""
import ctypes

SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79


def virtual_screen(fallback_w, fallback_h):
    """(x, y, genislik, yukseklik) dondurur. Windows disinda ya da sorgu
    basarisiz olursa birincil ekran olculeriyle (0, 0, w, h) doner."""
    try:
        get = ctypes.windll.user32.GetSystemMetrics
        x, y = get(SM_XVIRTUALSCREEN), get(SM_YVIRTUALSCREEN)
        w, h = get(SM_CXVIRTUALSCREEN), get(SM_CYVIRTUALSCREEN)
        if w > 0 and h > 0:
            return x, y, w, h
    except Exception:
        pass
    return 0, 0, fallback_w, fallback_h
