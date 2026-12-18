#!/usr/bin/env python3
"""Gera as imagens (PNG) das faces: mostradores e ponteiros.

Uso:  python3 tools/gen_assets.py
As imagens vão para faces/<face>/src/main/res/drawable-nodpi/.
Tudo é desenhado em 4x e reduzido, para bordas suaves.
"""
import math
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageFilter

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


# ---------------------------------------------------------------- Código (chuva digital)
KATA = [chr(c) for c in range(0x30A2, 0x30F3)] + list("0123456789Z:.=*+<>")
CJK = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"


def glyph_column(d, f, x, y0, n, step, rnd, head=True, base=1.0):
    """Coluna de símbolos espelhados, com cabeça clara e cauda que some."""
    for i in range(n):
        t = i / max(1, n - 1)                # 0 = topo (cauda), 1 = cabeça
        ch = rnd.choice(KATA)
        if head and i == n - 1:
            col = (220, 255, 230, int(255 * base))
        else:
            g = int(90 + 165 * t)
            col = (0, g, int(g * 0.35), int(255 * base * (0.15 + 0.85 * t)))
        tmp = Image.new("RGBA", (int(step * S * 1.4), int(step * S * 1.4)), (0, 0, 0, 0))
        ImageDraw.Draw(tmp).text((tmp.width / 2, tmp.height / 2), ch, font=f, fill=col, anchor="mm")
        tmp = tmp.transpose(Image.FLIP_LEFT_RIGHT)
        d.alpha_composite(tmp, (int(x * S - tmp.width / 2), int((y0 + i * step) * S - tmp.height / 2)))


def glow_text(chars, font_path, size, fill, glow, out_face, prefix, height, pad=10, blur=7, shadow=None, italic_shift=0):
    """Gera um PNG por caractere (fonte bitmap) com brilho neon. Retorna {char: (nome, largura)}."""
    f = ImageFont.truetype(font_path, int(size * S))
    res = {}
    for ch in chars:
        bbox = f.getbbox(ch)
        w = int((bbox[2] - bbox[0]) / S) + pad * 2 + italic_shift
        if ch == ":":
            w = int(size * 0.34) + pad * 2
        img = Image.new("RGBA", (w * S, height * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        pos = (w * S / 2, height * S / 2)
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).text(pos, ch, font=f, fill=glow, anchor="mm")
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur * S)))
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur * S / 3)))
        if shadow:
            off, col = shadow
            ImageDraw.Draw(img).text((pos[0] + off * S, pos[1] + off * S), ch, font=f, fill=col, anchor="mm")
        d.text(pos, ch, font=f, fill=fill, anchor="mm")
        name = prefix + ("colon" if ch == ":" else ch)
        save(img, out_face, name)
        res[ch] = (name, w)
    return res


def codigo():
    import random
    face = "codigo"
    rnd = random.Random(7)
    f = ImageFont.truetype(CJK, 15 * S)
    img, d = canvas(bg=(0, 0, 0, 255))
    step = 19
    for col in range(24):
        x = 10 + col * 18.7
        y = rnd.randint(-300, 200)
        while y < W:
            n = rnd.randint(6, 18)
            glyph_column(img, f, x, y, n, step, rnd, head=rnd.random() < 0.5, base=0.8)
            y += n * step + rnd.randint(40, 160)
    # faixa escura atrás da hora, para ler bem
    band = Image.new("L", (W * S, W * S), 0)
    ImageDraw.Draw(band).rounded_rectangle([20 * S, 150 * S, 430 * S, 300 * S], radius=40 * S, fill=215)
    band = band.filter(ImageFilter.GaussianBlur(26 * S))
    dark = Image.new("RGBA", img.size, (0, 0, 0, 255))
    dark.putalpha(band)
    img.alpha_composite(dark)
    save(img, face, "rain")
    # rastros que caem (animados no relógio)
    for k, n in enumerate([14, 11, 16, 12]):
        col, dd = canvas(24, 14 * 19 + 10)
        glyph_column(col, f, 12, 10, n if n <= 14 else 14, 19, random.Random(k + 40), head=True)
        save(col, face, f"streak{k}")
    glow_text("0123456789:", MONO, 100, (200, 255, 215, 255), (0, 255, 110, 230),
              face, "d_", 130, pad=6, blur=7)


