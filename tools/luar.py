#!/usr/bin/env python3
"""Gera a face Luar: relógio clássico de ponteiros com a fase da lua.

Mostrador de "sunburst" (raios finos que pegam a luz) na cor escolhida, índices de metal
aplicados, dois pequenos mostradores rebaixados às 9 e às 3 (widget e atalho de app) e, às 6,
a janela da fase da lua dos relógios clássicos: um disco de céu estrelado com duas luas de
metal gira devagar atrás da janela, e as duas "corcovas" da janela escondem a lua aos poucos.
O disco gira [MOON_PHASE_POSITION] * 180 / 29.5 graus: meia volta por lunação, lua cheia no
meio da janela e lua nova escondida atrás das corcovas.

Camadas (de baixo para cima): fundo liso na cor do mostrador (PartDraw), disco da lua (céu,
luas pintadas pelo tintColor e crateras), um remendo na cor do mostrador com o furo da janela
(esconde o resto do disco), a textura do sunburst com o mesmo furo, aro da janela, índices,
widgets e ponteiros.
No Always On: fundo preto, índices e janela só em contorno cinza e ponteiros cinza.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/luar.py
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "luar"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, metal, mostrador)
    ("cor_meia_noite", "Meia-noite", "Midnight", "Medianoche", "#ffe4c372", "#ff13284f"),
    ("cor_grafite", "Grafite", "Graphite", "Grafito", "#ffdfe4ea", "#ff25282d"),
    ("cor_bordo", "Bordô", "Burgundy", "Burdeos", "#ffefb092", "#ff4a1524"),
    ("cor_floresta", "Floresta", "Forest", "Bosque", "#ffdcc27e", "#ff10392b"),
    ("cor_gelo", "Gelo", "Ice", "Hielo", "#ffeef3f8", "#ff27465f"),
]
NOME = ("Luar", "Moonlight", "Luz de luna")
COR_CONFIG = ("Cores", "Colors", "Colores")
ESPACOS = [("Esquerda", "Left", "Izquierda"), ("Atalho de app", "App shortcut", "Acceso directo")]

# Janela da lua: disco com centro D, céu de raio R_DISCO; luas na órbita R_ORB com raio R_LUA.
DX, DY = C, 338
R_DISCO = 78
R_JANELA = 70
R_ORB = 47
R_LUA = 19
R_CORCOVA = 24
SUB = [(C - 112, C), (C + 112, C)]   # centros dos mostradores rebaixados (9 h e 3 h)
R_SUB = 50
CREME = (238, 230, 212)
CINZA_A = (120, 120, 124)            # Always On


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


# ---------------------------------------------------------------- janela da lua

def mascara_janela(ox=0, oy=0, w=W, h=W, folga=0.0):
    """Máscara (L, em 3x) da janela: dentro do círculo, acima da linha das corcovas, sem as corcovas."""
    m = Image.new("L", (k(w), k(h)), 0)
    d = ImageDraw.Draw(m)
    cx, cy = DX - ox, DY - oy
    r = R_JANELA + folga
    d.pieslice((k(cx - r), k(cy - r), k(cx + r), k(cy + r)), 180, 360, fill=255)
    for sx in (-1, 1):
        circ(d, cx + sx * R_ORB, cy, R_CORCOVA - folga, fill=0)
    # o miolo entre as corcovas desce um pouco, como nas janelas clássicas
    d.pieslice((k(cx - R_ORB + R_CORCOVA - folga), k(cy - 10), k(cx + R_ORB - R_CORCOVA + folga), k(cy + 10 + 2 * folga)),
               0, 180, fill=255)
    return m


def contorno_janela(d, cor, largura, ox=0, oy=0):
    """Contorno da janela (arco de cima, as duas corcovas e o miolo)."""
    cx, cy = DX - ox, DY - oy
    r = R_JANELA
    d.arc((k(cx - r), k(cy - r), k(cx + r), k(cy + r)), 180, 360, fill=cor, width=k(largura))
    for sx in (-1, 1):
        hx = cx + sx * R_ORB
        # arco da corcova acima da linha de base
        d.arc((k(hx - R_CORCOVA), k(cy - R_CORCOVA), k(hx + R_CORCOVA), k(cy + R_CORCOVA)), 180, 360,
              fill=cor, width=k(largura))
        # pé da corcova até o aro
        x0, x1 = (hx + sx * R_CORCOVA, cx + sx * r)
        d.line((k(min(x0, x1)), k(cy), k(max(x0, x1)), k(cy)), fill=cor, width=k(largura))
    e = R_ORB - R_CORCOVA
    d.arc((k(cx - e), k(cy - 10), k(cx + e), k(cy + 10)), 0, 180, fill=cor, width=k(largura))


def disco_ceu():
    """Céu do disco: azul da noite, estrelas e um leve degradê para o centro."""
    w = 2 * R_DISCO
    im, d = tela((0, 0, 0, 0), w, w)
    c = R_DISCO
    circ(d, c, c, R_DISCO, fill=(10, 18, 44, 255))
    glow, dg = tela((0, 0, 0, 0), w, w)
    circ(dg, c - R_ORB, c, 30, fill=(60, 90, 160, 90))
    circ(dg, c + R_ORB, c, 30, fill=(60, 90, 160, 90))
    im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(k(12))))
    d = ImageDraw.Draw(im)
    rnd = random.Random(11)
    for _ in range(46):
        a = rnd.uniform(0, 360)
        r = rnd.uniform(14, R_DISCO - 4)
        x, y = polar(r, a, c, c)
        if any(math.hypot(x - (c + s * R_ORB), y - c) < R_LUA + 4 for s in (-1, 1)):
            continue
        tam = rnd.choice([0.7, 0.9, 1.1, 1.5])
        alfa = rnd.randint(150, 255)
        if tam > 1.3:  # estrelinha de 4 pontas
            for dx, dy in ((1, 0), (0, 1)):
                d.line((k(x - 3 * dx), k(y - 3 * dy), k(x + 3 * dx), k(y + 3 * dy)), fill=CREME + (alfa,), width=k(0.6))
        circ(d, x, y, tam, fill=CREME + (alfa,))
    return im


def luas(parte):
    """As duas luas do disco (à esquerda e à direita: com o disco parado, lua nova). "luz": branca, pintada pelo tintColor;
    "relevo": crateras e sombra de volume, sem cor."""
    w = 2 * R_DISCO
    im, d = tela((0, 0, 0, 0), w, w)
    c = R_DISCO
    rnd = random.Random(5)
    for s in (-1, 1):
        cx, cy = c + s * R_ORB, c
        if parte == "luz":
            circ(d, cx, cy, R_LUA, fill=(255, 255, 255, 255))
            continue
        camada, dc = tela((0, 0, 0, 0), w, w)
        # sombra de volume na borda, crateras e um rostinho discreto de "mares"
        for i in range(10):
            circ(dc, cx, cy, R_LUA - i * 0.6, outline=(60, 40, 10, 14), width=k(0.6))
        for _ in range(7):
            a = rnd.uniform(0, 360)
            r = rnd.uniform(0, R_LUA - 6)
            x, y = polar(r, a, cx, cy)
            rr = rnd.uniform(1.6, 4.2)
            circ(dc, x, y, rr, fill=(70, 48, 16, 60))
            circ(dc, x + 0.5, y + 0.6, rr * 0.7, fill=(255, 255, 255, 40))
        circ(dc, cx - 5, cy - 6, 6, fill=(255, 255, 255, 50))
        mask = Image.new("L", im.size, 0)
        circ(ImageDraw.Draw(mask), cx, cy, R_LUA, fill=255)
        camada.putalpha(ImageChops.multiply(camada.getchannel("A"), mask))
        im = Image.alpha_composite(im, camada)
    if parte != "luz":
        return im.filter(ImageFilter.GaussianBlur(k(0.3)))
    return im


def remendo():
    """Quadrado branco (recebe a cor do mostrador) com o furo da janela: esconde o disco."""
    ox, oy = int(DX - R_DISCO - 6), int(DY - R_DISCO - 6)
    w = 2 * R_DISCO + 12
    im = Image.new("RGBA", (k(w), k(w)), (255, 255, 255, 255))
    furo = mascara_janela(ox, oy, w, w)
    im.putalpha(ImageChops.invert(furo))
    return im, (ox, oy, w)


# ---------------------------------------------------------------- mostrador

def sunburst():
    """Textura do mostrador (por cima da cor): raios finos claros e escuros, luz que bate em
    cima à esquerda, vinheta na borda, os mostradores rebaixados, a trilha dos minutos e o
    furo da janela da lua com sombra interna."""
    n = W  # em 1x (a textura é suave)
    ang = Image.new("L", (n, n))
    rad = Image.new("L", (n, n))
    pa, pr = ang.load(), rad.load()
    for y in range(n):
        for x in range(n):
            a = math.atan2(y - C, x - C)
            pa[x, y] = int((math.degrees(a) % 360) / 360 * 255)
            pr[x, y] = min(255, int(math.hypot(x - C, y - C)))
    im = Image.new("RGBA", (n, n))
    ip = im.load()
    rnd = random.Random(3)
    fios = [rnd.uniform(-1, 1) for _ in range(720)]
    for y in range(n):
        for x in range(n):
            a = math.atan2(y - C, x - C)
            r = pr[x, y]
            fio = fios[int((math.degrees(a) % 360) * 2) % 720] * 0.35
            luz = 0.55 * math.cos(2 * (a + math.radians(135))) + fio   # sunburst: duas faixas de luz
            viny = max(0.0, (r - 150) / 75) ** 1.6
            if luz > 0:
                cor = (255, 255, 255, int(min(255, 34 * luz)))
            else:
                cor = (0, 0, 0, int(min(255, -48 * luz)))
            if viny > 0:
                sa = cor[3] / 255
                va = min(1.0, viny * 0.6)
                out_a = va + sa * (1 - va)
                cor = tuple(int(cor[i] * sa * (1 - va) / out_a) for i in range(3)) + (int(out_a * 255),)
            ip[x, y] = cor
    im = im.resize((k(W), k(W)), Image.BICUBIC)
    d = ImageDraw.Draw(im)
    # mostradores rebaixados: guilhochê de anéis, sombra em cima e brilho embaixo
    for sx, sy in SUB:
        sombra, ds = tela()
        circ(ds, sx, sy, R_SUB, fill=(0, 0, 0, 70))
        im = Image.alpha_composite(im, sombra)
        d = ImageDraw.Draw(im)
        for i in range(2, R_SUB, 3):
            circ(d, sx, sy, i, outline=(255, 255, 255, 14), width=k(0.7))
        d.arc((k(sx - R_SUB), k(sy - R_SUB), k(sx + R_SUB), k(sy + R_SUB)), 200, 340, fill=(0, 0, 0, 120), width=k(2.2))
        d.arc((k(sx - R_SUB), k(sy - R_SUB), k(sx + R_SUB), k(sy + R_SUB)), 20, 160, fill=(255, 255, 255, 60), width=k(1.4))
    # trilha dos minutos (impressa, cor de creme)
    for m in range(60):
        if m % 5 == 0:
            x0, y0 = polar(197, m * 6)
            x1, y1 = polar(207, m * 6)
            d.line((k(x0), k(y0), k(x1), k(y1)), fill=CREME + (230,), width=k(1.8))
        else:
            x, y = polar(202, m * 6)
            circ(d, x, y, 1.1, fill=CREME + (170,))
    circ(d, C, C, 193, outline=CREME + (90,), width=k(0.8))
    # furo da janela, com sombra interna (fica por cima do disco)
    furo = mascara_janela()
    sombra_int, dsi = tela()
    dsi.rectangle((0, 0, k(W), k(W)), fill=(0, 0, 0, 200))
    sombra_int.putalpha(ImageChops.invert(furo))
    sombra_int = sombra_int.filter(ImageFilter.GaussianBlur(k(3)))
    sombra_int.putalpha(ImageChops.multiply(sombra_int.getchannel("A"), furo))
    a = im.getchannel("A")
    im.putalpha(ImageChops.multiply(a, ImageChops.invert(furo)))
    im = Image.alpha_composite(im, sombra_int)
    return im


def aro_janela():
    """Aro de metal da janela (branco, pintado pelo tintColor)."""
    im, d = tela()
    contorno_janela(d, (255, 255, 255, 255), 2.4)
    return im


def indices(parte):
    """Índices aplicados (bastões). Sem 3, 6 e 9: lá ficam os mostradores e a janela.
    "metal": branco (tintColor); "bisel": meia face escura e um fio de brilho, sem cor;
    "ambient": só o contorno cinza."""
    im, d = tela()
    for h in range(12):
        if h in (3, 6, 9):
            continue
        a = h * 30
        pares = [-5.5, 5.5] if h == 0 else [0]
        for off in pares:
            larg = 3.8
            r0, r1 = 158, 190
            pts = []
            for r, s in ((r0, -1), (r1, -1), (r1, 1), (r0, 1)):
                x, y = polar(r, a)
                t = math.radians(a)
                px, py = math.cos(t), math.sin(t)
                pts.append((x + (s * larg + off) * px, y + (s * larg + off) * py))
            kp = [(k(x), k(y)) for x, y in pts]
            if parte == "metal":
                d.polygon(kp, fill=(255, 255, 255, 255))
            elif parte == "sombra":
                d.polygon([(x + k(1.2), y + k(1.8)) for x, y in kp], fill=(0, 0, 0, 150))
            elif parte == "bisel":
                meio = [pts[0], pts[1], ((pts[1][0] + pts[2][0]) / 2, (pts[1][1] + pts[2][1]) / 2),
                        ((pts[0][0] + pts[3][0]) / 2, (pts[0][1] + pts[3][1]) / 2)]
                d.polygon([(k(x), k(y)) for x, y in meio], fill=(0, 0, 0, 80))
                d.line([kp[2], kp[3]], fill=(255, 255, 255, 120), width=k(0.6))
            else:
                d.polygon(kp, outline=CINZA_A + (255,), width=k(1.4))
    if parte == "sombra":
        im = im.filter(ImageFilter.GaussianBlur(k(1.2)))
    if parte == "ambient":
        contorno_janela(d, (90, 90, 96, 255), 1.4)
    return im


# ---------------------------------------------------------------- ponteiros

def folha(ponta, cauda, larg, parte):
    """Ponteiro em folha (feuille). "metal" branco (tintColor), "bisel" metade escura,
    "sombra" projetada, "ambient" cinza com contorno claro."""
    w = int(2 * larg + 8)
    h = ponta + cauda
    cx, py = w / 2, ponta
    pts = []
    for i in range(21):
        t = i / 20
        y = py - t * (ponta - 3)
        x = larg * math.sin(math.pi * (t ** 0.75)) ** 0.9
        pts.append((x, y))
    direita = [(cx + x, y) for x, y in pts]
    esquerda = [(cx - x, y) for x, y in reversed(pts)]
    rabo = [(cx - 2.2, py + cauda - 3), (cx + 2.2, py + cauda - 3)]
    contorno = esquerda + direita[1:] + list(reversed(rabo))
    im, d = tela(w=w, h=h)
    kp = [(k(x), k(y)) for x, y in contorno]
    if parte == "metal":
        d.polygon(kp, fill=(255, 255, 255, 255))
        circ(d, cx, py, 6, fill=(255, 255, 255, 255))
    elif parte == "bisel":
        d.polygon([(k(x), k(y)) for x, y in direita + [(cx, py + cauda - 3)]], fill=(0, 0, 0, 85))
        d.line([(k(cx), k(py)), (k(cx), k(6))], fill=(0, 0, 0, 110), width=k(0.7))
    elif parte == "sombra":
        d.polygon([(x + k(2), y + k(3)) for x, y in kp], fill=(0, 0, 0, 140))
        im = im.filter(ImageFilter.GaussianBlur(k(1.6)))
    else:
        d.polygon(kp, fill=(70, 70, 74, 255), outline=(190, 190, 196, 255), width=k(1.4))
        circ(d, cx, py, 6, fill=(70, 70, 74, 255), outline=(190, 190, 196, 255), width=k(1.4))
    return im, (w, h), py / h


def segundo():
    """Segundos: agulha fina cor de creme com contrapeso em forma de lua crescente."""
    w, ponta, cauda = 22, 196, 40
    h = ponta + cauda
    cx, py = w / 2, ponta
    im, d = tela(w=w, h=h)
    d.line((k(cx), k(4), k(cx), k(py + cauda - 18)), fill=CREME + (255,), width=k(1.4))
    cy = py + cauda - 11
    circ(d, cx, cy, 7.5, fill=CREME + (255,))
    circ(d, cx + 3.2, cy - 2.2, 6.2, fill=(0, 0, 0, 0))
    circ(d, cx, py, 4, fill=CREME + (255,))
    return im, (w, h), py / h


def centro(ambient=False):
    w = 20
    im, d = tela(w=w, h=w)
    if ambient:
        circ(d, w / 2, w / 2, 4.5, fill=(70, 70, 74, 255), outline=(190, 190, 196, 255), width=k(1.2))
    else:
        circ(d, w / 2, w / 2, 3.4, fill=(40, 36, 30, 255))
    return im


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, extra="", variante=""):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    return (f'      <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n{variante}      </{tag}>')


def xml(m, rem):
    ox, oy, rw = rem
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    metal = ' tintColor="[CONFIGURATION.accent.0]"'
    fundo = ' tintColor="[CONFIGURATION.accent.1]"'
    sweep = '        <Sweep frequency="15"/>\n'
    giro = '        <Transform target="angle" value="[MOON_PHASE_POSITION] * 180 / 29.5"/>\n'
    dx, dy, dw = int(DX - R_DISCO), int(DY - R_DISCO), 2 * R_DISCO

    def disco(res, extra=""):
        return (f'      <PartImage x="{dx}" y="{dy}" width="{dw}" height="{dw}" pivotX="0.5" pivotY="0.5"{extra}>\n'
                f'{giro}        <Image resource="{res}"/>\n      </PartImage>')

    def camada(res, extra="", x=0, y=0, w=450, h=450):
        return (f'      <PartImage x="{x}" y="{y}" width="{w}" height="{h}"{extra}>\n'
                f'        <Image resource="{res}"/>\n      </PartImage>')

    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Luar: relógio clássico de ponteiros com a fase da lua. Gerado por tools/luar.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Mostrador: cor lisa, disco da lua girando atrás da janela, remendo com o furo e textura -->
    <Group name="mostrador" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Rectangle x="0" y="0" width="450" height="450">
          <Fill color="[CONFIGURATION.accent.1]"/>
        </Rectangle>
      </PartDraw>
{disco("lua_ceu")}
{disco("lua_luz", metal)}
{disco("lua_relevo")}
{camada("remendo", fundo, ox, oy, rw, rw)}
{camada("sunburst")}
{camada("aro_janela", metal)}
{camada("indices_sombra")}
{camada("indices", metal)}
{camada("indices_bisel")}
    </Group>
    <!-- Always On: índices e janela só em contorno -->
    <Group name="mostrador_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{camada("indices_ambient")}
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Ponteiros em folha de metal, com sombra e bisel, e a agulha dos segundos -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_sombra", m["hora"])}
{mao("MinuteHand", "minuto_sombra", m["minuto"])}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", m["hora"], metal)}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_bisel", m["hora"])}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("MinuteHand", "minuto", m["minuto"], metal)}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("MinuteHand", "minuto_bisel", m["minuto"])}
{mao("SecondHand", "segundo", m["segundo"], "", sweep)}
      </AnalogClock>
      <PartImage x="215" y="215" width="20" height="20">
        <Image resource="centro"/>
      </PartImage>
    </Group>
    <!-- Always On: ponteiros cinza com contorno claro, sem segundos -->
    <Group name="ponteiros_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_ambient", m["hora"])}
{mao("MinuteHand", "minuto_ambient", m["minuto"])}
      </AnalogClock>
      <PartImage x="215" y="215" width="20" height="20">
        <Image resource="centro_ambient"/>
      </PartImage>
    </Group>
  </Scene>
</WatchFace>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_destaque">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
    linhas += [f'  <string name="espaco_{n}">{e[i]}</string>' for n, e in enumerate(ESPACOS)]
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
        "name": "Luar",
        "style": "Analógico clássico, fase da lua",
        "description": ("Um relógio clássico de fase da lua: mostrador sunburst que pega a luz, índices de metal "
                        "aplicados e ponteiros em folha. Às 6 horas fica a janela da lua: um disco de céu estrelado "
                        "com duas luas de metal gira devagar atrás dela, e as corcovas da janela vão escondendo a "
                        "lua conforme a fase de verdade (lua cheia no meio, lua nova escondida). Às 9 e às 3 há "
                        "dois mostradores rebaixados com 1 widget e 1 atalho de app. São 5 combinações de "
                        "mostrador e metal (meia-noite, grafite, bordô, floresta e gelo), e no Always On ficam só "
                        "os índices e a janela em contorno e os ponteiros em cinza."),
        "categories": ["Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(disco_ceu(), "lua_ceu")
    save(luas("luz"), "lua_luz")
    save(luas("relevo"), "lua_relevo")
    rem, info = remendo()
    save(rem, "remendo")
    save(sunburst(), "sunburst")
    save(aro_janela(), "aro_janela")
    for parte, nome in (("metal", "indices"), ("sombra", "indices_sombra"), ("bisel", "indices_bisel"),
                        ("ambient", "indices_ambient")):
        save(indices(parte), nome)
    save(centro(), "centro")
    save(centro(True), "centro_ambient")
    m = {}
    for nome, (ponta, cauda, larg) in (("hora", (112, 22, 9)), ("minuto", (172, 26, 7))):
        for parte, suf in (("metal", ""), ("bisel", "_bisel"), ("sombra", "_sombra"), ("ambient", "_ambient")):
            im, (w, h), p = folha(ponta, cauda, larg, parte)
            save(im, nome + suf)
        m[nome] = (w, h, p)
    im, (w, h), p = segundo()
    save(im, "segundo")
    m["segundo"] = (w, h, p)
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(m, info)
    # mantém os espaços de widget já gerados por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
