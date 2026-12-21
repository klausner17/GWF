#!/usr/bin/env python3
"""Gera a face Chiclete: relógio digital divertido com uma máquina de chicletes de bolinha.

No alto, um globo de vidro cheio de chicletes coloridos empilhados, com tampa e gola na
cor escolhida. Embaixo, o corpo de metal pintado da máquina, com uma plaquinha creme
onde ficam a data e a hora, a manivela cromada e a portinhola de saída.
A cada 20 segundos a manivela dá uma volta, as bolinhas do globo dão uma sacudida e um
chiclete cai na portinhola, fica um pouco ali e some.
O brilho do vidro anda um pouco quando a pessoa inclina o braço (Gyro).
Dos lados do globo ficam um widget e o atalho de app.
No Always On, fundo preto, contorno fino da máquina, a hora em traço fino e a data.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/chiclete.py
"""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "chiclete"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cor da máquina, parede)
    ("cor_cereja", "Cereja", "Cherry", "Cereza", "#ffd9352d", "#ff1c2540"),
    ("cor_hortela", "Hortelã", "Spearmint", "Hierbabuena", "#ff23a99c", "#ff2a1b31"),
    ("cor_banana", "Banana", "Banana", "Plátano", "#ffeeb02c", "#ff182836"),
    ("cor_tutti", "Tutti-frutti", "Tutti-frutti", "Tutti-frutti", "#ffe8619c", "#ff1a2338"),
    ("cor_mirtilo", "Mirtilo", "Blueberry", "Arándano", "#ff3b74d6", "#ff2b1f26"),
]
NOME = ("Chiclete", "Gumball", "Chicle")
COR_CONFIG = ("Cor da máquina", "Machine color", "Color de la máquina")

FONTE = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"   # licença livre (OFL)
PASSO, CH, DOIS = 31, 50, 14      # largura do algarismo, altura, largura dos dois pontos
TINTA = (43, 33, 29)              # cor dos algarismos na plaquinha

# Geometria (tela de 450)
GX, GY, GR = 225, 140, 98         # globo
GOLA = (168, 226, 282, 246)       # gola entre o globo e o corpo
CORPO_T, CORPO_B = 244, 412       # topo e base do corpo
CORPO_TW, CORPO_BW = 92, 104      # meia largura no topo e na base
PLACA = (144, 252, 306, 334)      # plaquinha creme
Y_DATA, Y_HORA = 256, 280
MANIVELA = (225, 361, 21)         # centro e raio do miolo da manivela
PORTA = (203, 384, 247, 404)      # portinhola de saída
BOLA_R = 9                        # chiclete que sai
CICLO, ATRASO = 20, 6             # gira aos 14, 34 e 54 s (a prévia animada começa aos 32 s)
GIRA, CAI, FICA, SOME = 0.8, 1.2, 4.6, 5.2

BALAS = [  # cores dos chicletes
    (232, 65, 58), (242, 140, 40), (245, 207, 58), (92, 200, 90),
    (63, 143, 232), (155, 106, 224), (242, 127, 178), (242, 237, 228),
]
SAIDA = [BALAS[0], BALAS[4], BALAS[2]]   # o chiclete que sai alterna entre 3 cores


def k(v):
    return int(round(v * S))


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def camada(cor, mascara):
    im = Image.new("RGBA", mascara.size, cor[:3] + (0,))
    im.putalpha(mascara)
    return im


# ---------------------------------------------------------------- formas

def corpo_poly():
    t, b = CORPO_T, CORPO_B
    return [(k(C - CORPO_TW), k(t)), (k(C + CORPO_TW), k(t)), (k(C + CORPO_BW), k(b)), (k(C - CORPO_BW), k(b))]


def arredonda(m, r):
    return m.filter(ImageFilter.GaussianBlur(k(r))).point(lambda v: 255 if v > 127 else 0) \
            .filter(ImageFilter.GaussianBlur(k(0.4)))


def mascara_corpo():
    m = Image.new("L", (k(W), k(W)), 0)
    ImageDraw.Draw(m).polygon(corpo_poly(), fill=255)
    return arredonda(m, 6)


