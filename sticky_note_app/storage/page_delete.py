"""Sayfa 'silme' (Faz 4) - aslinda KALICI SILME degil, arsivleme.

Kullanicinin yanlislikla bir sayfayi kaybetmesini onlemek icin, silinen
sayfa '_deleted_pages/<sayfa>_<tarih_saat>/' altina (varsa otomatik yedek
klasoruyle birlikte) tasinir. Hicbir dosya gercekten silinmez; geri almak
icin o klasordeki .txt dosyasi DATA_DIR'in kokune elle geri tasinabilir.
"""
import os
import shutil
import time
from dataclasses import dataclass

from .backups import backup_dir_for_page

DELETED_PAGES_SUBDIR = "_deleted_pages"


def archived_pages_dir(data_dir):
    return os.path.join(data_dir, DELETED_PAGES_SUBDIR)


def archive_page(data_dir, page_name):
    """Sayfanin .txt dosyasini (ve varsa otomatik yedek klasorunu)
    _deleted_pages altina tasir. Basariliysa hedef klasor yolunu, sayfa
    dosyasi zaten yoksa None dondurur."""
    src_file = os.path.join(data_dir, f"{page_name}.txt")
    if not os.path.exists(src_file):
        return None

    stamp = time.strftime("%Y%m%d_%H%M%S")
    base_dest = os.path.join(archived_pages_dir(data_dir), f"{page_name}_{stamp}")
    # Ayni saniyede ayni adli sayfa tekrar arsivlenirse oncekini ezmemek icin
    # benzersiz bir klasor adi secilir.
    dest_dir, n = base_dest, 1
    while os.path.exists(dest_dir):
        n += 1
        dest_dir = f"{base_dest}_{n}"
    os.makedirs(dest_dir)

    shutil.move(src_file, os.path.join(dest_dir, f"{page_name}.txt"))

    backups_src = backup_dir_for_page(data_dir, page_name)
    if os.path.exists(backups_src):
        shutil.move(backups_src, os.path.join(dest_dir, "_backups"))

    return dest_dir


@dataclass(frozen=True)
class ArchivedPage:
    name: str       # sayfanin silinmeden onceki adi
    folder: str     # _deleted_pages altindaki klasor
    label: str      # silinme zamani: "2026-09-19 12:02:07"
    mtime: float


def list_archived_pages(data_dir):
    """Arsivlenmis (silinmis) sayfalari, en yeni silinen basta olacak sekilde dondurur."""
    root = archived_pages_dir(data_dir)
    if not os.path.isdir(root):
        return []
    found = []
    for entry in os.listdir(root):
        folder = os.path.join(root, entry)
        if not os.path.isdir(folder):
            continue
        txts = [f for f in os.listdir(folder) if f.endswith(".txt")]
        if not txts:
            continue
        mtime = os.path.getmtime(folder)
        found.append(ArchivedPage(
            name=os.path.splitext(txts[0])[0],
            folder=folder,
            label=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mtime)),
            mtime=mtime,
        ))
    return sorted(found, key=lambda a: a.mtime, reverse=True)


def read_archived_page(archived):
    path = os.path.join(archived.folder, f"{archived.name}.txt")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def restore_archived_page(data_dir, archived, target_name):
    """Arsivlenmis sayfayi (ve varsa yedeklerini) target_name adiyla geri getirir.
    Bu adda bir sayfa varsa FileExistsError firlatir, hicbir seyin ustune yazmaz."""
    dest = os.path.join(data_dir, f"{target_name}.txt")
    if os.path.exists(dest):
        raise FileExistsError(dest)
    shutil.move(os.path.join(archived.folder, f"{archived.name}.txt"), dest)

    backups_src = os.path.join(archived.folder, "_backups")
    backups_dest = backup_dir_for_page(data_dir, target_name)
    if os.path.isdir(backups_src) and not os.path.exists(backups_dest):
        os.makedirs(os.path.dirname(backups_dest), exist_ok=True)
        shutil.move(backups_src, backups_dest)

    try:
        os.rmdir(archived.folder)  # bos kaldiysa kaldir; doluysa (artik yedekler) dokunma
    except OSError:
        pass
    return dest
