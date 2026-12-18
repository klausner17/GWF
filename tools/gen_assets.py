#!/usr/bin/env python3
"""Gera as imagens (PNG) das faces: mostradores e ponteiros.

Uso:  python3 tools/gen_assets.py
As imagens vão para faces/<face>/src/main/res/drawable-nodpi/.
Tudo é desenhado em 4x e reduzido, para bordas suaves.
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
S = 4            # supersampling
W = 450          # tamanho da face em px
C = W / 2
FONT_DIR = Path("/usr/share/fonts/opentype/inter")


def font(name, size):
    return ImageFont.truetype(str(FONT_DIR / name), int(size * S))


def canvas(w=W, h=W, bg=(0, 0, 0, 0)):
    img = Image.new("RGBA", (w * S, h * S), bg)
    return img, ImageDraw.Draw(img)


def save(img, face, name, w=None, h=None):
    w = w or img.width // S
    h = h or img.height // S
    out = ROOT / "faces" / face / "src/main/res/drawable-nodpi" / f"{name}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    img.resize((w, h), Image.LANCZOS).save(out)
    print("ok", out.relative_to(ROOT))


def polar(r, deg, cx=C, cy=C):
    a = math.radians(deg - 90)
    return (cx + r * math.cos(a)) * S, (cy + r * math.sin(a)) * S


def tick(d, r1, r2, deg, width, color):
    d.line([polar(r1, deg), polar(r2, deg)], fill=color, width=int(width * S))


def round_hand(w, h, pivot, body, color, tail_color=None):
    """Ponteiro em barra arredondada. pivot = y do eixo (px)."""
    img, d = canvas(w, h)
    r = w * S / 2
    d.rounded_rectangle([0, 0, w * S - 1, body * S], radius=r, fill=color)
    if tail_color:
        d.rounded_rectangle([w * S * 0.3, (pivot - 4) * S, w * S * 0.7, h * S - 1],
                            radius=w * S * 0.2, fill=tail_color)
    return img


# ---------------------------------------------------------------- Órbita
def orbita():
    face = "orbita"
    accent = (255, 106, 61, 255)
    img, d = canvas()
    # anel interno discreto
    d.ellipse([(C - 150) * S, (C - 150) * S, (C + 150) * S, (C + 150) * S],
              outline=(32, 32, 32, 255), width=2 * S)
    for m in range(60):
        deg = m * 6
        if m % 5 == 0:
            if m == 0:
                tick(d, 184, 214, deg - 2.2, 5, (245, 245, 245, 255))
                tick(d, 184, 214, deg + 2.2, 5, (245, 245, 245, 255))
            else:
                tick(d, 190, 214, deg, 5, (245, 245, 245, 255))
        else:
            tick(d, 205, 214, deg, 2, (110, 110, 110, 255))
    # ponto laranja na órbita, às 12
    x, y = polar(150, 0)
    d.ellipse([x - 5 * S, y - 5 * S, x + 5 * S, y + 5 * S], fill=accent)
    save(img, face, "dial")

    # versão Always On: só os marcadores de hora, finos
    img, d = canvas()
    for h in range(12):
        tick(d, 194, 214, h * 30, 3, (150, 150, 150, 255))
    save(img, face, "dial_ambient")

    save(round_hand(24, 160, 148, 148, (245, 245, 245, 255)), face, "hour")
    save(round_hand(16, 214, 202, 202, (245, 245, 245, 255)), face, "minute")
    # segundos: haste laranja fina com contrapeso
    img, d = canvas(14, 240)
    cx = 7 * S
    d.rounded_rectangle([cx - 1.5 * S, 0, cx + 1.5 * S, 240 * S - 1], radius=1.5 * S, fill=accent)
    d.ellipse([cx - 6 * S, (240 - 30) * S, cx + 6 * S, (240 - 18) * S], fill=accent)
    save(img, face, "second")


# ---------------------------------------------------------------- Maré
def wave_ring(d, r, amp, waves, phase, color, width):
    pts = []
    for i in range(721):
        t = i / 720 * 360
        rr = r + amp * math.sin(math.radians(t * waves + phase))
        pts.append(polar(rr, t))
    d.line(pts, fill=color, width=int(width * S), joint="curve")


def mare():
    face = "mare"
    sand = (242, 227, 198, 255)
    # fundo: gradiente radial azul-oceano
    base = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 255))
    px = Image.radial_gradient("L").resize((W * S, W * S))
    inner, outer = (14, 70, 104), (3, 16, 30)
    grad = Image.merge("RGB", [px.point(lambda v, a=a, b=b: int(a + (b - a) * min(1, v / 255 * 1.15)))
                               for a, b in zip(inner, outer)]).convert("RGBA")
    mask = Image.new("L", (W * S, W * S), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, W * S - 1, W * S - 1], fill=255)
    base.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(base)
    # anéis de maré (ondas concêntricas)
    for i, r in enumerate([70, 98, 126, 154]):
        wave_ring(d, r, 3 + i * 0.6, 9 + i * 2, i * 40, (90, 190, 200, 70 - i * 10), 1.6)
    # minutos em pontos
    for m in range(60):
        if m % 5:
            x, y = polar(206, m * 6)
            d.ellipse([x - 1.6 * S, y - 1.6 * S, x + 1.6 * S, y + 1.6 * S], fill=(160, 200, 210, 200))
    # números 12, 3, 9 e marcas nas outras horas (o 6 vira janela de data)
    f = font("InterDisplay-Bold.otf", 46)
    for h, (dx, dy) in {12: (0, -176), 3: (176, 0), 9: (-176, 0)}.items():
        d.text(((C + dx) * S, (C + dy) * S), str(h), font=f, fill=sand, anchor="mm")
    for h in [1, 2, 4, 5, 7, 8, 10, 11]:
        tick(d, 186, 206, h * 30, 5, sand)
    save(base, face, "dial")

    img, d = canvas()
    f = font("InterDisplay-Light.otf", 46)
    for h, (dx, dy) in {12: (0, -176), 3: (176, 0), 9: (-176, 0)}.items():
        d.text(((C + dx) * S, (C + dy) * S), str(h), font=f, fill=(170, 170, 170, 255), anchor="mm")
    for h in [1, 2, 4, 5, 7, 8, 10, 11]:
        tick(d, 190, 206, h * 30, 2, (140, 140, 140, 255))
    save(img, face, "dial_ambient")

    def leaf(w, h, pivot, color, edge):
        img, d = canvas(w, h)
        cx = w / 2
        pts = [(cx, 0), (w - 1, pivot * 0.55), (cx + 3, pivot), (cx + 2, h - 1),
               (cx - 2, h - 1), (cx - 3, pivot), (1, pivot * 0.55)]
        d.polygon([(x * S, y * S) for x, y in pts], fill=color, outline=edge, width=2 * S)
        # nervura central
        d.line([(cx * S, 14 * S), (cx * S, pivot * 0.8 * S)], fill=edge, width=2 * S)
        return img

    save(leaf(30, 150, 136, sand, (3, 16, 30, 255)), face, "hour")
    save(leaf(22, 208, 194, sand, (3, 16, 30, 255)), face, "minute")
    coral = (255, 122, 89, 255)
    img, d = canvas(16, 236)
    cx = 8 * S
    d.rounded_rectangle([cx - 1.4 * S, 0, cx + 1.4 * S, 236 * S - 1], radius=1.4 * S, fill=coral)
    d.ellipse([cx - 6 * S, 20 * S, cx + 6 * S, 32 * S], outline=coral, width=int(2.4 * S))
    save(img, face, "second")


if __name__ == "__main__":
    orbita()
    mare()