def mascara_gola():
    m = Image.new("L", (k(W), k(W)), 0)
    x0, y0, x1, y1 = GOLA
    ImageDraw.Draw(m).rounded_rectangle((k(x0), k(y0), k(x1), k(y1)), radius=k(6), fill=255)
    return m


def mascara_tampa():
    m = Image.new("L", (k(W), k(W)), 0)
    d = ImageDraw.Draw(m)
    # tampa em cúpula achatada que abraça o alto do globo, com um botão em cima
    d.pieslice((k(GX - 46), k(GY - GR - 12), k(GX + 46), k(GY - GR + 28)), 180, 360, fill=255)
    d.rounded_rectangle((k(GX - 48), k(GY - GR + 4), k(GX + 48), k(GY - GR + 12)), radius=k(3), fill=255)
    d.ellipse((k(GX - 9), k(GY - GR - 22), k(GX + 9), k(GY - GR - 6)), fill=255)
    return m


def mascara_globo(r=GR):
    m = Image.new("L", (k(W), k(W)), 0)
    ImageDraw.Draw(m).ellipse((k(GX - r), k(GY - r), k(GX + r), k(GY + r)), fill=255)
    return m


# ---------------------------------------------------------------- fundo

def fundo():
    """Camada sem cor por cima da parede: bolinhas claras, vinheta, balcão e os nichos dos widgets."""
    w = k(W)
    yy, xx = np.mgrid[0:w, 0:w] / S
    r = np.hypot(xx - C, yy - C)
    a = np.clip((r - 120) / 110, 0, 1) ** 1.6 * 150
    rgb = np.zeros((w, w, 3), np.uint8)
    im = Image.fromarray(np.dstack([rgb, a.astype(np.uint8)]), "RGBA")
    d = ImageDraw.Draw(im)
    # papel de parede: bolinhas em losango, bem apagadas
    pontos = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dp = ImageDraw.Draw(pontos)
    for j, y in enumerate(range(-10, W + 20, 30)):
        for x in range(-10 + (15 if j % 2 else 0), W + 20, 30):
            dp.ellipse((k(x - 2.6), k(y - 2.6), k(x + 2.6), k(y + 2.6)), fill=(255, 255, 255, 20))
    im = Image.alpha_composite(pontos, im)
    d = ImageDraw.Draw(im)
    # balcão onde a máquina está apoiada
    d.rectangle((0, k(CORPO_B - 6), w, w), fill=(0, 0, 0, 90))
    d.line((0, k(CORPO_B - 6), w, k(CORPO_B - 6)), fill=(255, 255, 255, 34), width=k(1.2))
    # sombra da máquina no balcão
    sombra = Image.new("L", im.size, 0)
    ImageDraw.Draw(sombra).ellipse((k(C - 130), k(CORPO_B - 14), k(C + 130), k(CORPO_B + 10)), fill=150)
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(7)))
    im.alpha_composite(camada((0, 0, 0), sombra))
    # sombra suave do globo e do corpo na parede
    s2 = Image.new("L", im.size, 0)
    ds = ImageDraw.Draw(s2)
    ds.ellipse((k(GX - GR + 6), k(GY - GR + 10), k(GX + GR + 6), k(GY + GR + 10)), fill=90)
    ds.polygon([(x + k(6), y + k(8)) for x, y in corpo_poly()], fill=90)
    s2 = s2.filter(ImageFilter.GaussianBlur(k(9)))
    im.alpha_composite(camada((0, 0, 0), s2))
    # nichos dos widgets
    d = ImageDraw.Draw(im)
    for cx, cy, rr in ((80, 236, 42), (370, 236, 28)):
        d.ellipse((k(cx - rr), k(cy - rr), k(cx + rr), k(cy + rr)), fill=(0, 0, 0, 95))
        d.ellipse((k(cx - rr), k(cy - rr), k(cx + rr), k(cy + rr)), outline=(255, 255, 255, 40), width=k(1.4))
    return im


# ---------------------------------------------------------------- globo e chicletes