# ---------------------------------------------------------------- Costa Neon
def costa():
    face = "costa"
    hz = 292                                   # linha do horizonte
    img, d = canvas(bg=(0, 0, 0, 255))
    sky = [(0, (22, 8, 54)), (0.45, (92, 18, 112)), (0.78, (255, 46, 136)), (1, (255, 150, 60))]
    for y in range(hz * S):
        t = y / (hz * S)
        for (a, ca), (b, cb) in zip(sky, sky[1:]):
            if a <= t <= b:
                u = (t - a) / (b - a)
                c = tuple(int(ca[i] + (cb[i] - ca[i]) * u) for i in range(3))
                break
        d.line([(0, y), (W * S, y)], fill=c + (255,))
    # estrelas
    import random
    rnd = random.Random(3)
    for _ in range(40):
        x, y = rnd.uniform(40, 410), rnd.uniform(30, 150)
        r = rnd.uniform(0.6, 1.5)
        d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=(255, 230, 250, rnd.randint(120, 230)))
    # sol com faixas
    sun = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun)
    R, cy = 92, hz - 8
    for y in range(int((cy - R) * S), int(hz * S)):
        t = (y / S - (cy - R)) / R
        c = (255, int(236 - 120 * min(1, t)), int(120 - 40 * min(1, t)), 255)
        dx = math.sqrt(max(0, R * R - (y / S - cy) ** 2)) * S
        yy = y / S
        if yy > cy - R * 0.25:
            k = (yy - (cy - R * 0.25))
            gap = 2 + k / 9
            if (k % 13) < gap:
                continue
        sd.line([(C * S - dx, y), (C * S + dx, y)], fill=c)
    glow = sun.filter(ImageFilter.GaussianBlur(18 * S))
    img.alpha_composite(glow)
    img.alpha_composite(sun)
    # mar
    for y in range(hz * S, W * S):
        t = (y - hz * S) / ((W - hz) * S)
        c = (int(40 - 30 * t), int(10 + 4 * t), int(80 - 40 * t), 255)
        d.line([(0, y), (W * S, y)], fill=c)
    for i in range(12):
        y = hz + 6 + i * i * 1.1 + i * 4
        half = (70 - i * 4.5)
        if half < 6:
            break
        d.line([((C - half) * S, y * S), ((C + half) * S, y * S)], fill=(255, 90, 150, 200 - i * 14), width=int(2.2 * S))
    d.line([(0, hz * S), (W * S, hz * S)], fill=(80, 240, 255, 255), width=2 * S)

    def palm(x0, y0, h, lean, mirror=False):
        L = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(L)
        pts = []
        for i in range(31):
            t = i / 30
            pts.append(((x0 + lean * t * t) * S, (y0 - h * t) * S))
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            ld.line([a, b], fill=(10, 2, 20, 255), width=int((9 - 5 * i / 30) * S))
        tx, ty = pts[-1]
        for ang, ln in [(-160, 80), (-130, 90), (-95, 70), (-60, 90), (-25, 85), (10, 75), (-190, 65)]:
            a = math.radians(ang)
            fp = []
            for j in range(21):
                t = j / 20
                fx = tx + math.cos(a) * ln * t * S
                fy = ty + (math.sin(a) * ln * t + 38 * t * t) * S
                fp.append((fx, fy))
            for j, (a1, b1) in enumerate(zip(fp, fp[1:])):
                ld.line([a1, b1], fill=(10, 2, 20, 255), width=int((7 - 6 * j / 20) * S))
        if mirror:
            L = L.transpose(Image.FLIP_LEFT_RIGHT)
        img.alpha_composite(L)

    palm(70, 330, 230, 40)
    palm(25, 340, 170, 25)
    palm(60, 335, 210, 30, mirror=True)
    # máscara redonda
    out = Image.new("RGBA", img.size, (0, 0, 0, 255))
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, W * S - 1, W * S - 1], fill=255)
    out.paste(img, (0, 0), m)
    save(out, face, "scene")

    # Always On: só o contorno do sol e o horizonte, bem fracos
    amb, ad = canvas()
    for k in range(5):
        yy = hz - 8 - R * 0.25 + k * 15
        dx = math.sqrt(max(0, R * R - (yy - (hz - 8)) ** 2))
        if yy < hz:
            ad.line([((C - dx) * S, yy * S), ((C + dx) * S, yy * S)], fill=(255, 60, 140, 160), width=2 * S)
    ad.line([(60 * S, hz * S), (390 * S, hz * S)], fill=(60, 200, 220, 150), width=2 * S)
    save(amb, face, "scene_ambient")

    glow_text("0123456789:", str(FONT_DIR / "InterDisplay-BlackItalic.otf"), 90, (255, 244, 252, 255),
              (255, 40, 150, 255), face, "d_", 120, pad=5, blur=8, shadow=(4, (40, 230, 255, 255)), italic_shift=8)


