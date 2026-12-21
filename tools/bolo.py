#!/usr/bin/env python3
"""Gera a face Bolo: relógio de ponteiros divertido em cima de um bolo de aniversário.

Visto de cima: um prato de porcelana numa toalha de bolinhas, o bolo com cobertura na cor
escolhida, uma borda de chantili confeitado, granulado nas horas e confeitos espalhados.
Os ponteiros são duas velinhas listradas com a chama na ponta, e no meio tem uma cereja.
A cada 20 s alguém assopra: as chamas apagam, sobe uma fumacinha e elas acendem de novo.
Os widgets ficam em dois discos de chocolate e a data numa plaquinha de chocolate.
No Always On: fundo preto, o granulado em cinza e as velinhas em traço fino.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/bolo.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "bolo"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cobertura, listras/segundos)
    ("cor_morango", "Morango", "Strawberry", "Fresa", "#ffc93f69", "#ff3f8fdc"),
    ("cor_chocolate", "Chocolate", "Chocolate", "Chocolate", "#ff6b4230", "#ffff7aa6"),
    ("cor_menta", "Menta", "Mint", "Menta", "#ff2c9682", "#ffff8f3a"),
    ("cor_mirtilo", "Mirtilo", "Blueberry", "Arándano", "#ff5747a3", "#ffffc93d"),
    ("cor_caramelo", "Caramelo", "Caramel", "Caramelo", "#ffa5601f", "#ffd9356c"),
]
NOME = ("Bolo", "Cake", "Pastel")
COR_CONFIG = ("Sabor", "Flavor", "Sabor")

R_PRATO = 214        # borda do prato
R_BOLO = 197         # borda da cobertura
R_CONFEITO = 186     # anel de chantili
CREME = (250, 243, 228)
CHOCO = (58, 34, 24)
DISCOS = [(120, 225, 44), (330, 225, 30)]   # discos de chocolate dos widgets (cx, cy, r)
PLACA = (163, 284, 287, 318)                 # plaquinha da data
CICLO, ATRASO = 20, 6  # sopro a cada 20 s; +6 s para acontecer aos 34 s da prévia animada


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


def grade():
    y, x = np.mgrid[0:W, 0:W].astype(np.float32)
    dx, dy = x + 0.5 - C, y + 0.5 - C
    return np.hypot(dx, dy), np.arctan2(dx, -dy), x, y


def rgba(rgb, a):
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(a, 0, 255)]).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- mesa, prato e bolo

def mesa():
    """Toalha azul-marinho de bolinhas nos cantos, prato de porcelana e o furo do bolo.
    A cobertura vem por baixo (PartDraw na cor escolhida), por isso o miolo é transparente."""
    r, th, x, y = grade()
    rgb = np.zeros((W, W, 3), np.float32)
    rgb[...] = (26, 32, 58)
    bol = (((x // 30 + y // 30) % 2) == 0)
    dx, dy = (x % 30) - 15, (y % 30) - 15
    pontos = np.hypot(dx, dy) < 4.5
    rgb[pontos & bol] = (52, 60, 96)
    # sombra do prato na toalha
    sombra = np.clip((r - R_PRATO) / 14, 0, 1)
    rgb *= (0.45 + 0.55 * sombra)[..., None]
    # porcelana: branco quente com luz em cima e borda mais escura
    luz = np.cos(th + math.radians(35)) * 0.5 + 0.5
    porc = 214 + 26 * luz
    aba = (r > R_BOLO) & (r <= R_PRATO)
    borda = np.clip(1 - np.abs(r - (R_PRATO - 2)) / 2.5, 0, 1)
    v = porc * (1 - 0.25 * borda)
    # sombra do bolo na porcelana
    sb = np.clip((r - R_BOLO) / 7, 0, 1)
    v = v * (0.55 + 0.45 * sb)
    for i, cor in enumerate((1.0, 0.985, 0.95)):
        rgb[..., i] = np.where(aba, v * cor, rgb[..., i])
    a = np.where(r <= R_BOLO, 0, 255).astype(np.float32)
    # borda suave do furo
    a = np.where(r <= R_BOLO, np.clip((r - R_BOLO + 1) * 255, 0, 255), a)
    return rgba(rgb, a)


def cobertura():
    """Por cima da cor da cobertura: luz e sombra, marcas da espátula e a beirada escura.
    Sem cor própria (preto e branco translúcidos)."""
    r, th, x, y = grade()
    rng = np.random.default_rng(7)
    dentro = r <= R_BOLO
    luz = np.cos(th + math.radians(40))           # luz vindo de cima, à esquerda
    branco = np.clip(luz, 0, 1) * 34 * np.clip(r / 120, 0, 1)
    preto = np.clip(-luz, 0, 1) * 40 * np.clip(r / 120, 0, 1)
    # marcas da espátula: arcos suaves em volta do meio
    ruido = rng.normal(0, 1, 800)
    ruido = np.convolve(ruido, np.ones(9) / 9, "same")
    esp = ruido[np.clip((r * 2).astype(int), 0, 799)] * np.sin(th * 3 + r * 0.02)
    branco += np.clip(esp, 0, None) * 30
    preto += np.clip(-esp, 0, None) * 22
    # beirada: a cobertura escurece onde vira para o lado do bolo
    beira = np.clip((r - (R_BOLO - 14)) / 14, 0, 1) ** 2
    preto += beira * 90
    rgb = np.zeros((W, W, 3), np.float32)
    # junta as duas camadas em uma: cor = branco onde clareia, preto onde escurece
    a = np.where(branco > preto, branco - preto, preto - branco)
    cor = np.where((branco > preto)[..., None], 255.0, 0.0)
    rgb[...] = cor
    a = a * dentro
    return rgba(rgb, a)


def chantili():
    """Anel de rosetas de chantili na beira do bolo e confeitos coloridos espalhados."""
    im, d = tela()
    som, ds = tela()
    n = 36
    for i in range(n):
        cx, cy = polar(R_CONFEITO, i * 360 / n + 5)
        circulo(ds, cx + 2, cy + 3, 10.5, fill=(0, 0, 0, 120))
    im.alpha_composite(som.filter(ImageFilter.GaussianBlur(k(2.5))))
    d = ImageDraw.Draw(im)
    for i in range(n):
        cx, cy = polar(R_CONFEITO, i * 360 / n + 5)
        circulo(d, cx, cy, 10.5, fill=(236, 226, 212, 255))
        circulo(d, cx - 1.2, cy - 1.4, 8.4, fill=(248, 242, 232, 255))
        # espiral da roseta
        pts = []
        for j in range(40):
            t = j / 39
            ang = t * 4.2 * math.pi + i
            rr = 8.6 * (1 - t) + 1
            pts.append((k(cx + rr * math.cos(ang)), k(cy + rr * math.sin(ang))))
        d.line(pts, fill=(205, 192, 176, 255), width=k(1.1), joint="curve")
        circulo(d, cx - 2.5, cy - 3, 2, fill=(255, 255, 255, 230))
    # confeitos espalhados (longe dos discos, da placa e do meio)
    rng = np.random.default_rng(11)
    cores = [(255, 214, 92), (126, 214, 255), (255, 132, 176), (170, 236, 140), (255, 255, 255), (200, 160, 255)]
    feitos = 0
    tent = 0
    while feitos < 64 and tent < 5000:
        tent += 1
        rr = math.sqrt(rng.uniform(40 ** 2, 168 ** 2))
        a = rng.uniform(0, 360)
        x, y = polar(rr, a)
        if any(math.hypot(x - cx, y - cy) < r + 10 for cx, cy, r in DISCOS):
            continue
        if PLACA[0] - 10 < x < PLACA[2] + 10 and PLACA[1] - 10 < y < PLACA[3] + 10:
            continue
        # marcas das horas: deixa um respiro em volta
        ah = (a % 30)
        if rr > 140 and (ah < 6 or ah > 24):
            continue
        ang = rng.uniform(0, math.pi)
        L, Lw = 3.4, 1.3
        p0 = (x - L * math.cos(ang), y - L * math.sin(ang))
        p1 = (x + L * math.cos(ang), y + L * math.sin(ang))
        cor = cores[feitos % len(cores)]
        d.line([(k(p0[0] + 0.8), k(p0[1] + 1.2)), (k(p1[0] + 0.8), k(p1[1] + 1.2))], fill=(0, 0, 0, 70), width=k(Lw * 2))
        d.line([(k(p0[0]), k(p0[1])), (k(p1[0]), k(p1[1]))], fill=cor + (235,), width=k(Lw * 2))
        for p in (p0, p1):
            circulo(d, p[0], p[1], Lw, fill=cor + (235,))
        feitos += 1
    return im


def chocolate():
    """Discos de chocolate para os widgets e a plaquinha da data, com borda de glacê."""
    im, d = tela()
    som, ds = tela()
    for cx, cy, r in DISCOS:
        circulo(ds, cx + 2, cy + 3, r + 3, fill=(0, 0, 0, 140))
    ds.rounded_rectangle([k(PLACA[0] + 2), k(PLACA[1] + 3), k(PLACA[2] + 2), k(PLACA[3] + 3)], radius=k(10), fill=(0, 0, 0, 140))
    im.alpha_composite(som.filter(ImageFilter.GaussianBlur(k(3))))
    d = ImageDraw.Draw(im)
    for cx, cy, r in DISCOS:
        circulo(d, cx, cy, r + 3, fill=CREME + (255,))
        circulo(d, cx, cy, r, fill=CHOCO + (255,))
        d.arc([k(cx - r + 3), k(cy - r + 3), k(cx + r - 3), k(cy + r - 3)], 200, 290, fill=(96, 62, 46, 255), width=k(1.6))
    x0, y0, x1, y1 = PLACA
    d.rounded_rectangle([k(x0 - 3), k(y0 - 3), k(x1 + 3), k(y1 + 3)], radius=k(12), fill=CREME + (255,))
    d.rounded_rectangle([k(x0), k(y0), k(x1), k(y1)], radius=k(9), fill=CHOCO + (255,))
    d.line([(k(x0 + 10), k(y0 + 3)), (k(x1 - 10), k(y0 + 3))], fill=(96, 62, 46, 255), width=k(1.4))
    return im


def granulado(ambient=False):
    """Marcas das horas: granulados creme em pé (mais grossos às 12, 3, 6 e 9)."""
    im, d = tela()
    if not ambient:
        s, ds = tela()
    for i in range(12):
        a = i * 30
        forte = i % 3 == 0
        larg = 7 if forte else 5
        r0, r1 = (148, 168) if forte else (152, 166)
        if ambient:
            larg -= 2
        p0, p1 = polar(r0, a), polar(r1, a)
        alvos = [(d, CREME if not ambient else (150, 146, 138), 0, 0)]
        if not ambient:
            alvos.insert(0, (ds, (0, 0, 0, 150), 1.5, 2.5))
        for dr, cor, ox, oy in alvos:
            cor = cor + (255,) if len(cor) == 3 else cor
            dr.line([(k(p0[0] + ox), k(p0[1] + oy)), (k(p1[0] + ox), k(p1[1] + oy))], fill=cor, width=k(larg))
            for p in (p0, p1):
                circulo(dr, p[0] + ox, p[1] + oy, larg / 2, fill=cor)
    if not ambient:
        out, _ = tela()
        out.alpha_composite(s.filter(ImageFilter.GaussianBlur(k(1.5))))
        out.alpha_composite(im)
        return out
    return im


# ---------------------------------------------------------------- velinhas (ponteiros)

def vela(larg, comp, chama, ambient=False):
    """Uma velinha deitada do meio para fora, com a chama na ponta.
    Todas as camadas usam a mesma caixa e o mesmo pivô. Retorna dict de imagens e (x, y, w, h, pivotY)."""
    pad = 10
    fumo = 34
    w = int(math.ceil(larg + 2 * pad + 18))
    h = int(math.ceil(comp + chama + fumo + pad + 14))
    py = h - 14                  # pivô (centro do relógio)
    topo = py - comp             # ponta da vela (onde sai o pavio)
    cx = w / 2
    r0 = 16                      # a vela começa um pouco fora do meio (cereja)
    corpo = [k(cx - larg / 2), k(topo), k(cx + larg / 2), k(py - r0)]
    imgs = {}

    if ambient:
        im, d = tela(w, h)
        d.rounded_rectangle(corpo, radius=k(larg / 2.6), outline=(205, 200, 190, 255), width=k(1.6))
        # chama em contorno, laranja apagado
        imgs["vela"] = im
        im, d = tela(w, h)
        d.line(gota(cx, topo - 3, chama * 0.8, larg * 0.75), fill=(170, 110, 50, 255), width=k(1.5), joint="curve")
        imgs["chama"] = im
        return imgs, (int(C - w / 2), int(C - py), w, h, py / h)

    # corpo: sombra + cera creme
    im, d = tela(w, h)
    s, ds = tela(w, h)
    ds.rounded_rectangle([corpo[0] + k(3), corpo[1] + k(4), corpo[2] + k(3), corpo[3] + k(4)], radius=k(larg / 2.6), fill=(0, 0, 0, 170))
    im.alpha_composite(s.filter(ImageFilter.GaussianBlur(k(2.4))))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(corpo, radius=k(larg / 2.6), fill=CREME + (255,))
    imgs["vela"] = im

    # listras em espiral (brancas, tingidas na cor das listras) só dentro do corpo
    mask, dm = tela(w, h)
    dm.rounded_rectangle(corpo, radius=k(larg / 2.6), fill=(255, 255, 255, 255))
    li, dl = tela(w, h)
    passo = larg * 1.7
    yy = topo - larg
    while yy < py:
        dl.polygon([(k(cx - larg), k(yy)), (k(cx + larg), k(yy - larg * 1.1)),
                    (k(cx + larg), k(yy - larg * 1.1 + passo * 0.45)), (k(cx - larg), k(yy + passo * 0.45))],
                   fill=(255, 255, 255, 255))
        yy += passo
    a = np.minimum(np.array(li)[..., 3], np.array(mask)[..., 3])
    lim = np.zeros(a.shape + (4,), np.uint8)
    lim[..., :3] = 255
    lim[..., 3] = a
    imgs["listras"] = Image.fromarray(lim, "RGBA")

    # volume: bordas mais escuras, um brilho fino e o pavio
    vol = np.zeros(a.shape + (4,), np.uint8)
    xs = (np.arange(k(w)) / S - cx) / (larg / 2)
    perfil = np.clip(np.abs(xs), 0, 1)
    escuro = (perfil ** 3 * 120).astype(np.uint8)
    m = np.array(mask)[..., 3] > 0
    vol[..., 3] = np.where(m, escuro[None, :], 0)
    vimg = Image.fromarray(vol, "RGBA")
    dv = ImageDraw.Draw(vimg)
    dv.line([(k(cx - larg * 0.22), k(topo + 3)), (k(cx - larg * 0.22), k(py - r0 - 3))], fill=(255, 255, 255, 120), width=k(max(1.0, larg * 0.16)))
    # pavio
    dv.line([(k(cx), k(topo + 1)), (k(cx), k(topo - 5))], fill=(40, 30, 26, 255), width=k(1.8))
    imgs["volume"] = vimg

    # chama: brilho, laranja e o miolo amarelo
    ch, dc = tela(w, h)
    g, dg = tela(w, h)
    circulo(dg, cx, topo - chama * 0.42, chama * 0.7, fill=(255, 170, 60, 110))
    ch.alpha_composite(g.filter(ImageFilter.GaussianBlur(k(chama * 0.32))))
    dc = ImageDraw.Draw(ch)
    dc.polygon(gota(cx, topo - 3, chama, larg * 0.95), fill=(255, 140, 40, 255))
    dc.polygon(gota(cx, topo - 4, chama * 0.66, larg * 0.6), fill=(255, 224, 110, 255))
    dc.polygon(gota(cx, topo - 4.5, chama * 0.32, larg * 0.3), fill=(255, 252, 230, 255))
    imgs["chama"] = ch

    # fumacinha: um fio cinza ondulado que sobe do pavio
    fm, df = tela(w, h)
    pts = []
    for j in range(30):
        t = j / 29
        yv = topo - 6 - t * (chama + fumo - 6)
        xv = cx + math.sin(t * 2.6 * math.pi) * (2 + 4 * t)
        pts.append((k(xv), k(yv)))
    df.line(pts, fill=(232, 232, 236, 235), width=k(3.4), joint="curve")
    fm = fm.filter(ImageFilter.GaussianBlur(k(0.9)))
    imgs["fumaca"] = fm
    return imgs, (int(C - w / 2), int(C - py), w, h, py / h)


def gota(cx, base, alt, larg):
    """Contorno de uma chama em gota, com a base em (cx, base) e a ponta para cima (em 3x)."""
    pts = []
    for j in range(41):
        t = j / 40 * 2 * math.pi
        # gota: largura máxima perto da base, ponta afinada em cima
        u = (1 - math.cos(t)) / 2            # 0 na base, 1 na ponta
        meia = larg / 2 * math.sin(math.pi * u ** 0.7) * (1 - u) ** 0.15
        lado = 1 if t < math.pi else -1
        pts.append((k(cx + lado * meia), k(base - alt * u)))
    return pts


def segundos():
    """Palitinho fino com um confeito redondo na cauda (tingido na cor das listras)."""
    larg, comp, cauda = 2.4, 168, 30
    pad = 8
    w = 20
    h = int(comp + cauda + 2 * pad)
    py = pad + comp
    im, d = tela(w, h)
    cx = w / 2
    d.rounded_rectangle([k(cx - larg / 2), k(pad), k(cx + larg / 2), k(py + cauda)], radius=k(1), fill=(255, 255, 255, 255))
    circulo(d, cx, py + cauda - 4, 5.5, fill=(255, 255, 255, 255))
    return im, (int(C - w / 2), int(C - py), w, h, py / h)


def cereja(ambient=False):
    w = 34
    im, d = tela(w, w)
    if ambient:
        circulo(d, 17, 17, 7, outline=(205, 200, 190, 255), width=k(1.6))
        return im
    s, ds = tela(w, w)
    circulo(ds, 19, 20, 10, fill=(0, 0, 0, 160))
    im.alpha_composite(s.filter(ImageFilter.GaussianBlur(k(2))))
    d = ImageDraw.Draw(im)
    circulo(d, 17, 17, 10, fill=(178, 20, 40, 255))
    circulo(d, 16, 16, 8, fill=(214, 34, 56, 255))
    circulo(d, 13.5, 13, 2.8, fill=(255, 220, 225, 235))
    # cabinho
    d.line([(k(17), k(9)), (k(20), k(3)), (k(25), k(1.5))], fill=(84, 120, 46, 255), width=k(1.8), joint="curve")
    return im


# ---------------------------------------------------------------- XML

def t_ciclo():
    return f"(([SECOND_MILLISECOND] + {ATRASO}) % {CICLO})"


def relogio(tag, res, dim, tint="", extra="", ind="      "):
    x, y, w, h, pv = dim
    t = f' tintColor="{tint}"' if tint else ""
    return f'''{ind}<AnalogClock x="0" y="0" width="450" height="450">
{ind}  <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" pivotY="{pv:.6f}"{t}>{extra}
{ind}  </{tag}>
{ind}</AnalogClock>'''


def xml(dh, dm, ds):
    opcoes = "\n".join(
        f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>' for i, c in enumerate(CORES))
    a0, a1 = "[CONFIGURATION.accent.0]", "[CONFIGURATION.accent.1]"
    t = t_ciclo()
    # chama: apaga logo no começo do ciclo e acende de novo depois de 2,2 s
    chama = f"255 * (1 - clamp({t} * 6, 0, 1) + clamp(({t} - 2.2) * 3, 0, 1))"
    fumaca = f"200 * sin(clamp(({t} - 0.1) / 2.0, 0, 1) * 180)"
    sweep = "\n          <Sweep frequency=\"15\"/>"
    ind = "        "
    maos = []
    for tag, nome, dim in (("HourHand", "hora", dh), ("MinuteHand", "minuto", dm)):
        maos.append(relogio(tag, f"{nome}_vela", dim))
        maos.append(relogio(tag, f"{nome}_listras", dim, a1))
        maos.append(relogio(tag, f"{nome}_volume", dim))
    chamas = "\n".join(relogio(tag, f"{nome}_chama", dim, ind=ind)
                       for tag, nome, dim in (("HourHand", "hora", dh), ("MinuteHand", "minuto", dm)))
    fumos = "\n".join(relogio(tag, f"{nome}_fumaca", dim, ind=ind)
                      for tag, nome, dim in (("HourHand", "hora", dh), ("MinuteHand", "minuto", dm)))
    px0, py0, px1, py1 = PLACA
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Bolo: analógico divertido em cima de um bolo de aniversário. Gerado por tools/bolo.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Cobertura na cor escolhida, luz e espátula, mesa e prato, chantili, chocolate e granulado -->
    <Group name="bolo" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Ellipse x="{C - R_BOLO - 1}" y="{C - R_BOLO - 1}" width="{2 * R_BOLO + 2}" height="{2 * R_BOLO + 2}">
          <Fill color="{a0}"/>
        </Ellipse>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="cobertura"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="mesa"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="chantili"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="chocolate"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="granulado"/>
      </PartImage>
      <PartText x="{px0}" y="{py0 + 2}" width="{px1 - px0}" height="{py1 - py0 - 4}">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="BOLD" color="#fffaf3e4">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: só o granulado das horas em cinza -->
    <Group name="bolo_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="granulado_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Velinhas: cera creme, listras na cor escolhida, volume e pavio -->
    <Group name="velas" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{chr(10).join(maos)}
      <!-- Chamas: apagam com um sopro a cada {CICLO} s e acendem de novo -->
      <Group name="chamas" x="0" y="0" width="450" height="450">
        <Transform target="alpha" value="{chama}"/>
{chamas}
      </Group>
      <!-- Fumacinha que sobe enquanto as chamas estão apagadas -->
      <Group name="fumaca" x="0" y="0" width="450" height="450" alpha="0">
        <Transform target="alpha" value="{fumaca}"/>
{fumos}
      </Group>
{relogio("SecondHand", "segundo", ds, a1, sweep)}
      <PartImage x="208" y="208" width="34" height="34">
        <Image resource="cereja"/>
      </PartImage>
    </Group>
    <!-- Always On: velinhas em traço fino, chama em contorno apagado -->
    <Group name="velas_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{relogio("HourHand", "hora_ambient", dh)}
{relogio("HourHand", "hora_chama_ambient", dh)}
{relogio("MinuteHand", "minuto_ambient", dm)}
{relogio("MinuteHand", "minuto_chama_ambient", dm)}
      <PartImage x="208" y="208" width="34" height="34">
        <Image resource="cereja_ambient"/>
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
        "name": "Bolo",
        "style": "Analógico divertido, bolo de aniversário",
        "description": ("Um relógio de ponteiros em cima de um bolo de aniversário visto de cima, num prato de "
                        "porcelana: cobertura no sabor escolhido, borda de chantili, granulado marcando as horas e "
                        "confeitos coloridos espalhados. Os ponteiros são duas velinhas listradas com a chama acesa "
                        "na ponta e uma cereja no meio. A cada 20 segundos alguém assopra: as chamas apagam, sobe "
                        "uma fumacinha e elas acendem de novo. A data fica numa plaquinha de chocolate. 1 widget e "
                        "1 atalho de app em discos de chocolate e 5 sabores (morango, chocolate, menta, mirtilo e "
                        "caramelo), que mudam a cobertura e as listras das velas. No Always On ficam só o granulado "
                        "e as velinhas em traço fino."),
        "categories": ["Divertidas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(mesa(), "mesa", reduz=False)
    save(cobertura(), "cobertura", reduz=False)
    save(chantili(), "chantili")
    save(chocolate(), "chocolate")
    save(granulado(), "granulado")
    save(granulado(ambient=True), "granulado_ambient")
    dims = {}
    for nome, larg, comp, chama in (("hora", 16, 96, 28), ("minuto", 9, 146, 22)):
        imgs, dim = vela(larg, comp, chama)
        for parte, im in imgs.items():
            save(im, f"{nome}_{parte}")
        amb, _ = vela(larg, comp, chama, ambient=True)
        save(amb["vela"], f"{nome}_ambient")
        save(amb["chama"], f"{nome}_chama_ambient")
        dims[nome] = dim
    seg, ds = segundos()
    save(seg, "segundo")
    save(cereja(), "cereja")
    save(cereja(ambient=True), "cereja_ambient")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(dims["hora"], dims["minuto"], ds)
    # mantém os espaços de widget já gerados por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
