#!/usr/bin/env python3
"""Ícones brancos usados só na prévia da página de aprovação, para simular widgets."""
import math
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "approval" / "icons"
S, N = 4, 48
W = (255, 255, 255, 255)


def new():
    img = Image.new("RGBA", (N * S, N * S), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def k(*v):
    return [x * S for x in v]


def save(img, name):
    OUT.mkdir(parents=True, exist_ok=True)
    img.resize((N, N), Image.LANCZOS).save(OUT / f"{name}.png")


img, d = new()  # passos: duas pegadas
for dx, dy in [(12, 18), (28, 6)]:
    d.ellipse(k(dx, dy, dx + 10, dy + 17), fill=W)
    d.ellipse(k(dx + 1, dy + 19, dx + 9, dy + 26), fill=W)
save(img, "steps")
img, d = new()  # bateria
d.rounded_rectangle(k(6, 14, 38, 34), radius=4 * S, outline=W, width=3 * S)
d.rectangle(k(39, 20, 43, 28), fill=W)
d.polygon([tuple(k(24, 16)), tuple(k(15, 26)), tuple(k(22, 26)), tuple(k(19, 33)), tuple(k(29, 22)), tuple(k(22, 22))], fill=W)
save(img, "battery")
img, d = new()  # coração
d.ellipse(k(6, 10, 25, 29), fill=W); d.ellipse(k(23, 10, 42, 29), fill=W)
d.polygon([tuple(k(7, 23)), tuple(k(41, 23)), tuple(k(24, 41))], fill=W)
save(img, "heart")
img, d = new()  # calendário
d.rounded_rectangle(k(8, 10, 40, 40), radius=4 * S, outline=W, width=3 * S)
d.rectangle(k(8, 10, 40, 18), fill=W)
for x in (15, 33):
    d.rectangle(k(x - 1, 6, x + 2, 13), fill=W)
save(img, "calendar")
img, d = new()  # sol
d.ellipse(k(16, 16, 32, 32), fill=W)
for i in range(8):
    a = math.radians(i * 45)
    d.line([tuple(k(24 + 12 * math.cos(a), 24 + 12 * math.sin(a))), tuple(k(24 + 19 * math.cos(a), 24 + 19 * math.sin(a)))], fill=W, width=3 * S)
save(img, "sun")
img, d = new()  # sino
d.chord(k(10, 8, 38, 40), 180, 360, fill=W)
d.rectangle(k(10, 23, 38, 34), fill=W)
d.rectangle(k(6, 33, 42, 36), fill=W)
d.ellipse(k(20, 36, 28, 43), fill=W)
save(img, "bell")
img, d = new()  # atalho de app (colorido, como o ícone de um app)
d.ellipse(k(0, 0, 48, 48), fill=(255, 120, 40, 255))
d.polygon([tuple(k(19, 13)), tuple(k(19, 35)), tuple(k(36, 24))], fill=W)
save(img, "app")
print("ok")
