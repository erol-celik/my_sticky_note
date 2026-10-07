"""Uygulama genelinde kullanilan sabitler (renkler vb.) ve kaynak yolu yardimcisi."""
import os
import sys

RENK_UST = "#1E3A8A"
RENK_ALT = "#E0F2FE"
YAZI_RENGI = "#0F172A"


def resource_path(relative_path):
    """Uygulamayla birlikte gelen salt-okunur kaynaklarin (assets/icon.png vb.)
    yolu. PyInstaller ile paketlenmisse gecici cikarma klasoru (sys._MEIPASS),
    degilse proje koku baz alinir."""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative_path)
