#!/usr/bin/env python3
"""Gera a face Guindaste: um canteiro de obras que monta a hora a cada minuto.

Ao entardecer, num canteiro com a cidade ao fundo, a hora está assentada numa laje de
concreto em blocos grandes e claros. Um guindaste de torre (pintado com a cor escolhida)
cuida do último algarismo: alguns segundos antes de virar o minuto, o carrinho corre pela
lança, o gancho desce, pega o algarismo velho e o leva embora; na virada, volta trazendo
o algarismo novo, desce devagar, encaixa na laje, solta e recolhe o gancho. No resto do
minuto o guindaste descansa, só com a luz vermelha do topo piscando de vez em quando.
Embaixo, no tapume da obra, 1 widget e 1 atalho de app; em cima, a data.

Always On: fundo preto, o guindaste só em traço fino cinza, a hora em contorno e a data.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo.
Depois dele, rode tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/guindaste.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "guindaste"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3
W = 450
C = W / 2
FONTE = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"   # licença livre (OFL)
FONTE_FINA = "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf"

CORES = [  # (chave, pt, en, es, tinta do guindaste)
    ("cor_amarelo", "Amarelo obra", "Site yellow", "Amarillo obra", "#ffffc21a"),
    ("cor_laranja", "Laranja", "Orange", "Naranja", "#ffff8a1f"),
    ("cor_vermelho", "Vermelho", "Red", "Rojo", "#ffef4a36"),
    ("cor_azul", "Azul", "Blue", "Azul", "#ff3f95e6"),
    ("cor_verde", "Verde", "Green", "Verde", "#ff4fc46e"),
]
NOME = ("Guindaste", "Crane", "Grúa")
COR_CONFIG = ("Cor do guindaste", "Crane color", "Color de la grúa")

# Hora
CH = 64
PASSO = 50
DOIS = 22
X0 = int(C - (4 * PASSO + DOIS) / 2)      # 114
XH = X0                                    # caixa das horas (2 algarismos)
XM1 = X0 + 2 * PASSO + DOIS                # dezena dos minutos
XM2 = XM1 + PASSO                          # unidade dos minutos (a que o guindaste troca)
Y_HORA = 262
Y_LAJE = Y_HORA + CH                       # 326

# Guindaste
MASTRO = (350, 368)        # x do mastro
Y_LANCA = 100              # banzo de cima da lança
Y_BANZO = 116              # banzo de baixo (por onde o carrinho anda)
X_PONTA = 78               # ponta da lança
X_CONTRA = 396             # ponta da contralança
Y_TOPO = 74                # topo da torre (luz vermelha)
Y_CARRO = Y_BANZO + 8      # onde o cabo começa (embaixo do carrinho)
GANCHO = 34                # altura do moitão + gancho + lingas
PARQUE = XH + PASSO / 2 - 18   # onde o carrinho descansa (x do centro do algarismo levado)
ALVO = XM2 + PASSO / 2         # centro da unidade dos minutos
L_CIMA = 20                # cabo recolhido
L_BAIXO = Y_HORA - Y_CARRO - GANCHO   # cabo com o algarismo na laje (104)

Y_DATA = 40


def k(v):
    return int(round(v * S))


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((max(1, img.width // S), max(1, img.height // S)), Image.LANCZOS).save(p)


def tela():
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


# ---------------------------------------------------------------- imagens

def fundo():
    """Céu de entardecer, cidade escura ao fundo, laje, chão e tapume (sem cor de destaque)."""
    n = k(W)
    y = np.linspace(0, 1, n)[:, None] * np.ones((1, n))
    x = np.ones((n, 1)) * np.linspace(0, 1, n)[None, :]
    topo = np.array([10, 16, 34.0])
    meio = np.array([38, 34, 66.0])
    baixo = np.array([120, 66, 58.0])
    t1 = np.clip(y / 0.5, 0, 1)[..., None]
    t2 = np.clip((y - 0.5) / 0.25, 0, 1)[..., None]
    ceu = topo * (1 - t1) + meio * t1
    ceu = ceu * (1 - t2) + baixo * t2
    # brilho do sol já posto, à esquerda
    g = np.exp(-(((x - 0.3) / 0.35) ** 2 + ((y - 0.74) / 0.12) ** 2))[..., None]
    ceu = ceu + g * np.array([60, 28, 10.0])
    rng = np.random.default_rng(7)
    ceu = ceu + rng.normal(0, 1.2, ceu.shape)
    im = Image.fromarray(np.clip(ceu, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(im)
    # estrelas no alto
    for _ in range(40):
        sx, sy = rng.uniform(60, 390), rng.uniform(60, 170)
        if math.hypot(sx - C, sy - C) > 200:
            continue
        r = rng.uniform(0.5, 1.1)
        a = int(rng.uniform(60, 160))
        d.ellipse((k(sx - r), k(sy - r), k(sx + r), k(sy + r)), fill=(230, 230, 255, a))
    # cidade ao longe: prédios escuros com algumas janelas acesas
    x = 20
    while x < 430:
        w = rng.uniform(16, 34)
        h = rng.uniform(26, 92)
        top = Y_LAJE - h
        d.rectangle((k(x), k(top), k(x + w), k(Y_LAJE)), fill=(20, 20, 34, 255))
        for wy in np.arange(top + 6, Y_LAJE - 6, 7):
            for wx in np.arange(x + 4, x + w - 4, 6):
                if rng.random() < 0.13:
                    d.rectangle((k(wx), k(wy), k(wx + 2.2), k(wy + 3)), fill=(150, 112, 66, 255))
        x += w + rng.uniform(0, 4)
    # véu escuro atrás da hora (a hora clara se destaca)
    veu = Image.new("L", im.size, 0)
    ImageDraw.Draw(veu).rounded_rectangle((k(X0 - 14), k(Y_HORA - 16), k(XM2 + PASSO + 14), k(Y_LAJE)),
                                          radius=k(18), fill=120)
    veu = veu.filter(ImageFilter.GaussianBlur(k(12)))
    im = Image.composite(Image.new("RGBA", im.size, (12, 12, 22, 255)), im, veu)
    d = ImageDraw.Draw(im)
    # chão
    d.rectangle((0, k(Y_LAJE), k(W), k(W)), fill=(22, 21, 24, 255))
    # laje de concreto com faixa de sinalização na borda
    d.rectangle((k(X0 - 20), k(Y_LAJE), k(MASTRO[1] + 10), k(Y_LAJE + 10)), fill=(92, 90, 88, 255))
    d.rectangle((k(X0 - 20), k(Y_LAJE), k(MASTRO[1] + 10), k(Y_LAJE + 1.6)), fill=(140, 138, 134, 255))
    for i in range(int((MASTRO[1] + 30 - X0) / 10) + 1):
        xs = X0 - 20 + i * 10
        d.polygon([(k(xs), k(Y_LAJE + 10)), (k(xs + 5), k(Y_LAJE + 10)), (k(xs + 9), k(Y_LAJE + 6)),
                   (k(xs + 4), k(Y_LAJE + 6))], fill=(50, 48, 46, 255))
    # tapume embaixo (onde ficam os widgets)
    d.rounded_rectangle((k(104), k(Y_LAJE + 14), k(346), k(Y_LAJE + 74)), radius=k(6), fill=(30, 30, 36, 255))
    for xs in range(112, 346, 18):
        d.line((k(xs), k(Y_LAJE + 16), k(xs), k(Y_LAJE + 72)), fill=(36, 36, 43, 255), width=k(1))
    # pilha de algarismos/blocos esperando, à esquerda, no chão
    for bx, by, bw, bh in [(58, Y_LAJE - 14, 26, 14), (64, Y_LAJE - 26, 18, 12), (86, Y_LAJE - 9, 14, 9)]:
        d.rectangle((k(bx), k(by), k(bx + bw), k(by + bh)), fill=(70, 68, 66, 255), outline=(40, 40, 42, 255),
                    width=k(1))
    # base do mastro (sapata)
    d.rectangle((k(MASTRO[0] - 8), k(Y_LAJE - 6), k(MASTRO[1] + 8), k(Y_LAJE)), fill=(70, 70, 74, 255))
    return im.convert("RGB")


def trelica(d, x0, y0, x1, y1, passo, cor, larg, vertical=False):
    """Trelica: dois banzos e diagonais em zigue-zague."""
    if vertical:
        d.line((k(x0), k(y0), k(x0), k(y1)), fill=cor, width=k(larg * 1.4))
        d.line((k(x1), k(y0), k(x1), k(y1)), fill=cor, width=k(larg * 1.4))
        y, lado = y0, 0
        while y < y1 - 0.1:
            y2 = min(y + passo, y1)
            xa, xb = (x0, x1) if lado == 0 else (x1, x0)
            d.line((k(xa), k(y), k(xb), k(y2)), fill=cor, width=k(larg))
            d.line((k(x0), k(y), k(x1), k(y)), fill=cor, width=k(larg * 0.8))
            y, lado = y2, 1 - lado
    else:
        d.line((k(x0), k(y0), k(x1), k(y0)), fill=cor, width=k(larg * 1.4))
        d.line((k(x0), k(y1), k(x1), k(y1)), fill=cor, width=k(larg * 1.4))
        x, lado = x0, 0
        while x < x1 - 0.1:
            x2 = min(x + passo, x1)
            ya, yb = (y0, y1) if lado == 0 else (y1, y0)
            d.line((k(x), k(ya), k(x2), k(yb)), fill=cor, width=k(larg))
            x, lado = x2, 1 - lado


def guindaste(fino=False):
    """O guindaste (mastro, lança, contralança, torre) em branco/cinza para o tintColor.
    fino=True: só os contornos principais, para o Always On."""
    im, d = tela()
    cor = (255, 255, 255, 255) if not fino else (255, 255, 255, 255)
    larg = 1.3 if not fino else 1.0
    trelica(d, MASTRO[0], Y_LANCA, MASTRO[1], Y_LAJE - 6, 18, cor, larg, vertical=True)
    trelica(d, X_PONTA, Y_LANCA, MASTRO[0], Y_BANZO, 16, cor, larg)
    trelica(d, MASTRO[1], Y_LANCA, X_CONTRA, Y_LANCA + 10, 14, cor, larg)
    # torre (topo) em A
    xm = (MASTRO[0] + MASTRO[1]) / 2
    d.line((k(MASTRO[0]), k(Y_LANCA), k(xm), k(Y_TOPO)), fill=cor, width=k(larg * 1.4))
    d.line((k(MASTRO[1]), k(Y_LANCA), k(xm), k(Y_TOPO)), fill=cor, width=k(larg * 1.4))
    d.line((k(MASTRO[0] + 4), k(Y_LANCA - 12), k(MASTRO[1] - 4), k(Y_LANCA - 12)), fill=cor, width=k(larg))
    if fino:
        return im
    # sombra nos banzos de baixo (volume)
    sombra = (150, 150, 150, 255)
    d.line((k(X_PONTA), k(Y_BANZO + 1.2), k(MASTRO[0]), k(Y_BANZO + 1.2)), fill=sombra, width=k(1))
    # cabine do operador
    d.rectangle((k(MASTRO[0] - 17), k(Y_BANZO), k(MASTRO[0]), k(Y_BANZO + 15)), fill=(215, 215, 215, 255))
    return im


def guindaste_detalhes():
    """Partes que não mudam de cor: tirantes, contrapeso, vidro da cabine."""
    im, d = tela()
    xm = (MASTRO[0] + MASTRO[1]) / 2
    cabo = (24, 24, 30, 255)
    d.line((k(xm), k(Y_TOPO), k(170), k(Y_LANCA)), fill=cabo, width=k(1.1))
    d.line((k(xm), k(Y_TOPO), k(X_CONTRA - 4), k(Y_LANCA)), fill=cabo, width=k(1.1))
    # contrapeso (blocos de concreto)
    for i in range(3):
        x = X_CONTRA - 22 + i * 7
        d.rectangle((k(x), k(Y_LANCA + 10), k(x + 6.4), k(Y_LANCA + 30)), fill=(118, 116, 112, 255),
                    outline=(60, 60, 62, 255), width=k(0.8))
    # vidro da cabine
    d.rectangle((k(MASTRO[0] - 15), k(Y_BANZO + 3), k(MASTRO[0] - 3), k(Y_BANZO + 10)), fill=(255, 196, 120, 255))
    # base da luz do topo
    d.ellipse((k(xm - 2), k(Y_TOPO - 3), k(xm + 2), k(Y_TOPO + 1)), fill=(60, 20, 20, 255))
    return im


def luz():
    t = 16
    im = Image.new("RGBA", (k(t), k(t)), (0, 0, 0, 0))
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).ellipse((k(4), k(4), k(12), k(12)), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(k(2)))
    im.paste((255, 60, 50, 255), mask=m)
    ImageDraw.Draw(im).ellipse((k(6.4), k(6.4), k(9.6), k(9.6)), fill=(255, 200, 190, 255))
    return im


def carrinho():
    """O carrinho que corre embaixo da lança (cinza escuro, com rodinhas)."""
    w, h = 24, 9
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((k(1), k(2), k(w - 1), k(h - 1)), fill=(58, 58, 64, 255), outline=(20, 20, 24, 255), width=k(0.8))
    for cx in (5, w - 5):
        d.ellipse((k(cx - 2.2), k(0), k(cx + 2.2), k(4.4)), fill=(30, 30, 34, 255))
    return im


def cabo():
    im = Image.new("RGBA", (k(4), k(40)), (0, 0, 0, 0))
    ImageDraw.Draw(im).rectangle((k(1.3), 0, k(2.7), k(40)), fill=(165, 165, 175, 255))
    return im


def gancho():
    """Moitão listrado, gancho e as duas lingas que seguram o algarismo (sem cor de destaque)."""
    w, h = PASSO, GANCHO
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    d.rounded_rectangle((k(cx - 8), 0, k(cx + 8), k(12)), radius=k(2), fill=(240, 186, 30, 255),
                        outline=(30, 30, 30, 255), width=k(1))
    for i in range(3):
        x = cx - 8 + i * 6
        d.polygon([(k(x), k(12)), (k(x + 3), k(12)), (k(x + 7), 0), (k(x + 4), 0)], fill=(30, 30, 30, 255))
    d.arc((k(cx - 5), k(11), k(cx + 5), k(21)), 0, 270, fill=(200, 200, 205, 255), width=k(2))
    d.line((k(cx), k(19), k(8), k(h)), fill=(205, 205, 210, 255), width=k(1.2))
    d.line((k(cx), k(19), k(w - 8), k(h)), fill=(205, 205, 210, 255), width=k(1.2))
    return im


def mascara_digito(ch, w, fonte):
    m = Image.new("L", (k(w), k(CH)), 0)
    dm = ImageDraw.Draw(m)
    if ch == ":":
        for y in (CH * 0.34, CH * 0.68):
            dm.rectangle((k(w / 2 - 5), k(y - 5), k(w / 2 + 5), k(y + 5)), fill=255)
    else:
        dm.text((k(w / 2), k(CH / 2 + 2)), ch, font=ImageFont.truetype(fonte, k(70)), fill=255, anchor="mm")
    return m


def digito(ch, fino=False):
    """Algarismo de concreto claro: luz de cima, borda escura e marcas de forma."""
    w = DOIS if ch == ":" else PASSO
    m = mascara_digito(ch, w, FONTE_FINA if fino else FONTE)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if fino:
        borda = m.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 128 else 0)
        miolo = m.filter(ImageFilter.MinFilter(3)).point(lambda v: 255 if v > 128 else 0)
        borda.paste(0, mask=miolo)
        im.paste((206, 206, 210, 255), mask=borda)
        return im
    hh, ww = m.size[1], m.size[0]
    yy = np.linspace(0, 1, hh)[:, None] * np.ones((1, ww))
    base = 246 - 34 * yy
    rng = np.random.default_rng(len(ch) + ord(ch))
    base = base + rng.normal(0, 3.5, base.shape)
    # marcas horizontais da forma de madeira
    base = base - 7 * ((np.arange(hh)[:, None] // k(9)) % 2) * np.ones((1, ww))
    rgb = np.dstack([base, base - 2, base - 7]).clip(0, 255).astype(np.uint8)
    pinta = Image.fromarray(rgb, "RGB")
    contorno = m.filter(ImageFilter.MaxFilter(k(2.2) // 2 * 2 + 1))
    im.paste((26, 26, 32, 255), mask=contorno)
    im.paste(pinta, mask=m)
    return im


def fino_guindaste():
    return guindaste(fino=True)


# ---------------------------------------------------------------- XML e módulo

def suave(a, b):
    p = f"clamp(([SECOND_MILLISECOND] - {a}) / {b - a}, 0, 1)"
    return f"({p} * {p} * (3 - 2 * {p}))"


# Linha do tempo de cada minuto (segundos):
#  0,0–0,3 o algarismo novo aparece no gancho, parado no PARQUE
#  0,3–1,8 o carrinho leva até o lugar; 1,8–3,0 desce; 3,0–3,3 solta; 3,3–4,2 sobe; 4,2–5,6 volta
#  54,6–56,0 vai; 56,0–56,9 desce; 56,9–57,2 pega; 57,2–58,4 sobe; 58,4–59,6 leva; 59,6–60 some
VAI = f"({suave(0.3, 1.8)} - {suave(4.2, 5.6)} + {suave(54.6, 56.0)} - {suave(58.4, 59.6)})"
DESCE = f"({suave(1.8, 3.0)} - {suave(3.3, 4.2)} + {suave(56.0, 56.9)} - {suave(57.2, 58.4)})"
TX = f"({PARQUE} + {ALVO - PARQUE} * {VAI})"           # centro do gancho
L = f"({L_CIMA} + {L_BAIXO - L_CIMA} * {DESCE})"       # comprimento do cabo
PRESO = "(clamp((3.3 - [SECOND_MILLISECOND]) * 100, 0, 1) + clamp(([SECOND_MILLISECOND] - 56.9) * 100, 0, 1))"
VISIVEL = "(clamp([SECOND_MILLISECOND] / 0.3, 0, 1) * (1 - clamp(([SECOND_MILLISECOND] - 59.6) / 0.4, 0, 1)))"


def igual(expr, n):
    return f"(1 - clamp(abs({expr} - {n}), 0, 1))"


def minutos_xml():
    partes = []
    for n in range(10):
        partes.append(f'''      <PartImage name="dezena_{n}" x="{XM1}" y="{Y_HORA}" width="{PASSO}" height="{CH}">
        <Transform target="alpha" value="255 * {igual("floor([MINUTE] / 10)", n)}"/>
        <Image resource="d_{n}"/>
      </PartImage>''')
    dx = f"({PRESO} * ({TX} - {ALVO}))"
    dy = f"({PRESO} * ({Y_CARRO} + {L} + {GANCHO} - {Y_HORA}))"
    for n in range(10):
        partes.append(f'''      <PartImage name="unidade_{n}" x="{XM2}" y="{Y_HORA}" width="{PASSO}" height="{CH}">
        <Transform target="x" value="{XM2} + {dx}"/>
        <Transform target="y" value="{Y_HORA} + {dy}"/>
        <Transform target="alpha" value="255 * {igual("([MINUTE] % 10)", n)} * (1 - {PRESO} * (1 - {VISIVEL}))"/>
        <Image resource="d_{n}"/>
      </PartImage>''')
    return "\n".join(partes)


def guindaste_movel_xml():
    cw = 24
    return f'''      <PartImage name="cabo" x="{int(PARQUE - 2)}" y="{Y_CARRO}" width="4" height="{L_CIMA}">
        <Transform target="x" value="{TX} - 2"/>
        <Transform target="height" value="{L}"/>
        <Image resource="cabo"/>
      </PartImage>
      <PartImage name="gancho" x="{int(PARQUE - PASSO / 2)}" y="{Y_CARRO + L_CIMA}" width="{PASSO}" height="{GANCHO}">
        <Transform target="x" value="{TX} - {PASSO / 2}"/>
        <Transform target="y" value="{Y_CARRO} + {L}"/>
        <Image resource="gancho"/>
      </PartImage>
      <PartImage name="carrinho" x="{int(PARQUE - cw / 2)}" y="{Y_BANZO}" width="{cw}" height="9">
        <Transform target="x" value="{TX} - {cw / 2}"/>
        <Image resource="carrinho"/>
      </PartImage>'''


def fonte_xml(nome, pref):
    chars = [f'      <Character name="{n}" resource="{pref}{n}" width="{PASSO}" height="{CH}"/>' for n in range(10)]
    chars.append(f'      <Character name=":" resource="{pref}dp" width="{DOIS}" height="{CH}"/>')
    return f'    <BitmapFont name="{nome}">\n' + "\n".join(chars) + '\n    </BitmapFont>'


def data_xml(cor):
    return (f'      <PartText x="135" y="{Y_DATA}" width="180" height="28">\n'
            f'        <Text align="CENTER">\n'
            f'          <Font family="SYNC_TO_DEVICE" size="20" weight="BOLD" color="{cor}">\n'
            f'            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/>'
            f'<Parameter expression="[DAY]"/></Template>\n'
            f'          </Font>\n'
            f'        </Text>\n'
            f'      </PartText>')


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]}"/>'
                       for i, c in enumerate(CORES))
    full = 'x="0" y="0" width="450" height="450"'
    xm = (MASTRO[0] + MASTRO[1]) / 2
    pisca = "255 * clamp(1 - abs(([SECOND_MILLISECOND] % 4) - 0.35) / 0.35, 0, 1)"
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Guindaste: um canteiro de obras que monta a hora a cada minuto. Gerado por tools/guindaste.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
{fonte_xml("hora", "d_")}
{fonte_xml("hora_fina", "a_")}
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Modo normal: canteiro, guindaste, hora em blocos de concreto -->
    <Group name="obra" {full}>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage {full}>
        <Image resource="fundo"/>
      </PartImage>
      <PartImage {full} tintColor="[CONFIGURATION.accent.0]">
        <Image resource="guindaste"/>
      </PartImage>
      <PartImage {full}>
        <Image resource="detalhes"/>
      </PartImage>
      <PartImage name="luz" x="{int(xm - 8)}" y="{Y_TOPO - 9}" width="16" height="16">
        <Transform target="alpha" value="{pisca}"/>
        <Image resource="luz"/>
      </PartImage>
      <DigitalClock x="0" y="0" width="450" height="450">
        <TimeText format="hh" align="CENTER" x="{XH}" y="{Y_HORA}" width="{2 * PASSO}" height="{CH}">
          <BitmapFont family="hora" size="{CH}"/>
        </TimeText>
      </DigitalClock>
      <PartImage name="dois_pontos" x="{XH + 2 * PASSO}" y="{Y_HORA}" width="{DOIS}" height="{CH}">
        <Image resource="d_dp"/>
      </PartImage>
{minutos_xml()}
{guindaste_movel_xml()}
{data_xml("#ffe9e4dc")}
    </Group>
    <!-- Always On: guindaste em traço fino, hora em contorno e data -->
    <Group name="obra_ambient" {full} alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage {full} tintColor="#ff4a4a50">
        <Image resource="guindaste_a"/>
      </PartImage>
      <DigitalClock x="0" y="0" width="450" height="450">
        <TimeText format="hh:mm" align="CENTER" x="0" y="{Y_HORA}" width="450" height="{CH}">
          <BitmapFont family="hora_fina" size="{CH}"/>
        </TimeText>
      </DigitalClock>
{data_xml("#ff8a8a90")}
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
  </Scene>
</WatchFace>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_destaque">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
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
        "name": "Guindaste",
        "style": "Digital divertida, um guindaste que monta a hora a cada minuto",
        "description": ("Um canteiro de obras ao entardecer, com a cidade ao fundo. A hora fica assentada numa "
                        "laje em grandes blocos de concreto claro, e um guindaste de torre cuida do último "
                        "algarismo: alguns segundos antes de virar o minuto, o carrinho corre pela lança, o gancho "
                        "desce, pega o algarismo velho e o leva embora; na virada, volta com o algarismo novo, "
                        "desce devagar, encaixa na laje e recolhe o gancho. No resto do minuto o guindaste "
                        "descansa, só com a luz vermelha do topo piscando. Em cima, a data; embaixo, no tapume, "
                        "1 widget e 1 atalho de app. São 5 cores de pintura do guindaste (Amarelo obra, Laranja, "
                        "Vermelho, Azul e Verde). No Always On ficam o guindaste em traço fino cinza, a hora em "
                        "contorno e a data, sem nada se mexendo."),
        "categories": ["Divertidas", "Coloridas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(fundo().convert("RGBA"), "fundo")
    save(guindaste(), "guindaste")
    save(fino_guindaste(), "guindaste_a")
    save(guindaste_detalhes(), "detalhes")
    save(luz(), "luz")
    save(carrinho(), "carrinho")
    save(cabo(), "cabo")
    save(gancho(), "gancho")
    for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")]:
        save(digito(c), f"d_{n}")
        save(digito(c, True), f"a_{n}")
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
