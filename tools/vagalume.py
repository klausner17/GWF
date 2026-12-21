#!/usr/bin/env python3
"""Gera a face Vagalume: relógio de ponteiros divertido numa noite de verão.

Um céu de noite com estrelinhas e um campo de capim escuro embaixo. As 12 marcas das horas
são vaga-lumes acesos (maiores às 12, 3, 6 e 9). A cada 20 s eles piscam em onda, um depois
do outro, em volta do mostrador, e alguns vaga-lumes soltos no céu e no capim acendem de vez
em quando. Os ponteiros são duas folhas de capim cor de luar, e um vaga-lume está pousado na
ponta do ponteiro dos minutos. A data fica numa plaquinha de madeira fincada no capim, e os
widgets ficam em dois potes de vidro.
No Always On: fundo preto, marcas em pontinhos cinza e as folhas em contorno fino.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/vagalume.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "vagalume"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, céu, luz)
    ("cor_verao", "Verão", "Summer", "Verano", "#ff15294a", "#ffd9f25c"),
    ("cor_ambar", "Âmbar", "Amber", "Ámbar", "#ff2a1d40", "#ffffb84d"),
    ("cor_menta", "Menta", "Mint", "Menta", "#ff0f2f31", "#ff86ffc8"),
    ("cor_gelo", "Gelo", "Ice", "Hielo", "#ff131b36", "#ffa6dcff"),
    ("cor_rosa", "Rosa", "Pink", "Rosa", "#ff2b1533", "#ffffa0d4"),
]
NOME = ("Vagalume", "Firefly", "Luciérnaga")
COR_CONFIG = ("Luz", "Glow", "Luz")

R_MARCA = 168
LUAR = (240, 236, 214)
POTES = [(120, 225, 46), (344, 225, 32)]      # potes de vidro dos widgets (cx, cy, r)
PLACA = (177, 292, 273, 322)                  # plaquinha da data
SOLTOS = [  # vaga-lumes soltos: (x, y, início do brilho no ciclo de 9 s)
    (163, 116, 0.4), (288, 100, 5.2), (318, 150, 2.6), (106, 312, 7.0), (350, 302, 3.8), (262, 356, 1.4),
]
CICLO, ATRASO = 20, 6   # onda a cada 20 s; +6 s para começar aos 34 s da prévia animada
PASSO, LARG = 0.22, 0.45  # tempo entre um vaga-lume e o próximo; meia largura da piscada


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


# ---------------------------------------------------------------- céu e capim

def horizonte(x):
    """Altura do capim em x (y da linha de cima do campo, sem as folhas)."""
    return 338 + 10 * math.sin(x / 70 + 0.6) + 5 * math.sin(x / 23 + 2.0)


def ceu():
    """Por cima da cor do céu: mais escuro em cima, um brilho perto do horizonte, estrelinhas
    e vinheta. Sem cor própria (preto e branco translúcidos)."""
    y, x = np.mgrid[0:W, 0:W].astype(np.float32)
    r = np.hypot(x + 0.5 - C, y + 0.5 - C)
    escuro = np.clip((330 - y) / 330, 0, 1) ** 1.3 * 120 + np.clip((r - 150) / 75, 0, 1) ** 2 * 90
    claro = np.clip(1 - np.abs(y - 330) / 90, 0, 1) ** 2 * 40
    a = np.where(claro > escuro, claro - escuro, escuro - claro)
    cor = np.where((claro > escuro)[..., None], 255.0, 0.0) * np.ones(3)
    im = rgba(cor, a)
    # estrelinhas fracas, longe dos potes e da hora
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(5)
    feitas = 0
    while feitas < 70:
        sx, sy = rng.uniform(20, 430), rng.uniform(20, 300)
        if math.hypot(sx - C, sy - C) > 205:
            continue
        if any(math.hypot(sx - cx, sy - cy) < rr + 6 for cx, cy, rr in POTES):
            continue
        br = rng.uniform(0.25, 1) ** 2
        rad = 0.5 + 0.7 * br
        d.ellipse([sx - rad, sy - rad, sx + rad, sy + rad], fill=(255, 255, 255, int(60 + 120 * br)))
        feitas += 1
    return im


def capim():
    """Campo de capim escuro embaixo, com folhas finas e alguns talos altos com sementes."""
    im, d = tela()
    rng = np.random.default_rng(9)
    pts = [(k(x), k(horizonte(x))) for x in range(0, W + 1, 2)] + [(k(W), k(W)), (0, k(W))]
    d.polygon(pts, fill=(4, 8, 8, 248))
    for camada, (n, alt, cor) in enumerate(((260, 26, (10, 18, 16, 255)), (200, 18, (4, 8, 8, 255)))):
        for _ in range(n):
            x = rng.uniform(0, W)
            base = horizonte(x) + 6 + camada * 6
            h = rng.uniform(0.4, 1) * alt
            curva = rng.uniform(-9, 9)
            larg = rng.uniform(1.4, 2.6)
            folha = []
            for j in range(9):
                t = j / 8
                folha.append((x + curva * t * t, base - h * t, larg * (1 - t)))
            esq = [(k(px - w), k(py)) for px, py, w in folha]
            dir_ = [(k(px + w), k(py)) for px, py, w in reversed(folha)]
            d.polygon(esq + dir_, fill=cor)
    # talos altos com sementes, longe da plaquinha
    for x in (64, 92, 138, 312, 346, 380):
        base = horizonte(x) + 4
        h = rng.uniform(34, 52)
        curva = rng.uniform(-8, 8)
        pts = [(k(x + curva * (j / 10) ** 2), k(base - h * j / 10)) for j in range(11)]
        d.line(pts, fill=(8, 14, 13, 255), width=k(1.6), joint="curve")
        tx, ty = x + curva, base - h
        for j in range(5):
            circulo(d, tx + math.sin(j * 1.3) * 2.2, ty + j * 3.2, 2.2 - j * 0.25, fill=(8, 14, 13, 255))
    return im


def placa():
    """Plaquinha de madeira para a data, fincada no capim por uma estaca."""
    im, d = tela()
    s, ds = tela()
    x0, y0, x1, y1 = PLACA
    cx = (x0 + x1) / 2
    ds.rounded_rectangle([k(x0 + 2), k(y0 + 3), k(x1 + 2), k(y1 + 3)], radius=k(5), fill=(0, 0, 0, 170))
    im.alpha_composite(s.filter(ImageFilter.GaussianBlur(k(2.5))))
    d = ImageDraw.Draw(im)
    d.rectangle([k(cx - 4), k(y1 - 2), k(cx + 4), k(y1 + 30)], fill=(70, 46, 30, 255))
    d.rectangle([k(cx - 4), k(y1 - 2), k(cx - 1), k(y1 + 30)], fill=(92, 62, 40, 255))
    d.rounded_rectangle([k(x0), k(y0), k(x1), k(y1)], radius=k(5), fill=(178, 132, 88, 255))
    # veios da madeira
    rng = np.random.default_rng(3)
    for j in range(7):
        yy = y0 + 4 + j * (y1 - y0 - 8) / 6 + rng.uniform(-1, 1)
        pts = [(k(x0 + 4 + t * (x1 - x0 - 8) / 20), k(yy + 0.8 * math.sin(t * 0.9 + j))) for t in range(21)]
        d.line(pts, fill=(158, 112, 72, 255), width=k(0.8))
    d.rounded_rectangle([k(x0), k(y0), k(x1), k(y1)], radius=k(5), outline=(110, 74, 46, 255), width=k(1.5))
    for px in (x0 + 7, x1 - 7):
        circulo(d, px, (y0 + y1) / 2, 1.6, fill=(80, 70, 60, 255))
    # a ponta do capim cobre a estaca
    return im


def potes():
    """Potes de vidro escuros para os widgets: fundo translúcido, aro de vidro e um reflexo."""
    im, d = tela()
    for cx, cy, r in POTES:
        circulo(d, cx, cy, r, fill=(0, 6, 12, 150))
        circulo(d, cx, cy, r, outline=(210, 230, 240, 90), width=k(1.6))
        circulo(d, cx, cy, r - 3.5, outline=(210, 230, 240, 34), width=k(1))
        d.arc([k(cx - r + 6), k(cy - r + 6), k(cx + r - 6), k(cy + r - 6)], 200, 250,
              fill=(255, 255, 255, 110), width=k(2))
    return im


# ---------------------------------------------------------------- vaga-lumes

def marcas_pos():
    for i in range(12):
        x, y = polar(R_MARCA, i * 30)
        yield i, x, y, i % 3 == 0


def brilho(ambient=False):
    """Brilho das 12 marcas (branco, tingido na cor da luz): halo suave e miolo forte."""
    im, d = tela()
    g, dg = tela()
    for i, x, y, forte in marcas_pos():
        if ambient:
            circulo(d, x, y, 4 if forte else 2.6, fill=(150, 150, 150, 255))
            continue
        circulo(dg, x, y, 15 if forte else 11, fill=(255, 255, 255, 175))
    if ambient:
        return im
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(k(4))))
    d = ImageDraw.Draw(im)
    for i, x, y, forte in marcas_pos():
        a = i * 30
        rx, ry = (6, 4.4) if forte else (4.4, 3.2)
        # o corpo fica de lado, na direção da borda (tangente)
        corpo = Image.new("RGBA", (k(24), k(24)), (0, 0, 0, 0))
        dc = ImageDraw.Draw(corpo)
        dc.ellipse([k(12 - rx), k(12 - ry), k(12 + rx), k(12 + ry)], fill=(255, 255, 255, 255))
        corpo = corpo.rotate(-a, resample=Image.BICUBIC)
        im.alpha_composite(corpo, (k(x - 12), k(y - 12)))
    return im


def corpos():
    """Cabecinha e asas escuras de cada vaga-lume das marcas (sem cor própria)."""
    im, d = tela()
    for i, x, y, forte in marcas_pos():
        a = i * 30
        esc = 1.1 if forte else 0.85
        sp = Image.new("RGBA", (k(30), k(30)), (0, 0, 0, 0))
        ds = ImageDraw.Draw(sp)
        # o brilho (abdome) fica no meio; cabeça e asas para o lado da tangente
        cx, cy = 15, 15
        hx = cx - (7.6 if forte else 5.8)
        ds.ellipse([k(hx - 2 * esc), k(cy - 1.8 * esc), k(hx + 2 * esc), k(cy + 1.8 * esc)], fill=(28, 22, 18, 255))
        for sgn in (-1, 1):
            ds.ellipse([k(hx + 0.5 * esc), k(cy + sgn * 1.2 * esc - 1.6 * esc), k(hx + 6.5 * esc),
                        k(cy + sgn * 1.2 * esc + 1.6 * esc)], fill=(40, 32, 26, 235))
        for sgn in (-1, 1):
            ds.line([(k(hx - 1.5 * esc), k(cy)), (k(hx - 4 * esc), k(cy + sgn * 2.8 * esc))],
                    fill=(28, 22, 18, 255), width=k(0.6))
        sp = sp.rotate(-a, resample=Image.BICUBIC)
        im.alpha_composite(sp, (k(x - 15), k(y - 15)))
    return im


def halo(r=24):
    """Brilho grande de uma piscada (branco, tingido na cor da luz), usado em cada marca."""
    w = 2 * r + 4
    im, d = tela(w, w)
    g, dg = tela(w, w)
    circulo(dg, w / 2, w / 2, r * 0.6, fill=(255, 255, 255, 255))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(k(r * 0.24))))
    d = ImageDraw.Draw(im)
    circulo(d, w / 2, w / 2, 4.5, fill=(255, 255, 255, 255))
    return im


def solto():
    """Um vaga-lume solto pequeno: halo e miolo (tingido)."""
    w = 30
    im, d = tela(w, w)
    g, dg = tela(w, w)
    circulo(dg, 15, 15, 5, fill=(255, 255, 255, 170))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(k(3.2))))
    d = ImageDraw.Draw(im)
    circulo(d, 15, 15, 1.6, fill=(255, 255, 255, 255))
    return im


# ---------------------------------------------------------------- ponteiros (folhas de capim)

def folha_pts(cx, py, comp, larg):
    """Contorno de uma folha de capim que sai do pivô (cx, py) para cima: largura quase igual
    até a metade e depois afina até a ponta, com a base arredondada no pivô."""
    dir_ = []
    n = 48
    for j in range(n + 1):
        t = j / n
        meia = larg / 2 * (1 - 0.12 * t if t < 0.5 else 0.94 * ((1 - t) / 0.5) ** 0.75)
        dir_.append((cx + max(meia, 0.35), py - comp * t))
    esq = [(2 * cx - x, y) for x, y in reversed(dir_)]
    # meia-volta embaixo do pivô, da esquerda para a direita
    base = [(cx - larg / 2 * math.cos(math.pi * j / 12), py + larg / 2 * math.sin(math.pi * j / 12)) for j in range(13)]
    return dir_ + esq + base


def ponteiro(comp, larg, vagalume=False, ambient=False):
    """Folha de capim cor de luar com sombra e nervura. Retorna dict de imagens e (x, y, w, h, pivotY)."""
    pad = 12
    w = int(math.ceil(larg + 2 * pad + 16))
    h = int(math.ceil(comp + 2 * pad + 14))
    py = h - pad - 12
    cx = w / 2
    pts = [(k(x), k(y)) for x, y in folha_pts(cx, py, comp, larg)]
    imgs = {}
    dim = (int(C - w / 2), int(C - py), w, h, py / h)
    if ambient:
        im, d = tela(w, h)
        d.polygon(pts, outline=(200, 198, 186, 255), width=k(1.5))
        imgs["folha"] = im
        return imgs, dim
    im, d = tela(w, h)
    s, ds = tela(w, h)
    ds.polygon([(x + k(3), y + k(4)) for x, y in pts], fill=(0, 0, 0, 190))
    im.alpha_composite(s.filter(ImageFilter.GaussianBlur(k(2.6))))
    d = ImageDraw.Draw(im)
    d.polygon(pts, fill=LUAR + (255,))
    # metade sombreada e nervura central
    sombra, dso = tela(w, h)
    dso.polygon(pts, fill=(255, 255, 255, 255))
    arr = np.array(sombra)
    arr[:, : k(cx), 3] = 0
    arr[..., :3] = (150, 150, 128)
    arr[..., 3] = (arr[..., 3] * 0.45).astype(np.uint8)
    im.alpha_composite(Image.fromarray(arr, "RGBA"))
    d = ImageDraw.Draw(im)
    d.line([(k(cx), k(py - 14)), (k(cx), k(py - comp * 0.82))], fill=(176, 172, 146, 255), width=k(1.1))
    imgs["folha"] = im
    if vagalume:
        # vaga-lume pousado perto da ponta: corpo escuro (sem cor) e brilho (tingido)
        vy = py - comp * 0.9
        b, db = tela(w, h)
        g, dg = tela(w, h)
        circulo(dg, cx, vy + 3, 8, fill=(255, 255, 255, 170))
        b.alpha_composite(g.filter(ImageFilter.GaussianBlur(k(3.5))))
        db = ImageDraw.Draw(b)
        db.ellipse([k(cx - 2.6), k(vy), k(cx + 2.6), k(vy + 7)], fill=(255, 255, 255, 255))
        imgs["luz"] = b
        c_, dc = tela(w, h)
        dc.ellipse([k(cx - 2.4), k(vy - 6), k(cx + 2.4), k(vy - 1)], fill=(28, 22, 18, 255))
        for sgn in (-1, 1):
            dc.ellipse([k(cx + sgn * 1.4 - 1.8), k(vy - 4), k(cx + sgn * 1.4 + 1.8), k(vy + 3)], fill=(46, 36, 28, 230))
            dc.line([(k(cx), k(vy - 5.5)), (k(cx + sgn * 3), k(vy - 9))], fill=(28, 22, 18, 255), width=k(0.7))
        imgs["bicho"] = c_
    return imgs, dim


def miolo(ambient=False):
    w = 30
    im, d = tela(w, w)
    if ambient:
        circulo(d, 15, 15, 5, outline=(200, 198, 186, 255), width=k(1.5))
        return im
    s, ds = tela(w, w)
    circulo(ds, 17, 18, 7, fill=(0, 0, 0, 170))
    im.alpha_composite(s.filter(ImageFilter.GaussianBlur(k(1.8))))
    d = ImageDraw.Draw(im)
    circulo(d, 15, 15, 7, fill=LUAR + (255,))
    circulo(d, 15, 15, 3, fill=(40, 46, 44, 255))
    return im


# ---------------------------------------------------------------- XML

def t_ciclo():
    return f"(([SECOND_MILLISECOND] + {ATRASO}) % {CICLO})"


def relogio(tag, res, dim, tint="", ind="      "):
    x, y, w, h, pv = dim
    t = f' tintColor="{tint}"' if tint else ""
    return f'''{ind}<AnalogClock x="0" y="0" width="450" height="450">
{ind}  <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" pivotY="{pv:.6f}"{t}/>
{ind}</AnalogClock>'''


def xml(dh, dm):
    opcoes = "\n".join(
        f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>' for i, c in enumerate(CORES))
    a0, a1 = "[CONFIGURATION.accent.0]", "[CONFIGURATION.accent.1]"
    t = t_ciclo()
    piscas = []
    for i, x, y, forte in marcas_pos():
        hw = 62 if forte else 50
        p = 0.3 + PASSO * i
        alpha = f"255 * clamp(1 - abs({t} - {p:.2f}) / {LARG}, 0, 1)"
        piscas.append(f'''        <PartImage x="{int(round(x - hw / 2))}" y="{int(round(y - hw / 2))}" width="{hw}" height="{hw}" tintColor="{a1}">
          <Image resource="halo"/>
          <Transform target="alpha" value="{alpha}"/>
        </PartImage>''')
    soltos = []
    for x, y, ini in SOLTOS:
        ts = f"(([SECOND_MILLISECOND] + {ATRASO}) % 9)"
        alpha = f"10 + 200 * sin(clamp(({ts} - {ini}) / 1.1, 0, 1) * 180)"
        soltos.append(f'''        <PartImage x="{x - 15}" y="{y - 15}" width="30" height="30" tintColor="{a1}">
          <Image resource="solto"/>
          <Transform target="alpha" value="{alpha}"/>
        </PartImage>''')
    px0, py0, px1, py1 = PLACA
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Vagalume: analógico divertido numa noite de verão. Gerado por tools/vagalume.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Céu na cor escolhida, estrelinhas, capim, potes de vidro e a plaquinha da data -->
    <Group name="noite" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Rectangle x="0" y="0" width="450" height="450">
          <Fill color="{a0}"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ceu"/>
      </PartImage>
      <!-- Vaga-lumes soltos: acendem um de cada vez, num ciclo de 9 s -->
      <Group name="soltos" x="0" y="0" width="450" height="450">
{chr(10).join(soltos)}
      </Group>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="placa"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="capim"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="potes"/>
      </PartImage>
      <PartText x="{px0}" y="{py0 + 2}" width="{px1 - px0}" height="{py1 - py0 - 4}">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="BOLD" color="#ff3a2414">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
      <!-- Marcas das horas: vaga-lumes acesos -->
      <PartImage x="0" y="0" width="450" height="450" tintColor="{a1}">
        <Image resource="brilho"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="corpos"/>
      </PartImage>
      <!-- A cada {CICLO} s os vaga-lumes das horas piscam em onda, um depois do outro -->
      <Group name="onda" x="0" y="0" width="450" height="450">
{chr(10).join(piscas)}
      </Group>
    </Group>
    <!-- Always On: só as marcas em pontinhos cinza -->
    <Group name="noite_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="brilho_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Ponteiros: folhas de capim cor de luar, com um vaga-lume pousado no dos minutos -->
    <Group name="folhas" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{relogio("HourHand", "hora_folha", dh)}
{relogio("MinuteHand", "minuto_folha", dm)}
{relogio("MinuteHand", "minuto_luz", dm, a1)}
{relogio("MinuteHand", "minuto_bicho", dm)}
      <PartImage x="210" y="210" width="30" height="30">
        <Image resource="miolo"/>
      </PartImage>
    </Group>
    <!-- Always On: folhas em contorno fino -->
    <Group name="folhas_ambient" x="0" y="0" width="450" height="450" alpha="0">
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
        "name": "Vagalume",
        "style": "Analógico divertido, noite de vaga-lumes",
        "description": ("Uma noite de verão no pulso: céu escuro com estrelinhas e um campo de capim embaixo. As "
                        "marcas das horas são 12 vaga-lumes acesos, e a cada 20 segundos eles piscam em onda, um "
                        "depois do outro, em volta do mostrador. Alguns vaga-lumes soltos no céu e no capim acendem "
                        "de vez em quando. Os ponteiros são duas folhas de capim cor de luar, com um vaga-lume pousado "
                        "na ponta do ponteiro dos minutos. A data fica numa plaquinha de madeira fincada no capim. "
                        "1 widget e 1 atalho de app em potes de vidro e 5 cores de luz (verão, âmbar, menta, gelo e "
                        "rosa), que mudam o brilho dos vaga-lumes e o tom do céu. No Always On ficam só as marcas em "
                        "pontinhos e as folhas em traço fino."),
        "categories": ["Divertidas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(ceu(), "ceu", reduz=False)
    save(capim(), "capim")
    save(placa(), "placa")
    save(potes(), "potes")
    save(brilho(), "brilho")
    save(brilho(ambient=True), "brilho_ambient")
    save(corpos(), "corpos")
    save(halo(), "halo")
    save(solto(), "solto")
    dims = {}
    for nome, comp, larg, vg in (("hora", 98, 18, False), ("minuto", 152, 11, True)):
        imgs, dim = ponteiro(comp, larg, vagalume=vg)
        for parte, im in imgs.items():
            save(im, f"{nome}_{parte}")
        amb, _ = ponteiro(comp, larg, ambient=True)
        save(amb["folha"], f"{nome}_ambient")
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
