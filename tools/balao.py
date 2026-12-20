#!/usr/bin/env python3
"""Gera a face Balão: relógio digital divertido com um balão de ar quente.

No alto, um balão de ar quente de gomos listrados (os gomos coloridos mudam com a cor
escolhida, os outros são cor de creme), com o cesto de vime pendurado por cordinhas.
O céu de fim de tarde tem nuvens fofas, um balãozinho ao longe e morros escuros embaixo.
A hora fica no meio, em algarismos gordinhos cor de creme, com a data logo abaixo.
A cada 20 segundos o queimador acende (1,4 s): a chama brilha, o balão se ilumina por
dentro e sobe um pouquinho, depois desce devagar e fica parado.
Nos morros ficam um widget e o atalho de app.
No Always On, fundo preto, contorno fino do balão, a hora em traço fino e a data.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/balao.py
"""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "balao"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cor dos gomos, céu)
    ("cor_aurora", "Aurora", "Dawn", "Aurora", "#ffef5b47", "#ff1d2748"),
    ("cor_girassol", "Girassol", "Sunflower", "Girasol", "#fff4b63a", "#ff2a2242"),
    ("cor_menta", "Menta", "Mint", "Menta", "#ff4fd1a5", "#ff10293a"),
    ("cor_lavanda", "Lavanda", "Lavender", "Lavanda", "#ffb48bf0", "#ff231a3c"),
    ("cor_ceu", "Céu azul", "Blue sky", "Cielo azul", "#ff5fb4f5", "#ff1a1f36"),
]
NOME = ("Balão", "Balloon", "Globo")
COR_CONFIG = ("Cor do balão", "Balloon color", "Color del globo")

FONTE = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"   # licença livre (OFL)
PASSO, CH, DOIS = 46, 72, 22      # largura do algarismo, altura, largura dos dois pontos
Y_HORA = 212
Y_DATA = 288

# Balão: caixa e geometria (coordenadas dentro da caixa)
BW, BH = 120, 172
BX, BY = int(C - BW / 2), 32
EX, EY, ER = 60, 58, 55           # centro e raio da parte redonda do envelope
BOCA_Y, BOCA = 128, 14            # onde o envelope termina e meia largura da boca
GOMOS = 8                         # gomos visíveis
CESTO = (48, 150, 72, 168)        # x0, y0, x1, y1
CHAMA = (50, 116, 20, 32)         # x, y, largura, altura (na caixa do balão)
CICLO, QUEIMA, DESCE = 20, 1.4, 7.0   # segundos
ATRASO = 6                        # acende aos 14, 34 e 54 s (a prévia animada começa aos 32 s)


def k(v):
    return int(round(v * S))


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


# ---------------------------------------------------------------- céu

def nuvem(d, x, y, w, cor):
    """Nuvem fofa: algumas bolas sobrepostas com a base reta."""
    for dx, dy, r in ((-0.30, 0.10, 0.22), (-0.08, -0.12, 0.30), (0.20, -0.02, 0.25), (0.36, 0.14, 0.16)):
        cx, cy, rr = x + dx * w, y + dy * w, r * w
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=cor)
    d.rectangle((x - w, y + 0.12 * w, x + w, y + w), fill=(0, 0, 0, 0))


