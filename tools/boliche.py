#!/usr/bin/env python3
"""Gera a face Boliche: relógio digital esportivo de pista de boliche.

A pista vista de quem vai jogar: as tábuas de madeira clara fogem para o fundo, com as
setinhas e os pontos de mira, as canaletas escuras dos lados e, lá no fim, os dez pinos
em triângulo iluminados contra a cortina preta. Acima dos pinos fica o painel da pista,
com a hora em algarismos firmes na cor neon escolhida e a data em cima. A bola espera
na frente, no começo da pista. A cada 20 segundos ela rola até os pinos fazendo uma
curvinha, os pinos voam girando (strike!), somem e a máquina baixa um jogo novo.
Widget à esquerda e atalho de app à direita, ao lado da pista.
No Always On, fundo preto, só as bordas da pista em traço fino, os pinos como bolinhas,
a hora em traço fino e a data.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/boliche.py
"""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "boliche"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, bola, neon/hora)
    ("cor_cereja", "Cereja", "Cherry", "Cereza", "#ffc8283e", "#ffffdcaa"),
    ("cor_galaxia", "Galáxia", "Galaxy", "Galaxia", "#ff6a40d8", "#ff8cf2ff"),
    ("cor_oceano", "Oceano", "Ocean", "Océano", "#ff2466d0", "#ffffd24e"),
    ("cor_jade", "Jade", "Jade", "Jade", "#ff16a07c", "#ffaaffd0"),
    ("cor_rosa", "Rosa", "Pink", "Rosa", "#ffde3f8e", "#ffffbade"),
]
NOME = ("Boliche", "Bowling", "Boliche")
COR_CONFIG = ("Cores da pista", "Lane colors", "Colores de la pista")

FONTE = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"   # licença livre (OFL)
PASSO, CH, DOIS = 42, 64, 18     # largura do algarismo, altura, largura dos dois pontos
Y_HORA = 76
Y_DATA = 44
PAINEL = (30, 146)               # faixa do painel acima dos pinos
CORTINA = 180                    # fim da cortina preta / começo do piso dos pinos
Y0, MEIA0, MEIA1 = 170, 56, 176  # pista: meia largura em y=170 e em y=450
CANALETA = 13                    # largura da canaleta em y=450 (proporcional à pista)
BOLA = (225, 384)                # bola parada no começo da pista
R_BOLA = 30
BW = 80                          # caixa da imagem da bola
ALVO = (231, 204)                # onde a bola chega (entre o pino 1 e o 3)
CICLO = 20
ROLA = 1.6                       # segundos rolando
ATRASO = 16                      # rola aos 4, 24 e 44 s; parado às 10:08:32 da prévia
PW, PH = 20, 48                  # caixa de um pino em tamanho 1


def k(v):
    return int(round(v * S))


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def meia(y):
    """Meia largura da pista (sem canaleta) na altura y da tela."""
    return MEIA0 + (MEIA1 - MEIA0) * (y - Y0) / (W - Y0)


def canaleta(y):
    return CANALETA * meia(y) / MEIA1


