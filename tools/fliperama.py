#!/usr/bin/env python3
"""Gera a face Fliperama: relógio digital divertido numa mesa de pinball vista de cima.

No alto, o placar: um painel escuro com borda cromada onde a hora acende como num
placar de fliperama, com a data embaixo. No meio da mesa ficam três bumpers redondos
(tampas na cor escolhida) e, embaixo, os dois flippers, com a bolinha de metal parada
no flipper da esquerda. A cada 20 segundos o flipper bate: a bolinha sobe, acerta o
bumper de baixo (que pisca), e volta rolando para o flipper.
Nas laterais ficam um widget e o atalho de app.
No Always On, fundo preto, a hora em traço apagado, a data e o contorno fino dos
flippers e bumpers.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/fliperama.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "fliperama"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, luzes/bumpers/placar, flippers, mesa)
    ("cor_classico", "Clássico", "Classic", "Clásico", "#ffffb02e", "#ffff4f6d", "#ff1b2a6b"),
    ("cor_neon", "Neon", "Neon", "Neón", "#ff3ef2ff", "#ffff4fd8", "#ff2a1350"),
    ("cor_lima", "Lima", "Lime", "Lima", "#ffc6ff3d", "#ff3dd6ff", "#ff0f3b2c"),
    ("cor_brasa", "Brasa", "Ember", "Brasa", "#ffffd24a", "#ffff6a2e", "#ff4a1616"),
    ("cor_gelo", "Gelo", "Ice", "Hielo", "#ffffffff", "#ff7fb8ff", "#ff1c2733"),
]
NOME = ("Fliperama", "Pinball", "Pinball")
COR_CONFIG = ("Cor da mesa", "Table color", "Color de la mesa")

FONTE = "/usr/share/fonts/opentype/inter/InterDisplay-BoldItalic.otf"   # licença livre (OFL)
PASSO, CH, DOIS = 38, 60, 16       # largura do algarismo, altura, largura dos dois pontos
PAINEL = (112, 76, 338, 176)       # placar
Y_HORA, Y_DATA = 84, 142

BUMPERS = [(185, 214), (265, 214), (225, 264)]   # centros; o de baixo é o que a bolinha acerta
BR, BS = 22, 30                    # raio da tampa e da saia do bumper
BB = 68                            # caixa da imagem do bumper

# Flipper: desenhado na horizontal (pivô à esquerda) e girado no XML
FL, FR_P, FR_T, FPAD = 72, 12, 6, 6        # comprimento, raio do pivô, raio da ponta, margem
FW, FH = FPAD + FR_P + FL + FR_T + FPAD, 2 * (FR_P + FPAD)
PIV_E, PIV_D = (150, 348), (300, 348)
REPOUSO, BATIDA = 28, 46                   # graus: inclinação parada e quanto sobe ao bater

BOLA = 22                                  # caixa da bolinha (raio 9 + sombra)
RB = 9
CICLO, ATRASO = 20, 6                      # bate aos 14, 34 e 54 s (a prévia animada começa aos 32 s)

SLOT_E = (94, 240, 42)                     # centro e raio do widget da esquerda
SLOT_D = (359, 240, 32)                    # atalho de app


def k(v):
    return int(round(v * S))


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def circ(d, x, y, r, **kw):
    d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), **kw)


def cromo(d, x, y, r0, r1, escuro=70, claro=235):
    """Anel cromado: faixas concêntricas que clareiam no alto-esquerda (luz de cima)."""
    n = 24
    for i in range(n):
        a0, a1 = i * 360 / n, (i + 1) * 360 / n
        luz = (math.cos(math.radians((a0 + a1) / 2 + 135)) + 1) / 2
        v = int(escuro + (claro - escuro) * luz)
        d.pieslice((k(x - r1), k(y - r1), k(x + r1), k(y + r1)), a0, a1 + 0.5, fill=(v, v, v + 6, 255))
    circ(d, x, y, r0, fill=(0, 0, 0, 0))


# ---------------------------------------------------------------- mesa

def mesa():
    """Camada sem tintColor por cima da cor da mesa: raios impressos, vinheta, trilhos
    cromados, guias das raias e os fundos escuros dos widgets."""
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    # raios claros saindo de baixo (estampa da mesa)
    raios = Image.new("L", (k(W), k(W)), 0)
    dr = ImageDraw.Draw(raios)
    ox, oy = C, 470
    for i in range(-9, 10):
        a = math.radians(-90 + i * 9)
        b = math.radians(-90 + i * 9 + 4)
        dr.polygon([(k(ox), k(oy)), (k(ox + 600 * math.cos(a)), k(oy + 600 * math.sin(a))),
                    (k(ox + 600 * math.cos(b)), k(oy + 600 * math.sin(b)))], fill=34)
    raios = raios.resize((W, W), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1))
    claro = Image.new("RGBA", (W, W), (255, 255, 255, 255))
    claro.putalpha(raios)
    im.alpha_composite(claro)
    # vinheta: escurece a borda e o alto (atrás do placar)
    ys, xs = np.mgrid[0:W, 0:W].astype(np.float32)
    r = np.hypot(xs - C, ys - C) / C
    a = np.clip((r - 0.55) / 0.45, 0, 1) ** 1.5 * 0.75 + np.clip((150 - ys) / 150, 0, 1) * 0.25
    esc = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    esc.putalpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)))
    im.alpha_composite(esc)

    top, d = tela()
    # fundos escuros dos widgets, com aro cromado fino
    for x, y, rr in (SLOT_E, SLOT_D):
        cromo(d, x, y, rr + 4, rr + 7, 60, 200)
        circ(d, x, y, rr + 4, fill=(8, 9, 14, 230))
    # guias das raias (trilhos cromados que levam aos flippers)
    for sx in (1, -1):
        p0 = (C - sx * 133, 296)
        p1 = (C - sx * 82, 334)
        d.line((k(p0[0]), k(p0[1]), k(p1[0]), k(p1[1])), fill=(20, 20, 26, 200), width=k(7))
        d.line((k(p0[0]), k(p0[1] - 0.8), k(p1[0]), k(p1[1] - 0.8)), fill=(214, 218, 228, 255), width=k(3))
        for p in (p0, p1):
            circ(d, p[0], p[1], 4, fill=(190, 194, 204, 255))
            circ(d, p[0] - 1, p[1] - 1, 1.6, fill=(255, 255, 255, 255))
    # sombra suave do placar sobre a mesa
    sh = Image.new("L", (k(W), k(W)), 0)
    x0, y0, x1, y1 = PAINEL
    ImageDraw.Draw(sh).rounded_rectangle((k(x0 - 2), k(y0 + 4), k(x1 + 2), k(y1 + 8)), radius=k(20), fill=170)
    sh = sh.filter(ImageFilter.GaussianBlur(k(6)))
    sombra = Image.new("RGBA", sh.size, (0, 0, 0, 255))
    sombra.putalpha(sh)
    sombra.alpha_composite(top)
    im.alpha_composite(sombra.resize((W, W), Image.LANCZOS))
    # trilho cromado em volta (pode ser cortado pela borda redonda)
    an, da = tela()
    cromo(da, C, C, 209, 216, 50, 190)
    im.alpha_composite(an.resize((W, W), Image.LANCZOS))
    return im


def luzes():
    """Lâmpadas de raia (tintColor): três no alto, acima do placar."""
    im, d = tela()
    for x in (195, 225, 255):
        circ(d, x, 58, 5.5, fill=(255, 255, 255, 255))
    return im


def luzes_det():
    """Aros escuros e reflexo das lâmpadas (sem tintColor)."""
    im, d = tela()
    for x in (195, 225, 255):
        circ(d, x, 58, 7.5, outline=(10, 10, 14, 220), width=k(2))
        circ(d, x - 1.8, 56.2, 1.6, fill=(255, 255, 255, 200))
    return im


# ---------------------------------------------------------------- placar

def painel():
    x0, y0, x1, y1 = PAINEL
    im, d = tela()
    # moldura cromada em degradê vertical
    mold = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    dm = ImageDraw.Draw(mold)
    for y in range(k(y0), k(y1) + 1):
        t = (y - k(y0)) / max(1, k(y1 - y0))
        v = int(225 - 150 * t + 40 * max(0, t - 0.8) / 0.2)
        dm.line((0, y, k(W), y), fill=(v, v, v + 8, 255))
    m = Image.new("L", mold.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((k(x0), k(y0), k(x1), k(y1)), radius=k(20), fill=255)
    im.paste(mold, mask=m)
    # vidro escuro do placar
    d.rounded_rectangle((k(x0 + 5), k(y0 + 5), k(x1 - 5), k(y1 - 5)), radius=k(15), fill=(9, 9, 12, 255))
    # linhas finas de grade (textura de placar), bem apagadas
    for y in range(y0 + 9, y1 - 7, 3):
        d.line((k(x0 + 12), k(y), k(x1 - 12), k(y)), fill=(255, 255, 255, 7), width=k(1))
    # reflexo do vidro no alto
    d.rounded_rectangle((k(x0 + 12), k(y0 + 8), k(x1 - 12), k(y0 + 13)), radius=k(3), fill=(255, 255, 255, 14))
    return im


def painel_luz():
    """Fio de luz por dentro da moldura (tintColor)."""
    x0, y0, x1, y1 = PAINEL
    im, d = tela()
    d.rounded_rectangle((k(x0 + 8), k(y0 + 8), k(x1 - 8), k(y1 - 8)), radius=k(12),
                        outline=(255, 255, 255, 120), width=k(1.5))
    return im


# ---------------------------------------------------------------- bumpers

def bumper_base():
    im, d = tela(BB, BB)
    c = BB / 2
    sh = Image.new("L", im.size, 0)
    circ(ImageDraw.Draw(sh), c + 2, c + 4, BS, fill=200)
    sh = sh.filter(ImageFilter.GaussianBlur(k(3)))
    im.paste((0, 0, 0, 255), mask=sh)
    cromo(d, c, c, BS - 4, BS)
    circ(d, c, c, BS - 4, fill=(20, 20, 26, 255))
    circ(d, c, c, BR + 2, fill=(245, 245, 240, 255))   # aro branco por baixo da tampa
    return im


def bumper_tampa():
    im, d = tela(BB, BB)
    circ(d, BB / 2, BB / 2, BR - 1, fill=(255, 255, 255, 255))
    return im


def estrela(d, x, y, r0, r1, cor, n=5):
    pts = []
    for i in range(2 * n):
        r = r1 if i % 2 == 0 else r0
        a = math.radians(-90 + i * 180 / n)
        pts.append((k(x + r * math.cos(a)), k(y + r * math.sin(a))))
    d.polygon(pts, fill=cor)


def bumper_det():
    """Volume da tampa: sombra embaixo, brilho no alto e a estrela impressa (sem tintColor)."""
    im = Image.new("RGBA", (k(BB), k(BB)), (0, 0, 0, 0))
    c = BB / 2
    ys, xs = np.mgrid[0:k(BB), 0:k(BB)].astype(np.float32) / S
    dist = np.hypot(xs - c, ys - c)
    dentro = dist <= BR - 1
    luz = np.hypot(xs - (c - 8), ys - (c - 9))
    sombra = np.clip((luz - 8) / 26, 0, 1) * 0.55
    arr = np.zeros((k(BB), k(BB), 4), np.uint8)
    arr[..., 3] = (sombra * 255 * dentro).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    d = ImageDraw.Draw(im)
    estrela(d, c, c + 1, 4.5, 10.5, (0, 0, 0, 70))
    estrela(d, c, c, 4, 9.5, (255, 255, 255, 150))
    d.ellipse((k(c - 13), k(c - 15), k(c - 3), k(c - 9)), fill=(255, 255, 255, 120))
    circ(d, c, c, BR - 1, outline=(0, 0, 0, 90), width=k(1.2))
    return im


def bumper_flash():
    im = Image.new("RGBA", (k(BB), k(BB)), (0, 0, 0, 0))
    g = Image.new("L", im.size, 0)
    dg = ImageDraw.Draw(g)
    circ(dg, BB / 2, BB / 2, BS + 1, fill=150)
    g = g.filter(ImageFilter.GaussianBlur(k(2.5)))
    circ(ImageDraw.Draw(g), BB / 2, BB / 2, BR - 1, fill=235)
    im.paste((255, 252, 236, 255), mask=g)
    return im


# ---------------------------------------------------------------- flippers e bolinha

def mascara_flipper():
    m = Image.new("L", (k(FW), k(FH)), 0)
    dm = ImageDraw.Draw(m)
    px, py = FPAD + FR_P, FH / 2
    tx = px + FL
    circ(dm, px, py, FR_P, fill=255)
    circ(dm, tx, py, FR_T, fill=255)
    # tangentes externas entre os dois círculos
    a = math.asin((FR_P - FR_T) / FL)
    pts = [(px + FR_P * math.sin(a), py - FR_P * math.cos(a)), (tx + FR_T * math.sin(a), py - FR_T * math.cos(a)),
           (tx + FR_T * math.sin(a), py + FR_T * math.cos(a)), (px + FR_P * math.sin(a), py + FR_P * math.cos(a))]
    dm.polygon([(k(x), k(y)) for x, y in pts], fill=255)
    return m


def flipper_corpo():
    im = Image.new("RGBA", (k(FW), k(FH)), (0, 0, 0, 0))
    m = mascara_flipper().filter(ImageFilter.MinFilter(k(2) | 1))
    im.paste((255, 255, 255, 255), mask=m)
    return im


def flipper_sombra():
    m = mascara_flipper()
    sh = Image.new("L", m.size, 0)
    sh.paste(m, (k(2), k(4)))
    sh = sh.filter(ImageFilter.GaussianBlur(k(2.5))).point(lambda v: v * 170 // 255)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    im.paste((0, 0, 0, 255), mask=sh)
    return im


def flipper_det():
    """Borracha escura em volta, brilho em cima, sombra embaixo e o pino cromado."""
    m = mascara_flipper()
    miolo = m.filter(ImageFilter.MinFilter(k(2) | 1))
    borda = m.copy()
    borda.paste(0, mask=miolo)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    im.paste((16, 14, 18, 255), mask=borda)
    # brilho na metade de cima e sombra na de baixo (só dentro do corpo)
    arr = np.zeros((m.height, m.width), np.float32)
    ys = np.arange(m.height, dtype=np.float32)[:, None] / S
    t = (ys - FH / 2) / FR_P
    luz = np.clip(-t, 0, 1) * 0.45
    som = np.clip(t, 0, 1) * 0.40
    mi = np.asarray(miolo, np.float32) / 255
    camada = np.zeros((m.height, m.width, 4), np.uint8)
    camada[..., :3] = np.where((luz > som)[..., None], 255, 0).astype(np.uint8)
    camada[..., 3] = (np.broadcast_to(np.maximum(luz, som), arr.shape) * mi * 255).astype(np.uint8)
    im.alpha_composite(Image.fromarray(camada, "RGBA"))
    d = ImageDraw.Draw(im)
    px, py = FPAD + FR_P, FH / 2
    cromo(d, px, py, 0.01, 5, 90, 250)
    circ(d, px, py, 1.6, fill=(40, 40, 46, 255))
    return im


def bola():
    im = Image.new("RGBA", (k(BOLA), k(BOLA)), (0, 0, 0, 0))
    c = BOLA / 2
    sh = Image.new("L", im.size, 0)
    circ(ImageDraw.Draw(sh), c + 1.2, c + 2, RB, fill=160)
    sh = sh.filter(ImageFilter.GaussianBlur(k(1.4)))
    im.paste((0, 0, 0, 255), mask=sh)
    ys, xs = np.mgrid[0:k(BOLA), 0:k(BOLA)].astype(np.float32) / S
    dist = np.hypot(xs - c, ys - c)
    luz = np.hypot(xs - (c - 3), ys - (c - 3.5)) / (RB * 1.6)
    v = np.clip(1 - luz, 0, 1)
    tom = (70 + 185 * v ** 1.3)
    # reflexo da mesa embaixo
    tom += np.clip((ys - c - 2) / RB, 0, 1) * 40
    arr = np.zeros((k(BOLA), k(BOLA), 4), np.uint8)
    arr[..., 0] = np.clip(tom, 0, 255)
    arr[..., 1] = np.clip(tom, 0, 255)
    arr[..., 2] = np.clip(tom + 10, 0, 255)
    arr[..., 3] = (np.clip(RB - dist + 0.5, 0, 1) * 255).astype(np.uint8)
    corpo = Image.fromarray(arr, "RGBA")
    im.alpha_composite(corpo)
    d = ImageDraw.Draw(im)
    circ(d, c - 3, c - 3.6, 2.2, fill=(255, 255, 255, 235))
    return im


def flipper_pontos(piv, ang, espelho):
    """Centro da bolinha parada em cima do flipper da esquerda."""
    a = math.radians(ang)
    dist = 50
    ux, uy = math.cos(a), math.sin(a)
    meia = FR_P - (FR_P - FR_T) * dist / FL
    x, y = piv[0] + dist * ux, piv[1] + dist * uy
    nx, ny = uy, -ux
    return x + (meia + RB) * nx, y + (meia + RB) * ny


P0 = flipper_pontos(PIV_E, REPOUSO, False)
_bx, _by = BUMPERS[2]
_dx, _dy = P0[0] - _bx, P0[1] - _by
_n = math.hypot(_dx, _dy)
P1 = (_bx + _dx / _n * (BS + RB), _by + _dy / _n * (BS + RB))


def contorno():
    """Always On: contorno fino dos flippers e bumpers, em cinza apagado."""
    im, d = tela()
    cor = (92, 92, 96, 255)
    for x, y in BUMPERS:
        circ(d, x, y, BS - 2, outline=cor, width=k(1.6))
    m = mascara_flipper()
    borda = m.copy()
    borda.paste(0, mask=m.filter(ImageFilter.MinFilter(k(1.6) | 1)))
    fl = Image.new("RGBA", m.size, (0, 0, 0, 0))
    fl.paste(cor, mask=borda)
    for piv, ang, esp in ((PIV_E, REPOUSO, False), (PIV_D, -REPOUSO, True)):
        f = fl.transpose(Image.FLIP_LEFT_RIGHT) if esp else fl
        px = (FW - FPAD - FR_P) if esp else (FPAD + FR_P)
        g = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
        g.paste(f, (k(piv[0] - px), k(piv[1] - FH / 2)))
        g = g.rotate(-ang, resample=Image.BICUBIC, center=(k(piv[0]), k(piv[1])))
        im.alpha_composite(g)
    return im


# ---------------------------------------------------------------- algarismos

def mascara_digito(ch, w):
    m = Image.new("L", (k(w), k(CH)), 0)
    dm = ImageDraw.Draw(m)
    if ch == ":":
        for y in (CH * 0.40, CH * 0.66):
            x = w / 2 - (y - CH / 2) * 0.12
            dm.ellipse((k(x - 3.6), k(y - 3.6), k(x + 3.6), k(y + 3.6)), fill=255)
        return m
    dm.text((k(w / 2 - 1), k(CH / 2 + 1)), ch, font=ImageFont.truetype(FONTE, k(54)), fill=255, anchor="mm")
    return m


def digito(ch, brilho=True):
    w = DOIS if ch == ":" else PASSO
    m = mascara_digito(ch, w)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if brilho:
        g = m.filter(ImageFilter.GaussianBlur(k(4))).point(lambda v: min(255, v * 150 // 255))
        im.paste((255, 255, 255, 255), mask=g)
    corpo = Image.new("RGBA", m.size, (255, 255, 255, 255))
    corpo.putalpha(m)
    im.alpha_composite(corpo)
    return im


# ---------------------------------------------------------------- XML e módulo

def tempo():
    return f"(([SECOND_MILLISECOND] + {ATRASO}) % {CICLO})"


def batida():
    """0 parado, 1 com o flipper levantado."""
    t = tempo()
    return f"(clamp({t} / 0.12, 0, 1) * (1 - clamp(({t} - 0.5) / 0.3, 0, 1)))"


def trajeto():
    """0 na posição parada, 1 encostada no bumper: sobe rápido e volta acelerando."""
    t = tempo()
    a = f"clamp(({t} - 0.06) / 0.3, 0, 1)"
    b = f"clamp(({t} - 0.36) / 0.74, 0, 1)"
    return f"((1 - (1 - {a}) * (1 - {a})) * (1 - {b} * {b}))"


def flash():
    t = tempo()
    return f"(clamp(({t} - 0.34) * 40, 0, 1) * (1 - clamp(({t} - 0.38) / 0.4, 0, 1)))"


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>'
                       for i, c in enumerate(CORES))
    chars = "\n".join(f'      <Character name="{c}" resource="d_{n}" width="{DOIS if c == ":" else PASSO}" height="{CH}"/>'
                      for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")])
    chars_a = chars.replace('resource="d_', 'resource="f_')
    x0, y0, x1, y1 = PAINEL

    bumpers = []
    for i, (bx, by) in enumerate(BUMPERS):
        x, y = bx - BB // 2, by - BB // 2
        bumpers.append(f'''      <PartImage x="{x}" y="{y}" width="{BB}" height="{BB}">
        <Image resource="bumper_base"/>
      </PartImage>
      <PartImage x="{x}" y="{y}" width="{BB}" height="{BB}" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="bumper_tampa"/>
      </PartImage>
      <PartImage x="{x}" y="{y}" width="{BB}" height="{BB}">
        <Image resource="bumper_det"/>
      </PartImage>''')
    bx, by = BUMPERS[2]
    bumpers.append(f'''      <!-- o bumper de baixo pisca quando a bolinha acerta -->
      <PartImage x="{bx - BB // 2}" y="{by - BB // 2}" width="{BB}" height="{BB}" alpha="0">
        <Transform target="alpha" value="255 * {flash()}"/>
        <Image resource="bumper_flash"/>
      </PartImage>''')

    piv_px = (FPAD + FR_P) / FW
    f = batida()

    def flipper(piv, esp, anim):
        px = round(piv[0] - (FW - FPAD - FR_P if esp else FPAD + FR_P))
        py = round(piv[1] - FH / 2)
        pvx = f"{1 - piv_px:.4f}" if esp else f"{piv_px:.4f}"
        ang = -REPOUSO if esp else REPOUSO
        suf = "_d" if esp else ""
        tr = f'\n        <Transform target="angle" value="{ang} - {BATIDA} * {f}"/>' if anim else ""
        partes = []
        for res, tint in ((f"flipper_sombra{suf}", ""), (f"flipper{suf}", ' tintColor="[CONFIGURATION.accent.1]"'),
                          (f"flipper_det{suf}", "")):
            partes.append(f'''      <PartImage x="{px}" y="{py}" width="{FW}" height="{FH}" angle="{ang}" pivotX="{pvx}" pivotY="0.5"{tint}>{tr}
        <Image resource="{res}"/>
      </PartImage>''')
        return "\n".join(partes)

    g = trajeto()
    bxp, byp = round(P0[0] - BOLA / 2), round(P0[1] - BOLA / 2)
    dx, dy = P1[0] - P0[0], P1[1] - P0[1]
    bolinha = f'''      <PartImage x="{bxp}" y="{byp}" width="{BOLA}" height="{BOLA}">
        <Transform target="x" value="{bxp} + {dx:.1f} * {g}"/>
        <Transform target="y" value="{byp} + {dy:.1f} * {g}"/>
        <Image resource="bola"/>
      </PartImage>'''

    data = '<Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Fliperama: digital divertido, mesa de pinball; o flipper bate a cada 20 s.
     Gerado por tools/fliperama.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="placar">
{chars}
    </BitmapFont>
    <BitmapFont name="placar_amb">
{chars_a}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Mesa na cor escolhida, lâmpadas, bumpers, flippers e o placar -->
    <Group name="mesa" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Rectangle x="0" y="0" width="450" height="450">
          <Fill color="[CONFIGURATION.accent.2]"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="mesa"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.1]">
        <Image resource="luzes"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="luzes_det"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="painel"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]" alpha="150">
        <Image resource="painel_luz"/>
      </PartImage>
{chr(10).join(bumpers)}
      <!-- Flippers: o da esquerda bate a cada 20 s (0,8 s) -->
{flipper(PIV_D, True, False)}
{flipper(PIV_E, False, True)}
      <!-- Bolinha: sobe até o bumper de baixo e volta rolando para o flipper -->
{bolinha}
      <PartText x="{x0}" y="{Y_DATA}" width="{x1 - x0}" height="28">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="BOLD" color="[CONFIGURATION.accent.0]">
            {data}
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: contorno dos flippers e bumpers e a data apagada -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="contorno"/>
      </PartImage>
      <PartText x="{x0}" y="{Y_DATA}" width="{x1 - x0}" height="28">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="MEDIUM" color="#ff8e8e8e">
            {data}
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <DigitalClock x="0" y="0" width="450" height="450">
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="{x0}" y="{Y_HORA}" width="{x1 - x0}" height="{CH}" tintColor="[CONFIGURATION.accent.0]">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <BitmapFont family="placar" size="{CH}"/>
      </TimeText>
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="{x0}" y="{Y_HORA}" width="{x1 - x0}" height="{CH}" tintColor="#ffa6a6a6" alpha="0">
        <Variant mode="AMBIENT" target="alpha" value="255"/>
        <BitmapFont family="placar_amb" size="{CH}"/>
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
        "name": "Fliperama",
        "style": "Digital divertido, mesa de pinball",
        "description": ("Uma partida de fliperama no pulso: a mesa de pinball vista de cima, com raios "
                        "estampados, trilhos cromados e lâmpadas de raia. No alto, o placar escuro acende a "
                        "hora em algarismos inclinados que brilham, com a data embaixo. No meio, três bumpers "
                        "redondos com estrela na tampa e, embaixo, os dois flippers, com a bolinha de metal "
                        "parada no da esquerda. A cada 20 segundos o flipper bate: a bolinha sobe, acerta o "
                        "bumper de baixo, que pisca, e volta rolando. Nas laterais ficam um widget e o atalho "
                        "de app. São 5 cores (luzes, flippers e mesa): Clássico, Neon, Lima, Brasa e Gelo. "
                        "No Always On ficam só a hora em traço apagado, a data e o contorno fino dos flippers "
                        "e bumpers."),
        "categories": ["Divertidas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(mesa().resize((k(W), k(W)), Image.LANCZOS), "mesa")
    save(luzes(), "luzes")
    save(luzes_det(), "luzes_det")
    save(painel(), "painel")
    save(painel_luz(), "painel_luz")
    save(bumper_base(), "bumper_base")
    save(bumper_tampa(), "bumper_tampa")
    save(bumper_det(), "bumper_det")
    save(bumper_flash(), "bumper_flash")
    for nome, img in (("flipper", flipper_corpo()), ("flipper_sombra", flipper_sombra()),
                      ("flipper_det", flipper_det())):
        save(img, nome)
        save(img.transpose(Image.FLIP_LEFT_RIGHT), nome + "_d")
    save(bola(), "bola")
    save(contorno(), "contorno")
    for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")]:
        save(digito(c), f"d_{n}")
        save(digito(c, brilho=False), f"f_{n}")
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