def ceu():
    """Camada sem tintColor por cima da cor do céu: escurece o alto, acende o horizonte,
    estrelinhas, nuvens, um balãozinho ao longe e os morros escuros."""
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    a = np.zeros((W, W), np.float32)
    ys = np.arange(W, dtype=np.float32)[:, None]
    # alto mais escuro
    a += np.clip((200 - ys) / 200, 0, 1) ** 1.4 * 0.55
    escuro = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    escuro.putalpha(Image.fromarray((np.broadcast_to(a, (W, W)) * 255).astype(np.uint8)))
    im.alpha_composite(escuro)
    # brilho quente no horizonte
    luz = Image.new("L", (W, W), 0)
    ImageDraw.Draw(luz).ellipse((C - 230, 270, C + 230, 420), fill=92)
    luz = luz.filter(ImageFilter.GaussianBlur(40))
    quente = Image.new("RGBA", (W, W), (255, 176, 120, 255))
    quente.putalpha(luz)
    im.alpha_composite(quente)
    d = ImageDraw.Draw(im)
    # estrelinhas só no alto, longe do balão
    rnd = random.Random(4)
    for _ in range(40):
        x, y = rnd.uniform(40, 410), rnd.uniform(30, 170)
        if 150 < x < 300 or (x - C) ** 2 + (y - C) ** 2 > 200 ** 2:
            continue
        s = rnd.choice((0.6, 0.8, 1.1))
        d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 246, 226, rnd.randint(50, 120)))
    # nuvens (em 3x para bordas suaves)
    for x, y, w, al in ((96, 150, 74, 110), (352, 104, 62, 92), (128, 90, 40, 64)):
        nv = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
        nuvem(ImageDraw.Draw(nv), k(x), k(y), k(w), (255, 240, 228, 255))
        nv = nv.resize((W, W), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
        nv.putalpha(nv.getchannel("A").point(lambda v, al=al: v * al // 255))
        im.alpha_composite(nv)
    # morros: dois planos escuros (deixam o tom do céu aparecer um pouco)
    mo = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    dm = ImageDraw.Draw(mo)

    def morro(base, picos, cor):
        pts = [(0, k(W))]
        for x in range(0, W + 1, 3):
            y = base + sum(h * math.exp(-((x - px) / lw) ** 2) for px, h, lw in picos)
            pts.append((k(x), k(y)))
        pts.append((k(W), k(W)))
        dm.polygon(pts, fill=cor)
    morro(334, [(70, -26, 70), (230, -12, 80), (380, -30, 60)], (8, 10, 20, 150))
    morro(356, [(150, -18, 90), (330, -10, 70)], (6, 8, 14, 225))
    # arvorezinhas no morro da frente
    for x in (44, 60, 392, 404):
        y = 356 - 18 * math.exp(-((x - 150) / 90) ** 2) - 10 * math.exp(-((x - 330) / 70) ** 2)
        dm.polygon([(k(x - 6), k(y + 2)), (k(x), k(y - 16)), (k(x + 6), k(y + 2))], fill=(6, 8, 14, 235))
    mo = mo.resize((W, W), Image.LANCZOS)
    im.alpha_composite(mo)
    # vinheta
    vin = Image.new("L", (W, W), 0)
    dv = ImageDraw.Draw(vin)
    for i in range(80):
        r = 225 - i
        dv.ellipse((C - r, C - r, C + r, C + r), outline=int(140 * (1 - i / 80) ** 2.2), width=2)
    vin = vin.filter(ImageFilter.GaussianBlur(6))
    preto = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    preto.putalpha(vin)
    im.alpha_composite(preto)
    return im.resize((k(W), k(W)), Image.BICUBIC)


def balaozinho(branco=True):
    """Balão pequeno ao longe (tintColor), 18 x 26."""
    im, d = tela(18, 26)
    d.ellipse((k(1), k(1), k(17), k(17)), fill=(255, 255, 255, 255))
    d.polygon([(k(2.2), k(12)), (k(15.8), k(12)), (k(11), k(19.5)), (k(7), k(19.5))], fill=(255, 255, 255, 255))
    d.line((k(7.5), k(19.5), k(8), k(22)), fill=(255, 255, 255, 200), width=k(0.7))
    d.line((k(10.5), k(19.5), k(10), k(22)), fill=(255, 255, 255, 200), width=k(0.7))
    d.rectangle((k(7.4), k(22), k(10.6), k(25)), fill=(255, 255, 255, 255))
    return im


# ---------------------------------------------------------------- balão

def meia_largura(y):
    """Meia largura do envelope na altura y (coordenadas da caixa)."""
    if y <= EY:
        dy = y - EY
        return math.sqrt(max(ER * ER - dy * dy, 0))
    t = min((y - EY) / (BOCA_Y - EY), 1)
    return BOCA + (ER - BOCA) * math.cos(t * math.pi / 2) ** 1.25


def campos():
    """Mapas em 3x: máscara do envelope, u (−1 a 1 de lado a lado) e índice do gomo."""
    h, w = k(BH), k(BW)
    ys = (np.arange(h) + 0.5) / S
    xs = (np.arange(w) + 0.5) / S
    hw = np.array([meia_largura(y) if EY - ER <= y <= BOCA_Y else 0 for y in ys])[:, None]
    dx = xs[None, :] - EX
    with np.errstate(divide="ignore", invalid="ignore"):
        u = np.where(hw > 0, dx / np.maximum(hw, 1e-6), 9)
    dentro = np.abs(u) <= 1
    th = np.arcsin(np.clip(u, -1, 1))                   # longitude do gomo
    pos = (th + math.pi / 2) / (math.pi / GOMOS)
    gomo = np.floor(pos).astype(int)
    frac = pos - gomo
    return dentro, u, gomo, frac, ys[:, None]


def mascara(arr):
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))


def envelope_base():
    """Envelope cor de creme, saia, cordas, queimador e cesto (sem tintColor)."""
    dentro, u, gomo, frac, ys = campos()
    im = Image.new("RGBA", (k(BW), k(BH)), (0, 0, 0, 0))
    m = mascara(dentro.astype(np.float32)).filter(ImageFilter.GaussianBlur(0.8))
    im.paste((250, 241, 224, 255), mask=m)
    d = ImageDraw.Draw(im)
    # saia da boca
    d.polygon([(k(EX - BOCA - 0.5), k(BOCA_Y - 1)), (k(EX + BOCA + 0.5), k(BOCA_Y - 1)),
               (k(EX + BOCA - 2), k(BOCA_Y + 7)), (k(EX - BOCA + 2), k(BOCA_Y + 7))], fill=(112, 70, 48, 255))
    # cordas
    x0, y0, x1, y1 = CESTO
    for xa, xb in ((EX - BOCA + 2.5, x0 + 1.5), (EX - 4, x0 + 8), (EX + 4, x1 - 8), (EX + BOCA - 2.5, x1 - 1.5)):
        d.line((k(xa), k(BOCA_Y + 7), k(xb), k(y0)), fill=(70, 50, 40, 255), width=k(1.0))
    # queimador
    d.rectangle((k(EX - 5), k(y0 - 8), k(EX + 5), k(y0 - 4)), fill=(140, 140, 150, 255))
    d.rectangle((k(EX - 1.5), k(y0 - 4), k(EX + 1.5), k(y0)), fill=(90, 90, 100, 255))
    # cesto de vime
    d.rounded_rectangle((k(x0), k(y0), k(x1), k(y1)), radius=k(3), fill=(150, 98, 52, 255))
    d.rounded_rectangle((k(x0 - 1.5), k(y0 - 1), k(x1 + 1.5), k(y0 + 3.5)), radius=k(1.5), fill=(110, 68, 36, 255))
    for yy in range(y0 + 6, y1, 4):
        d.line((k(x0 + 1), k(yy), k(x1 - 1), k(yy)), fill=(118, 74, 38, 255), width=k(0.8))
    for xx in range(x0 + 4, x1, 5):
        d.line((k(xx), k(y0 + 4), k(xx), k(y1 - 1)), fill=(178, 124, 72, 200), width=k(0.7))
    d.rectangle((k(x1 - 6), k(y0 + 4), k(x1 - 1), k(y1 - 1)), fill=(0, 0, 0, 60))
    return im


def gomos():
    """Gomos alternados em branco (tintColor accent.0)."""
    dentro, u, gomo, frac, ys = campos()
    sel = dentro & (gomo % 2 == 1)
    im = Image.new("RGBA", (k(BW), k(BH)), (0, 0, 0, 0))
    im.paste((255, 255, 255, 255), mask=mascara(sel.astype(np.float32)).filter(ImageFilter.GaussianBlur(0.8)))
    return im


def sombra_envelope():
    """Volume do envelope (sem tintColor): sombra à direita e embaixo, brilho no alto
    à esquerda, costuras entre os gomos e faixas de carga."""
    dentro, u, gomo, frac, ys = campos()
    din = dentro.astype(np.float32)
    # sombra
    s = np.clip(0.5 + 0.55 * u, 0, 1) ** 1.7 * 0.62
    s = s + np.clip((ys - 95) / 40, 0, 1) * 0.28
    s = np.clip(s, 0, 0.78) * din
    som = Image.new("RGBA", (k(BW), k(BH)), (34, 10, 24, 255))
    som.putalpha(mascara(s))
    im = Image.new("RGBA", (k(BW), k(BH)), (0, 0, 0, 0))
    im.alpha_composite(som)
    # brilho
    b = np.exp(-(((u + 0.45) / 0.22) ** 2) - (((ys - 34) / 22) ** 2)) * 0.55 * din
    bri = Image.new("RGBA", (k(BW), k(BH)), (255, 255, 255, 255))
    bri.putalpha(mascara(b))
    im.alpha_composite(bri)
    # costuras
    c = (np.minimum(frac, 1 - frac) < 0.05) * din * 0.30
    cos_ = Image.new("RGBA", (k(BW), k(BH)), (40, 20, 20, 255))
    cos_.putalpha(mascara(c.astype(np.float32)).filter(ImageFilter.GaussianBlur(0.6)))
    im.alpha_composite(cos_)
    d = ImageDraw.Draw(im)
    for yy in (EY + 30, BOCA_Y - 6):
        hw = meia_largura(yy)
        d.line((k(EX - hw + 1), k(yy), k(EX + hw - 1), k(yy)), fill=(40, 20, 20, 70), width=k(1.0))
    return im


def brilho_dentro():
    """Luz quente do queimador acendendo o envelope por dentro (sem tintColor)."""
    dentro, u, gomo, frac, ys = campos()
    g = np.exp(-((u / 0.8) ** 2) - (((ys - BOCA_Y) / 38) ** 2)) * dentro
    im = Image.new("RGBA", (k(BW), k(BH)), (255, 190, 90, 255))
    im.putalpha(mascara(g * 0.75))
    return im


def chama():
    x, y, w, h = CHAMA
    im, d = tela(w, h)
    glow = Image.new("L", im.size, 0)
    ImageDraw.Draw(glow).ellipse((k(2), k(6), k(w - 2), k(h - 1)), fill=200)
    glow = glow.filter(ImageFilter.GaussianBlur(k(3)))
    im.paste((255, 150, 40, 255), mask=glow)
    d = ImageDraw.Draw(im)

    d.ellipse((k(w / 2 - 6), k(h - 16), k(w / 2 + 6), k(h - 3)), fill=(255, 140, 30, 255))
    d.polygon([(k(w / 2 - 6), k(h - 9)), (k(w / 2), k(3)), (k(w / 2 + 6), k(h - 9))], fill=(255, 140, 30, 255))
    d.ellipse((k(w / 2 - 3.6), k(h - 12), k(w / 2 + 3.6), k(h - 4)), fill=(255, 232, 120, 255))
    d.polygon([(k(w / 2 - 3.6), k(h - 8)), (k(w / 2), k(10)), (k(w / 2 + 3.6), k(h - 8))], fill=(255, 232, 120, 255))
    return im


def contorno():
    """Contorno fino do balão para o Always On."""
    dentro, u, gomo, frac, ys = campos()
    m = mascara(dentro.astype(np.float32))
    borda = m.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 128 else 0)
    miolo = m.filter(ImageFilter.MinFilter(3)).point(lambda v: 255 if v > 128 else 0)
    borda.paste(0, mask=miolo)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    cor = (132, 126, 118, 255)
    im.paste(cor, mask=borda)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = CESTO
    for xa, xb in ((EX - BOCA + 1, x0 + 1.5), (EX + BOCA - 1, x1 - 1.5)):
        d.line((k(xa), k(BOCA_Y), k(xb), k(y0)), fill=cor, width=k(0.8))
    d.rounded_rectangle((k(x0), k(y0), k(x1), k(y1)), radius=k(3), outline=cor, width=k(1))
    return im


