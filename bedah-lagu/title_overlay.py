#!/usr/bin/env python3
"""
Generate PNG transparan (1080x1920) buat title bar "Bedah Lagu" — tiap baris
teks punya highlight merah SENDIRI (ngikutin panjang teks baris itu, bukan
1 box gede buat semua baris), teks putih bold ALL CAPS dengan stroke hitam +
shadow tipis (gaya caption meme), rounded-corner + soft glow tipis di tiap box.

Usage:
    python title_overlay.py "COVER WEDDING MARCH" "YANG MANIS" -o title.png
    python title_overlay.py "SATU BARIS AJA" -o title.png --center-y 960

Font: Arial Black (Montserrat/Poppins ga keinstall di mesin ini).
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FONT_PATH = "C:/Windows/Fonts/ariblk.ttf"
FONT_SIZE = 62
LINE_GAP = 6
PAD_X = 26
PAD_Y = 10
RADIUS = 12
RED = (230, 20, 20, 255)
GLOW = (255, 40, 40, 110)
STROKE_W = 4


def rounded_rect(size, radius, fill):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=fill)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lines", nargs="+", help="1-2 baris teks judul")
    ap.add_argument("-o", "--out", default="title.png")
    ap.add_argument("--center-y", type=int, default=960,
                    help="posisi vertikal tengah grup (px)")
    args = ap.parse_args()

    lines = [ln.upper() for ln in args.lines[:2]]
    font = ImageFont.truetype(FONT_PATH, FONT_SIZE)

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tmp = ImageDraw.Draw(canvas)

    # ukur tiap baris (pake stroke biar bbox termasuk outline)
    metrics = []
    for ln in lines:
        bbox = tmp.textbbox((0, 0), ln, font=font, stroke_width=STROKE_W)
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        box_w, box_h = w + PAD_X * 2, h + PAD_Y * 2
        metrics.append({"text": ln, "bbox": bbox, "w": w, "h": h,
                        "box_w": box_w, "box_h": box_h})

    total_h = sum(m["box_h"] for m in metrics) + LINE_GAP * (len(metrics) - 1)
    y = args.center_y - total_h // 2

    for m in metrics:
        box_x = (W - m["box_w"]) // 2
        box_y = y

        glow = rounded_rect((m["box_w"] + 30, m["box_h"] + 30), RADIUS + 8, GLOW)
        glow = glow.filter(ImageFilter.GaussianBlur(10))
        canvas.alpha_composite(glow, (box_x - 15, box_y - 15))

        box = rounded_rect((m["box_w"], m["box_h"]), RADIUS, RED)
        canvas.alpha_composite(box, (box_x, box_y))

        draw = ImageDraw.Draw(canvas)
        bbox = m["bbox"]
        tx = box_x + PAD_X - bbox[0]
        ty = box_y + PAD_Y - bbox[1]

        # shadow tipis (offset kecil, semi-transparan, di bawah stroke+teks)
        shadow_off = 4
        draw.text((tx + shadow_off, ty + shadow_off), m["text"], font=font,
                   fill=(0, 0, 0, 120))
        # stroke hitam + isi putih
        draw.text((tx, ty), m["text"], font=font, fill=(255, 255, 255, 255),
                   stroke_width=STROKE_W, stroke_fill=(0, 0, 0, 255))

        y += m["box_h"] + LINE_GAP

    canvas.save(args.out)
    print(f"Saved: {args.out}  (total group height {total_h}px, center_y={args.center_y})")


if __name__ == "__main__":
    if not Path(FONT_PATH).exists():
        sys.exit(f"Font ga ketemu: {FONT_PATH}")
    main()