def vidro_fundo():
    """Interior do globo: vidro levemente claro com a borda um pouco mais escura."""
    w = k(W)
    yy, xx = np.mgrid[0:w, 0:w] / S
    r = np.hypot(xx - GX, yy - GY) / GR
    dentro = np.clip((1 - r) * GR * 1.5, 0, 1)
    a = (26 + 40 * np.clip((r - 0.7) / 0.3, 0, 1) ** 2) * dentro
    luz = np.where(r < 0.78, 255, 40)
    rgb = np.dstack([luz, luz, luz]).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, a.astype(np.uint8)]), "RGBA")


def empilha():
    """Chicletes empilhados: posições aleatórias que caem (gravidade) e se empurram até assentar."""
    rnd = random.Random(7)
    lim = GR - 5
    n = 58
    r = np.array([rnd.uniform(10.2, 11.6) for _ in range(n)])
    p = np.array([[GX + rnd.uniform(-60, 60), GY + rnd.uniform(-60, 80)] for _ in range(n)])
    for it in range(600):
        p[:, 1] += 0.6                               # gravidade
        for _ in range(3):
            d = p[:, None, :] - p[None, :, :]
            dist = np.hypot(d[..., 0], d[..., 1]) + np.eye(n)
            sob = np.clip(r[:, None] + r[None, :] - dist, 0, None) * (1 - np.eye(n))
            p += (d / dist[..., None] * sob[..., None] * 0.5).sum(1)
            v = p - [GX, GY]
            dc = np.hypot(v[:, 0], v[:, 1])
            fora = dc + r > lim
            p[fora] = [GX, GY] + v[fora] / dc[fora, None] * (lim - r[fora, None])
    cores = [BALAS[rnd.randrange(len(BALAS))] for _ in range(n)]
    return [(p[i, 0], p[i, 1], r[i], cores[i]) for i in range(n)]


def esfera(arr, cx, cy, r, cor, sx=S):
    """Desenha uma bolinha brilhante (sombreamento de esfera) no array RGBA em escala sx."""
    x0, x1 = int((cx - r - 1) * sx), int((cx + r + 1) * sx) + 1
    y0, y1 = int((cy - r - 1) * sx), int((cy + r + 1) * sx) + 1
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(float) / sx
    dx, dy = (xx - cx) / r, (yy - cy) / r
    d2 = dx * dx + dy * dy
    a = np.clip((1 - np.sqrt(d2)) * r * 1.2, 0, 1)
    dz = np.sqrt(np.clip(1 - d2, 0, 1))
    L = np.array([-0.45, -0.62, 0.64]); L /= np.linalg.norm(L)
    dif = np.clip(dx * L[0] + dy * L[1] + dz * L[2], 0, 1)
    H = L + np.array([0, 0, 1.0]); H /= np.linalg.norm(H)
    spec = np.clip(dx * H[0] + dy * H[1] + dz * H[2], 0, 1) ** 40
    base = np.array(cor, float)
    col = base[None, None, :] * (0.38 + 0.72 * dif[..., None]) + 255 * spec[..., None] * 0.75
    # borda um pouco mais escura (contato entre as bolinhas)
    col *= (1 - 0.25 * np.clip((np.sqrt(d2) - 0.8) / 0.2, 0, 1))[..., None]
    col = np.clip(col, 0, 255)
    reg = arr[y0:y1, x0:x1]
    aa = a[..., None]
    reg[..., :3] = reg[..., :3] * (1 - aa) + col * aa
    reg[..., 3] = np.maximum(reg[..., 3], a * 255)


def chicletes():
    arr = np.zeros((k(W), k(W), 4), float)
    for x, y, r, cor in sorted(empilha(), key=lambda b: b[1]):
        esfera(arr, x, y, r, cor)
    im = Image.fromarray(arr.astype(np.uint8), "RGBA")
    # só dentro do globo
    m = mascara_globo(GR - 3)
    a = Image.fromarray(np.minimum(np.array(im.getchannel("A")), np.array(m)))
    im.putalpha(a)
    return im.crop((k(GX - GR), k(GY - GR), k(GX + GR), k(GY + GR)))


