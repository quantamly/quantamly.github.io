#!/usr/bin/env python3
"""Stamp a small credit at the bottom-right of blog images.

    python3 tools/watermark.py <clean_dir> <out_dir>

Reads every .jpg in <clean_dir> (un-watermarked copies) and writes the stamped version to
<out_dir> under the same name, so it can be re-run without stacking watermarks. The text
colour adapts to the corner: dark text on light backgrounds, white text on dark ones, and
a soft translucent pill behind it when the corner is busy (patterned).
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageStat

TEXT = "ThS. Vũ Anh Quân, quantamly.com"
FONT = "/System/Library/Fonts/Avenir Next.ttc"  # index 2 = Demi Bold; has Vietnamese diacritics

def stamp(src, dst):
    im = Image.open(src).convert("RGB")
    w, h = im.size
    size = max(12, round(w * 0.022))
    font = ImageFont.truetype(FONT, size, index=2)
    d = ImageDraw.Draw(im)
    l, t, r, b = d.textbbox((0, 0), TEXT, font=font)
    tw, th = r - l, b - t
    m = round(w * 0.022)
    x, y = w - m - tw - l, h - m - th - t
    corner = im.crop((max(0, x - 8), max(0, y - 6), w - m + 8, h - m + 6)).convert("L")
    st = ImageStat.Stat(corner)
    light, busy = st.mean[0] > 140, st.stddev[0] > 28
    fill, halo = ((31, 58, 46, 205), (255, 255, 255, 120)) if light else ((255, 255, 255, 220), (0, 0, 0, 110))
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    if busy:  # patterned corner: a soft pill keeps the text readable
        px, py = round(size * 0.55), round(size * 0.3)
        ld.rounded_rectangle((x + l - px, y + t - py, x + r + px, y + b + py), radius=size,
                             fill=(255, 255, 255, 175) if light else (15, 30, 45, 140))
    ld.text((x, y), TEXT, font=font, fill=fill,
                               stroke_width=max(1, size // 12), stroke_fill=halo)
    Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB").save(dst, "JPEG", quality=82, optimize=True, progressive=True)

def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    files = sorted(src.glob("*.jpg"))
    for f in files:
        stamp(f, out / f.name)
    print(f"✓ {len(files)} images stamped → {out}")

if __name__ == "__main__":
    main()
