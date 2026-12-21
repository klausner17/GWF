#!/usr/bin/env python3
"""Gera a face Cogumelo: relógio de ponteiros divertido num anel de cogumelos.

Uma clareira de musgo vista de cima, com um anel de grama mais escura (o "anel de fadas") e
12 cogumelinhos de chapéu pintado em volta, como marcas das horas (maiores às 12, 3, 6 e 9).
A cada 20 s os cogumelos dão um pulinho em onda, um depois do outro, e soltam uma nuvenzinha
de esporos. Os ponteiros são dois gravetos claros de bétula, com uma folhinha no dos minutos.
A data fica numa fatia de tronco, e os widgets em duas pedras chatas.
No Always On: fundo preto, cogumelos e gravetos em traço fino cinza.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/cogumelo.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "cogumelo"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, chapéu, musgo, esporos)
    ("cor_morango", "Morango", "Strawberry", "Fresa", "#ffe0392c", "#ff2c5428", "#fffff0c8"),
    ("cor_abobora", "Abóbora", "Pumpkin", "Calabaza", "#fff08a2a", "#ff34502a", "#ffffe6a8"),
    ("cor_ameixa", "Ameixa", "Plum", "Ciruela", "#ffa868e0", "#ff243f30", "#ffecd8ff"),
    ("cor_lago", "Lago", "Lake", "Lago", "#ff3fa6ec", "#ff21433a", "#ffd2f2ff"),
    ("cor_limao", "Limão", "Lemon", "Limón", "#ffeed23c", "#ff2a4a30", "#fffffbd0"),
]
NOME = ("Cogumelo", "Mushroom", "Seta")
COR_CONFIG = ("Chapéu", "Cap", "Sombrero")

R_ANEL = 166
PEDRAS = [(120, 225, 47), (344, 225, 33)]     # pedras dos widgets (cx, cy, r)
TRONCO = (225, 318, 52, 25)                   # fatia de tronco da data (cx, cy, rx, ry)
CICLO, ATRASO = 20, 6   # pulinho a cada 20 s; +6 s para começar aos 34 s da prévia animada
PASSO, DUR = 0.12, 0.7  # tempo entre um cogumelo e o próximo; duração do pulinho
CREME = (238, 230, 208)

# tamanhos dos cogumelos: (caixa w, caixa h, raio x do chapéu, altura do chapéu, largura e altura do pé)
TAM = {"p": (42, 46, 15, 13, 9, 12), "g": (58, 64, 22, 19, 13, 17)}


def k(v):
    return int(round(v * S))


def polar(r, a, cx=C, cy=C):
    """Ponto a r pixels do centro, no ângulo a (graus, 0 = 12 horas, sentido horário)."""
    t = math.radians(a)
    return cx + r * math.sin(t), cy - r * math.cos(t)


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name, reduz=True):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    if reduz:
        img = img.resize((img.width // S, img.height // S), Image.LANCZOS)
    img.save(p)


def circulo(d, cx, cy, r, **kw):
    d.ellipse([k(cx - r), k(cy - r), k(cx + r), k(cy + r)], **kw)


def rgba(rgb, a):
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(a, 0, 255)]).astype(np.uint8), "RGBA")


def ruido(n, escala, seed):
    """Ruído suave n×n em [-1, 1]: aleatório pequeno ampliado."""
    rng = np.random.default_rng(seed)
    m = max(2, int(n / escala))
    a = (rng.random((m, m)) * 255).astype(np.uint8)
    b = np.asarray(Image.fromarray(a).resize((n, n), Image.BICUBIC), dtype=np.float32)
    return b / 127.5 - 1


# ---------------------------------------------------------------- cogumelos

def marcas_pos():
    for i in range(12):
        x, y = polar(R_ANEL, i * 30)
        yield i, x, y, "g" if i % 3 == 0 else "p"


def geo(t):
    """Geometria de um cogumelo na sua caixa: (w, h, cx, y_chapeu, rx, ry, pw, ph, base)."""
    w, h, rx, ry, pw, ph = TAM[t]
    base = h - 5
    yc = base - ph
    return w, h, w / 2, yc, rx, ry, pw, ph, base


def pos_sprite(x, y, t):
    """Canto da caixa do cogumelo para que o meio dele fique no ponto (x, y) do anel."""
    w, h, cx, yc, rx, ry, pw, ph, base = geo(t)
    meio = (yc - ry + base) / 2
    return int(round(x - cx)), int(round(y - meio))


def mascara_chapeu(t):
    w, h, cx, yc, rx, ry, pw, ph, base = geo(t)
    im, d = tela(w, h)
    d.pieslice([k(cx - rx), k(yc - ry), k(cx + rx), k(yc + ry)], 180, 360, fill=(255, 255, 255, 255))
    d.ellipse([k(cx - rx), k(yc - ry * 0.24), k(cx + rx), k(yc + ry * 0.24)], fill=(255, 255, 255, 255))
    return np.array(im)[..., 3]


def chapeu(t):
    """Chapéu em tons de cinza (tingido na cor escolhida): luz do alto à esquerda, aba mais escura."""
    w, h, cx, yc, rx, ry, pw, ph, base = geo(t)
    m = mascara_chapeu(t).astype(np.float32)
    yy, xx = np.mgrid[0:k(h), 0:k(w)].astype(np.float32) / S
    nx, ny = (xx - cx) / rx, (yy - yc) / ry
    v = np.clip(1.08 - 0.42 * np.hypot(nx + 0.38, ny + 0.62), 0.5, 1)
    v = np.where(yy > yc + ry * 0.02, v * 0.74, v)
    return rgba(np.dstack([v * 255] * 3), m)


def corpo(t):
    """Pé creme, bolinhas brancas e brilho do chapéu (sem cor). Por cima do chapéu tingido."""
    w, h, cx, yc, rx, ry, pw, ph, base = geo(t)
    m = mascara_chapeu(t)
    pe, dp = tela(w, h)
    pts = [(k(cx - pw / 2), k(yc)), (k(cx + pw / 2), k(yc)),
           (k(cx + pw / 2 + 1.6), k(base - 2)), (k(cx - pw / 2 - 1.6), k(base - 2))]
    dp.polygon(pts, fill=CREME + (255,))
    dp.ellipse([k(cx - pw / 2 - 1.6), k(base - 4), k(cx + pw / 2 + 1.6), k(base)], fill=CREME + (255,))
    a = np.array(pe).astype(np.float32)
    yy, xx = np.mgrid[0:k(h), 0:k(w)].astype(np.float32) / S
    sombra = np.clip((xx - cx) / (pw / 2 + 2), 0, 1) * 0.28 + np.clip(1 - (yy - yc) / 5, 0, 1) * 0.45
    a[..., :3] *= (1 - sombra)[..., None]
    a[..., 3] = np.where(m > 0, 0, a[..., 3])
    im = Image.fromarray(a.astype(np.uint8), "RGBA")
    # bolinhas e brilho só dentro do chapéu
    top, dt = tela(w, h)
    rng = np.random.default_rng(7 if t == "p" else 11)
    esc = rx / 15
    for bx, by, br in ((-0.45, -0.45, 2.6), (0.1, -0.78, 2.2), (0.55, -0.35, 2.9), (-0.05, -0.2, 1.8),
                       (-0.8, -0.05, 1.6), (0.82, -0.02, 1.5)):
        px, py = cx + bx * rx + rng.uniform(-0.6, 0.6), yc + by * ry + rng.uniform(-0.5, 0.5)
        r = br * esc
        dt.ellipse([k(px - r), k(py - r * 0.8), k(px + r), k(py + r * 0.8)], fill=(250, 246, 236, 240))
    g, dg = tela(w, h)
    dg.ellipse([k(cx - rx * 0.62), k(yc - ry * 0.9), k(cx - rx * 0.1), k(yc - ry * 0.55)], fill=(255, 255, 255, 120))
    top.alpha_composite(g.filter(ImageFilter.GaussianBlur(k(1.4))))
    arr = np.array(top)
    arr[..., 3] = (arr[..., 3].astype(np.float32) * (m / 255.0)).astype(np.uint8)
    im.alpha_composite(Image.fromarray(arr, "RGBA"))
    return im


def esporos():
    """Nuvenzinha de esporos (branca, tingida): pontinhos soltos e um brilho fraco."""
    im, d = tela(34, 30)
    g, dg = tela(34, 30)
    circulo(dg, 17, 17, 9, fill=(255, 255, 255, 70))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(k(3))))
    d = ImageDraw.Draw(im)
    for x, y, r in ((9, 18, 1.6), (14, 10, 1.3), (20, 15, 1.8), (26, 9, 1.2), (24, 22, 1.3), (16, 23, 1.1),
                    (11, 6, 0.9), (29, 16, 1.0), (19, 5, 1.0)):
        circulo(d, x, y, r, fill=(255, 255, 255, 235))
    return im


def marcas_ambient():
    """Always On: contorno fino cinza de cada cogumelo, no lugar dele."""
    im, d = tela()
    for i, x, y, t in marcas_pos():
        w, h, cx, yc, rx, ry, pw, ph, base = geo(t)
        ox, oy = pos_sprite(x, y, t)
        cx, yc, base = cx + ox, yc + oy, base + oy
        cor = (150, 150, 144, 255)
        d.arc([k(cx - rx), k(yc - ry), k(cx + rx), k(yc + ry)], 180, 360, fill=cor, width=k(1.5))
        d.arc([k(cx - rx), k(yc - ry * 0.24), k(cx + rx), k(yc + ry * 0.24)], 0, 180, fill=cor, width=k(1.5))
        y0 = yc + ry * 0.24
        d.line([(k(cx - pw / 2), k(y0)), (k(cx - pw / 2 - 1.2), k(base))], fill=cor, width=k(1.4))
        d.line([(k(cx + pw / 2), k(y0)), (k(cx + pw / 2 + 1.2), k(base))], fill=cor, width=k(1.4))
    return im


# ---------------------------------------------------------------- chão

def chao():
    """Por cima da cor do musgo: textura de musgo, anel de grama escura, vinheta, sombras dos
    cogumelos, trevinhos, pedrinhas e folhas caídas. Sem cor própria, a não ser os detalhes."""
    n = W
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.hypot(xx + 0.5 - C, yy + 0.5 - C)
    t = 0.55 * ruido(n, 40, 1) + 0.3 * ruido(n, 12, 2) + 0.25 * ruido(n, 3, 3) + 0.15 * ruido(n, 1.2, 4)
    escuro = np.clip(-t, 0, 2) * 70 + np.clip((r - 150) / 75, 0, 1) ** 2 * 110
    escuro += np.exp(-((r - R_ANEL) / 20) ** 2) * 55               # anel de grama mais escura
    claro = np.clip(t, 0, 2) * 34 + np.clip(1 - r / 140, 0, 1) * 16  # clareira mais clara no meio
    a = np.abs(claro - escuro)
    cor = np.where((claro > escuro)[..., None], np.array([235, 255, 200.0]), np.array([0, 6, 0.0]))
    base_ = rgba(cor, a)
    im = base_.resize((k(W), k(W)), Image.BICUBIC)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(21)

    def livre(x, y, folga, anel=True):
        if anel and math.hypot(x - C, y - C) > 200:
            return False
        if anel and abs(math.hypot(x - C, y - C) - R_ANEL) < 30:
            return False
        if any(math.hypot(x - cx, y - cy) < rr + folga for cx, cy, rr in PEDRAS):
            return False
        tx, ty, trx, try_ = TRONCO
        return ((x - tx) / (trx + folga)) ** 2 + ((y - ty) / (try_ + folga)) ** 2 > 1

    # tufinhos de grama
    feitos = 0
    while feitos < 90:
        x, y = rng.uniform(15, 435), rng.uniform(15, 435)
        if math.hypot(x - C, y - C) > 215 or not livre(x, y, 4, anel=False):
            continue
        for _ in range(4):
            ang = rng.uniform(-0.9, 0.9) - math.pi / 2
            ln = rng.uniform(4, 8)
            d.line([(k(x), k(y)), (k(x + ln * math.cos(ang)), k(y + ln * math.sin(ang)))],
                   fill=(20, 44, 18, 200), width=k(1.1))
        feitos += 1
    # trevinhos de três folhas
    feitos = 0
    while feitos < 14:
        x, y = rng.uniform(40, 410), rng.uniform(40, 410)
        if not livre(x, y, 12) or math.hypot(x - C, y - C) < 40:
            continue
        rot = rng.uniform(0, 360)
        tam = rng.uniform(3.2, 4.4)
        for j in range(3):
            fx, fy = polar(tam, rot + j * 120, x, y)
            circulo(d, fx, fy, tam * 0.78, fill=(70, 120, 56, 230))
        circulo(d, x, y, 1.0, fill=(40, 80, 34, 255))
        feitos += 1
    # pedrinhas
    feitos = 0
    while feitos < 22:
        x, y = rng.uniform(30, 420), rng.uniform(30, 420)
        if not livre(x, y, 6):
            continue
        rr = rng.uniform(1.4, 3)
        circulo(d, x + 0.6, y + 0.8, rr, fill=(0, 0, 0, 110))
        circulo(d, x, y, rr, fill=(150, 146, 132, 220))
        circulo(d, x - rr * 0.3, y - rr * 0.3, rr * 0.4, fill=(200, 196, 182, 200))
        feitos += 1
    # folhas caídas fora do anel (podem ser cortadas pela borda)
    for ang, rr, rot, cor in ((40, 206, 30, (150, 88, 40)), (128, 210, -50, (170, 120, 50)),
                              (222, 207, 70, (130, 70, 40)), (312, 210, -20, (160, 104, 44))):
        x, y = polar(rr, ang)
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        pts = []
        for j in range(21):
            u = j / 20 * 2 * math.pi
            px, py = 11 * math.cos(u), 5.5 * math.sin(u) * (1 - 0.3 * math.cos(u))
            pts.append((k(x + px * ca - py * sa), k(y + px * sa + py * ca)))
        d.polygon(pts, fill=cor + (220,))
        d.line([(k(x - 11 * ca), k(y - 11 * sa)), (k(x + 11 * ca), k(y + 11 * sa))],
               fill=tuple(int(c * 0.7) for c in cor) + (230,), width=k(0.8))
    # sombras dos cogumelos
    s, ds = tela()
    for i, x, y, t in marcas_pos():
        w, h, cx, yc, rx, ry, pw, ph, base = geo(t)
        ox, oy = pos_sprite(x, y, t)
        bx, by = cx + ox + 3, base + oy - 1
        ds.ellipse([k(bx - rx * 0.9), k(by - 3.5), k(bx + rx * 0.9), k(by + 3.5)], fill=(0, 0, 0, 170))
    im.alpha_composite(s.filter(ImageFilter.GaussianBlur(k(2))))
    return im


def pedras():
    """Pedras chatas e escuras para os widgets, e a fatia de tronco da data."""
    im, d = tela()
    s, ds = tela()
    for cx, cy, r in PEDRAS:
        ds.ellipse([k(cx - r + 3), k(cy - r * 0.96 + 4), k(cx + r + 3), k(cy + r * 0.96 + 4)], fill=(0, 0, 0, 200))
    tx, ty, rx, ry = TRONCO
    ds.ellipse([k(tx - rx + 3), k(ty - ry + 5), k(tx + rx + 3), k(ty + ry + 7)], fill=(0, 0, 0, 200))
    im.alpha_composite(s.filter(ImageFilter.GaussianBlur(k(3))))
    # pedras com textura
    n = k(W)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / S
    ru = ruido(n, 18, 31) * 0.6 + ruido(n, 5, 32) * 0.4
    for cx, cy, r in PEDRAS:
        dx, dy = (xx - cx) / r, (yy - cy) / (r * 0.96)
        dist = np.hypot(dx, dy)
        m = np.clip((1 - dist) * r * S / 1.5, 0, 1)
        luz = np.clip(0.5 - 0.5 * (dx * 0.6 + dy * 0.8), 0, 1)
        v = 54 + 10 * ru + 26 * luz * np.clip((dist - 0.7) / 0.3, 0, 1)
        sel = m > 0
        arr = np.array(im)
        a = m * 255
        cor = np.dstack([v, v * 1.02, v * 0.98])
        arr[sel, :3] = np.clip(cor[sel], 0, 255).astype(np.uint8)
        arr[sel, 3] = np.maximum(arr[sel, 3], a[sel]).astype(np.uint8)
        im = Image.fromarray(arr, "RGBA")
    d = ImageDraw.Draw(im)
    # fatia de tronco: casca, madeira clara e anéis
    d.ellipse([k(tx - rx), k(ty - ry + 4), k(tx + rx), k(ty + ry + 4)], fill=(70, 44, 26, 255))
    d.ellipse([k(tx - rx), k(ty - ry), k(tx + rx), k(ty + ry)], fill=(88, 56, 32, 255))
    d.ellipse([k(tx - rx + 4), k(ty - ry + 3), k(tx + rx - 4), k(ty + ry - 3)], fill=(214, 176, 126, 255))
    for j in range(1, 6):
        f = j / 6
        d.ellipse([k(tx - (rx - 4) * f + 1), k(ty - (ry - 3) * f), k(tx + (rx - 4) * f + 1), k(ty + (ry - 3) * f)],
                  outline=(194, 152, 104, 255), width=k(0.8))
    d.line([(k(tx + 4), k(ty)), (k(tx + rx - 10), k(ty - 9))], fill=(150, 108, 70, 200), width=k(0.9))
    return im


# ---------------------------------------------------------------- ponteiros

def graveto_pts(cx, py, comp, larg, seed):
    """Contorno de um graveto: afina até a ponta, com curvinhas leves e um rabinho curto."""
    rng = np.random.default_rng(seed)
    n = 14
    meio = []
    desvio = 0
    for j in range(n + 1):
        u = j / n
        if 0 < j < n:
            desvio += rng.uniform(-0.6, 0.6)
        y = py + 14 - (comp + 14) * u
        meio.append((cx + desvio * 0.8, y, larg / 2 * (1 - 0.55 * u)))
    dir_ = [(x + w, y) for x, y, w in meio]
    esq = [(x - w, y) for x, y, w in reversed(meio)]
    top = meio[-1]
    ponta = [(top[0] + top[2] * math.cos(math.pi * j / 6), top[1] - top[2] * math.sin(math.pi * j / 6))
             for j in range(7)]
    bx, by, bw = meio[0]
    cauda = [(bx - bw * math.cos(math.pi * j / 6), by + bw * math.sin(math.pi * j / 6)) for j in range(7)]
    return dir_ + ponta + esq + cauda, meio


def ponteiro(comp, larg, seed, folha=False, ambient=False):
    """Graveto de bétula claro com marquinhas escuras e sombra. Retorna (imagem, (x, y, w, h, pivotY))."""
    pad = 14
    w = int(math.ceil(larg + 2 * pad + (24 if folha else 0)))
    h = int(math.ceil(comp + 14 + 2 * pad + 4))
    py = h - pad - 14
    cx = w / 2
    pts, meio = graveto_pts(cx, py, comp, larg, seed)
    kp = [(k(x), k(y)) for x, y in pts]
    dim = (int(C - w / 2), int(C - py), w, h, py / h)
    im, d = tela(w, h)
    if ambient:
        d.polygon(kp, outline=(196, 194, 184, 255), width=k(1.5))
        return im, dim
    s, ds = tela(w, h)
    ds.polygon([(x + k(3), y + k(4)) for x, y in kp], fill=(0, 0, 0, 200))
    im.alpha_composite(s.filter(ImageFilter.GaussianBlur(k(2.4))))
    d = ImageDraw.Draw(im)
    if folha:
        # folhinha verde saindo do graveto perto da ponta
        fx, fy, fw = meio[int(len(meio) * 0.68)]
        base = (fx + fw * 0.6, fy)
        ang = math.radians(-35)
        L = 13
        pts_f = []
        for j in range(21):
            u = j / 20 * 2 * math.pi
            px, py2 = L / 2 * (1 + math.cos(u + math.pi)), 3.6 * math.sin(u)
            pts_f.append((k(base[0] + px * math.cos(ang) - py2 * math.sin(ang)),
                          k(base[1] + px * math.sin(ang) + py2 * math.cos(ang))))
        d.polygon(pts_f, fill=(96, 168, 70, 255))
        d.line([(k(base[0]), k(base[1])), (k(base[0] + L * math.cos(ang)), k(base[1] + L * math.sin(ang)))],
               fill=(62, 120, 46, 255), width=k(0.8))
    d.polygon(kp, fill=CREME + (255,))
    # lado direito um pouco mais escuro
    lado, dl = tela(w, h)
    dl.polygon(kp, fill=(255, 255, 255, 255))
    arr = np.array(lado)
    arr[:, : k(cx), 3] = 0
    arr[..., :3] = (150, 140, 118)
    arr[..., 3] = (arr[..., 3] * 0.4).astype(np.uint8)
    im.alpha_composite(Image.fromarray(arr, "RGBA"))
    d = ImageDraw.Draw(im)
    # marquinhas escuras da casca (traços curtos de través)
    rng = np.random.default_rng(seed + 100)
    for j in range(2, len(meio) - 2):
        if rng.random() < 0.55:
            x, y, ww = meio[j]
            y += rng.uniform(-2, 2)
            l = ww * rng.uniform(0.6, 1.2)
            d.line([(k(x - l), k(y)), (k(x + l * 0.6), k(y - 0.4))], fill=(70, 62, 52, 230), width=k(1.1))
    return im, dim


def miolo(ambient=False):
    """Chapeuzinho de bolota no centro."""
    w = 30
    im, d = tela(w, w)
    if ambient:
        circulo(d, 15, 15, 5, outline=(196, 194, 184, 255), width=k(1.5))
        return im
    s, ds = tela(w, w)
    circulo(ds, 17, 18, 8, fill=(0, 0, 0, 170))
    im.alpha_composite(s.filter(ImageFilter.GaussianBlur(k(1.8))))
    d = ImageDraw.Draw(im)
    circulo(d, 15, 15, 8, fill=(122, 86, 50, 255))
    hach, dh = tela(w, w)
    for j in range(-2, 3):
        dh.line([(k(9 + j * 3), k(9)), (k(17 + j * 3), k(21))], fill=(94, 64, 36, 255), width=k(0.8))
        dh.line([(k(21 + j * 3), k(9)), (k(13 + j * 3), k(21))], fill=(94, 64, 36, 255), width=k(0.8))
    m, dm = tela(w, w)
    circulo(dm, 15, 15, 7.5, fill=(255, 255, 255, 255))
    a = np.array(hach)
    a[..., 3] = np.minimum(a[..., 3], np.array(m)[..., 3])
    im.alpha_composite(Image.fromarray(a, "RGBA"))
    d = ImageDraw.Draw(im)
    circulo(d, 15, 15, 8, outline=(80, 54, 30, 255), width=k(1))
    circulo(d, 15, 15, 2.6, fill=(60, 40, 22, 255))
    return im


# ---------------------------------------------------------------- XML

def t_ciclo():
    return f"(([SECOND_MILLISECOND] + {ATRASO}) % {CICLO})"


def relogio(tag, res, dim, ind="      "):
    x, y, w, h, pv = dim
    return f'''{ind}<AnalogClock x="0" y="0" width="450" height="450">
{ind}  <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" pivotY="{pv:.6f}"/>
{ind}</AnalogClock>'''


def xml(dh, dm):
    opcoes = "\n".join(
        f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>' for i, c in enumerate(CORES))
    a0, a1, a2 = "[CONFIGURATION.accent.0]", "[CONFIGURATION.accent.1]", "[CONFIGURATION.accent.2]"
    t = t_ciclo()
    cogus, nuvens = [], []
    for i, x, y, tam in marcas_pos():
        w, h, cx, yc, rx, ry, pw, ph, base = geo(tam)
        ox, oy = pos_sprite(x, y, tam)
        p = 0.3 + PASSO * i
        u = f"clamp(({t} - {p:.2f}) / {DUR}, 0, 1)"
        f = f"sin({u} * 540) * (1 - {u})"
        pvy = base / h
        for res, tint in ((f"chapeu_{tam}", f' tintColor="{a0}"'), (f"corpo_{tam}", "")):
            cogus.append(f'''        <PartImage x="{ox}" y="{oy}" width="{w}" height="{h}" pivotX="0.5" pivotY="{pvy:.4f}"{tint}>
          <Image resource="{res}"/>
          <Transform target="scaleY" value="1 + 0.16 * {f}"/>
          <Transform target="scaleX" value="1 - 0.08 * {f}"/>
        </PartImage>''')
        v = f"clamp(({t} - {p + 0.2:.2f}) / 1.4, 0, 1)"
        ny = int(round(oy + yc - ry - 26))
        nuvens.append(f'''        <PartImage x="{int(round(ox + cx - 17))}" y="{ny}" width="34" height="30" tintColor="{a2}">
          <Image resource="esporos"/>
          <Transform target="alpha" value="230 * sin({v} * 180)"/>
          <Transform target="y" value="{ny} - 14 * {v}"/>
        </PartImage>''')
    tx, ty, trx, try_ = TRONCO
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Cogumelo: analógico divertido num anel de cogumelos. Gerado por tools/cogumelo.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Clareira de musgo na cor escolhida, pedras dos widgets e a fatia de tronco da data -->
    <Group name="clareira" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Rectangle x="0" y="0" width="450" height="450">
          <Fill color="{a1}"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="chao"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="pedras"/>
      </PartImage>
      <PartText x="{tx - 48}" y="{ty - 13}" width="96" height="26">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="BOLD" color="#ff4a2c14">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
      <!-- Marcas das horas: 12 cogumelos. A cada {CICLO} s eles dão um pulinho em onda -->
      <Group name="cogumelos" x="0" y="0" width="450" height="450">
{chr(10).join(cogus)}
      </Group>
      <!-- Depois do pulinho, cada um solta uma nuvenzinha de esporos -->
      <Group name="esporos" x="0" y="0" width="450" height="450">
{chr(10).join(nuvens)}
      </Group>
    </Group>
    <!-- Always On: cogumelos em traço fino cinza -->
    <Group name="clareira_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="marcas_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Ponteiros: gravetos claros de bétula, com uma folhinha no dos minutos -->
    <Group name="gravetos" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{relogio("HourHand", "hora", dh)}
{relogio("MinuteHand", "minuto", dm)}
      <PartImage x="210" y="210" width="30" height="30">
        <Image resource="miolo"/>
      </PartImage>
    </Group>
    <!-- Always On: gravetos em contorno fino -->
    <Group name="gravetos_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{relogio("HourHand", "hora_ambient", dh)}
{relogio("MinuteHand", "minuto_ambient", dm)}
      <PartImage x="210" y="210" width="30" height="30">
        <Image resource="miolo_ambient"/>
      </PartImage>
    </Group>
  </Scene>
</WatchFace>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_destaque">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
    return '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n' + "\n".join(linhas) + "\n</resources>\n"


def modulo():
    base_ = ROOT / "faces" / "breu"
    (DIR / "src/main").mkdir(parents=True, exist_ok=True)
    (DIR / "build.gradle.kts").write_text((base_ / "build.gradle.kts").read_text().replace("breu", ID))
    (DIR / "src/main/AndroidManifest.xml").write_text((base_ / "src/main/AndroidManifest.xml").read_text())
    for i, pasta in enumerate(["values", "values-en", "values-es"]):
        p = RES / pasta / "strings.xml"
        p.parent.mkdir(parents=True, exist_ok=True)
        novo = strings(i)
        # mantém os nomes dos espaços de widget (espaco_*) já escritos
        if p.exists():
            extra = [l for l in p.read_text().splitlines() if 'name="espaco_' in l]
            if extra:
                novo = novo.replace("</resources>", "\n".join(extra) + "\n</resources>")
        p.write_text(novo)
    (RES / "xml").mkdir(parents=True, exist_ok=True)
    (RES / "xml/watch_face_info.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<WatchFaceInfo>\n  <Preview value="@drawable/preview" />\n'
        '  <Editable value="true" />\n</WatchFaceInfo>\n')
    meta = {
        "name": "Cogumelo",
        "style": "Analógico divertido, anel de cogumelos",
        "description": ("Uma clareira de musgo vista de cima, com um anel de grama mais escura e 12 cogumelinhos de "
                        "chapéu pintado com bolinhas brancas em volta, que marcam as horas (os das 12, 3, 6 e 9 são "
                        "maiores). A cada 20 segundos os cogumelos dão um pulinho em onda, um depois do outro, e "
                        "soltam uma nuvenzinha de esporos. Os ponteiros são dois gravetos claros de bétula, com uma "
                        "folhinha verde no dos minutos e um chapeuzinho de bolota no meio. A data fica numa fatia de "
                        "tronco, e há 1 widget e 1 atalho de app em pedras chatas. 5 cores de chapéu (morango, "
                        "abóbora, ameixa, lago e limão), que também mudam o tom do musgo. No Always On ficam só os "
                        "cogumelos e os gravetos em traço fino."),
        "categories": ["Divertidas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(chao(), "chao")
    save(pedras(), "pedras")
    for t in ("p", "g"):
        save(chapeu(t), f"chapeu_{t}")
        save(corpo(t), f"corpo_{t}")
    save(esporos(), "esporos")
    save(marcas_ambient(), "marcas_ambient")
    dims = {}
    for nome, comp, larg, seed, fl in (("hora", 96, 14, 3, False), ("minuto", 150, 9.5, 8, True)):
        im, dim = ponteiro(comp, larg, seed, folha=fl)
        save(im, nome)
        amb, _ = ponteiro(comp, larg, seed, ambient=True)
        save(amb, f"{nome}_ambient")
        dims[nome] = dim
    save(miolo(), "miolo")
    save(miolo(ambient=True), "miolo_ambient")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(dims["hora"], dims["minuto"])
    # mantém os espaços de widget já gerados por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