def vidro_frente():
    """Brilhos do vidro (anda um pouco com o Gyro)."""
    im, d = tela(2 * GR + 20, 2 * GR + 20)
    o = 10
    cx, cy = GR + o, GR + o
    m = Image.new("L", im.size, 0)
    dm = ImageDraw.Draw(m)
    dm.ellipse((k(cx - 72), k(cy - 80), k(cx - 22), k(cy - 8)), fill=120)
    dm.ellipse((k(cx - 52), k(cy - 72), k(cx - 20), k(cy - 26)), fill=0)
    m = m.filter(ImageFilter.GaussianBlur(k(5)))
    im.alpha_composite(camada((255, 255, 255), m))
    m2 = Image.new("L", im.size, 0)
    ImageDraw.Draw(m2).arc((k(cx - GR + 9), k(cy - GR + 9), k(cx + GR - 9), k(cy + GR - 9)),
                           200, 250, fill=200, width=k(4))
    ImageDraw.Draw(m2).arc((k(cx - GR + 9), k(cy - GR + 9), k(cx + GR - 9), k(cy + GR - 9)),
                           20, 50, fill=90, width=k(3))
    m2 = m2.filter(ImageFilter.GaussianBlur(k(1.5)))
    im.alpha_composite(camada((255, 255, 255), m2))
    d = ImageDraw.Draw(im)
    d.ellipse((k(cx - 52), k(cy - 66), k(cx - 42), k(cy - 54)), fill=(255, 255, 255, 220))
    return im


def aro_globo():
    """Borda do vidro (fixa)."""
    im, d = tela()
    d.ellipse((k(GX - GR), k(GY - GR), k(GX + GR), k(GY + GR)), outline=(255, 255, 255, 110), width=k(2))
    d.ellipse((k(GX - GR + 2), k(GY - GR + 2), k(GX + GR - 2), k(GY + GR - 2)), outline=(0, 0, 0, 70), width=k(1.5))
    return im


# ---------------------------------------------------------------- máquina

def maquina_base():
    """Tampa, gola e corpo em cinza claro (recebem a cor escolhida)."""
    m = np.maximum(np.maximum(np.array(mascara_corpo()), np.array(mascara_gola())), np.array(mascara_tampa()))
    return camada((236, 236, 236), Image.fromarray(m))


def maquina_volume():
    """Luz e sombra sem cor por cima da pintura: lado escuro, faixa de brilho, frisos e parafusos."""
    w = k(W)
    yy, xx = np.mgrid[0:w, 0:w] / S
    m = np.maximum(np.maximum(np.array(mascara_corpo()), np.array(mascara_gola())), np.array(mascara_tampa())) / 255
    # sombreamento cilíndrico: claro à esquerda, escuro à direita
    u = (xx - C) / 110
    luz = np.clip(1 - np.abs(u + 0.38) * 2.2, 0, 1) ** 2
    esc = np.clip(u * 1.3 + 0.15, 0, 1) ** 1.5
    vert = np.clip((yy - (CORPO_B - 40)) / 40, 0, 1)
    a_esc = np.clip(esc * 150 + vert * 70, 0, 200) * m
    a_luz = luz * 110 * m
    branco = np.full((w, w, 3), 255, np.uint8)
    im = Image.fromarray(np.dstack([branco, a_luz.astype(np.uint8)]), "RGBA")
    im.alpha_composite(Image.fromarray(np.dstack([branco * 0, a_esc.astype(np.uint8)]), "RGBA"))
    d = ImageDraw.Draw(im)
    # frisos: borda de cima do corpo e da gola
    x0, y0, x1, y1 = GOLA
    d.line((k(x0 + 4), k(y0 + 2), k(x1 - 4), k(y0 + 2)), fill=(255, 255, 255, 120), width=k(1.4))
    d.line((k(x0 + 4), k(y1 - 1.5), k(x1 - 4), k(y1 - 1.5)), fill=(0, 0, 0, 90), width=k(1.4))
    d.line((k(C - CORPO_TW + 8), k(CORPO_T + 3), k(C + CORPO_TW - 8), k(CORPO_T + 3)),
           fill=(255, 255, 255, 110), width=k(1.4))
    # tampa: brilho em arco
    d.arc((k(GX - 40), k(GY - GR - 8), k(GX + 40), k(GY - GR + 24)), 200, 260, fill=(255, 255, 255, 150), width=k(2.5))
    # parafusos nos cantos do corpo
    for px, py in ((C - CORPO_TW + 14, CORPO_T + 14), (C + CORPO_TW - 14, CORPO_T + 14),
                   (C - CORPO_BW + 16, CORPO_B - 16), (C + CORPO_BW - 16, CORPO_B - 16)):
        d.ellipse((k(px - 3.5), k(py - 3.5), k(px + 3.5), k(py + 3.5)), fill=(200, 200, 205, 255))
        d.ellipse((k(px - 3.5), k(py - 3.5), k(px + 3.5), k(py + 3.5)), outline=(60, 60, 66, 200), width=k(0.8))
        d.line((k(px - 2.2), k(py + 1.2), k(px + 2.2), k(py - 1.2)), fill=(70, 70, 76, 255), width=k(0.9))
    return im