# ---------------------------------------------------------------- Bloco (neobrutalismo)
def brutal_box(d, x0, y0, x1, y1, fill, r=14, border=6, shadow=8):
    k = lambda v: v * S
    d.rounded_rectangle([k(x0 + shadow), k(y0 + shadow), k(x1 + shadow), k(y1 + shadow)], radius=k(r), fill=(0, 0, 0, 255))
    d.rounded_rectangle([k(x0), k(y0), k(x1), k(y1)], radius=k(r), fill=fill, outline=(0, 0, 0, 255), width=k(border))


def bloco():
    face = "bloco"
    img, d = canvas(bg=(255, 225, 77, 255))
    # pontilhado de fundo
    for y in range(12, W, 22):
        for x in range(12 + (y // 22 % 2) * 11, W, 22):
            d.ellipse([(x - 1.6) * S, (y - 1.6) * S, (x + 1.6) * S, (y + 1.6) * S], fill=(0, 0, 0, 40))
    brutal_box(d, 128, 64, 322, 116, (255, 111, 181, 255), r=26)        # data
    brutal_box(d, 42, 132, 400, 276, (255, 255, 255, 255), r=18)       # hora
    brutal_box(d, 62, 294, 236, 362, (92, 225, 230, 255), r=16)        # passos
    brutal_box(d, 252, 294, 382, 362, (163, 230, 53, 255), r=16)       # bateria
    # trilho da barra de passos
    d.rounded_rectangle([78 * S, 340 * S, 220 * S, 350 * S], radius=5 * S, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=int(2.5 * S))
    # estrela adesivo
    cx, cy, R, r = 84, 100, 28, 12
    pts = []
    for i in range(10):
        a = math.radians(i * 36 - 90 - 14)
        rr = R if i % 2 == 0 else r
        pts.append(((cx + rr * math.cos(a)) * S, (cy + rr * math.sin(a)) * S))
    d.polygon([(x + 5 * S, y + 5 * S) for x, y in pts], fill=(0, 0, 0, 255))
    d.polygon(pts, fill=(255, 255, 255, 255))
    d.line(pts + [pts[0]], fill=(0, 0, 0, 255), width=5 * S, joint="curve")
    out = Image.new("RGBA", img.size, (0, 0, 0, 255))
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, W * S - 1, W * S - 1], fill=255)
    out.paste(img, (0, 0), m)
    save(out, face, "board")

    # Always On: só o contorno do cartão da hora
    amb, ad = canvas()
    ad.rounded_rectangle([42 * S, 132 * S, 400 * S, 276 * S], radius=18 * S, outline=(200, 200, 200, 255), width=3 * S)
    save(amb, face, "board_ambient")

    glow_text("0123456789:", str(FONT_DIR / "InterDisplay-Black.otf"), 112, (0, 0, 0, 255),
              (0, 0, 0, 0), face, "d_", 124, pad=2, blur=1)


