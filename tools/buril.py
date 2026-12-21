#!/usr/bin/env python3
"""Gera a face Buril: relógio social com mostrador guilhochê e ponteiros de aço azulado.

Guilhochê é o desenho gravado a buril (a ferramenta do gravador) no metal do mostrador:
linhas finas que pegam a luz conforme o ângulo. Aqui o centro tem raios ondulados
(como uma onda que gira), o anel de fora tem sulcos concêntricos finos e o mostradorzinho
das 9 é rebaixado com sulcos em volta do próprio centro. Índices aplicados de metal polido
(bastões facetados, duplo às 12), trilha de minutos pintada, janela de data às 3, um disco
liso às 6 para o atalho de app e ponteiros dauphine de aço azulado, com duas facetas.
Ponteiro central de segundos fino, com contrapeso redondo, girando suave.

Camadas (de baixo para cima): cor do mostrador (PartDraw accent.0), relevo do guilhochê e
sombras (sem cor), pintura e índices (tintColor accent.1), luz das facetas dos índices (sem
cor), brilho que escorrega com o braço (Gyro), caixa de aço, data, widgets, ponteiros
(accent.2 + facetas + sombra) e segundos.
No Always On: fundo preto, índices em contorno cinza e ponteiros em contorno, sem segundos.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/buril.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "buril"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, mostrador, índices e pintura, ponteiros)
    ("cor_prata", "Prata", "Silver", "Plata", "#ffd3d6da", "#ff23262c", "#ff2448a8"),
    ("cor_champanhe", "Champanhe", "Champagne", "Champán", "#ffd9c69e", "#ff4c3512", "#ff203f94"),
    ("cor_salmao", "Salmão", "Salmon", "Salmón", "#ffdca58b", "#ff35201a", "#ff1f3880"),
    ("cor_ardosia", "Ardósia", "Slate", "Pizarra", "#ff3c4047", "#ffe6e8ec", "#ff9fc0ff"),
    ("cor_azul", "Azul noite", "Midnight blue", "Azul noche", "#ff1c2a54", "#ffead8a6", "#fff2e4bc"),
]
NOME = ("Buril", "Burin", "Buril")
COR_CONFIG = ("Cores", "Colors", "Colores")

R_DIAL = 202             # raio do mostrador (a caixa de aço vai daí até a borda)
R_CENTRO = 140           # guilhochê de raios ondulados até aqui
R_ANEL = 146             # anel de sulcos concêntricos daqui até a borda do mostrador
IND = (151, 181)         # índices aplicados (raio de dentro e de fora)
SUB = (C - 92, C)        # mostradorzinho rebaixado do widget (9 h)
R_SUB = 44
APP = (C, C + 94)        # disco liso do atalho de app (6 h)
R_APP = 31
DATA = (C + 96, C)       # janela de data (3 h)
DATA_WH = (42, 30)
LUZ = math.radians(-45)  # de onde vem a luz (em cima à esquerda)
CINZA_A = (112, 112, 118)


def k(v):
    return int(round(v * S))


def polar(r, a, cx=C, cy=C):
    """Ponto a r pixels do centro, no ângulo a (graus, 0 = 12 horas, sentido horário)."""
    t = math.radians(a)
    return cx + r * math.sin(t), cy - r * math.cos(t)


def tela(cor=(0, 0, 0, 0), w=W, h=W):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def circ(d, cx, cy, r, **kw):
    d.ellipse((k(cx - r), k(cy - r), k(cx + r), k(cy + r)), **kw)


def suave(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- mostrador

def relevo():
    """Relevo sem cor, por cima da cor do mostrador: luz (branco) e sombra (preto) do
    guilhochê, as bordas dos degraus, o rebaixo das 9, a janela da data e as sombras dos
    índices e da caixa."""
    n = k(W)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / S
    dx, dy = xx - C, yy - C
    r = np.hypot(dx, dy)
    th = np.arctan2(dx, -dy)                      # 0 = 12 h, sentido horário
    v = np.zeros_like(r)

    # centro: raios que ondulam (72 sulcos), mais fortes onde a luz bate de lado
    onda = np.cos(72 * th + 1.5 * np.sin(r / 6.0))
    onda = np.tanh(1.4 * onda)
    luz_raio = 0.45 + 0.55 * np.abs(np.cos(th - LUZ))
    centro = onda * luz_raio * 0.42 * suave(r, 14, 30) * (1 - suave(r, R_CENTRO - 1.5, R_CENTRO))
    v += centro

    # anel de fora: sulcos concêntricos finos, brilham onde ficam de frente para a luz
    sulco = np.sin(2 * np.pi * r / 2.1)
    luz_anel = 0.15 + 0.85 * np.abs(np.sin(th - LUZ)) ** 1.5
    anel = sulco * luz_anel * 0.45 * suave(r, R_ANEL, R_ANEL + 1.5)
    v += anel

    # mostradorzinho das 9: rebaixado, sulcos concêntricos em volta do próprio centro
    sx, sy = SUB
    rs = np.hypot(xx - sx, yy - sy)
    ths = np.arctan2(xx - sx, -(yy - sy))
    dentro = 1 - suave(rs, R_SUB - 1, R_SUB)
    v = v * (1 - dentro) + dentro * np.sin(2 * np.pi * rs / 1.8) * (0.15 + 0.85 * np.abs(np.sin(ths - LUZ))) * 0.5

    # disco liso das 6 (polido, sem desenho) e janela da data
    ax, ay = APP
    ra = np.hypot(xx - ax, yy - ay)
    liso = 1 - suave(ra, R_APP - 1, R_APP)
    v = v * (1 - liso) - liso * 0.06
    jx, jy = DATA
    jw, jh = DATA_WH
    janela = (np.abs(xx - jx) < jw / 2 + 4) & (np.abs(yy - jy) < jh / 2 + 4)
    v[janela] = 0

    # a borda do mostrador escurece um pouco (curva do metal)
    v -= 0.22 * suave(r, 150, R_DIAL)

    v = np.clip(v, -1, 1)
    a = np.where(v > 0, v * 120, -v * 150).clip(0, 255).astype(np.uint8)
    g = np.where(v > 0, 255, 0).astype(np.uint8)
    im = Image.fromarray(np.dstack([g, g, g, a]), "RGBA")

    d = ImageDraw.Draw(im)
    # degrau entre o centro e o anel: fio de luz embaixo à direita, sombra em cima à esquerda
    caixa = (k(C - R_CENTRO - 3), k(C - R_CENTRO - 3), k(C + R_CENTRO + 3), k(C + R_CENTRO + 3))
    deg, dd = tela()
    dd.ellipse(caixa, outline=(0, 0, 0, 90), width=k(1.6))
    dd.arc(caixa, -20, 160, fill=(255, 255, 255, 120), width=k(1.2))
    im = Image.alpha_composite(im, deg.filter(ImageFilter.GaussianBlur(k(0.5))))

    # rebaixo das 9: sombra em cima, luz embaixo
    sub, ds = tela()
    cs = (k(sx - R_SUB), k(sy - R_SUB), k(sx + R_SUB), k(sy + R_SUB))
    ds.arc(cs, 180, 360, fill=(0, 0, 0, 140), width=k(2.6))
    ds.arc(cs, 10, 170, fill=(255, 255, 255, 130), width=k(1.4))
    im = Image.alpha_composite(im, sub.filter(ImageFilter.GaussianBlur(k(0.7))))

    # disco das 6: um fio de luz em cima
    ap, da = tela()
    ca = (k(ax - R_APP), k(ay - R_APP), k(ax + R_APP), k(ay + R_APP))
    da.arc(ca, 200, 340, fill=(255, 255, 255, 90), width=k(1.2))
    da.arc(ca, 20, 160, fill=(0, 0, 0, 80), width=k(1.2))
    im = Image.alpha_composite(im, ap.filter(ImageFilter.GaussianBlur(k(0.5))))

    # janela da data: papel claro afundado
    jan, dj = tela()
    x0, y0, x1, y1 = jx - jw / 2, jy - jh / 2, jx + jw / 2, jy + jh / 2
    dj.rectangle((k(x0), k(y0), k(x1), k(y1)), fill=(244, 241, 232, 255))
    im = Image.alpha_composite(im, jan)
    som, dso = tela()
    dso.rectangle((k(x0), k(y0), k(x1), k(y0 + 3)), fill=(0, 0, 0, 90))
    dso.rectangle((k(x0), k(y0), k(x0 + 2), k(y1)), fill=(0, 0, 0, 60))
    im = Image.alpha_composite(im, som.filter(ImageFilter.GaussianBlur(k(1.2))))

    # sombra dos índices aplicados
    sh, dsh = tela()
    for h in range(12):
        for poly in indice_polys(h):
            dsh.polygon([(k(x + 1.6), k(y + 2.4)) for x, y in poly], fill=(0, 0, 0, 120))
    dsh.rectangle((k(x0 - 3.2 + 1.2), k(y0 - 3.2 + 1.8), k(x1 + 3.2 + 1.2), k(y1 + 3.2 + 1.8)), outline=(0, 0, 0, 110), width=k(2.6))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(k(1.5))))

    # sombra da caixa no mostrador
    cx_, dc = tela()
    dc.ellipse((0, 0, k(W), k(W)), fill=(0, 0, 0, 150))
    circ(dc, C, C + 3, R_DIAL - 4, fill=(0, 0, 0, 0))
    im = Image.alpha_composite(im, cx_.filter(ImageFilter.GaussianBlur(k(3))))

    m = Image.new("L", im.size, 0)
    circ(ImageDraw.Draw(m), C, C, R_DIAL + 1, fill=255)
    im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    return im


def indice_polys(h):
    """Polígonos (em px de tela) do índice da hora h: bastão afinando para dentro; duplo às 12."""
    a = h * 30
    r0, r1 = IND
    if h == 0:
        larg, desloc = 5.2, (-4.4, 4.4)
    else:
        larg, desloc = 7.0, (0,)
    polys = []
    for dlat in desloc:
        t = math.radians(a)
        ux, uy = math.sin(t), -math.cos(t)          # para fora
        px, py = math.cos(t), math.sin(t)           # de lado
        cx0, cy0 = C + px * dlat, C + py * dlat
        fora = larg / 2
        dentro = larg / 2 * 0.82
        polys.append([
            (cx0 + ux * r0 - px * dentro, cy0 + uy * r0 - py * dentro),
            (cx0 + ux * r1 - px * fora, cy0 + uy * r1 - py * fora),
            (cx0 + ux * r1 + px * fora, cy0 + uy * r1 + py * fora),
            (cx0 + ux * r0 + px * dentro, cy0 + uy * r0 + py * dentro),
        ])
    return polys


def pintura(ambient=False):
    """Pintura e índices (brancos: recebem a cor accent.1). Índices aplicados, trilha de
    minutos, moldura da janela de data e os fios dos dois mostradorzinhos.
    No Always On: só os índices em contorno cinza."""
    im, d = tela()
    if ambient:
        cor = CINZA_A + (255,)
        for h in range(12):
            for poly in indice_polys(h):
                d.polygon([(k(x), k(y)) for x, y in poly], outline=cor, width=k(1.4))
        return im
    cor = (255, 255, 255, 255)
    for h in range(12):
        for poly in indice_polys(h):
            d.polygon([(k(x), k(y)) for x, y in poly], fill=cor)
    # trilha de minutos: dois fios finos e um traço por minuto
    for rr in (185.5, 194.5):
        circ(d, C, C, rr, outline=cor, width=k(0.8))
    for mi in range(60):
        x0, y0 = polar(185.5, mi * 6)
        x1, y1 = polar(194.5, mi * 6)
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=cor, width=k(1.8 if mi % 5 == 0 else 0.8))
    # moldura da janela de data
    jx, jy = DATA
    jw, jh = DATA_WH
    d.rectangle((k(jx - jw / 2 - 3.2), k(jy - jh / 2 - 3.2), k(jx + jw / 2 + 3.2), k(jy + jh / 2 + 3.2)),
                outline=cor, width=k(2.6))
    # fios dos mostradorzinhos
    sx, sy = SUB
    circ(d, sx, sy, R_SUB + 2.5, outline=cor[:3] + (210,), width=k(1.0))
    for i in range(12):
        x0, y0 = polar(R_SUB - 5, i * 30, sx, sy)
        x1, y1 = polar(R_SUB - 1.5, i * 30, sx, sy)
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=cor[:3] + (170,), width=k(0.9))
    ax, ay = APP
    circ(d, ax, ay, R_APP + 2.5, outline=cor[:3] + (210,), width=k(1.0))
    return im


def facetas_indices():
    """Luz das facetas dos índices (sem cor): cada bastão tem uma aresta no meio; a metade
    virada para a luz fica clara, a outra escura. A moldura da data ganha um fio de luz."""
    im, d = tela()
    for h in range(12):
        t = math.radians(h * 30)
        px, py = math.cos(t), math.sin(t)           # lado "direito" do bastão
        # a metade que olha para a luz (em cima à esquerda) fica clara
        lado_luz = 1 if (px * -1 + py * -1) > 0 else -1
        for poly in indice_polys(h):
            a0, a1, a2, a3 = poly
            m0 = ((a0[0] + a3[0]) / 2, (a0[1] + a3[1]) / 2)
            m1 = ((a1[0] + a2[0]) / 2, (a1[1] + a2[1]) / 2)
            direita = [m0, m1, a2, a3]
            esquerda = [a0, a1, m1, m0]
            claro, escuro = (direita, esquerda) if lado_luz > 0 else (esquerda, direita)
            d.polygon([(k(x), k(y)) for x, y in claro], fill=(255, 255, 255, 120))
            d.polygon([(k(x), k(y)) for x, y in escuro], fill=(0, 0, 0, 70))
    jx, jy = DATA
    jw, jh = DATA_WH
    x0, y0, x1, y1 = jx - jw / 2 - 3.2, jy - jh / 2 - 3.2, jx + jw / 2 + 3.2, jy + jh / 2 + 3.2
    d.line((k(x0), k(y0 + 0.6), k(x1), k(y0 + 0.6)), fill=(255, 255, 255, 120), width=k(0.9))
    d.line((k(x0 + 0.6), k(y0), k(x0 + 0.6), k(y1)), fill=(255, 255, 255, 90), width=k(0.9))
    d.line((k(x0), k(y1 - 0.6), k(x1), k(y1 - 0.6)), fill=(0, 0, 0, 80), width=k(0.9))
    return im


def brilho():
    """Reflexo largo e suave que escorrega com o braço (Gyro)."""
    im, d = tela()
    circ(d, C - 40, C - 48, 120, fill=(255, 255, 255, 46))
    im = im.filter(ImageFilter.GaussianBlur(k(26)))
    m = Image.new("L", im.size, 0)
    circ(ImageDraw.Draw(m), C, C, R_DIAL - 6, fill=255)
    im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    return im


def caixa():
    """Caixa de aço polido: anel do raio do mostrador até a borda, com luz que muda com o
    ângulo, um friso e o degrau escuro do vidro."""
    n = k(W)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / S
    dx, dy = xx - C, yy - C
    r = np.hypot(dx, dy)
    a = np.arctan2(dy, dx)
    luz = 0.5 + 0.35 * np.cos(a + math.radians(135)) + 0.15 * np.cos(3 * a)
    t = np.clip((r - R_DIAL) / (226 - R_DIAL), 0, 1)
    luz = np.clip(luz * (0.7 + 0.4 * np.sin(np.pi * t)), 0, 1.15)
    base = np.array([70, 74, 80], np.float32)
    topo = np.array([236, 239, 243], np.float32)
    cor = base + (topo - base) * np.clip(luz, 0, 1)[..., None]
    cor += (np.clip(luz - 1, 0, 0.15) / 0.15 * 30)[..., None]
    alpha = ((r >= R_DIAL - 1) & (r <= 230)).astype(np.uint8) * 255
    im = Image.fromarray(np.dstack([cor.clip(0, 255).astype(np.uint8), alpha]), "RGBA")
    d = ImageDraw.Draw(im)
    circ(d, C, C, R_DIAL, outline=(30, 32, 36, 255), width=k(1.6))
    circ(d, C, C, R_DIAL + 2.2, outline=(255, 255, 255, 150), width=k(0.8))
    circ(d, C, C, 216, outline=(40, 42, 46, 170), width=k(0.9))
    circ(d, C, C, 217.2, outline=(255, 255, 255, 110), width=k(0.6))
    return im


# ---------------------------------------------------------------- ponteiros

def dauphine(ponta, cauda, larg, hub, parte):
    """Ponteiro dauphine: losango comprido com aresta no meio, mais largo perto do centro.
    Devolve a imagem (em 3x), (largura, altura) e pivotY."""
    w = int(max(larg, 2 * hub) + 8)
    h = ponta + cauda
    cx, py = w / 2, ponta
    lmax = py - ponta * 0.24                         # onde fica a parte mais larga
    contorno = [(cx, 2), (cx + larg / 2, lmax), (cx + larg * 0.28, py + cauda - 3),
                (cx - larg * 0.28, py + cauda - 3), (cx - larg / 2, lmax)]
    m = Image.new("L", (k(w), k(h)), 0)
    d = ImageDraw.Draw(m)
    d.polygon([(k(x), k(y)) for x, y in contorno], fill=255)
    circ(d, cx, py, hub, fill=255)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if parte == "metal":
        im.paste((255, 255, 255, 255), mask=m)
    elif parte == "faceta":
        luz, dl = tela(w=w, h=h)
        dl.polygon([(k(x), k(y)) for x, y in [(cx, 2), (cx - larg / 2, lmax), (cx - larg * 0.28, py + cauda - 3),
                                                (cx, py + cauda - 3)]], fill=(255, 255, 255, 95))
        dl.polygon([(k(x), k(y)) for x, y in [(cx, 2), (cx + larg / 2, lmax), (cx + larg * 0.28, py + cauda - 3),
                                                (cx, py + cauda - 3)]], fill=(0, 0, 0, 85))
        dl.line((k(cx), k(3), k(cx), k(py - hub)), fill=(255, 255, 255, 110), width=k(0.6))
        circ(dl, cx, py, hub, fill=(0, 0, 0, 0))
        circ(dl, cx - hub * 0.3, py - hub * 0.3, hub * 0.5, fill=(255, 255, 255, 80))
        luz.putalpha(ImageChops.multiply(luz.getchannel("A"), m))
        im = luz
    elif parte == "sombra":
        sm = Image.new("L", m.size, 0)
        sm.paste(m, (k(2), k(3)))
        im.paste((0, 0, 0, 120), mask=sm)
        im = im.filter(ImageFilter.GaussianBlur(k(1.6)))
    else:  # ambient: miolo escuro e contorno claro
        miolo = m.filter(ImageFilter.MinFilter(5))
        im.paste((40, 40, 44, 255), mask=m)
        borda = ImageChops.subtract(m, miolo)
        im.paste((182, 182, 188, 255), mask=borda)
    return im, (w, h), py / h


def segundo(parte):
    """Ponteiro central de segundos: agulha fina com contrapeso redondo e um cubo."""
    w, ponta, cauda = 14, 184, 40
    h = ponta + cauda
    cx, py = w / 2, ponta
    m = Image.new("L", (k(w), k(h)), 0)
    d = ImageDraw.Draw(m)
    d.polygon([(k(cx - 0.6), k(2)), (k(cx + 0.6), k(2)), (k(cx + 1.1), k(py)), (k(cx + 1.4), k(py + cauda - 10)),
               (k(cx - 1.4), k(py + cauda - 10)), (k(cx - 1.1), k(py))], fill=255)
    circ(d, cx, py + cauda - 12, 5.2, fill=255)
    circ(d, cx, py, 4.2, fill=255)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if parte == "metal":
        im.paste((255, 255, 255, 255), mask=m)
        dd = ImageDraw.Draw(im)
        circ(dd, cx, py + cauda - 12, 2.4, fill=(0, 0, 0, 0))        # contrapeso vazado
        circ(dd, cx, py, 1.4, fill=(0, 0, 0, 0))
    else:  # sombra
        sm = Image.new("L", m.size, 0)
        sm.paste(m, (k(2), k(3)))
        im.paste((0, 0, 0, 100), mask=sm)
        im = im.filter(ImageFilter.GaussianBlur(k(1.2)))
    return im, (w, h), py / h


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, cx=C, cy=C, extra="", variante=""):
    w, h, p = dims
    x, y = int(round(cx - w / 2)), int(round(cy - h * p))
    return (f'      <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n{variante}      </{tag}>')


def xml(m):
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>'
                       for i, c in enumerate(CORES))
    pint = ' tintColor="[CONFIGURATION.accent.1]"'
    aco = ' tintColor="[CONFIGURATION.accent.2]"'
    sweep = '        <Sweep frequency="15"/>\n'
    gyro = ('        <Gyro x="clamp([ACCELEROMETER_ANGLE_X], -35, 35) * 0.9" '
            'y="clamp([ACCELEROMETER_ANGLE_Y], -35, 35) * 0.7"/>\n')
    jx, jy = DATA
    jw, jh = DATA_WH

    def camada(res, extra="", interno=""):
        return (f'      <PartImage x="0" y="0" width="450" height="450"{extra}>\n'
                f'{interno}        <Image resource="{res}"/>\n      </PartImage>')

    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Buril: relógio social com mostrador guilhochê e ponteiros de aço azulado. Gerado por tools/buril.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Mostrador: cor lisa, relevo do guilhochê, índices aplicados com facetas, brilho (Gyro) e caixa de aço -->
    <Group name="mostrador" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Ellipse x="{int(C - R_DIAL)}" y="{int(C - R_DIAL)}" width="{2 * R_DIAL}" height="{2 * R_DIAL}">
          <Fill color="[CONFIGURATION.accent.0]"/>
        </Ellipse>
      </PartDraw>
{camada("relevo")}
{camada("pintura", pint)}
{camada("facetas")}
{camada("brilho", "", gyro)}
{camada("caixa")}
      <!-- Data na janela das 3 -->
      <PartText x="{int(jx - jw / 2)}" y="{int(jy - jh / 2)}" width="{jw}" height="{jh}">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="21" weight="BOLD" color="#ff1d1d20">
            <Template>%s<Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: só os índices, em contorno cinza -->
    <Group name="mostrador_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{camada("pintura_ambient")}
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Ponteiros dauphine de aço azulado: sombra, aço (cor da opção) e as duas facetas -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_sombra", m["hora"])}
{mao("MinuteHand", "minuto_sombra", m["minuto"])}
{mao("SecondHand", "segundo_sombra", m["segundo"], variante=sweep)}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", m["hora"], extra=aco)}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_faceta", m["hora"])}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("MinuteHand", "minuto", m["minuto"], extra=aco)}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("MinuteHand", "minuto_faceta", m["minuto"])}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("SecondHand", "segundo", m["segundo"], extra=aco, variante=sweep)}
      </AnalogClock>
    </Group>
    <!-- Always On: ponteiros cinza com contorno claro, sem segundos -->
    <Group name="ponteiros_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_ambient", m["hora"])}
{mao("MinuteHand", "minuto_ambient", m["minuto"])}
      </AnalogClock>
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
        "name": "Buril",
        "style": "Analógico clássico, mostrador guilhochê",
        "description": ("Um relógio social de gaveta de relojoeiro: mostrador guilhochê, gravado a buril, com "
                        "raios ondulados no centro e sulcos finos em volta que pegam a luz, índices aplicados de "
                        "metal polido com facetas (duplo às 12), trilha de minutos pintada e ponteiros dauphine de "
                        "aço azulado. O ponteiro de segundos gira suave no centro, e um reflexo largo escorrega pelo "
                        "mostrador quando você inclina o braço. Às 9 há um mostradorzinho rebaixado para 1 widget, "
                        "às 6 um disco liso para o atalho de app e às 3 a janela da data. São 5 mostradores (prata, "
                        "champanhe, salmão, ardósia e azul noite); nos escuros os ponteiros viram aço claro ou ouro "
                        "para não sumir. No Always On ficam só os índices e os ponteiros em contorno."),
        "categories": ["Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(relevo(), "relevo")
    save(pintura(), "pintura")
    save(pintura(True), "pintura_ambient")
    save(facetas_indices(), "facetas")
    save(brilho(), "brilho")
    save(caixa(), "caixa")
    m = {}
    for nome, args in (("hora", (104, 18, 17.0, 7.5)), ("minuto", (170, 22, 13.0, 6.0))):
        for parte, suf in (("metal", ""), ("faceta", "_faceta"), ("sombra", "_sombra"), ("ambient", "_ambient")):
            im, (w, h), p = dauphine(*args, parte)
            save(im, nome + suf)
        m[nome] = (w, h, p)
    for parte, suf in (("metal", ""), ("sombra", "_sombra")):
        im, (w, h), p = segundo(parte)
        save(im, "segundo" + suf)
    m["segundo"] = (w, h, p)
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(m)
    # mantém os espaços de widget já gerados por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
