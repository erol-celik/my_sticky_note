"""Uygulama logosunu (assets/icon.png ve assets/icon.ico) uretir.

Kullanim:  python tools/make_icon.py

Mavi gradyan yuvarlak-kare zemin uzerinde, pastel kapakli, spiralli
sevimli bir defter cizer. 1024 px'te cizilip kucultuldugu icin kenarlar
puruzsuz cikar.
"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

S = 1024
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets")

BG_TOP = (125, 185, 255)
BG_BOTTOM = (52, 104, 214)
COVER = (255, 166, 190)        # pastel pembe kapak
COVER_SHADE = (247, 140, 170)
PAGES = (255, 250, 236)        # krem sayfalar
PAGE_EDGE = (236, 226, 204)
LABEL = (255, 255, 255)
LINE = (178, 208, 250)
RING = (250, 252, 255)
RING_EDGE = (150, 170, 205)
HEART = (255, 120, 150)


def vertical_gradient(size, top, bottom):
    base = Image.new("RGB", (1, size))
    px = base.load()
    for y in range(size):
        t = y / (size - 1)
        px[0, y] = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    return base.resize((size, size))


def rounded_mask(size, radius):
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return mask


def heart_polygon(cx, cy, r, steps=120):
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * r / 17, cy + y * r / 17))
    return pts


def draw_notebook():
    """Defteri seffaf bir katmana, egimsiz olarak cizer."""
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    left, top, right, bottom = 262, 168, 772, 860

    # sayfa kenari (kapagin arkasinda, sag ve altta hafifce gorunur)
    d.rounded_rectangle((left + 22, top + 26, right + 30, bottom + 22), radius=56, fill=PAGE_EDGE)
    d.rounded_rectangle((left + 14, top + 16, right + 20, bottom + 14), radius=56, fill=PAGES)

    # kapak
    d.rounded_rectangle((left, top, right, bottom), radius=60, fill=COVER)
    # kapagin alt kismina yumusak golge seridi
    shade = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(shade).rounded_rectangle((left, bottom - 150, right, bottom), radius=60, fill=COVER_SHADE + (255,))
    clip = Image.new("L", (S, S), 0)
    ImageDraw.Draw(clip).rounded_rectangle((left, top, right, bottom), radius=60, fill=255)
    shade.putalpha(ImageChops.multiply(shade.getchannel("A"), clip))
    layer = Image.alpha_composite(layer, shade)
    d = ImageDraw.Draw(layer)

    # etiket ve cizgiler
    lx0, ly0, lx1, ly1 = left + 120, top + 120, right - 70, top + 420
    d.rounded_rectangle((lx0, ly0, lx1, ly1), radius=40, fill=LABEL)
    for i in range(3):
        y = ly0 + 80 + i * 78
        x_end = lx1 - 40 - (70 if i == 2 else 0)
        d.rounded_rectangle((lx0 + 40, y - 9, x_end, y + 9), radius=9, fill=LINE)

    # kalp
    hx, hy = (lx0 + lx1) // 2 + 40, bottom - 175
    d.polygon(heart_polygon(hx, hy, 74), fill=HEART)
    d.ellipse((hx - 40, hy - 36, hx - 22, hy - 18), fill=(255, 190, 205))

    # spiral halkalari (sol kenari kesen)
    for i in range(7):
        cy = top + 95 + i * 93
        d.rounded_rectangle((left - 62, cy - 24, left + 62, cy + 24), radius=24,
                            fill=RING, outline=RING_EDGE, width=6)
        d.ellipse((left + 30, cy - 12, left + 54, cy + 12), fill=(210, 110, 140))  # delik
    return layer


def build_master():
    bg = vertical_gradient(S, BG_TOP, BG_BOTTOM).convert("RGBA")

    # ust kisimda yumusak isik
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((-200, -420, S + 200, 520), fill=(255, 255, 255, 46))
    bg = Image.alpha_composite(bg, glow.filter(ImageFilter.GaussianBlur(60)))

    notebook = draw_notebook()

    # yumusak golge
    shadow_alpha = notebook.getchannel("A").filter(ImageFilter.GaussianBlur(28))
    shadow = Image.new("RGBA", (S, S), (20, 40, 110, 0))
    shadow.putalpha(shadow_alpha.point(lambda v: int(v * 0.45)))
    shadow = ImageChops.offset(shadow, 0, 26)

    scene = Image.alpha_composite(bg, shadow)
    scene = Image.alpha_composite(scene, notebook)

    master = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    master.paste(scene, (0, 0), rounded_mask(S, 230))
    return master


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    master = build_master()
    master.resize((256, 256), Image.Resampling.LANCZOS).save(os.path.join(OUT_DIR, "icon.png"))
    master.save(
        os.path.join(OUT_DIR, "icon.ico"),
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    master.resize((512, 512), Image.Resampling.LANCZOS).save(os.path.join(OUT_DIR, "icon_preview.png"))
    print("Yazildi:", OUT_DIR)


if __name__ == "__main__":
    main()