def frente():
    """Partes sem cor: plaquinha creme, miolo cromado da manivela e portinhola."""
    im, d = tela()
    x0, y0, x1, y1 = PLACA
    # moldura cromada e sombra embaixo da placa
    sh = Image.new("L", im.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((k(x0 - 3), k(y0 - 1), k(x1 + 3), k(y1 + 5)), radius=k(10), fill=140)
    sh = sh.filter(ImageFilter.GaussianBlur(k(2.5)))
    im.alpha_composite(camada((0, 0, 0), sh))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((k(x0 - 4), k(y0 - 4), k(x1 + 4), k(y1 + 4)), radius=k(12), fill=(196, 198, 204, 255))
    d.rounded_rectangle((k(x0 - 4), k(y0 - 4), k(x1 + 4), k(y1 + 4)), radius=k(12), outline=(110, 112, 120, 255), width=k(1))
    # placa: creme com leve degradê e sombra interna em cima
    w, h = k(x1 - x0), k(y1 - y0)
    yy = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    base = np.array([246, 238, 220], float)
    col = base[None, None, :] * (1 - 0.06 * yy[..., None])
    col *= (1 - 0.18 * np.clip(1 - yy * 14, 0, 1))[..., None]
    placa = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    mm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mm).rounded_rectangle((0, 0, w - 1, h - 1), radius=k(9), fill=255)
    im.paste(placa, (k(x0), k(y0)), mm)
    d = ImageDraw.Draw(im)
    # linha fina separando a data da hora
    d.line((k(x0 + 22), k(Y_HORA - 1), k(x1 - 22), k(Y_HORA - 1)), fill=(214, 200, 176, 255), width=k(1))
    # manivela: disco cromado
    cx, cy, r = MANIVELA
    yy2, xx2 = np.mgrid[0:k(2 * r + 12), 0:k(2 * r + 12)] / S
    dx, dy = (xx2 - r - 6) / (r + 6), (yy2 - r - 6) / (r + 6)
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    v = 175 + 60 * np.cos(2 * ang + 0.8) - 30 * dy
    v = np.clip(v, 70, 250)
    aa = np.clip((1 - rr) * (r + 6) * 1.3, 0, 1) * 255
    disco = Image.fromarray(np.dstack([v, v, v * 1.02, aa]).clip(0, 255).astype(np.uint8), "RGBA")
    sh2 = Image.new("L", im.size, 0)
    ImageDraw.Draw(sh2).ellipse((k(cx - r - 6), k(cy - r - 3), k(cx + r + 6), k(cy + r + 9)), fill=150)
    im.alpha_composite(camada((0, 0, 0), sh2.filter(ImageFilter.GaussianBlur(k(2.5)))))
    im.alpha_composite(disco, (k(cx - r - 6), k(cy - r - 6)))
    d = ImageDraw.Draw(im)
    d.ellipse((k(cx - r - 6), k(cy - r - 6), k(cx + r + 6), k(cy + r + 6)), outline=(90, 92, 100, 255), width=k(1))
    d.ellipse((k(cx - r + 2), k(cy - r + 2), k(cx + r - 2), k(cy + r - 2)), outline=(120, 122, 130, 200), width=k(1))
    # portinhola de saída
    px0, py0, px1, py1 = PORTA
    d.rounded_rectangle((k(px0 - 3), k(py0 - 3), k(px1 + 3), k(py1 + 3)), radius=k(7), fill=(190, 192, 198, 255))
    d.rounded_rectangle((k(px0 - 3), k(py0 - 3), k(px1 + 3), k(py1 + 3)), radius=k(7), outline=(100, 102, 110, 255), width=k(1))
    d.rounded_rectangle((k(px0), k(py0), k(px1), k(py1)), radius=k(5), fill=(26, 22, 24, 255))
    d.line((k(px0 + 4), k(py0 + 3), k(px1 - 4), k(py0 + 3)), fill=(70, 66, 70, 255), width=k(1.5))
    return im


