"""Sayfa (.txt dosyasi) listeleme ve isim dogrulama mantigi.

Orijinal tek-dosyalik uygulamada get_pages() ve rename_current_page()
icine gomulmus sanitizasyon kodu buraya, Tkinter'dan bagimsiz saf
fonksiyonlar olarak tasindi. Davranis BIREBIR AYNI.
"""
import os

# Windows'ta dosya adi olarak kullanilamayan ayrilmis cihaz isimleri
WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}
MAX_PAGE_NAME_LENGTH = 80
DEFAULT_PAGE = "Sayfa 1"
SORT_ALPHA = "alpha"
SORT_RECENT = "recent"


def page_names(data_dir):
    """DATA_DIR kokundeki *.txt dosyalarinin (uzantisiz) alfabetik listesi (bos olabilir)."""
    if not os.path.isdir(data_dir):
        return []
    pages = []
    for fname in os.listdir(data_dir):
        stem, ext = os.path.splitext(fname)
        if ext == ".txt" and os.path.isfile(os.path.join(data_dir, fname)):
            pages.append(stem)
    return sorted(pages)


def has_pages(data_dir):
    """Diskte en az bir not var mi? Yoksa uygulama kullanicidan ilk notun
    adini ister (hazir 'Sayfa 1' dayatilmaz)."""
    return bool(page_names(data_dir))


def list_pages(data_dir, sort=SORT_ALPHA):
    """Notlarin listesi. sort='recent' ise en son degistirilen basta olur.
    Hic sayfa yoksa varsayilan sayfa adi doner; ama baska sayfalar varken
    kullanicinin sildigi/arsivledigi 'Sayfa 1' hayalet olarak geri eklenmez."""
    pages = page_names(data_dir)
    if sort == SORT_RECENT:
        def mtime(name):
            try:
                return os.path.getmtime(os.path.join(data_dir, f"{name}.txt"))
            except OSError:
                return 0.0
        pages.sort(key=lambda n: (-mtime(n), n.casefold()))
    return pages or [DEFAULT_PAGE]


def sanitize_page_name(raw_name):
    """Sayfa adi olarak izin verilen karakterleri filtreler, Windows'ta
    dosya adi sonunda olamayacak nokta/bosluklari kirpar ve asiri uzun
    isimleri kisaltir."""
    name = "".join(c for c in raw_name if c.isalnum() or c in " _-")
    name = name.strip(" .")
    if len(name) > MAX_PAGE_NAME_LENGTH:
        name = name[:MAX_PAGE_NAME_LENGTH].strip(" .")
    return name


def is_reserved_name(name):
    return name.upper() in WINDOWS_RESERVED_NAMES


def validate_new_page_name(raw_name, existing_pages):
    """Yeni not adi dogrulamasi. (temiz_ad, None) ya da (None, hata_mesaji)
    doner. Windows dosya sistemi buyuk/kucuk harfe duyarsiz oldugu icin
    'Notlar' ile 'notlar' ayni sayilir."""
    raw = (raw_name or "").strip()
    if not raw:
        return None, "Bir isim girmelisiniz"
    name = sanitize_page_name(raw)
    if not name:
        return None, "Geçerli karakter yok (harf, rakam, boşluk, _ ve - kullanın)"
    if is_reserved_name(name):
        return None, "Bu isim kullanılamaz"
    if name.casefold() in {p.casefold() for p in existing_pages}:
        return None, "Bu isimde bir not zaten var"
    return name, None