# ---------------------------------------------------------------- Vidro (liquid glass)
def glass(base, shape_mask, bbox, magnify=1.12, blur=10, tint=(255, 255, 255, 46)):
    """Aplica uma peça de vidro: lente que amplia e desfoca o fundo, tinta clara, borda com reflexo."""
    x0, y0, x1, y1 = [int(v * S) for v in bbox]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    # sombra suave embaixo
    sh = shape_mask.filter(ImageFilter.GaussianBlur(14 * S)).point(lambda v: int(v * 0.45))
    shadow = Image.new("RGBA", base.size, (10, 0, 30, 255)); shadow.putalpha(sh)
    shadow = shadow.transform(base.size, Image.AFFINE, (1, 0, 0, 0, 1, -8 * S))
    base.alpha_composite(shadow)
    # lente: amplia o fundo em torno do centro e desfoca
    w, h = base.size
    a = 1 / magnify
    lens = base.transform((w, h), Image.AFFINE, (a, 0, cx - a * cx, 0, a, cy - a * cy), resample=Image.BICUBIC)
    lens = lens.filter(ImageFilter.GaussianBlur(blur * S))
    tint_l = Image.new("RGBA", base.size, tint)
    lens.alpha_composite(tint_l)
    base.paste(lens, (0, 0), shape_mask)
    # borda: anel claro em cima/esquerda, escuro embaixo/direita
    edge = ImageChops.subtract(shape_mask, shape_mask.filter(ImageFilter.MinFilter(9)))
    grad = Image.linear_gradient("L").rotate(45, expand=False).resize(base.size)
    hi = Image.new("RGBA", base.size, (255, 255, 255, 255))
    hi.putalpha(ImageChops.multiply(edge, grad.point(lambda v: 255 - v)))
    lo = Image.new("RGBA", base.size, (255, 255, 255, 255))
    lo.putalpha(ImageChops.multiply(edge, grad.point(lambda v: int(v * 0.45))))
    base.alpha_composite(hi)
    base.alpha_composite(lo)
    # brilho interno de cima
    gl = Image.new("L", base.size, 0)
    ImageDraw.Draw(gl).ellipse([x0 + (x1 - x0) * 0.08, y0 - (y1 - y0) * 0.25, x1 - (x1 - x0) * 0.08, y0 + (y1 - y0) * 0.45], fill=60)
    gl = ImageChops.multiply(gl.filter(ImageFilter.GaussianBlur(10 * S)), shape_mask)
    shine = Image.new("RGBA", base.size, (255, 255, 255, 255)); shine.putalpha(gl)
    base.alpha_composite(shine)


