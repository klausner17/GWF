#!/usr/bin/env python3
"""Gera a face Alien: um olho de criatura que acompanha o pulso, pisca de vez em
quando, veias que pulsam no ritmo dos batimentos e gosma escorrendo.

As partes que mudam de cor (íris, veias, hora, gotas) são brancas/cinza e recebem a
cor escolhida pelo tintColor. Também escreve o watchface.xml.

Uso:  python3 tools/alien.py
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FACE = "alien"
OUT = ROOT / "faces" / FACE / "src/main/res/drawable-nodpi"
XML = ROOT / "faces" / FACE / "src/main/res/raw/watchface.xml"
S = 2
W = 450
C = W / 2
EYE_CX, EYE_CY, EYE_W, EYE_H = 225, 178, 250, 128   # olho amendoado
IRIS = 118                                          # diâmetro da íris
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


def k(v):
    return int(round(v * S))


def save(img, name, size=None):
    OUT.mkdir(parents=True, exist_ok=True)
    img = img.resize(size or (img.width // S, img.height // S), Image.LANCZOS)
    img.save(OUT / f"{name}.png")


def blur(img, r):
    """Desfoque largo feito em 1/4 do tamanho (mais rápido)."""
    small = img.resize((img.width // 4, img.height // 4), Image.BILINEAR)
    return small.filter(ImageFilter.GaussianBlur(r / 4)).resize(img.size, Image.BILINEAR)


def almond(scale=1.0, open_=1.0):
    """Pontos do contorno do olho (amendoado, puxado para cima nas pontas)."""
    w, h = EYE_W * scale / 2, EYE_H * scale / 2 * open_
    pts_top, pts_bot = [], []
    for i in range(61):
        t = -1 + 2 * i / 60
        x = EYE_CX + w * t
        lift = -10 * scale * t * t            # pontas sobem: olhar inclinado
        top = EYE_CY + lift - h * (1 - t * t) ** 0.8
        bot = EYE_CY + lift + h * 0.85 * (1 - t * t) ** 0.9
        pts_top.append((x, top))
        pts_bot.append((x, bot))
    return pts_top, pts_bot


def almond_mask(scale=1.0, open_=1.0):
    top, bot = almond(scale, open_)
    m = Image.new("L", (k(W), k(W)), 0)
    ImageDraw.Draw(m).polygon([(k(x), k(y)) for x, y in top + bot[::-1]], fill=255)
    return m


def noise(rnd_seed, scale):
    rng = np.random.default_rng(rnd_seed)
    n = rng.random((max(2, k(W) // scale), max(2, k(W) // scale))).astype(np.float32)
    img = Image.fromarray((n * 255).astype(np.uint8), "L").resize((k(W), k(W)), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255


def skin():
    """Pele escura, úmida, com costelas orgânicas que saem do olho."""
    yy, xx = np.mgrid[0:k(W), 0:k(W)].astype(np.float32) / S
    dx, dy = xx - EYE_CX, yy - EYE_CY
    r = np.hypot(dx, dy)
    a = np.arctan2(dy, dx)
    n1, n2, n3 = noise(1, 60), noise(2, 18), noise(3, 6)
    ribs = 0.5 + 0.5 * np.sin(a * 22 + n1 * 6 + r * 0.02)
    ribs = ribs ** 3
    rings = 0.5 + 0.5 * np.sin(r * 0.11 + n1 * 4)
    base = 0.25 + 0.35 * ribs * np.clip(r / 160, 0, 1) + 0.15 * rings + 0.2 * n2 + 0.1 * n3
    vign = np.clip(1.15 - (np.hypot(xx - C, yy - C) / 225) ** 2.2, 0, 1)
    base = base * (0.35 + 0.65 * vign)
    rgb = np.stack([base * 34 + 6, base * 40 + 8, base * 30 + 10], -1)
    # brilho molhado nas costelas
    wet = np.clip((ribs - 0.7) * 3, 0, 1) * (n2 > 0.55) * 60 * vign
    rgb += wet[..., None] * np.array([0.6, 0.9, 0.7])
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    # sombra funda em volta do olho (cavidade)
    hole = almond_mask(1.18)
    sh = blur(hole, 30)
    dark = Image.new("RGBA", img.size, (0, 0, 0, 255))
    dark.putalpha(sh.point(lambda v: int(v * 0.85)))
    img.alpha_composite(dark)
    band = Image.new("L", img.size, 0)
    ImageDraw.Draw(band).rounded_rectangle([k(40), k(262), k(410), k(372)], radius=k(50), fill=170)
    dark2 = Image.new("RGBA", img.size, (0, 0, 0, 255))
    dark2.putalpha(blur(band, 30))
    img.alpha_composite(dark2)
    # pálpebras grossas: anel de carne em volta do buraco
    lid = ImageChops.subtract(almond_mask(1.1), almond_mask(1.0))
    lidc = Image.new("RGBA", img.size, (58, 52, 60, 255))
    lidc.putalpha(blur(lid, 6))
    img.alpha_composite(lidc)
    rim = ImageChops.subtract(almond_mask(1.025), almond_mask(1.0))
    rimc = Image.new("RGBA", img.size, (12, 6, 10, 255))
    rimc.putalpha(rim)
    img.alpha_composite(rimc)
    return img


def veins(seed, n, start, spread, length):
    """Veias ramificadas (cinza, tingidas depois)."""
    rnd = random.Random(seed)
    m = Image.new("L", (k(W), k(W)), 0)
    d = ImageDraw.Draw(m)

    def grow(x, y, ang, w, life):
        while life > 0 and w > 0.6:
            nx = x + math.cos(ang) * 6
            ny = y + math.sin(ang) * 6
            d.line([(k(x), k(y)), (k(nx), k(ny))], fill=255, width=max(1, k(w)))
            x, y = nx, ny
            ang += rnd.uniform(-0.35, 0.35)
            w *= 0.975
            life -= 1
            if rnd.random() < 0.07:
                grow(x, y, ang + rnd.choice([-1, 1]) * rnd.uniform(0.5, 1.0), w * 0.7, life * 0.6)

    for i in range(n):
        ang = start + spread * (i / n) + rnd.uniform(-0.15, 0.15)
        r0 = rnd.uniform(0.62, 0.7)
        x = EYE_CX + math.cos(ang) * EYE_W * r0
        y = EYE_CY + math.sin(ang) * EYE_H * r0 * 0.9
        grow(x, y, ang, rnd.uniform(3.0, 4.5), length + rnd.randint(-8, 8))
    return m


def veins_layer():
    m = veins(5, 26, 0, math.tau, 34)
    # recorta fora do círculo
    circ = Image.new("L", m.size, 0)
    ImageDraw.Draw(circ).ellipse([k(6), k(6), k(W - 6), k(W - 6)], fill=255)
    m = ImageChops.multiply(m, circ)
    m = ImageChops.subtract(m, almond_mask(1.12))
    # menos veias atrás da hora, para ler bem
    band = Image.new("L", m.size, 0)
    ImageDraw.Draw(band).rounded_rectangle([k(50), k(262), k(400), k(372)], radius=k(40), fill=190)
    m = ImageChops.subtract(m, blur(band, 30))
    glow = blur(m, 10)
    v = Image.new("RGBA", m.size, (255, 255, 255, 0))
    a = ImageChops.add(m.point(lambda x: int(x * 0.7)), glow.point(lambda x: min(255, int(x * 1.1))))
    v.putalpha(a)
    return v


def sclera():
    """Fundo do olho: membrana úmida amarelada com capilares."""
    m = almond_mask(1.0)
    yy, xx = np.mgrid[0:k(W), 0:k(W)].astype(np.float32) / S
    r = np.hypot((xx - EYE_CX) / (EYE_W / 2), (yy - EYE_CY) / (EYE_H / 2))
    n = noise(9, 14)
    t = np.clip(1 - r * 0.9, 0, 1)
    rgb = np.stack([60 + 120 * t + 20 * n, 55 + 110 * t + 15 * n, 20 + 30 * t], -1)
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    cap = veins(11, 14, 0, math.tau, 10)
    capc = Image.new("RGBA", img.size, (150, 25, 25, 255))
    capc.putalpha(ImageChops.multiply(cap, almond_mask(0.98)).point(lambda v: int(v * 0.8)))
    # capilares entram de fora para dentro: inverte o sentido desenhando com o próprio contorno
    img.alpha_composite(capc)
    # sombra da pálpebra de cima
    sh = Image.new("L", img.size, 0)
    ImageDraw.Draw(sh).rectangle([0, 0, k(W), k(EYE_CY - EYE_H * 0.22)], fill=200)
    shc = Image.new("RGBA", img.size, (0, 0, 0, 255))
    shc.putalpha(blur(sh, 24))
    img.alpha_composite(shc)
    img.putalpha(m)
    box = (k(EYE_CX - EYE_W / 2 - 4), k(EYE_CY - EYE_H / 2 - 16), k(EYE_CX + EYE_W / 2 + 4), k(EYE_CY + EYE_H / 2 + 4))
    return img.crop(box), box


def iris():
    """Íris cinza (vira a cor escolhida) com pupila em fenda."""
    D = IRIS + 24
    img = Image.new("RGBA", (k(D), k(D)), (0, 0, 0, 0))
    yy, xx = np.mgrid[0:k(D), 0:k(D)].astype(np.float32) / S
    dx, dy = xx - D / 2, yy - D / 2
    r = np.hypot(dx, dy) / (IRIS / 2)
    a = np.arctan2(dy, dx)
    rng = np.random.default_rng(4)
    fib = np.interp(a, np.linspace(-math.pi, math.pi, 181), rng.random(181))
    lum = 0.55 + 0.45 * np.clip(1 - r, 0, 1) ** 0.6 * (0.6 + 0.4 * fib) + 0.15 * np.sin(r * 30 + fib * 3)
    lum = np.clip(lum, 0, 1) * np.where(r > 0.86, np.clip((1 - r) / 0.14 * 0.6, 0, 1) + 0.15, 1)
    alpha = np.clip((1 - r) * IRIS / 2 * S, 0, 1)
    rgb = (lum * 255).astype(np.uint8)
    arr = np.dstack([rgb, rgb, rgb, (alpha * 255).astype(np.uint8)])
    img = Image.fromarray(arr, "RGBA")
    d = ImageDraw.Draw(img)
    cx = cy = D / 2
    # pupila em fenda vertical
    pts = []
    for i in range(41):
        t = -1 + 2 * i / 40
        pts.append((cx + 9 * (1 - t * t) ** 1.3, cy + t * IRIS * 0.43))
    pts += [(2 * cx - x, y) for x, y in pts[::-1]]
    d.polygon([(k(x), k(y)) for x, y in pts], fill=(0, 0, 0, 255))
    return img


def eye_shine():
    img = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([k(EYE_CX - 52), k(EYE_CY - 40), k(EYE_CX - 26), k(EYE_CY - 22)], fill=(255, 255, 240, 200))
    d.ellipse([k(EYE_CX + 30), k(EYE_CY + 14), k(EYE_CX + 40), k(EYE_CY + 22)], fill=(255, 255, 240, 120))
    soft = blur(img, 3)
    soft.putalpha(ImageChops.multiply(soft.getchannel("A"), almond_mask(0.96)))
    return soft


def lid(open_):
    """Pálpebra fechando (open_=0.45 meio fechada, 0 fechada)."""
    full = almond_mask(1.0)
    opening = almond_mask(1.0, open_) if open_ > 0 else Image.new("L", full.size, 0)
    # a abertura desce: a pálpebra de cima cobre mais que a de baixo
    opening = opening.transform(opening.size, Image.AFFINE, (1, 0, 0, 0, 1, -k(EYE_H * 0.18 * (1 - open_))))
    cover = ImageChops.subtract(full, opening)
    yy, xx = np.mgrid[0:k(W), 0:k(W)].astype(np.float32) / S
    n = noise(21, 10)
    shade = np.clip(0.55 + 0.45 * ((yy - (EYE_CY - EYE_H / 2)) / EYE_H) * -1 + 0.2 * n, 0.2, 1)
    rgb = np.stack([shade * 62, shade * 58, shade * 66], -1)
    img = Image.fromarray(rgb.astype(np.uint8), "RGB").convert("RGBA")
    # dobras
    d = ImageDraw.Draw(img)
    top, _ = almond(1.0)
    for j in range(3):
        f = 0.3 + j * 0.22
        pts = [(k(x), k(EYE_CY + (y - EYE_CY) * f + EYE_H * 0.12 * (1 - open_))) for x, y in top[8:53]]
        d.line(pts, fill=(18, 14, 20, 255), width=k(2))
    img.putalpha(cover)
    # linha onde as pálpebras se encontram
    if open_ == 0:
        _, bot = almond(1.0, 0.04)
        dl = ImageDraw.Draw(img)
        dl.line([(k(x), k(y + EYE_H * 0.18)) for x, y in bot], fill=(8, 4, 8, 255), width=k(3))
    return img


def drip(h):
    """Gota de gosma alongada (branca, tingida depois)."""
    w = 22
    img = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(k(w / 2 - 2), 0), (k(w / 2 + 2), 0), (k(w / 2 + 6), k(h - 18)), (k(w / 2 - 6), k(h - 18))], fill=(255, 255, 255, 150))
    d.ellipse([k(w / 2 - 9), k(h - 26), k(w / 2 + 9), k(h - 4)], fill=(255, 255, 255, 235))
    d.ellipse([k(w / 2 - 4), k(h - 22), k(w / 2), k(h - 16)], fill=(255, 255, 255, 255))
    g = blur(img, 4)
    g.alpha_composite(img)
    return g


def slime_top():
    """Gosma pendurada na borda de cima."""
    m = Image.new("L", (k(W), k(W)), 0)
    d = ImageDraw.Draw(m)
    rnd = random.Random(3)
    for x in range(40, 411, 6):
        ang = math.acos(max(-1, min(1, (x - C) / 225)))
        y0 = C - 225 * math.sin(ang)
        depth = 8 + 10 * (0.5 + 0.5 * math.sin(x * 0.09)) + rnd.uniform(0, 6)
        d.ellipse([k(x - 8), k(y0 - 6), k(x + 8), k(y0 + depth)], fill=255)
    for x, ln in [(118, 34), (196, 22), (262, 46), (330, 28)]:
        ang = math.acos((x - C) / 225)
        y0 = C - 225 * math.sin(ang) + 10
        d.rounded_rectangle([k(x - 4), k(y0), k(x + 4), k(y0 + ln)], radius=k(4), fill=255)
        d.ellipse([k(x - 7), k(y0 + ln - 6), k(x + 7), k(y0 + ln + 8)], fill=255)
    circ = Image.new("L", m.size, 0)
    ImageDraw.Draw(circ).ellipse([0, 0, k(W), k(W)], fill=255)
    m = ImageChops.multiply(m, circ)
    img = Image.new("RGBA", m.size, (200, 200, 200, 0))
    img.putalpha(m.point(lambda v: int(v * 0.8)))
    hi = Image.new("RGBA", m.size, (255, 255, 255, 0))
    hi.putalpha(m.filter(ImageFilter.MinFilter(5)).transform(m.size, Image.AFFINE, (1, 0, k(2), 0, 1, k(3))).point(lambda v: int(v * 0.35)))
    img.alpha_composite(hi)
    return img


def glyphs():
    """Fonte bitmap da hora: números escorrendo gosma."""
    size, height, pad = 92, 128, 6
    f = ImageFont.truetype(FONT, k(size))
    res = {}
    for ch in "0123456789:":
        rnd = random.Random(ord(ch))
        bbox = f.getbbox(ch)
        w = int((bbox[2] - bbox[0]) / S) + pad * 2
        if ch == ":":
            w = 30
        m = Image.new("L", (k(w), k(height)), 0)
        d = ImageDraw.Draw(m)
        d.text((k(w / 2), k(52)), ch, font=f, fill=255, anchor="mm")
        # gotas saindo da parte de baixo do traço
        arr = np.asarray(m)
        cols = [c for c in range(k(4), arr.shape[1] - k(4), k(4)) if arr[:, c].any()]
        rnd.shuffle(cols)
        for c in cols[: 2 if ch != ":" else 1]:
            bottom = np.nonzero(arr[:, c])[0].max() / S
            ln = rnd.uniform(10, 30) if ch != ":" else 10
            x = c / S
            d.rounded_rectangle([k(x - 2.5), k(bottom - 4), k(x + 2.5), k(bottom + ln)], radius=k(2), fill=255)
            d.ellipse([k(x - 4.5), k(bottom + ln - 4), k(x + 4.5), k(bottom + ln + 5)], fill=255)
        # borda irregular (derretida)
        m = m.filter(ImageFilter.GaussianBlur(k(1.2))).point(lambda v: 255 if v > 110 else 0)
        glow = blur(m, 16)
        img = Image.new("RGBA", m.size, (255, 255, 255, 0))
        img.putalpha(ImageChops.add(glow.point(lambda v: int(v * 0.9)), Image.new("L", m.size, 0)))
        core = Image.new("RGBA", m.size, (255, 255, 255, 255))
        core.putalpha(m)
        img.alpha_composite(core)
        # brilho úmido por dentro
        shade = Image.new("RGBA", m.size, (150, 150, 150, 0))
        shade.putalpha(ImageChops.multiply(m, m.filter(ImageFilter.MinFilter(7)).point(lambda v: 255 - v)).point(lambda v: int(v * 0.6)))
        img.alpha_composite(shade)
        name = "g_" + ("colon" if ch == ":" else ch)
        save(img, name)
        res[ch] = (name, w, height)
    return res


def heart_icon():
    img = Image.new("RGBA", (k(24), k(22)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, k(13), k(13)], fill=(255, 255, 255, 255))
    d.ellipse([k(11), 0, k(24), k(13)], fill=(255, 255, 255, 255))
    d.polygon([(k(1), k(9)), (k(23), k(9)), (k(12), k(21))], fill=(255, 255, 255, 255))
    return img


def ambient():
    img = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    _, bot = almond(1.0, 0.04)
    d.line([(k(x), k(y + EYE_H * 0.18)) for x, y in bot], fill=(90, 110, 90, 255), width=k(2))
    top, _ = almond(1.0)
    pts = [(k(x), k(EYE_CY + (y - EYE_CY) * 0.4 + EYE_H * 0.12)) for x, y in top[10:51]]
    d.line(pts, fill=(50, 60, 50, 255), width=k(2))
    return img


ACCENTS = [
    ("cor_acido", "#ff9dff3a #ffd4ffa0"),
    ("cor_sangue", "#ffff2e3a #ffff9aa0"),
    ("cor_toxina", "#ffb45cff #ffdcb8ff"),
    ("cor_ambar", "#ffffb020 #ffffd890"),
    ("cor_gelo", "#ff3ae6ff #ffb0f4ff"),
]

BLINK = 9  # segundos entre piscadas


def write_xml(font, sbox):
    sx, sy = sbox[0] // S, sbox[1] // S
    sw, sh = (sbox[2] - sbox[0]) // S, (sbox[3] - sbox[1]) // S
    D = IRIS + 24
    ix, iy = EYE_CX - D // 2, EYE_CY - D // 2
    hr = "clamp(round([HEART_RATE]), 40, 180)"
    pulse = f"pow(abs(sin(3.14159 * [SECOND_MILLISECOND] * {hr} / 60)), 6)"
    blink_t = f"([SECOND_MILLISECOND] % {BLINK})"

    def win(a, b):
        return f"clamp(({blink_t} - {a}) * 1000, 0, 1) * clamp(({b} - {blink_t}) * 1000, 0, 1)"
    look_x = "clamp([ACCELEROMETER_ANGLE_X], -35, 35) * 0.75"
    look_y = "clamp([ACCELEROMETER_ANGLE_Y], -35, 35) * 0.45"
    chars = "\n".join(
        f'      <Character name="{c}" resource="{n}" width="{w}" height="{h}"/>' for c, (n, w, h) in font.items())
    opts = "\n".join(
        f'      <ColorOption id="{i}" displayName="{n}" colors="{c}"/>' for i, (n, c) in enumerate(ACCENTS))
    drops = []
    for x, period, off in [(118, 11, 0), (262, 7, 3), (330, 13, 8)]:
        y0 = int(C - 225 * math.sin(math.acos((x - C) / 225))) + 10
        fall = W - y0 + 20
        p = f"((([SECOND_MILLISECOND] + {off}) % {period}) / {period})"
        drops.append(f'''      <PartImage x="{x - 11}" y="{y0 - 50}" width="22" height="70" tintColor="[CONFIGURATION.accent.0]">
        <Transform target="y" value="{y0 - 50} + 40 * clamp({p} * 2.5, 0, 1) + {fall} * pow(clamp(({p} - 0.4) / 0.6, 0, 1), 2)"/>
        <Transform target="alpha" value="255 * clamp({p} * 4, 0, 1)"/>
        <Image resource="gota"/>
      </PartImage>''')
    drops = "\n".join(drops)
    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Alien: olho de criatura que segue o pulso e pisca, veias que pulsam no ritmo do
     coração e gosma escorrendo. Gerado por tools/alien.py (não edite à mão). -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opts}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="gosma">
{chars}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <Group name="criatura" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <!-- Olho: fundo, íris que acompanha o pulso, brilho -->
      <PartImage x="{sx}" y="{sy}" width="{sw}" height="{sh}">
        <Image resource="esclera"/>
      </PartImage>
      <PartImage x="{ix}" y="{iy}" width="{D}" height="{D}" tintColor="[CONFIGURATION.accent.0]">
        <Gyro x="{look_x}" y="{look_y}"/>
        <Image resource="iris"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Gyro x="{look_x} * 0.3" y="{look_y} * 0.3"/>
        <Image resource="brilho"/>
      </PartImage>
      <!-- Pele por cima, com o buraco do olho -->
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="pele"/>
      </PartImage>
      <!-- Piscada a cada {BLINK} segundos -->
      <PartImage x="0" y="0" width="450" height="450">
        <Transform target="alpha" value="255 * {win(0.08, 0.30)}"/>
        <Image resource="palpebra_meia"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Transform target="alpha" value="255 * {win(0.12, 0.22)}"/>
        <Image resource="palpebra"/>
      </PartImage>
      <!-- Veias pulsando com os batimentos -->
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Transform target="alpha" value="70 + 185 * {pulse}"/>
        <Image resource="veias"/>
      </PartImage>
      <!-- Gosma -->
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="gosma_topo"/>
      </PartImage>
{drops}
      <!-- Data e batimentos -->
      <PartText x="0" y="82" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="BOLD" color="[CONFIGURATION.accent.1]">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
      <PartImage x="186" y="384" width="24" height="22" tintColor="[CONFIGURATION.accent.0]">
        <Transform target="scaleX" value="1 + 0.18 * {pulse}"/>
        <Transform target="scaleY" value="1 + 0.18 * {pulse}"/>
        <Image resource="coracao"/>
      </PartImage>
      <PartText x="214" y="378" width="70" height="34">
        <Text align="START">
          <Font family="SYNC_TO_DEVICE" size="24" weight="BOLD" color="[CONFIGURATION.accent.1]">
            <Template>%s<Parameter expression="round([HEART_RATE])"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="alien_ambient"/>
      </PartImage>
    </Group>
    <DigitalClock x="0" y="0" width="450" height="450">
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="252" width="450" height="128" tintColor="[CONFIGURATION.accent.0]">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <BitmapFont family="gosma" size="128"/>
      </TimeText>
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="262" width="450" height="100" alpha="0">
        <Variant mode="AMBIENT" target="alpha" value="255"/>
        <Font family="SYNC_TO_DEVICE" size="80" weight="THIN" color="#ffb0c0b0"/>
      </TimeText>
    </DigitalClock>
  </Scene>
</WatchFace>
'''
    XML.parent.mkdir(parents=True, exist_ok=True)
    XML.write_text(xml)


def main():
    save(skin_with_hole(), "pele")
    sc, box = sclera()
    save(sc, "esclera")
    save(iris(), "iris")
    save(eye_shine(), "brilho")
    save(lid(0.45), "palpebra_meia")
    save(lid(0.0), "palpebra")
    save(veins_layer(), "veias")
    save(slime_top(), "gosma_topo")
    save(drip(70), "gota", (22, 70))
    save(heart_icon(), "coracao")
    save(ambient(), "alien_ambient")
    write_xml(glyphs(), box)


def skin_with_hole():
    img = skin()
    a = ImageChops.subtract(Image.new("L", img.size, 255), almond_mask(1.0))
    img.putalpha(a)
    return img


if __name__ == "__main__":
    main()
