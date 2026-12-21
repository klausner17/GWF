#!/usr/bin/env python3
"""Gera a face Ringue: relógio digital esportivo de boxe.

Um ringue de boxe visto de cima, iluminado no meio da arena escura: a lona na cor
escolhida, três cordas de cada lado presas nos quatro postes com protetores (um canto
vermelho, um azul e dois neutros) e um círculo pintado no centro da lona. No meio, a
hora em algarismos itálicos firmes cor de creme, a data em cima e, embaixo, uma fileira
de 12 luzinhas de cronômetro de round que acendem a cada 5 segundos. No canto de baixo
da lona ficam um widget e o atalho de app. Fora das cordas, no alto, o gongo toca a cada
20 segundos: balança rápido, com dois tracinhos de som, e para.
No Always On, fundo preto, só o contorno fino das cordas, a hora em traço fino e a data.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/ringue.py
"""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "ringue"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cordas/luzes, lona)
    ("cor_campeao", "Campeão", "Champion", "Campeón", "#ffe23b34", "#ff1d2b4e"),
    ("cor_ouro", "Ouro", "Gold", "Oro", "#ffe8b545", "#ff26262b"),
    ("cor_eletrico", "Elétrico", "Electric", "Eléctrico", "#ff45a4ff", "#ff2b2f37"),
    ("cor_verde", "Verde", "Green", "Verde", "#ff4fd17a", "#ff1c2b25"),
    ("cor_rosa", "Rosa", "Pink", "Rosa", "#ffff6aa6", "#ff2c1f33"),
]
NOME = ("Ringue", "Ring", "Ring")
COR_CONFIG = ("Cores do ringue", "Ring colors", "Colores del ring")

FONTE = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBoldItalic.otf"   # licença livre (OFL)
FONTE_FINA = "/usr/share/fonts/opentype/inter/InterDisplay-LightItalic.otf"
PASSO, CH, DOIS = 46, 72, 22     # largura do algarismo, altura, largura dos dois pontos
Y_HORA = 158
Y_DATA = 116
LONA = 150                       # meia largura da lona (até a borda do tablado)
POSTE = 136                      # meia distância entre os postes (centro)
CORDAS = (136, 129, 122)         # meia largura de cada corda (de cima para baixo)
GONGO = (225, 54)                # centro do gongo, fora das cordas no alto
GW, GH = 64, 50                  # caixa do gongo
Y_LUZES = 242
N_LUZES, PASSO_LUZ, R_LUZ = 12, 14, 3.6
CICLO, TOQUE = 20, 1.3           # segundos
ATRASO = 8.3                     # o gongo está tocando às 10:08:32 da prévia


