"""Notu, kullandigi gorsellerle birlikte bir KLASOR olarak disa/ice aktarma.

Bir not tek basina tasinirsa icindeki gorseller (images/ klasorunde ayri
duruyor) kaybolur. Burada not, kendi gorselleriyle ayni klasore konur:

    <hedef>/<not adi>/
        <not adi>.txt
        images/<gorsel dosyalari>

Zip/bulut yok; klasoru istediginiz gibi kopyalayip tasiyabilirsiniz. Ice
aktarirken ayni adli ama FARKLI icerikli bir gorsel varsa mevcut gorselin
ustune yazilmaz, ice aktarilan gorsele yeni bir ad verilir.
"""
import filecmp
import os
import shutil
import time

from .atomic_io import atomic_write
from .note_format import parse_segments

IMAGES_SUBDIR = "images"


def _read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _referenced_images(content):
    seen = []
    for seg in parse_segments(content):
        if seg[0] == "image" and seg[1] not in seen:
            seen.append(seg[1])
    return seen


def _unique_dir(parent, name):
    path, n = os.path.join(parent, name), 1
    while os.path.exists(path):
        n += 1
        path = os.path.join(parent, f"{name} ({n})")
    return path


def export_page(data_dir, img_dir, page_name, dest_root):
    """Notu dest_root/<not adi>/ altina gorselleriyle yazar. (klasor, eksik_gorseller) doner."""
    content = _read(os.path.join(data_dir, f"{page_name}.txt"))
    folder = _unique_dir(dest_root, page_name)
    os.makedirs(os.path.join(folder, IMAGES_SUBDIR))

    missing = []
    for filename in _referenced_images(content):
        src = os.path.join(img_dir, filename)
        if os.path.isfile(src):
            shutil.copyfile(src, os.path.join(folder, IMAGES_SUBDIR, filename))
        else:
            missing.append(filename)
    atomic_write(os.path.join(folder, f"{page_name}.txt"), content)
    return folder, missing


def find_exported_note(folder):
    """Klasorde disa aktarilmis notun .txt dosyasini bulur; yoksa None."""
    if not os.path.isdir(folder):
        return None
    txts = sorted(f for f in os.listdir(folder) if f.endswith(".txt"))
    return os.path.join(folder, txts[0]) if txts else None


def _free_image_name(img_dir, filename):
    stem, ext = os.path.splitext(filename)
    n = 1
    while True:
        candidate = f"{stem}_{int(time.time() * 1000)}_{n}{ext}"
        if not os.path.exists(os.path.join(img_dir, candidate)):
            return candidate
        n += 1


def import_page(folder, data_dir, img_dir, new_name):
    """Disa aktarilmis not klasorunu data_dir/<new_name>.txt olarak iceri alir.
    (yazilan_dosya, eksik_gorseller) doner. Ayni adli not varsa FileExistsError."""
    txt_path = find_exported_note(folder)
    if txt_path is None:
        raise FileNotFoundError(f"Klasorde not (.txt) bulunamadi: {folder}")
    dest = os.path.join(data_dir, f"{new_name}.txt")
    if os.path.exists(dest):
        raise FileExistsError(dest)

    os.makedirs(img_dir, exist_ok=True)
    renames, missing = {}, []
    for filename in _referenced_images(_read(txt_path)):
        src = os.path.join(folder, IMAGES_SUBDIR, filename)
        if not os.path.isfile(src):
            missing.append(filename)
            continue
        target = os.path.join(img_dir, filename)
        if os.path.exists(target) and not filecmp.cmp(src, target, shallow=False):
            filename_new = _free_image_name(img_dir, filename)
            renames[filename] = filename_new
            shutil.copyfile(src, os.path.join(img_dir, filename_new))
        elif not os.path.exists(target):
            shutil.copyfile(src, target)

    parts = []
    for seg in parse_segments(_read(txt_path)):
        if seg[0] == "text":
            parts.append(seg[1])
        else:
            _, filename, scale = seg
            parts.append(f"[RESIM:{renames.get(filename, filename)}|{scale}]")
    atomic_write(dest, "".join(parts))
    return dest, missing