def vidro():
    face = "vidro"
    base = Image.new("RGBA", (W * S, W * S), (30, 12, 70, 255))
    blobs = Image.new("RGBA", base.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(blobs)
    for (x, y, r, c) in [(110, 120, 150, (120, 60, 255)), (360, 110, 130, (255, 80, 160)),
                         (330, 360, 160, (255, 150, 50)), (90, 370, 130, (40, 190, 255)),
                         (225, 240, 90, (255, 220, 120))]:
        bd.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=c + (255,))
    blobs = blobs.filter(ImageFilter.GaussianBlur(50 * S))
    base.alpha_composite(blobs)
    # bolhinhas soltas, para o vidro ter o que distorcer
    bub = Image.new("RGBA", base.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(bub)
    for (x, y, r) in [(62, 200, 10), (392, 236, 8), (300, 52, 6), (160, 422, 7), (410, 300, 5), (40, 280, 4)]:
        rd.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=(255, 255, 255, 120),
                   outline=(255, 255, 255, 230), width=int(1.5 * S))
    base.alpha_composite(bub)
    # lente redonda da hora
    m = Image.new("L", base.size, 0)
    ImageDraw.Draw(m).ellipse([95 * S, 88 * S, 355 * S, 348 * S], fill=255)
    glass(base, m, (95, 88, 355, 348), magnify=1.18, blur=8, tint=(255, 255, 255, 30))
    # pílulas de passos e bateria
    for bb in [(98, 362, 218, 410), (232, 362, 352, 410)]:
        m = Image.new("L", base.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([v * S for v in bb], radius=26 * S, fill=255)
        glass(base, m, bb, magnify=1.08, blur=6)
    out = Image.new("RGBA", base.size, (0, 0, 0, 255))
    mk = Image.new("L", base.size, 0)
    ImageDraw.Draw(mk).ellipse([0, 0, W * S - 1, W * S - 1], fill=255)
    out.paste(base, (0, 0), mk)
    save(out, face, "glass")

    amb, ad = canvas()
    ad.ellipse([95 * S, 88 * S, 355 * S, 348 * S], outline=(150, 150, 170, 255), width=2 * S)
    save(amb, face, "glass_ambient")


# ---------------------------------------------------------------- Pista (painel esportivo)
def pista():
    face = "pista"
    orange = (255, 90, 31, 255)
    img, d = canvas(bg=(8, 8, 10, 255))
    # textura de fibra de carbono
    for y in range(0, W, 6):
        for x in range(0, W, 6):
            if (x // 6 + y // 6) % 2:
                d.rectangle([x * S, y * S, (x + 3) * S, (y + 6) * S], fill=(22, 22, 26, 255))
            else:
                d.rectangle([x * S, y * S, (x + 6) * S, (y + 3) * S], fill=(22, 22, 26, 255))
    # vinheta para escurecer as bordas
    vg = Image.radial_gradient("L").resize(img.size).point(lambda v: min(255, max(0, int((v - 90) * 1.6))))
    dark = Image.new("RGBA", img.size, (0, 0, 0, 255)); dark.putalpha(vg)
    img.alpha_composite(dark)
    d = ImageDraw.Draw(img)
    # trilho dos segundos
    d.ellipse([(C - 209) * S, (C - 209) * S, (C + 209) * S, (C + 209) * S], outline=(40, 40, 46, 255), width=8 * S)
    # escala do bisel
    f = font("InterDisplay-BoldItalic.otf", 15)
    for m in range(60):
        deg = m * 6
        if m % 5 == 0:
            tick(d, 180, 196, deg, 3, (235, 235, 240, 255))
            if m:
                x, y = polar(166, deg)
                d.text((x, y), str(m), font=f, fill=(150, 150, 160, 255), anchor="mm")
        else:
            tick(d, 188, 196, deg, 1.6, (110, 110, 120, 255))
    # triângulo laranja no 12
    x, y = polar(170, 0)
    d.polygon([(x - 8 * S, y - 8 * S), (x + 8 * S, y - 8 * S), (x, y + 6 * S)], fill=orange)
    # dois mostradores pequenos
    for cx, cy in [(154, 306), (296, 306)]:
        d.ellipse([(cx - 50) * S, (cy - 50) * S, (cx + 50) * S, (cy + 50) * S], fill=(14, 14, 18, 255), outline=(60, 60, 68, 255), width=2 * S)
        for k in range(10):
            a = math.radians(-135 + k * 30 - 90)
            # marcações ao longo de 270 graus
        for k in range(11):
            deg = -135 + k * 27
            tick(d, 36, 42, deg, 1.6, (120, 120, 130, 255)) if False else None
            a = math.radians(deg - 90)
            d.line([((cx + 33 * math.cos(a)) * S, (cy + 33 * math.sin(a)) * S),
                    ((cx + 38 * math.cos(a)) * S, (cy + 38 * math.sin(a)) * S)], fill=(120, 120, 130, 255), width=int(1.6 * S))
    # faixa laranja inclinada atrás da hora (listra de corrida)
    st = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.polygon([(118 * S, 216 * S), (342 * S, 216 * S), (336 * S, 222 * S), (112 * S, 222 * S)], fill=orange)
    img.alpha_composite(st)
    out = Image.new("RGBA", img.size, (0, 0, 0, 255))
    mk = Image.new("L", img.size, 0)
    ImageDraw.Draw(mk).ellipse([0, 0, W * S - 1, W * S - 1], fill=255)
    out.paste(img, (0, 0), mk)
    save(out, face, "dash")

    amb, ad = canvas()
    for m in range(12):
        tick(ad, 184, 196, m * 30, 2, (130, 130, 140, 255))
    for cx, cy in [(154, 306), (296, 306)]:
        ad.ellipse([(cx - 50) * S, (cy - 50) * S, (cx + 50) * S, (cy + 50) * S], outline=(80, 80, 90, 255), width=2 * S)
    save(amb, face, "dash_ambient")

    glow_text("0123456789:", str(FONT_DIR / "InterDisplay-BlackItalic.otf"), 96, (255, 255, 255, 255),
              (0, 0, 0, 0), face, "d_", 112, pad=3, blur=1, italic_shift=10)


if __name__ == "__main__":
    orbita()
    mare()
    codigo()
    costa()
    bloco()
    vidro()
    pista()