def k(v):
    return int(round(v * S))


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def ruido(w, h, escala, semente):
    """Ruído suave (valor entre 0 e 1) por interpolação de uma grade aleatória."""
    rnd = np.random.default_rng(semente)
    g = rnd.random((h // escala + 2, w // escala + 2)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((w + escala * 2, h + escala * 2), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32)[:h, :w] / 255


# ---------------------------------------------------------------- arena, lona e cordas

def arena():
    """Fundo sem tinta: a arena escura em volta do ringue, com a luz do alto caindo no
    meio, plateia apagada (pontinhos) e a vinheta na borda."""
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    r = np.hypot(xx - C, yy - C)
    base = 10 + 16 * np.clip(1 - r / 260, 0, 1) ** 1.5
    rgb = np.stack([base * 0.9, base * 0.92, base * 1.05], -1)
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    # plateia: pontinhos apagados de rosto e flash, só fora da lona
    d = ImageDraw.Draw(im)
    rnd = random.Random(11)
    for _ in range(520):
        x, y = rnd.uniform(0, W), rnd.uniform(0, W)
        if max(abs(x - C), abs(y - C)) < LONA + 12:
            continue
        v = rnd.randint(22, 46)
        s = rnd.uniform(1.2, 2.6)
        d.ellipse((x - s, y - s, x + s, y + s), fill=(v + 6, v, v - 4, 255))
    for _ in range(14):
        x, y = rnd.uniform(0, W), rnd.uniform(0, W)
        if max(abs(x - C), abs(y - C)) < LONA + 16:
            continue
        d.ellipse((x - 1.4, y - 1.4, x + 1.4, y + 1.4), fill=(150, 150, 160, 255))
    # sombra do tablado no chão
    sombra = Image.new("L", (W, W), 0)
    ImageDraw.Draw(sombra).rectangle((C - LONA - 4, C - LONA + 2, C + LONA + 8, C + LONA + 12), fill=200)
    sombra = sombra.filter(ImageFilter.GaussianBlur(8))
    im.paste((0, 0, 0, 255), mask=sombra)
    vin = (np.clip((r - 170) / 55, 0, 1) ** 1.6 * 200).astype(np.uint8)
    im.paste((0, 0, 0, 255), mask=Image.fromarray(vin, "L"))
    return im.resize((k(W), k(W)), Image.BICUBIC)


def lona():
    """Camada sem tinta sobre a lona colorida: trama do tecido, luz no meio, cantos mais
    escuros, marcas de uso, o círculo pintado no centro, a sombra das cordas e a borda do
    tablado."""
    n = 2 * LONA
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    dx, dy = xx - LONA, yy - LONA
    r = np.hypot(dx, dy)
    # trama fina (linhas cruzadas) e manchas suaves
    trama = (np.sin(xx * 2.1) * np.sin(yy * 2.1)) * 0.5 + 0.5
    manchas = ruido(n, n, 24, 3)
    claro = np.clip(1 - r / 190, 0, 1) ** 1.4 * 70 + trama * 7 + manchas * 14
    escuro = np.clip((np.maximum(abs(dx), abs(dy)) - 90) / 60, 0, 1) ** 1.5 * 120 + (1 - manchas) * 20
    a = np.zeros((n, n, 4), np.uint8)
    # branco (luz) e preto (sombra) somados num só RGBA: luz onde claro > escuro
    luz = claro - escuro
    a[..., :3] = np.where(luz[..., None] > 0, 255, 0).astype(np.uint8)
    a[..., 3] = np.clip(np.abs(luz), 0, 255).astype(np.uint8)
    im = Image.fromarray(a, "RGBA")
    # círculo pintado no centro (mais claro, apagado) atrás da hora
    tinta = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    dt = ImageDraw.Draw(tinta)
    for rr, w in ((106, 3), (98, 1.4)):
        dt.ellipse((LONA - rr, LONA - rr, LONA + rr, LONA + rr), outline=(255, 255, 255, 26), width=int(round(w)))
    im.alpha_composite(tinta)
    # marcas de solado (riscos curtos e claros)
    d = ImageDraw.Draw(im)
    rnd = random.Random(5)
    for _ in range(40):
        x, y = rnd.uniform(30, n - 30), rnd.uniform(30, n - 30)
        a0 = rnd.uniform(0, math.pi)
        l = rnd.uniform(4, 12)
        d.line((x, y, x + l * math.cos(a0), y + l * math.sin(a0)), fill=(255, 255, 255, rnd.randint(8, 18)), width=2)
    # sombra das cordas na lona (deslocada para baixo e à direita)
    som = Image.new("L", (n, n), 0)
    ds = ImageDraw.Draw(som)
    for h in CORDAS:
        o = LONA - h
        ds.rectangle((o + 5, o + 7, n - o + 5, n - o + 7), outline=150, width=3)
    som = som.filter(ImageFilter.GaussianBlur(3))
    im.paste((0, 0, 0, 255), mask=som.point(lambda v: v * 0.6))
    # borda do tablado (faixa escura com uma linha clara)
    d.rectangle((0, 0, n - 1, n - 1), outline=(0, 0, 0, 150), width=5)
    d.rectangle((5, 5, n - 6, n - 6), outline=(255, 255, 255, 30), width=1)
    return im.resize((k(n), k(n)), Image.BICUBIC)


def corda_linhas(d, h, w, cor):
    o = C - h
    p = POSTE
    # cada lado vai de poste a poste (o canto fica coberto pelo protetor)
    d.line((k(C - p), k(o), k(C + p), k(o)), fill=cor, width=k(w))
    d.line((k(C - p), k(W - o), k(C + p), k(W - o)), fill=cor, width=k(w))
    d.line((k(o), k(C - p), k(o), k(C + p)), fill=cor, width=k(w))
    d.line((k(W - o), k(C - p), k(W - o), k(C + p)), fill=cor, width=k(w))


def cordas(parte):
    """'base': as três cordas em branco (tintColor nas cordas). 'volume': sem tinta, a
    sombra de baixo e o brilho de cima de cada corda, mais as fitas que amarram as
    cordas no meio de cada lado."""
    im, d = tela()
    for i, h in enumerate(CORDAS):
        w = 4.6 - i * 0.5
        if parte == "base":
            corda_linhas(d, h, w, (255, 255, 255, 255))
            continue
        # sombra (embaixo/à direita) e brilho (em cima/à esquerda): linhas finas desviadas
        o = C - h
        p = POSTE
        e = w / 2 - 0.6
        sh, hl = (0, 0, 0, 110), (255, 255, 255, 140)
        d.line((k(C - p), k(o + e), k(C + p), k(o + e)), fill=sh, width=k(1.2))
        d.line((k(C - p), k(W - o + e), k(C + p), k(W - o + e)), fill=sh, width=k(1.2))
        d.line((k(o + e), k(C - p), k(o + e), k(C + p)), fill=sh, width=k(1.2))
        d.line((k(W - o + e), k(C - p), k(W - o + e), k(C + p)), fill=sh, width=k(1.2))
        d.line((k(C - p), k(o - e), k(C + p), k(o - e)), fill=hl, width=k(1))
        d.line((k(C - p), k(W - o - e), k(C + p), k(W - o - e)), fill=hl, width=k(1))
        d.line((k(o - e), k(C - p), k(o - e), k(C + p)), fill=hl, width=k(1))
        d.line((k(W - o - e), k(C - p), k(W - o - e), k(C + p)), fill=hl, width=k(1))
    if parte == "volume":
        # fitas verticais no meio de cada lado, amarrando as três cordas
        a, b = C - CORDAS[0] - 3, C - CORDAS[-1] + 3
        for (x0, y0, x1, y1) in ((C - 3, a, C + 3, b), (C - 3, W - b, C + 3, W - a),
                                 (a, C - 3, b, C + 3), (W - b, C - 3, W - a, C + 3)):
            d.rectangle((k(x0), k(y0), k(x1), k(y1)), fill=(236, 232, 222, 255))
            d.rectangle((k(x0), k(y0), k(x1), k(y1)), outline=(0, 0, 0, 90), width=k(0.8))
    return im


def postes():
    """Os quatro postes com protetores redondos vistos de cima (sem tinta): canto
    vermelho em cima à esquerda, azul embaixo à direita e dois neutros brancos."""
    im, d = tela()
    cores = {(-1, -1): (200, 38, 40), (1, 1): (40, 84, 200), (1, -1): (226, 224, 216), (-1, 1): (226, 224, 216)}
    for (sx, sy), cor in cores.items():
        x, y = C + sx * POSTE, C + sy * POSTE
        sombra = Image.new("L", im.size, 0)
        ImageDraw.Draw(sombra).ellipse((k(x - 13 + 5), k(y - 13 + 7), k(x + 13 + 5), k(y + 13 + 7)), fill=170)
        im.paste((0, 0, 0, 255), mask=sombra.filter(ImageFilter.GaussianBlur(k(4))))
        d = ImageDraw.Draw(im)
        d.ellipse((k(x - 13), k(y - 13), k(x + 13), k(y + 13)), fill=cor + (255,))
        esc = tuple(int(c * 0.62) for c in cor)
        d.ellipse((k(x - 13), k(y - 13), k(x + 13), k(y + 13)), outline=esc + (255,), width=k(2))
        # brilho do estofado
        br = Image.new("L", im.size, 0)
        ImageDraw.Draw(br).ellipse((k(x - 9), k(y - 10), k(x + 2), k(y - 1)), fill=110)
        im.paste((255, 255, 255, 255), mask=br.filter(ImageFilter.GaussianBlur(k(2.5))))
        d = ImageDraw.Draw(im)
        d.ellipse((k(x - 3), k(y - 3), k(x + 3), k(y + 3)), fill=esc + (255,))
    return im


def luz_apagada():
    """As 12 luzinhas apagadas do cronômetro de round (sem tinta)."""
    im, d = tela()
    x0 = C - (N_LUZES - 1) * PASSO_LUZ / 2
    for i in range(N_LUZES):
        x = x0 + i * PASSO_LUZ
        r = R_LUZ + 1.2
        d.ellipse((k(x - r), k(Y_LUZES - r), k(x + r), k(Y_LUZES + r)), fill=(0, 0, 0, 150))
        d.ellipse((k(x - R_LUZ), k(Y_LUZES - R_LUZ), k(x + R_LUZ), k(Y_LUZES + R_LUZ)), fill=(255, 255, 255, 34))
    return im


def luz_acesa():
    """Uma luzinha acesa, branca (tintColor), com um halo suave."""
    n = 16
    im, d = tela(n, n)
    halo = Image.new("L", im.size, 0)
    ImageDraw.Draw(halo).ellipse((k(n / 2 - 5.5), k(n / 2 - 5.5), k(n / 2 + 5.5), k(n / 2 + 5.5)), fill=120)
    im.paste((255, 255, 255, 255), mask=halo.filter(ImageFilter.GaussianBlur(k(2))))
    d = ImageDraw.Draw(im)
    d.ellipse((k(n / 2 - R_LUZ), k(n / 2 - R_LUZ), k(n / 2 + R_LUZ), k(n / 2 + R_LUZ)), fill=(255, 255, 255, 255))
    return im


# ---------------------------------------------------------------- gongo

def gongo():
    """O gongo de mesa visto de lado: sino de latão em cima de uma base escura, com o
    martelinho (sem tinta). O pivô de balanço fica no topo do sino."""
    im, d = tela(GW, GH)
    cx = GW / 2
    # base de madeira
    d.rounded_rectangle((k(cx - 22), k(GH - 10), k(cx + 22), k(GH - 3)), radius=k(2), fill=(70, 46, 30, 255))
    d.line((k(cx - 20), k(GH - 9), k(cx + 20), k(GH - 9)), fill=(120, 84, 56, 255), width=k(1))
    # haste
    d.rectangle((k(cx - 1.6), k(GH - 16), k(cx + 1.6), k(GH - 10)), fill=(90, 90, 96, 255))
    # sino: domo de latão com degradê
    sino = Image.new("L", im.size, 0)
    ImageDraw.Draw(sino).pieslice((k(cx - 18), k(6), k(cx + 18), k(6 + 36)), 180, 360, fill=255)
    ImageDraw.Draw(sino).rectangle((k(cx - 18), k(23), k(cx + 18), k(GH - 16)), fill=255)
    grad = np.zeros((im.height, im.width, 4), np.uint8)
    xs = (np.arange(im.width) / S - (cx - 18)) / 36
    t = np.clip(xs, 0, 1)
    br = 0.55 + 0.45 * np.cos((t - 0.32) * math.pi * 1.3)
    grad[..., 0] = np.clip(214 * br + 20, 0, 255)
    grad[..., 1] = np.clip(164 * br + 10, 0, 255)
    grad[..., 2] = np.clip(70 * br, 0, 255)
    grad[..., 3] = 255
    im.paste(Image.fromarray(grad, "RGBA"), mask=sino)
    d = ImageDraw.Draw(im)
    d.rectangle((k(cx - 19), k(GH - 19), k(cx + 19), k(GH - 15.5)), fill=(150, 108, 40, 255))
    d.ellipse((k(cx - 3), k(3), k(cx + 3), k(9)), fill=(170, 130, 54, 255))
    # brilho
    d.line((k(cx - 10), k(14), k(cx - 13), k(26)), fill=(255, 240, 200, 170), width=k(2))
    return im


def som():
    """Dois tracinhos de som de cada lado do gongo (branco, tintColor)."""
    im, d = tela(GW + 56, GH)
    cx, cy = (GW + 56) / 2, 24
    for lado in (-1, 1):
        for j, rr in enumerate((30, 38)):
            a0 = 180 - 35 if lado < 0 else -35
            d.arc((k(cx - rr), k(cy - rr), k(cx + rr), k(cy + rr)), a0, a0 + 70, fill=(255, 255, 255, 255 - 70 * j), width=k(2.4))
    return im


# ---------------------------------------------------------------- algarismos e contorno

def mascara_digito(ch, w, fonte=FONTE):
    m = Image.new("L", (k(w), k(CH)), 0)
    dm = ImageDraw.Draw(m)
    if ch == ":":
        for y, dx in ((CH * 0.36, 2.2), (CH * 0.66, -0.8)):
            dm.ellipse((k(w / 2 + dx - 4.5), k(y - 4.5), k(w / 2 + dx + 4.5), k(y + 4.5)), fill=255)
    else:
        dm.text((k(w / 2), k(CH / 2 + 1)), ch, font=ImageFont.truetype(fonte, k(70)), fill=255, anchor="mm")
    return m


def digito(ch, fino=False):
    w = DOIS if ch == ":" else PASSO
    if fino:
        m = mascara_digito(ch, w, FONTE)
        borda = m.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 128 else 0)
        miolo = m.filter(ImageFilter.MinFilter(3)).point(lambda v: 255 if v > 128 else 0)
        borda.paste(0, mask=miolo)
        im = Image.new("RGBA", m.size, (0, 0, 0, 0))
        im.paste((206, 204, 198, 255), mask=borda)
        return im
    m = mascara_digito(ch, w)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    sombra = Image.new("L", m.size, 0)
    sombra.paste(m, (k(1.5), k(3)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(1.8)))
    im.paste((0, 0, 0, 255), mask=sombra.point(lambda v: v * 230 // 255))
    grad = Image.new("RGBA", m.size)
    dg = ImageDraw.Draw(grad)
    for y in range(m.height):
        t = y / m.height
        dg.line((0, y, m.width, y), fill=(int(255 - 8 * t), int(250 - 16 * t), int(238 - 28 * t), 255))
    corpo = Image.new("RGBA", m.size, (0, 0, 0, 0))
    corpo.paste(grad, mask=m)
    im.alpha_composite(corpo)
    return im


def contorno():
    """Always On: só a corda de cima de cada lado, em traço fino cinza, e os postes vazados."""
    im, d = tela()
    h = CORDAS[0]
    corda_linhas(d, h, 1.4, (110, 110, 110, 255))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = C + sx * POSTE, C + sy * POSTE
            d.ellipse((k(x - 9), k(y - 9), k(x + 9), k(y + 9)), fill=(0, 0, 0, 255), outline=(110, 110, 110, 255), width=k(1.4))
    return im


# ---------------------------------------------------------------- XML e módulo

def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    chars = "\n".join(f'      <Character name="{c}" resource="d_{n}" width="{DOIS if c == ":" else PASSO}" height="{CH}"/>'
                      for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")])
    chars_a = chars.replace('resource="d_', 'resource="f_')
    x0 = C - (N_LUZES - 1) * PASSO_LUZ / 2
    luzes = "\n".join(
        f'''      <PartImage x="{x0 + i * PASSO_LUZ - 8:.0f}" y="{Y_LUZES - 8}" width="16" height="16" tintColor="[CONFIGURATION.accent.0]">
        <Transform target="alpha" value="255 * clamp([SECOND] - {5 * i} + 1, 0, 1)"/>
        <Image resource="luz_acesa"/>
      </PartImage>''' for i in range(N_LUZES))
    t = f"(([SECOND_MILLISECOND] + {ATRASO}) % {CICLO})"
    balanco = f"13 * sin({t} * 26) * clamp(1 - {t} / {TOQUE}, 0, 1)"
    alfa_som = f"255 * clamp({t} * 12, 0, 1) * clamp(1 - {t} / {TOQUE - 0.2}, 0, 1)"
    gx, gy = GONGO[0] - GW / 2, GONGO[1] - GH / 2
    sx = GONGO[0] - (GW + 56) / 2
    n = 2 * LONA
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Ringue: digital esportivo, boxe. O gongo toca a cada 20 s e as luzinhas contam os segundos.
     Gerado por tools/ringue.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="ringue">
{chars}
    </BitmapFont>
    <BitmapFont name="fina">
{chars_a}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Arena, lona na cor escolhida, cordas, postes e o cronômetro de round -->
    <Group name="ringue" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="arena"/>
      </PartImage>
      <PartDraw x="{C - LONA:.0f}" y="{C - LONA:.0f}" width="{n}" height="{n}">
        <Rectangle x="0" y="0" width="{n}" height="{n}">
          <Fill color="[CONFIGURATION.accent.1]"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="{C - LONA:.0f}" y="{C - LONA:.0f}" width="{n}" height="{n}">
        <Image resource="lona"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="cordas"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="cordas_volume"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="postes"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="luzes"/>
      </PartImage>
      <!-- Uma luzinha acende a cada 5 segundos, como no cronômetro de round -->
{luzes}
      <!-- A cada 20 s (aos 12, 32 e 52 s) o gongo balança e solta dois tracinhos de som -->
      <PartImage x="{sx:.0f}" y="{gy:.0f}" width="{GW + 56}" height="{GH}" tintColor="[CONFIGURATION.accent.0]">
        <Transform target="alpha" value="{alfa_som}"/>
        <Image resource="som"/>
      </PartImage>
      <PartImage x="{gx:.0f}" y="{gy:.0f}" width="{GW}" height="{GH}" pivotX="0.5" pivotY="0.8">
        <Transform target="angle" value="{balanco}"/>
        <Image resource="gongo"/>
      </PartImage>
      <PartText x="100" y="{Y_DATA}" width="250" height="30">
        <Text align="CENTER" ellipsis="TRUE">
          <Font family="SYNC_TO_DEVICE" size="21" weight="BOLD" color="#ffc4c8cc">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: contorno fino das cordas e a data apagada -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="contorno"/>
      </PartImage>
      <PartText x="100" y="{Y_DATA}" width="250" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="21" weight="MEDIUM" color="#ff8f9396">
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
        <BitmapFont family="ringue" size="{CH}"/>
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
        "name": "Ringue",
        "style": "Digital esportivo, ringue de boxe",
        "description": ("Boxe no pulso: um ringue visto de cima, iluminado no meio da arena escura, com três "
                        "cordas de cada lado, quatro postes com protetores (canto vermelho, canto azul e dois "
                        "neutros) e um círculo pintado no centro da lona. No meio, a hora em algarismos "
                        "itálicos firmes cor de creme, a data em cima e uma fileira de 12 luzinhas de "
                        "cronômetro de round que acendem uma a cada 5 segundos. Fora das cordas, no alto, o "
                        "gongo toca a cada 20 segundos: balança rápido com dois tracinhos de som e para. "
                        "Widget e atalho de app no canto de baixo da lona. São 5 cores para as cordas, as "
                        "luzinhas e a lona: Campeão, Ouro, Elétrico, Verde e Rosa. No Always On ficam só o "
                        "contorno fino das cordas, a hora em traço fino e a data."),
        "categories": ["Esportivas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(arena(), "arena")
    save(lona(), "lona")
    save(cordas("base"), "cordas")
    save(cordas("volume"), "cordas_volume")
    save(postes(), "postes")
    save(luz_apagada(), "luzes")
    save(luz_acesa(), "luz_acesa")
    save(gongo(), "gongo")
    save(som(), "som")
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