def manivela():
    """Alavanca cromada em T, que gira em volta do centro do disco."""
    cx, cy, r = MANIVELA
    t = 2 * r + 8
    im, d = tela(t, t)
    c = t / 2
    sh = Image.new("L", im.size, 0)
    ds = ImageDraw.Draw(sh)
    ds.rounded_rectangle((k(c - r + 2), k(c - 4.5 + 2), k(c + r + 2), k(c + 4.5 + 2)), radius=k(4.5), fill=150)
    im.alpha_composite(camada((0, 0, 0), sh.filter(ImageFilter.GaussianBlur(k(1.5)))))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((k(c - r), k(c - 4.5), k(c + r), k(c + 4.5)), radius=k(4.5), fill=(214, 216, 222, 255))
    d.rounded_rectangle((k(c - r), k(c - 4.5), k(c + r), k(c + 4.5)), radius=k(4.5), outline=(96, 98, 106, 255), width=k(1))
    d.line((k(c - r + 4), k(c - 2), k(c + r - 4), k(c - 2)), fill=(255, 255, 255, 230), width=k(1.2))
    d.ellipse((k(c - 7), k(c - 7), k(c + 7), k(c + 7)), fill=(176, 178, 186, 255), outline=(90, 92, 100, 255), width=k(1))
    d.rounded_rectangle((k(c - 1.4), k(c - 5), k(c + 1.4), k(c + 5)), radius=k(1), fill=(40, 40, 46, 255))
    return im


def bola(cor):
    t = 2 * BOLA_R + 4
    arr = np.zeros((k(t), k(t), 4), float)
    esfera(arr, t / 2, t / 2, BOLA_R, cor)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def contorno():
    """Always On: contorno fino da máquina, cinza apagado."""
    cor = (96, 96, 100, 255)
    m = np.maximum(np.maximum(np.array(mascara_corpo()), np.array(mascara_gola())), np.array(mascara_tampa()))
    m = np.maximum(m, np.array(mascara_globo()))
    mi = Image.fromarray(m)
    borda = np.array(mi.filter(ImageFilter.MaxFilter(5))).astype(int) - np.array(mi.filter(ImageFilter.MinFilter(3)))
    borda = Image.fromarray(np.clip(borda, 0, 255).astype(np.uint8))
    im = camada(cor, borda)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = GOLA
    d.line((k(x0 + 2), k(y0), k(x1 - 2), k(y0)), fill=cor, width=k(1))
    return im


# ---------------------------------------------------------------- algarismos

def mascara_digito(ch, w):
    m = Image.new("L", (k(w), k(CH)), 0)
    dm = ImageDraw.Draw(m)
    if ch == ":":
        for y in (CH * 0.38, CH * 0.68):
            dm.ellipse((k(w / 2 - 3.6), k(y - 3.6), k(w / 2 + 3.6), k(y + 3.6)), fill=255)
        return m
    dm.text((k(w / 2), k(CH / 2 + 1)), ch, font=ImageFont.truetype(FONTE, k(44)), fill=255, anchor="mm")
    return m.filter(ImageFilter.GaussianBlur(k(0.9))).point(lambda v: 255 if v > 70 else 0) \
            .filter(ImageFilter.GaussianBlur(k(0.3)))


