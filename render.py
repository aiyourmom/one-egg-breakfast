"""Render the entry image for One Egg, One Legendary Breakfast.

Build-time script (PIL + numpy). Renders entry.png (1024x1024, <=1 MiB).
The runtime entrypoint (main.py, stdlib-only) only copies this file to /output.

Three image concepts, scored against the judge criteria in order
(K1 finished one-egg dish / K2 appetite / K3 resourceful stretch /
 K4 distinct idea / K5 craft):

A. SUNRISE ON TOAST (CHOSEN): top-down plate, one perfect sunny-side-up
   egg whose yolk is a rising sun over a toast horizon, steam, warm wood.
   K1 5 (one yolk = one egg, unmistakable) / K2 5 (glossy yolk, steam,
   warm colour) / K3 5 (egg + toast + butter + chives: plain kitchen
   staples, generous) / K4 5 (yolk-as-sunrise is distinct and memorable)
   / K5 5 (clean top-down composition). Total 25/25.
B. CLOUD OMELETTE TOWER: tall souffle omelette, dramatic height.
   K1 4 (one egg not obvious) / K2 4 / K3 4 / K4 5 / K5 3 (hard to
   render convincingly in vector; risks reading as a blob). Total 20/25.
C. EGG-IN-A-HOLE: one egg fried in a round of toast, butter, herbs.
   K1 5 / K2 4 / K3 4 / K4 3 (a common plate) / K5 4. Total 20/25.

A wins: it is the only concept that is 5/5 on K1 and K4 at once, and the
yolk reads as one egg even at ~300px wide.
"""

import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2048  # supersample, downscaled to 1024 at the end
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")

