"""Hafif otomatik surum gecmisi.

Her kayitta DEGIL, makul araliklarla (varsayilan: 5 dakika) mevcut
(henuz uzerine yazilmamis) sayfa icerigini "my_sticky_data/_backups/<sayfa>/"
altina zaman damgali bir kopya olarak alir. Sayfa basina en fazla
MAX_BACKUPS_PER_PAGE kopya tutulur, fazlasi (sadece KENDI olusturdugumuz
eski yedekler) silinir.

Bu modul kullanicinin asil .txt/gorsel dosyalarina yalnizca kullanici
acikca "yedekten geri yukle" dediginde dokunur; o durumda bile once mevcut
hali de yedeklenir, yani geri yukleme geri alinabilir.

"_backups" klasoru DATA_DIR'in koku degil bir ALT klasoru oldugu icin
storage.pages.list_pages() bunu sayfa sanip listeye eklemez.
"""
import os
import shutil
import time
from dataclasses import dataclass

from .atomic_io import atomic_write

BACKUP_SUBDIR = "_backups"
MAX_BACKUPS_PER_PAGE = 10
MIN_BACKUP_INTERVAL_SECONDS = 300  # 5 dakika


@dataclass(frozen=True)
class BackupInfo:
    path: str
    label: str      # "2026-09-19 12:02:07"
    mtime: float
    size: int


def backup_dir_for_page(data_dir, page_name):
    return os.path.join(data_dir, BACKUP_SUBDIR, page_name)


def _unique_dest(backup_dir):
    stamp = time.strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(backup_dir, f"{stamp}.txt")
    n = 1
    while os.path.exists(dest):
        n += 1
        dest = os.path.join(backup_dir, f"{stamp}_{n}.txt")
    return dest


def snapshot_now(data_dir, page_name, current_file_path):
    """Zaman araligina bakmadan mevcut dosyayi yedekler. Dosya yoksa None."""
    if not os.path.exists(current_file_path):
        return None
    backup_dir = backup_dir_for_page(data_dir, page_name)
    os.makedirs(backup_dir, exist_ok=True)
    dest = _unique_dest(backup_dir)
    shutil.copyfile(current_file_path, dest)
    _prune_old_backups(backup_dir)
    return dest


def snapshot_text(data_dir, page_name, text):
    """Verilen metni (ornegin kullanicinin henuz diske yazilmamis hali) yedek olarak saklar."""
    backup_dir = backup_dir_for_page(data_dir, page_name)
    os.makedirs(backup_dir, exist_ok=True)
    dest = _unique_dest(backup_dir)
    atomic_write(dest, text)
    _prune_old_backups(backup_dir)
    return dest


def maybe_snapshot(data_dir, page_name, current_file_path, last_backup_times):
    """Yeterince zaman gectiyse (last_backup_times[page_name] kontrolu),
    diskteki MEVCUT (henuz kaydedilmemis yeni icerikle degismemis) halini
    yedekler. current_file_path henuz yoksa hicbir sey yapmaz."""
    if not os.path.exists(current_file_path):
        return

    now = time.time()
    last = last_backup_times.get(page_name, 0)
    if now - last < MIN_BACKUP_INTERVAL_SECONDS:
        return

    if snapshot_now(data_dir, page_name, current_file_path):
        last_backup_times[page_name] = now


def _prune_old_backups(backup_dir):
    files = sorted(f for f in os.listdir(backup_dir) if f.endswith(".txt"))
    excess = len(files) - MAX_BACKUPS_PER_PAGE
    for old_file in files[:max(0, excess)]:
        try:
            os.remove(os.path.join(backup_dir, old_file))
        except OSError:
            pass


def list_backups(data_dir, page_name):
    """Sayfanin yedeklerini (en yeni basta) dondurur."""
    backup_dir = backup_dir_for_page(data_dir, page_name)
    if not os.path.isdir(backup_dir):
        return []
    infos = []
    for fname in sorted((f for f in os.listdir(backup_dir) if f.endswith(".txt")), reverse=True):
        path = os.path.join(backup_dir, fname)
        try:
            stat = os.stat(path)
        except OSError:
            continue
        infos.append(BackupInfo(path, _label_from_name(fname, stat.st_mtime), stat.st_mtime, stat.st_size))
    return infos


def _label_from_name(fname, fallback_mtime):
    try:
        parsed = time.strptime(fname[:15], "%Y%m%d_%H%M%S")
        return time.strftime("%Y-%m-%d %H:%M:%S", parsed)
    except ValueError:
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(fallback_mtime))


def read_backup(backup_path):
    with open(backup_path, "r", encoding="utf-8") as f:
        return f.read()


def restore_from_backup(data_dir, page_name, backup_path):
    """Sayfayi secilen yedegin icerigiyle degistirir. Mevcut hali once yedeklenir
    (geri yukleme de geri alinabilsin); yedek icerigi, budama onu silmeden once okunur."""
    content = read_backup(backup_path)
    page_file = os.path.join(data_dir, f"{page_name}.txt")
    snapshot_now(data_dir, page_name, page_file)
    atomic_write(page_file, content)
    return content


def rename_backup_dir(data_dir, old_page_name, new_page_name):
    """Sayfa yeniden adlandirildiginda, o sayfanin yedek klasoru de
    (varsa) yeni isimle eslessin diye tasinir. Yedek klasoru yoksa
    (hic yedek alinmamissa) hicbir sey yapmaz."""
    old_dir = backup_dir_for_page(data_dir, old_page_name)
    new_dir = backup_dir_for_page(data_dir, new_page_name)
    if not os.path.exists(old_dir):
        return
    # Windows'ta sadece buyuk/kucuk harf degisimi ("abc" -> "ABC") icin
    # new_dir "mevcut" gorunur ama ayni klasordur; bu durumda tasima serbest.
    same_dir = os.path.normcase(old_dir) == os.path.normcase(new_dir)
    if same_dir or not os.path.exists(new_dir):
        os.rename(old_dir, new_dir)