def digito(ch, fino=False):
    w = DOIS if ch == ":" else PASSO
    m = mascara_digito(ch, w)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if fino:
        borda = m.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 128 else 0)
        miolo = m.filter(ImageFilter.MinFilter(3)).point(lambda v: 255 if v > 128 else 0)
        borda.paste(0, mask=miolo)
        im.paste((214, 206, 192, 255), mask=borda)
        return im
    luz = Image.new("L", m.size, 0)
    luz.paste(m, (0, k(1)))
    im.paste((255, 255, 255, 170), mask=luz)
    im.paste(TINTA + (255,), mask=m)
    return im


# ---------------------------------------------------------------- XML e módulo

def tempo():
    return f"(([SECOND_MILLISECOND] + {ATRASO}) % {CICLO})"


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    chars = "\n".join(f'      <Character name="{c}" resource="d_{n}" width="{DOIS if c == ":" else PASSO}" height="{CH}"/>'
                      for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")])
    chars_a = chars.replace('resource="d_', 'resource="f_')
    t = tempo()
    giro = f"clamp({t} / {GIRA}, 0, 1)"
    giro = f"({giro} * {giro} * (3 - 2 * {giro}))"
    sacode = f"(clamp(({GIRA} - {t}) * 1000, 0, 1) * sin({t} / {GIRA} * 3 * 3.14159))"
    cai = f"clamp(({t} - {GIRA}) / ({CAI} - {GIRA}), 0, 1)"
    vis = (f"(clamp(({t} - {GIRA}) * 20, 0, 1) * clamp(({SOME} - {t}) / ({SOME} - {FICA}), 0, 1))")
    cx, cy, r = MANIVELA
    mt = 2 * r + 8
    bt = 2 * BOLA_R + 4
    bx = int(C - bt / 2)
    by0, by1 = PORTA[1] - 6, PORTA[1] + 1
    gx0, gy0 = GX - GR, GY - GR
    idx = f"(floor(([SECOND] + {ATRASO}) / {CICLO}) % 3)"
    bolas = "\n".join(f'''      <PartImage x="{bx}" y="{by0}" width="{bt}" height="{bt}" alpha="0">
        <Transform target="y" value="{by0} + {by1 - by0} * {cai} * {cai}"/>
        <Transform target="alpha" value="255 * {vis} * clamp(1 - abs({idx} - {i}) * 10, 0, 1)"/>
        <Image resource="bola_{i}"/>
      </PartImage>''' for i in range(3))
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Chiclete: digital divertido, máquina de chicletes de bolinha; a manivela gira a cada 20 s
     e um chiclete cai na portinhola. Gerado por tools/chiclete.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="placa">
{chars}
    </BitmapFont>
    <BitmapFont name="fina">
{chars_a}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Parede na cor escolhida, a máquina e o globo cheio de chicletes -->
    <Group name="maquina" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Rectangle x="0" y="0" width="450" height="450">
          <Fill color="[CONFIGURATION.accent.1]"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="fundo"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="vidro"/>
      </PartImage>
      <!-- Os chicletes dão uma sacudida enquanto a manivela gira -->
      <PartImage x="{gx0}" y="{gy0}" width="{2 * GR}" height="{2 * GR}">
        <Transform target="y" value="{gy0} + 2 * {sacode}"/>
        <Image resource="chicletes"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="aro"/>
      </PartImage>
      <!-- Brilho do vidro: anda um pouco ao inclinar o braço -->
      <PartImage x="{gx0 - 10}" y="{gy0 - 10}" width="{2 * GR + 20}" height="{2 * GR + 20}">
        <Transform target="x" value="{gx0 - 10} + clamp([ACCELEROMETER_ANGLE_X] * 0.15, -5, 5)"/>
        <Image resource="brilho"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="pintura"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="volume"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="frente"/>
      </PartImage>
      <!-- A cada 20 s: a manivela dá uma volta e um chiclete cai na portinhola -->
      <PartImage x="{cx - mt // 2}" y="{cy - mt // 2}" width="{mt}" height="{mt}">
        <Transform target="angle" value="360 * {giro}"/>
        <Image resource="manivela"/>
      </PartImage>
{bolas}
      <PartText x="{PLACA[0]}" y="{Y_DATA - 2}" width="{PLACA[2] - PLACA[0]}" height="24">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="BOLD" color="#ff8a3b2c">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: contorno da máquina e a data apagada -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="contorno"/>
      </PartImage>
      <PartText x="{PLACA[0]}" y="{Y_DATA - 2}" width="{PLACA[2] - PLACA[0]}" height="24">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="MEDIUM" color="#ff9a9286">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <DigitalClock x="0" y="0" width="450" height="450">
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{Y_HORA}" width="450" height="{CH}">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <BitmapFont family="placa" size="{CH}"/>
      </TimeText>
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{Y_HORA}" width="450" height="{CH}" alpha="0">
        <Variant mode="AMBIENT" target="alpha" value="255"/>
        <BitmapFont family="fina" size="{CH}"/>
      </TimeText>
    </DigitalClock>
  </Scene>
</WatchFace>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_destaque">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
    linhas.append(f'  <string name="espaco_0">{("Esquerda", "Left", "Izquierda")[i]}</string>')
    linhas.append(f'  <string name="espaco_1">{("Atalho de app", "App shortcut", "Acceso directo")[i]}</string>')
    return '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n' + "\n".join(linhas) + "\n</resources>\n"


def modulo():
    base = ROOT / "faces" / "breu"
    (DIR / "src/main").mkdir(parents=True, exist_ok=True)
    (DIR / "build.gradle.kts").write_text((base / "build.gradle.kts").read_text().replace("breu", ID))
    (DIR / "src/main/AndroidManifest.xml").write_text((base / "src/main/AndroidManifest.xml").read_text())
    for i, pasta in enumerate(["values", "values-en", "values-es"]):
        (RES / pasta).mkdir(parents=True, exist_ok=True)
        (RES / pasta / "strings.xml").write_text(strings(i))
    (RES / "xml").mkdir(parents=True, exist_ok=True)
    (RES / "xml/watch_face_info.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<WatchFaceInfo>\n  <Preview value="@drawable/preview" />\n'
        '  <Editable value="true" />\n</WatchFaceInfo>\n')
    meta = {
        "name": "Chiclete",
        "style": "Digital divertido, máquina de chicletes",
        "description": ("Uma máquina de chicletes de bolinha no pulso: no alto, um globo de vidro cheio de "
                        "chicletes coloridos empilhados, com tampa e gola pintadas; embaixo, o corpo de metal "
                        "com parafusos, uma plaquinha creme com a data e a hora em algarismos escuros, a "
                        "manivela cromada e a portinhola de saída. A cada 20 segundos a manivela dá uma volta, "
                        "os chicletes dão uma sacudida e um chiclete cai na portinhola, fica ali um pouco e some. "
                        "O brilho do vidro anda um pouco quando você inclina o braço. Dos lados do globo ficam "
                        "um widget e o atalho de app. São 5 cores (máquina e parede): Cereja, Hortelã, Banana, "
                        "Tutti-frutti e Mirtilo. No Always On ficam só o contorno fino da máquina, a hora em "
                        "traço fino e a data."),
        "categories": ["Divertidas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(fundo(), "fundo")
    save(vidro_fundo(), "vidro")
    save(chicletes(), "chicletes")
    save(aro_globo(), "aro")
    save(vidro_frente(), "brilho")
    save(maquina_base(), "pintura")
    save(maquina_volume(), "volume")
    save(frente(), "frente")
    save(manivela(), "manivela")
    for i, cor in enumerate(SAIDA):
        save(bola(cor), f"bola_{i}")
    save(contorno(), "contorno")
    for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")]:
        save(digito(c), f"d_{n}")
        save(digito(c, fino=True), f"f_{n}")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml()
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