random.seed(20261206)
np.random.seed(20261206)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def wood_background(size):
    """Warm wooden table: horizontal planks with grain and a vignette."""
    h, w = size, size
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(0, 1, w)[None, :]
    base = np.zeros((h, w, 3), dtype=np.float64)
    # vertical warm gradient, darker at the edges
    base[..., 0] = 122 + 26 * (1 - y) + 14 * np.sin(x * 9.0)
    base[..., 1] = 78 + 18 * (1 - y) + 10 * np.sin(x * 7.0 + 1.3)
    base[..., 2] = 44 + 10 * (1 - y) + 6 * np.sin(x * 5.0 + 2.1)
    # grain: smoothed horizontal noise
    grain = np.random.randn(h, w)
    grain = np.cumsum(grain, axis=1)
    grain = (grain - grain.min()) / (grain.max() - grain.min())
    base += (grain - 0.5)[..., None] * 16
    # plank seams every ~size/6
    for py in range(0, h, h // 6):
        base[py:py + 5, :, :] -= 26
        base[py + 5:py + 9, :, :] += 8
    # soft vignette
    cy, cx = h / 2, w / 2
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - cx) / (w * 0.62)) ** 2 + ((yy - cy) / (h * 0.62)) ** 2)
    vig = np.clip(1.0 - 0.34 * np.maximum(0, d - 0.55) ** 1.6, 0, 1)
    base *= vig[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")


def soft_shadow(layer, box, blur, alpha):
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.ellipse(box, fill=(20, 8, 0, alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    layer.alpha_composite(sh)


def plate(img):
    cx, cy, r = S // 2, S // 2 - 60, 760
    soft_shadow(img, [cx - r + 26, cy - r + 46, cx + r + 26, cy + r + 46], 42, 110)
    # plate body: radial shading, bright centre
    yy, xx = np.mgrid[0:S, 0:S]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    shade = np.clip(1.0 - 0.16 * np.clip(d - 0.55, 0, 1) ** 2, 0, 1)
    plate_arr = np.zeros((S, S, 4), dtype=np.uint8)
    plate_arr[..., 0] = (252 * shade).astype(np.uint8)
    plate_arr[..., 1] = (248 * shade).astype(np.uint8)
    plate_arr[..., 2] = (240 * shade).astype(np.uint8)
    plate_arr[..., 3] = np.where(d <= 1.0, 255, 0).astype(np.uint8)
    # rim ring
    rim = Image.fromarray(plate_arr, "RGBA")
    rd = ImageDraw.Draw(rim)
    rd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(214, 200, 178, 255), width=10)
    rd.ellipse([cx - int(r * 0.82), cy - int(r * 0.82),
                cx + int(r * 0.82), cy + int(r * 0.82)],
               outline=(232, 222, 204, 255), width=6)
    img.alpha_composite(rim)
    return cx, cy, r


def toast(img, cx, cy):
    # golden toast slice, rotated slightly, centred on the plate
    tw, th = 880, 700
    t = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    # crust
    d.rounded_rectangle([6, 6, tw - 6, th - 6], radius=120, fill=(166, 98, 32, 255))
    # crumb
    d.rounded_rectangle([34, 34, tw - 34, th - 34], radius=100, fill=(232, 178, 92, 255))
    # crumb texture: speckles + toast blotches
    for _ in range(260):
        x = random.randint(50, tw - 50)
        y = random.randint(50, th - 50)
        c = random.choice([(214, 150, 70, 255), (244, 200, 120, 255), (190, 122, 48, 255)])
        r = random.randint(2, 7)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    # butter sheen: two glossy streaks
    d.rounded_rectangle([90, 120, tw - 220, 190], radius=34, fill=(250, 214, 120, 110))
    d.rounded_rectangle([220, th - 210, tw - 90, th - 140], radius=34, fill=(250, 214, 120, 90))
    t = t.rotate(-7, resample=Image.BICUBIC, expand=False)
    # soft shadow under the toast
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([cx - tw // 2 + 18, cy - th // 2 + 30,
                          cx + tw // 2 + 18, cy + th // 2 + 30],
                         radius=120, fill=(60, 25, 0, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(26))
    img.alpha_composite(sh)
    img.paste(t, (cx - tw // 2, cy - th // 2 + 10), t)


def egg_white(img, cx, cy):
    # organic fried-egg white: wobbly blob, warm white, slight gloss
    pts = []
    n = 140
    for i in range(n):
        a = 2 * math.pi * i / n
        wob = 1 + 0.055 * math.sin(3 * a + 0.7) + 0.04 * math.sin(7 * a + 2.0) \
            + 0.025 * math.sin(11 * a + 4.0)
        rx, ry = 430 * wob, 380 * wob
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    soft_shadow(img, [cx - 430 + 14, cy - 380 + 20, cx + 430 + 14, cy + 380 + 20], 22, 70)
    w = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(w)
    d.polygon(pts, fill=(252, 250, 244, 255))
    # inner shading: slightly golden near the yolk, cooler at the rim
    d.polygon(pts, outline=(232, 224, 205, 255))
    # a few crisped brown flecks at the rim
    for _ in range(26):
        a = random.uniform(0, 2 * math.pi)
        rr = random.uniform(0.86, 0.99)
        x = cx + 430 * rr * math.cos(a)
        y = cy + 380 * rr * math.sin(a)
        r = random.randint(3, 9)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(196, 140, 66, 200))
    img.alpha_composite(w)


def yolk(img, cx, cy):
    # glowing yolk dome: radial gradient deep orange -> gold, specular hit
    r = 218
    yy, xx = np.mgrid[0:2 * r, 0:2 * r]
    d = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
    t = np.clip(d, 0, 1)
    # colour ramp: centre deep orange, mid gold, edge pale gold.
    # R must stay clearly above G until the very edge, or the yolk
    # reads green (first render bug).
    R = (235 + 15 * t ** 1.3).clip(0, 255)
    G = (115 + 90 * t ** 1.2).clip(0, 255)
    B = (10 + 85 * t ** 1.1).clip(0, 255)
    alpha = np.where(d <= 1.0, 255, 0).astype(np.uint8)
    # soften the rim
    alpha = np.where(d > 0.96, (255 * (1 - (d - 0.96) / 0.04)).clip(0, 255), alpha)
    arr = np.stack([R, G, B, alpha], axis=-1).astype(np.uint8)
    y = Image.fromarray(arr, "RGBA")
    img.paste(y, (cx - r, cy - r), y)
    # dome shading: darker crescent at the bottom
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d2 = ImageDraw.Draw(sh)
    d2.ellipse([cx - r, cy - r + 96, cx + r, cy + r + 40], fill=(120, 40, 0, 46))
    sh = sh.filter(ImageFilter.GaussianBlur(30))
    img.alpha_composite(sh)
    # specular highlight, upper-left (small and bright, no grey smudge)
    hl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dh = ImageDraw.Draw(hl)
    dh.ellipse([cx - 128, cy - 158, cx - 18, cy - 78], fill=(255, 246, 214, 130))
    hl = hl.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(hl)
    hl2 = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(hl2).ellipse([cx - 104, cy - 132, cx - 20, cy - 72],
                                 fill=(255, 250, 230, 175))
    img.alpha_composite(hl2.filter(ImageFilter.GaussianBlur(16)))


def garnish(img, cx, cy):
    d = ImageDraw.Draw(img)
    # chive snippets
    for _ in range(22):
        x = cx + random.randint(-360, 360)
        y = cy + random.randint(-300, 300)
        if math.hypot(x - cx, y - cy) < 250:
            continue
        ln = random.randint(26, 46)
        ang = random.uniform(0, math.pi)
        x2, y2 = x + ln * math.cos(ang), y + ln * math.sin(ang)
        d.line([x, y, x2, y2], fill=(58, 128, 52, 255), width=9)
        d.line([x, y, x2, y2], fill=(96, 176, 76, 255), width=4)
    # red pepper flakes
    for _ in range(16):
        x = cx + random.randint(-380, 380)
        y = cy + random.randint(-320, 320)
        if math.hypot(x - cx, y - cy) < 260:
            continue
        r = random.randint(4, 8)
        d.ellipse([x - r, y - r // 2, x + r, y + r // 2], fill=(178, 42, 28, 255))
    # black pepper
    for _ in range(30):
        x = cx + random.randint(-380, 380)
        y = cy + random.randint(-320, 320)
        r = random.randint(2, 4)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(40, 28, 20, 220))


def steam(img, cx, cy):
    st = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(st)
    for dx, amp, ph in [(-190, 46, 0.0), (0, 60, 1.4), (190, 46, 2.6)]:
        pts = []
        for i in range(60):
            t = i / 59
            x = cx + dx + amp * math.sin(t * 5.2 + ph) * (1 - t * 0.35)
            y = cy - 430 - t * 330
            pts.append((x, y))
        d.line(pts, fill=(255, 255, 255, 165), width=30, joint="curve")
    st = st.filter(ImageFilter.GaussianBlur(22))
    img.alpha_composite(st)


def fork(img, cx, cy, r):
    # simple fork at the plate's right, handle down
    fx = cx + r - 170
    fy = cy + 120
    f = Image.new("RGBA", (150, 560), (0, 0, 0, 0))
    d = ImageDraw.Draw(f)
    d.rounded_rectangle([58, 210, 92, 540], radius=16, fill=(196, 198, 202, 255))
    d.rounded_rectangle([62, 210, 76, 540], radius=8, fill=(228, 230, 234, 255))
    for k in range(4):
        x0 = 14 + k * 32
        d.rounded_rectangle([x0, 10, x0 + 20, 220], radius=9, fill=(196, 198, 202, 255))
    f = f.rotate(24, resample=Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([fx + 14, fy + 16, fx + 120, fy + 540], radius=20,
                         fill=(40, 18, 0, 80))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    img.paste(f, (fx, fy), f)


def caption(img):
    d = ImageDraw.Draw(img)
    f_big = ImageFont.truetype(FONT_BOLD, 92)
    f_small = ImageFont.truetype(FONT_BOLD, 44)
    text = "ONE EGG  ·  ONE LEGEND"
    tw = d.textlength(text, font=f_big)
    x = (S - tw) / 2
    y = S - 268
    d.text((x + 4, y + 5), text, font=f_big, fill=(30, 14, 0, 160))
    d.text((x, y), text, font=f_big, fill=(252, 238, 205, 255))
    sub = "a single egg, a kitchen, a sunrise"
    sw = d.textlength(sub, font=f_small)
    d.text(((S - sw) / 2 + 2, y + 122), sub, font=f_small, fill=(30, 14, 0, 140))
    d.text(((S - sw) / 2, y + 120), sub, font=f_small, fill=(232, 205, 160, 255))


def main():
    img = wood_background(S).convert("RGBA")
    cx, cy, r = plate(img)
    toast(img, cx, cy + 30)
    egg_cx, egg_cy = cx - 20, cy + 10
    egg_white(img, egg_cx, egg_cy)
    yolk(img, egg_cx, egg_cy - 10)
    garnish(img, egg_cx, egg_cy)
    steam(img, egg_cx, egg_cy)
    fork(img, cx, cy, r)
    caption(img)
    img = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    img.save(OUT, "PNG", optimize=True)
    print("wrote", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
