#!/usr/bin/env python3
"""Gera a face Tazo: imagem lenticular que troca de desenho ao inclinar o braço.

Lado A: robô parado num fundo amarelo com raios de sol.
Lado B: o mesmo robô acenando, num fundo rosa com estrelas.
Na transição aparece a mistura em listras, como num cartão lenticular de verdade.

Uso:  python3 tools/tazo.py
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FACE = "tazo"
OUT = ROOT / "faces" / FACE / "src/main/res/drawable-nodpi"
S = 4
W = 450
C = W / 2
K = (20, 16, 30, 255)          # contorno
LW = 7                          # espessura do contorno


def k(v):
    return v * S


def sunburst(d, c1, c2, rays=24, cx=C, cy=190):
    for i in range(rays):
        a0 = math.radians(i * 360 / rays)
        a1 = math.radians((i + 1) * 360 / rays + 0.3)
        R = 600
        d.polygon([(k(cx), k(cy)), (k(cx + R * math.cos(a0)), k(cy + R * math.sin(a0))),
                   (k(cx + R * math.cos(a1)), k(cy + R * math.sin(a1)))], fill=c1 if i % 2 else c2)


def star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = math.radians(i * 36 - 90)
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((k(cx + rr * math.cos(a)), k(cy + rr * math.sin(a))))
    d.polygon(pts, fill=fill, outline=K, width=k(3))


def robot(img, waving):
    d = ImageDraw.Draw(img)
    teal, teal_d, white = (70, 210, 205, 255), (30, 150, 150, 255), (255, 255, 255, 255)
    # sombra no chão
    d.ellipse([k(150), k(300), k(300), k(322)], fill=(0, 0, 0, 70))
    # pernas
    for x in (192, 240):
        d.rounded_rectangle([k(x), k(250), k(x + 20), k(306)], radius=k(6), fill=teal_d, outline=K, width=k(LW - 2))
        d.rounded_rectangle([k(x - 8), k(296), k(x + 28), k(312)], radius=k(7), fill=(255, 90, 90, 255), outline=K, width=k(LW - 2))
    # braço esquerdo (sempre para baixo)
    d.line([(k(160), k(196)), (k(138), k(250))], fill=K, width=k(18))
    d.line([(k(160), k(196)), (k(138), k(250))], fill=teal_d, width=k(10))
    d.ellipse([k(124), k(242), k(150), k(268)], fill=(255, 210, 60, 255), outline=K, width=k(LW - 2))
    # braço direito: para baixo ou acenando
    if waving:
        d.line([(k(290), k(196)), (k(326), k(132))], fill=K, width=k(18))
        d.line([(k(290), k(196)), (k(326), k(132))], fill=teal_d, width=k(10))
        d.ellipse([k(312), k(108), k(342), k(138)], fill=(255, 210, 60, 255), outline=K, width=k(LW - 2))
        for (x0, y0, x1, y1) in [(350, 104, 364, 94), (354, 124, 372, 122), (350, 144, 364, 152)]:
            d.line([(k(x0), k(y0)), (k(x1), k(y1))], fill=K, width=k(5))
    else:
        d.line([(k(290), k(196)), (k(312), k(250))], fill=K, width=k(18))
        d.line([(k(290), k(196)), (k(312), k(250))], fill=teal_d, width=k(10))
        d.ellipse([k(300), k(242), k(326), k(268)], fill=(255, 210, 60, 255), outline=K, width=k(LW - 2))
    # corpo
    d.rounded_rectangle([k(160), k(176), k(290), k(262)], radius=k(22), fill=teal, outline=K, width=k(LW))
    d.rounded_rectangle([k(196), k(196), k(254), k(240)], radius=k(10), fill=white, outline=K, width=k(4))
    for i, c in enumerate([(255, 90, 90, 255), (255, 210, 60, 255), (90, 140, 255, 255)]):
        d.ellipse([k(204 + i * 16), k(212), k(216 + i * 16), k(224)], fill=c, outline=K, width=k(2))
    # pescoço e cabeça
    d.rectangle([k(214), k(162), k(236), k(180)], fill=teal_d, outline=K, width=k(4))
    d.rounded_rectangle([k(150), k(78), k(300), k(170)], radius=k(30), fill=teal, outline=K, width=k(LW))
    # antena
    d.line([(k(225), k(78)), (k(225), k(50))], fill=K, width=k(6))
    if waving:
        hx, hy = 225, 42
        d.polygon([(k(hx), k(hy + 12)), (k(hx - 13), k(hy - 1)), (k(hx - 7), k(hy - 9)), (k(hx), k(hy - 4)),
                   (k(hx + 7), k(hy - 9)), (k(hx + 13), k(hy - 1))], fill=(255, 80, 140, 255), outline=K, width=k(3))
    else:
        d.ellipse([k(214), k(32), k(236), k(54)], fill=(255, 90, 90, 255), outline=K, width=k(4))
    # rosto
    d.rounded_rectangle([k(168), k(94), k(282), k(156)], radius=k(18), fill=(28, 34, 52, 255), outline=K, width=k(4))
    eye = (120, 255, 240, 255)
    if waving:
        for x in (198, 252):
            d.arc([k(x - 13), k(110), k(x + 13), k(136)], 200, 340, fill=eye, width=k(6))
        d.chord([k(208), k(126), k(242), k(150)], 0, 180, fill=eye)
        for x in (182, 268):
            d.ellipse([k(x - 8), k(134), k(x + 8), k(144)], fill=(255, 120, 160, 200))
    else:
        for x in (198, 252):
            d.ellipse([k(x - 11), k(112), k(x + 11), k(134)], fill=eye)
            d.ellipse([k(x - 3), k(116), k(x + 4), k(123)], fill=white)
        d.line([(k(212), k(144)), (k(238), k(144))], fill=eye, width=k(5))


def side(waving):
    img = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    if waving:
        sunburst(d, (255, 92, 168, 255), (200, 64, 230, 255))
        for (x, y, r) in [(80, 110, 16), (370, 95, 13), (95, 250, 10), (360, 250, 15), (300, 52, 8), (140, 50, 9)]:
            star(d, x, y, r, (255, 240, 120, 255))
    else:
        sunburst(d, (255, 214, 60, 255), (255, 178, 30, 255))
        for (x, y, r) in [(85, 115, 22), (365, 105, 16), (360, 250, 12)]:
            d.ellipse([k(x - r), k(y - r), k(x + r), k(y + r)], fill=(255, 255, 255, 230), outline=K, width=k(3))
    robot(img, waving)
    # faixa da hora (fixa nos dois lados, desenhada na face por cima)
    return img


def finish(img, name):
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, W * S - 1, W * S - 1], fill=255)
    out.paste(img, (0, 0), m)
    out.resize((W, W), Image.LANCZOS).save(OUT / f"{name}.png")
    print("ok", name)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    a, b = side(False), side(True)
    finish(a, "tazo_a")
    finish(b, "tazo_b")
    # B em listras verticais: aparece na transição, misturado com A
    stripes = Image.new("L", a.size, 0)
    sd = ImageDraw.Draw(stripes)
    for x in range(0, W, 6):
        sd.rectangle([k(x), 0, k(x + 3) - 1, k(W)], fill=255)
    bs = Image.new("RGBA", a.size, (0, 0, 0, 0))
    bs.paste(b, (0, 0), stripes)
    finish(bs, "tazo_b_listras")
    # relevo das lentes: linhas finas verticais
    ridges = Image.new("RGBA", a.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(ridges)
    for x in range(0, W, 3):
        rd.line([(k(x), 0), (k(x), k(W))], fill=(255, 255, 255, 26), width=k(1))
    finish(ridges, "tazo_relevo")
    # faixa de brilho holográfico (anda com a inclinação)
    sheen = Image.new("RGBA", (k(180), k(W)), (0, 0, 0, 0))
    sh = ImageDraw.Draw(sheen)
    for i in range(180):
        t = 1 - abs(i - 90) / 90
        hue = [(255, 120, 200), (120, 220, 255), (200, 255, 140)][i * 3 // 180]
        sh.line([(k(i), 0), (k(i), k(W))], fill=hue + (int(90 * t ** 2),), width=k(1))
    sheen = sheen.rotate(-18, resample=Image.BICUBIC, expand=False)
    sheen.resize((180, W), Image.LANCZOS).save(OUT / "tazo_brilho.png")
    # aro do tazo
    rim = Image.new("RGBA", a.size, (0, 0, 0, 0))
    ImageDraw.Draw(rim).ellipse([k(6), k(6), k(W - 6), k(W - 6)], outline=K, width=k(10))
    ImageDraw.Draw(rim).ellipse([k(14), k(14), k(W - 14), k(W - 14)], outline=(255, 255, 255, 200), width=k(3))
    finish(rim, "tazo_aro")
    # Always On: só o contorno do robô
    amb = Image.new("RGBA", a.size, (0, 0, 0, 255))
    robot(amb, False)
    g = amb.convert("L").point(lambda v: 255 if v < 40 else 0)
    edges = Image.new("RGBA", a.size, (150, 150, 165, 255))
    edges.putalpha(g.filter(ImageFilter.MaxFilter(3)).point(lambda v: int(v * 0.55)))
    edges.paste((0, 0, 0, 0), (0, k(300), k(W), k(W)))
    finish(edges, "tazo_ambient")


if __name__ == "__main__":
    main()