def ruido(w, h, escala, semente):
    rnd = np.random.default_rng(semente)
    g = rnd.random((h // escala + 2, w // escala + 2)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((w + escala * 2, h + escala * 2), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32)[:h, :w] / 255


# ---------------------------------------------------------------- fundo: painel, cortina e pista

def fundo():
    """Tudo o que fica parado e sem tinta: teto escuro, painel, cortina, a pista com
    tábuas, setas e pontos, canaletas, pistas vizinhas apagadas e a vinheta."""
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    rgb = np.zeros((W, W, 3), np.float32)
    # teto e paredes: azul-noite bem escuro
    rgb[:] = (13, 14, 22)
    # painel: um pouco mais claro, com faixas diagonais bem suaves
    p0, p1 = PAINEL
    pan = (yy >= p0) & (yy < p1)
    faixa = (np.sin((xx + yy * 0.6) * 0.09) > 0.6) * 4
    for i, v in enumerate((20, 22, 34)):
        rgb[..., i] = np.where(pan, v + faixa + 6 * (1 - (yy - p0) / (p1 - p0)), rgb[..., i])
    # cortina preta atrás dos pinos
    cort = (yy >= p1) & (yy < CORTINA)
    rgb[cort] = (5, 5, 8)
    # pista: coordenada lateral b (-1..1) e profundidade z
    m = meia(yy)
    b = (xx - C) / m
    z = 1 / np.maximum(yy - 39.3, 1)
    lane = (yy >= Y0) & (np.abs(b) <= 1)
    tabua = np.floor((b + 1) * 19.5)
    tom = (np.sin(tabua * 12.9898) * 43758.5453) % 1
    veio = ruido(W, W, 6, 4)
    claro = 0.84 + 0.1 * tom + 0.06 * veio
    # luz mais forte perto dos pinos e um brilho de óleo no meio
    luz = 0.78 + 0.32 * np.clip(1 - (yy - CORTINA) / 200, 0, 1) + 0.12 * np.exp(-(b / 0.25) ** 2)
    madeira = np.stack([222 * claro, 186 * claro, 138 * claro], -1) * luz[..., None]
    # juntas entre as tábuas
    junta = np.abs(((b + 1) * 19.5) % 1 - 0.5) > 0.47
    madeira[junta] *= 0.86
    # piso dos pinos mais claro, na frente da cortina
    deck = lane & (yy < 214)
    madeira[deck] = madeira[deck] * 1.06
    rgb = np.where(lane[..., None], madeira, rgb)
    # canaletas e pistas vizinhas
    g = canaleta(yy)
    lado = np.abs(xx - C) - m
    can = (yy >= Y0) & (lado > 0) & (lado <= g)
    prof = np.clip(lado / np.maximum(g, 1), 0, 1)
    escuro = 18 + 26 * np.sin(prof * math.pi)
    rgb[can] = np.stack([escuro * 0.9, escuro * 0.92, escuro * 1.05], -1)[can]
    viz = (yy >= Y0) & (lado > g)
    vt = 30 + 10 * ((np.floor((lado - g) / 7) % 2))
    rgb[viz] = np.stack([vt * 0.95, vt * 0.82, vt * 0.68], -1)[viz]
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(im)
    # beirada do painel e linha da cortina
    d.line((0, p1, W, p1), fill=(4, 4, 6, 255), width=2)
    d.line((0, p0, W, p0), fill=(6, 6, 10, 255), width=2)
    # setas de mira (7) e pontos, em perspectiva
    for i in range(7):
        bb = (i - 3) * 5 / 19.5
        yb = 318 - abs(i - 3) * 9
        h = 13 + 0 * i
        for (y_, s) in ((yb, 1),):
            mm = meia(y_)
            x = C + bb * mm
            ww = 4.2 * mm / MEIA1 * 2.2
            d.polygon([(x, y_ - h * mm / MEIA1 * 1.6), (x - ww, y_), (x + ww, y_)], fill=(70, 44, 26, 235))
    for i in range(10):
        bb = (i - 4.5) * 4 / 19.5
        y_ = 356
        mm = meia(y_)
        x = C + bb * mm
        if abs(i - 4.5) < 1:
            continue
        r = 2.1
        d.ellipse((x - r, y_ - r * 0.6, x + r, y_ + r * 0.6), fill=(70, 44, 26, 220))
    # linha de falta
    yf = 362
    d.line((C - meia(yf), yf, C + meia(yf), yf), fill=(40, 28, 22, 255), width=3)
    # nichos escuros dos widgets, sobre as pistas vizinhas
    for (x, y, r) in ((80, 238, 46), (370, 238, 33)):
        nm = Image.new("L", (W, W), 0)
        ImageDraw.Draw(nm).ellipse((x - r, y - r, x + r, y + r), fill=210)
        im.paste((8, 8, 12, 255), mask=nm.filter(ImageFilter.GaussianBlur(2)))
        ImageDraw.Draw(im).ellipse((x - r, y - r, x + r, y + r), outline=(70, 66, 72, 255), width=1)
    # vinheta
    r = np.hypot(xx - C, yy - C)
    vin = (np.clip((r - 175) / 50, 0, 1) ** 1.5 * 220).astype(np.uint8)
    im.paste((0, 0, 0, 255), mask=Image.fromarray(vin, "L"))
    return im.resize((k(W), k(W)), Image.BICUBIC)


def neon():
    """Os tubos de neon do painel (branco, tintColor): uma linha embaixo e em cima e duas
    estrelinhas de cada lado da hora, com halo suave."""
    im, d = tela()
    p0, p1 = PAINEL
    tra = Image.new("L", im.size, 0)
    dt = ImageDraw.Draw(tra)
    for y in (p0 + 5, p1 - 6):
        dt.line((k(0), k(y), k(W), k(y)), fill=255, width=k(2))
    for sx in (-1, 1):
        for (dx, dy, r) in ((136, 108, 9), (160, 92, 5)):
            x, y = C + sx * dx, dy
            pts = []
            for j in range(8):
                a = j * math.pi / 4 - math.pi / 2
                rr = r if j % 2 == 0 else r * 0.32
                pts.append((k(x + rr * math.cos(a)), k(y + rr * math.sin(a))))
            dt.polygon(pts, fill=255)
    halo = tra.filter(ImageFilter.GaussianBlur(k(3)))
    im.paste((255, 255, 255, 255), mask=halo.point(lambda v: min(255, v * 140 // 255)))
    im.paste((255, 255, 255, 255), mask=tra)
    return im


# ---------------------------------------------------------------- pinos

PERFIL = [(0, 0.40), (0.08, 0.74), (0.2, 0.97), (0.3, 1.0), (0.45, 0.84), (0.58, 0.52),
          (0.66, 0.40), (0.76, 0.44), (0.84, 0.56), (0.92, 0.5), (0.97, 0.32), (1.0, 0.0)]


def pino():
    """Um pino de pé visto de frente, branco com duas listras vermelhas no pescoço e a
    luz vinda do alto à esquerda (sem tinta)."""
    w, h = k(PW), k(PH)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = 1 - (yy + 0.5) / h                      # 0 na base, 1 no topo
    hs, ws = zip(*PERFIL)
    meia_l = np.interp(t, hs, ws) * (w / 2 - k(1))
    u = (xx + 0.5 - w / 2) / np.maximum(meia_l, 0.5)
    dentro = np.abs(u) <= 1
    nz = np.sqrt(np.clip(1 - u ** 2, 0, 1))
    luz = 0.55 + 0.45 * np.clip(nz * 0.8 - u * 0.45, 0, 1)
    rgb = np.stack([248 * luz, 246 * luz, 240 * luz], -1)
    listra = ((t > 0.63) & (t < 0.67)) | ((t > 0.705) & (t < 0.745))
    rgb[listra] = (np.array([206, 30, 44]) * luz[..., None])[listra]
    brilho = np.exp(-((u + 0.45) / 0.16) ** 2) * (t > 0.08) * (t < 0.95)
    rgb = rgb + brilho[..., None] * 70
    a = np.clip((1 - np.abs(u)) * w / 3, 0, 1) * dentro
    out = np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def pinos_layout():
    """Os 10 pinos: (x da base, y da base, escala, índice), do fundo para a frente."""
    out = []
    n = 10
    for r in range(3, -1, -1):          # fileira do fundo (4 pinos) até a da frente (1)
        esc = 1.0 - 0.05 * r
        yb = 206 - 6 * r
        sp = 23 * esc
        for j in range(r + 1):
            x = C + (j - r / 2) * sp
            out.append((x, yb, esc * 0.78, n))
            n -= 1
    return out


# ---------------------------------------------------------------- bola

def bola(parte):
    """'base': esfera cinza com o marmorizado e os três furos (tintColor; gira).
    'luz': sem tinta, sombra e reflexo da luz do alto (não gira)."""
    im, d = tela(BW, BW)
    n = k(BW)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    cx = cy = n / 2
    r = k(R_BOLA)
    dx, dy = (xx - cx) / r, (yy - cy) / r
    rr = np.hypot(dx, dy)
    dentro = np.clip((1 - rr) * r / 1.5, 0, 1)
    if parte == "base":
        # marmorizado: faixas onduladas de cinza
        ang = np.arctan2(dy, dx)
        mar = np.sin(dx * 5 + 2.2 * np.sin(dy * 4 + ang * 2)) * 0.5 + 0.5
        g = 190 + 50 * mar
        rgb = np.stack([g, g, g], -1)
        im = Image.fromarray(np.dstack([rgb, dentro * 255]).astype(np.uint8), "RGBA")
        d = ImageDraw.Draw(im)
        # três furos (dois dedos lado a lado e o polegar embaixo)
        for (fx, fy, fr) in ((-0.2, -0.32, 0.095), (0.12, -0.36, 0.095), (-0.02, 0.04, 0.12)):
            x, y, q = cx + fx * r, cy + fy * r, fr * r
            d.ellipse((x - q, y - q, x + q, y + q), fill=(20, 20, 24, 255))
            d.arc((x - q, y - q, x + q, y + q), 200, 340, fill=(255, 255, 255, 120), width=k(0.8))
        return im
    nz = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
    luz = np.clip(nz * 0.7 - dx * 0.35 - dy * 0.45, 0, 1)
    escuro = np.clip(1 - luz * 1.6, 0, 1) ** 1.6 * 200 + np.clip(rr - 0.82, 0, 1) * 300
    claro = np.exp(-((dx + 0.33) ** 2 + (dy + 0.4) ** 2) / 0.03) * 230
    v = claro - escuro
    a = np.zeros((n, n, 4), np.uint8)
    a[..., :3] = np.where(v[..., None] > 0, 255, 0).astype(np.uint8)
    # sombra de contato na pista, embaixo da bola (só fora dela)
    sombra = np.exp(-((dx / 1.05) ** 2 + ((dy - 0.8) / 0.32) ** 2) * 2.2) * 170 * (1 - dentro)
    a[..., 3] = np.clip(np.clip(np.abs(v), 0, 255) * dentro + sombra, 0, 255).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


# ---------------------------------------------------------------- algarismos e Always On

def mascara_digito(ch, w):
    m = Image.new("L", (k(w), k(CH)), 0)
    dm = ImageDraw.Draw(m)
    if ch == ":":
        for y in (CH * 0.37, CH * 0.67):
            dm.ellipse((k(w / 2 - 4), k(y - 4), k(w / 2 + 4), k(y + 4)), fill=255)
    else:
        dm.text((k(w / 2), k(CH / 2 + 1)), ch, font=ImageFont.truetype(FONTE, k(64)), fill=255, anchor="mm")
    return m


def digito(ch, fino=False):
    w = DOIS if ch == ":" else PASSO
    m = mascara_digito(ch, w)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if fino:
        borda = m.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 128 else 0)
        miolo = m.filter(ImageFilter.MinFilter(3)).point(lambda v: 255 if v > 128 else 0)
        borda.paste(0, mask=miolo)
        im.paste((206, 204, 198, 255), mask=borda)
        return im
    # algarismo branco (tintColor) com um halo suave de neon
    halo = m.filter(ImageFilter.GaussianBlur(k(3)))
    im.paste((255, 255, 255, 255), mask=halo.point(lambda v: v * 90 // 255))
    im.paste((255, 255, 255, 255), mask=m)
    return im


def contorno():
    """Always On: as bordas da pista em traço fino cinza e os dez pinos vistos de cima,
    como bolinhas vazadas em triângulo."""
    im, d = tela()
    for r in range(4):
        for j in range(r + 1):
            x, y = C + (j - r / 2) * 17, 206 - 13 * r
            d.ellipse((k(x - 4), k(y - 4), k(x + 4), k(y + 4)), outline=(120, 120, 120, 255), width=k(1.3))
    for sx in (-1, 1):
        d.line((k(C + sx * meia(214)), k(214), k(C + sx * meia(420)), k(420)), fill=(90, 90, 90, 255), width=k(1.4))
    return im


# ---------------------------------------------------------------- XML e módulo

def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    chars = "\n".join(f'      <Character name="{c}" resource="d_{n}" width="{DOIS if c == ":" else PASSO}" height="{CH}"/>'
                      for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")])
    chars_a = chars.replace('resource="d_', 'resource="f_')
    t = f"(([SECOND_MILLISECOND] + {ATRASO}) % {CICLO})"
    # bola: rola de BOLA até ALVO fazendo uma curva para a direita e voltando
    p = f"((1 - pow(1 - clamp({t} / {ROLA}, 0, 1), 1.35)) * (1 - clamp(({t} - 5.5) * 100, 0, 1)))"
    dy = ALVO[1] - BOLA[1]
    dx = ALVO[0] - BOLA[0]
    esc = f"(1 - {1 - 10.5 / R_BOLA:.3f} * {p})"
    bx = f"{dx} * {p} + 30 * sin({p} * 180)"
    by = f"{dy} * {p}"
    ang = f"620 * {p}"
    alfa_bola = f"255 * clamp(1 - clamp(({t} - {ROLA - 0.05}) / 0.12, 0, 1) + clamp(({t} - 5.6) / 0.5, 0, 1), 0, 1)"
    bx0, by0 = BOLA[0] - BW / 2, BOLA[1] - BW / 2

    def bola_xml(res, tinta, gira):
        tc = ' tintColor="[CONFIGURATION.accent.0]"' if tinta else ""
        g = f'\n        <Transform target="angle" value="{ang}"/>' if gira else ""
        return f'''      <PartImage x="{bx0:.0f}" y="{by0:.0f}" width="{BW}" height="{BW}" pivotX="0.5" pivotY="0.5"{tc}>
        <Transform target="x" value="{bx0:.0f} + {bx}"/>
        <Transform target="y" value="{by0:.0f} + {by}"/>
        <Transform target="scaleX" value="{esc}"/>
        <Transform target="scaleY" value="{esc}"/>{g}
        <Transform target="alpha" value="{alfa_bola}"/>
        <Image resource="{res}"/>
      </PartImage>'''

    # pinos: voam quando a bola chega, somem e a máquina baixa um jogo novo
    s = f"clamp(({t} - {ROLA - 0.08}) / 1.0, 0, 1)"
    c = f"clamp(({t} - 4.6) * 100, 0, 1)"
    v = f"clamp(({t} - 4.7) / 0.7, 0, 1)"
    alfa_pino = f"255 * clamp(1 - clamp(({t} - 1.95) / 0.5, 0, 1) + {v}, 0, 1)"
    rnd = random.Random(7)
    pinos = []
    for (x, yb, e, n) in pinos_layout():
        w, h = round(PW * e), round(PH * e)
        x0, y0 = round(x - w / 2), round(yb - h)
        lado = (x - C) / 30
        vx = lado * 70 + rnd.uniform(-26, 26) + (8 if n in (1, 3, 5) else 0)
        vy = -rnd.uniform(22, 34)
        rot = (1 if vx >= 0 else -1) * rnd.uniform(220, 480)
        pinos.append(f'''      <PartImage x="{x0}" y="{y0}" width="{w}" height="{h}" pivotX="0.5" pivotY="0.6">
        <Transform target="x" value="{x0} + {vx:.0f} * {s} * (1 - {c})"/>
        <Transform target="y" value="{y0} + ({vy:.0f} * {s} + 24 * {s} * {s}) * (1 - {c}) - 14 * (1 - {v}) * {c}"/>
        <Transform target="angle" value="{rot:.0f} * {s} * (1 - {c})"/>
        <Transform target="alpha" value="{alfa_pino}"/>
        <Image resource="pino"/>
      </PartImage>''')
    data = '''<Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>'''
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Boliche: digital esportivo, pista de boliche. A cada 20 s a bola rola e faz um strike.
     Gerado por tools/boliche.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="boliche">
{chars}
    </BitmapFont>
    <BitmapFont name="fina">
{chars_a}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Painel, cortina, pista, pinos e bola -->
    <Group name="pista" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="fundo"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.1]">
        <Image resource="neon"/>
      </PartImage>
      <!-- A cada 20 s (aos 4, 24 e 44 s) a bola rola, os pinos voam e um jogo novo desce -->
{chr(10).join(pinos)}
{bola_xml("bola", True, True)}
{bola_xml("bola_luz", False, False)}
      <PartText x="100" y="{Y_DATA}" width="250" height="28">
        <Text align="CENTER" ellipsis="TRUE">
          <Font family="SYNC_TO_DEVICE" size="20" weight="BOLD" color="#ffc8c6d2">
            {data}
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: bordas da pista, pinos vistos de cima e a data apagada -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="contorno"/>
      </PartImage>
      <PartText x="100" y="{Y_DATA}" width="250" height="28">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="MEDIUM" color="#ff8f9396">
            {data}
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <DigitalClock x="0" y="0" width="450" height="450">
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{Y_HORA}" width="450" height="{CH}" tintColor="[CONFIGURATION.accent.1]">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <BitmapFont family="boliche" size="{CH}"/>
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
        "name": "Boliche",
        "style": "Digital esportivo, pista de boliche",
        "description": ("Boliche no pulso: a pista vista de quem vai jogar, com as tábuas de madeira clara "
                        "fugindo para o fundo, as setinhas e os pontos de mira e as canaletas escuras dos "
                        "lados. Lá no fim, os dez pinos em triângulo contra a cortina preta e, acima deles, "
                        "o painel da pista com a hora em neon e a data. A bola espera no começo da pista e, "
                        "a cada 20 segundos, rola fazendo uma curvinha, os pinos voam girando num strike e "
                        "a máquina baixa um jogo novo. Widget à esquerda e atalho de app à direita, ao lado "
                        "da pista. São 5 cores para a bola e o neon: Cereja, Galáxia, Oceano, Jade e Rosa. "
                        "No Always On ficam só as bordas da pista, os pinos como bolinhas, a hora em traço "
                        "fino e a data."),
        "categories": ["Esportivas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(fundo(), "fundo")
    save(neon(), "neon")
    save(pino(), "pino")
    save(bola("base"), "bola")
    save(bola("luz"), "bola_luz")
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
