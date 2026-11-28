"""Compose the X post image: Grok's hero plus the headline, on-palette. Usage: python tools/x_card.py"""
from PIL import Image, ImageDraw, ImageFont

SRC, OUT = "assets/hero.jpg", "assets/x_post.png"
img = Image.open(SRC).convert("RGB").resize((1600, 900), Image.LANCZOS)
d = ImageDraw.Draw(img)


def font(size, weight):
    f = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", size)
    try:
        f.set_variation_by_axes([100, min(96, max(17, size)), 400, weight])  # axes: width, optical size, grade, weight
    except Exception:
        pass
    return f


TEXT, MUTE, LILAC = (243, 240, 250), (156, 150, 174), (184, 166, 255)
x = 96
d.text((x, 150), "PROMISE CHECK", font=font(26, 650), fill=LILAC, spacing=0)
y = 205
for line in ["Your help centre", "is lying to your", "customers."]:
    d.text((x, y), line, font=font(76, 700), fill=TEXT)
    y += 82
y += 28
for line in ["An AI agent follows every help article", "after every release, fixes the stale ones,", "and flags broken journeys", "before the first ticket."]:
    d.text((x, y), line, font=font(30, 450), fill=MUTE)
    y += 42
d.text((x, 800), "Built on H Company's Agents API  ·  London 2026", font=font(22, 500), fill=MUTE)
img.save(OUT)
print(OUT, img.size)