# ---------------------------------------------------------------- algarismos

def mascara_digito(ch, w):
    m = Image.new("L", (k(w), k(CH)), 0)
    dm = ImageDraw.Draw(m)
    if ch == ":":
        for y in (CH * 0.37, CH * 0.66):
            dm.ellipse((k(w / 2 - 5), k(y - 5), k(w / 2 + 5), k(y + 5)), fill=255)
        return m
    dm.text((k(w / 2), k(CH / 2 + 1)), ch, font=ImageFont.truetype(FONTE, k(60)), fill=255, anchor="mm")
    # cantos arredondados: engorda e suaviza (algarismos "fofinhos")
    return m.filter(ImageFilter.GaussianBlur(k(1.2))).point(lambda v: 255 if v > 70 else 0) \
            .filter(ImageFilter.GaussianBlur(k(0.35)))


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
    sombra = Image.new("L", m.size, 0)
    sombra.paste(m, (k(1.5), k(3)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(1.6)))
    im.paste((0, 0, 0, 255), mask=sombra.point(lambda v: v * 200 // 255))
    grad = Image.new("RGBA", m.size)
    dg = ImageDraw.Draw(grad)
    for y in range(m.height):
        t = y / m.height
        dg.line((0, y, m.width, y), fill=(int(255 - 4 * t), int(249 - 16 * t), int(236 - 34 * t), 255))
    corpo = Image.new("RGBA", m.size, (0, 0, 0, 0))
    corpo.paste(grad, mask=m)
    im.alpha_composite(corpo)
    return im


# ---------------------------------------------------------------- XML e módulo

def tempo():
    return f"(([SECOND_MILLISECOND] + {ATRASO}) % {CICLO})"


def subida():
    """0 parado; sobe enquanto o queimador está aceso e desce devagar depois."""
    t = tempo()
    up = f"clamp({t} / {QUEIMA}, 0, 1)"
    dn = f"clamp(({t} - {QUEIMA}) / {DESCE}, 0, 1)"
    return f"({up} * (1 - {dn} * {dn} * (3 - 2 * {dn})))"


def aceso():
    """1 enquanto o queimador está aceso, com um tremor leve; 0 no resto do ciclo."""
    t = tempo()
    return f"(clamp(({QUEIMA} - {t}) * 1000, 0, 1) * (0.8 + 0.2 * sin({t} * 37)))"


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    chars = "\n".join(f'      <Character name="{c}" resource="d_{n}" width="{DOIS if c == ":" else PASSO}" height="{CH}"/>'
                      for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")])
    chars_a = chars.replace('resource="d_', 'resource="f_')
    sobe, luz = subida(), aceso()
    cx, cy, cw, chh = CHAMA

    def parte(res, x, y, w, h, extra="", tint=""):
        t = f' tintColor="{tint}"' if tint else ""
        return f'''      <PartImage x="{x}" y="{y}" width="{w}" height="{h}"{t}{extra}>
        <Transform target="y" value="{y} - 8 * {sobe}"/>
        <Image resource="{res}"/>
      </PartImage>'''
    balao = "\n".join([
        parte("envelope", BX, BY, BW, BH),
        parte("gomos", BX, BY, BW, BH, tint="[CONFIGURATION.accent.0]"),
        parte("volume", BX, BY, BW, BH),
    ])
    brilho = f'''      <PartImage x="{BX}" y="{BY}" width="{BW}" height="{BH}" alpha="0">
        <Transform target="y" value="{BY} - 8 * {sobe}"/>
        <Transform target="alpha" value="255 * {luz}"/>
        <Image resource="brilho"/>
      </PartImage>
      <PartImage x="{BX + cx}" y="{BY + cy}" width="{cw}" height="{chh}" alpha="0">
        <Transform target="y" value="{BY + cy} - 8 * {sobe}"/>
        <Transform target="alpha" value="255 * {luz}"/>
        <Image resource="chama"/>
      </PartImage>'''
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Balão: digital divertido, balão de ar quente que acende o queimador a cada 20 s.
     Gerado por tools/balao.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="balao">
{chars}
    </BitmapFont>
    <BitmapFont name="fina">
{chars_a}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Céu na cor escolhida, nuvens, morros e o balão -->
    <Group name="ceu" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Rectangle x="0" y="0" width="450" height="450">
          <Fill color="[CONFIGURATION.accent.1]"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ceu"/>
      </PartImage>
      <PartImage x="356" y="150" width="18" height="26" tintColor="[CONFIGURATION.accent.0]" alpha="150">
        <Image resource="balaozinho"/>
      </PartImage>
      <!-- A cada 20 s (1,4 s): o queimador acende, o balão brilha por dentro e sobe um pouco -->
{balao}
{brilho}
      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="BOLD" color="#ffe8dccb">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: contorno do balão e a data apagada -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="{BX}" y="{BY}" width="{BW}" height="{BH}">
        <Image resource="contorno"/>
      </PartImage>
      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="MEDIUM" color="#ff9a9286">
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
        <BitmapFont family="balao" size="{CH}"/>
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
        "name": "Balão",
        "style": "Digital divertido, balão de ar quente",
        "description": ("Um passeio de balão no pulso: no alto, um balão de ar quente de gomos listrados com o "
                        "cesto de vime pendurado, num céu de fim de tarde com nuvens fofas, estrelinhas, um "
                        "balãozinho ao longe e morros escuros embaixo. A hora fica no meio, em algarismos "
                        "gordinhos cor de creme, com a data logo abaixo. A cada 20 segundos o queimador acende: "
                        "a chama brilha, o balão se ilumina por dentro e sobe um pouquinho, depois desce devagar "
                        "e fica parado. Nos morros ficam um widget e o atalho de app. São 5 cores (gomos e céu): "
                        "Aurora, Girassol, Menta, Lavanda e Céu azul. No Always On ficam só o contorno fino do "
                        "balão, a hora em traço fino e a data."),
        "categories": ["Divertidas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(ceu(), "ceu")
    save(balaozinho(), "balaozinho")
    save(envelope_base(), "envelope")
    save(gomos(), "gomos")
    save(sombra_envelope(), "volume")
    save(brilho_dentro(), "brilho")
    save(chama(), "chama")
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
