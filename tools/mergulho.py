#!/usr/bin/env python3
"""Gera a face Mergulho: relógio de ponteiros esportivo, de mergulhador.

Um mostrador escuro de águas profundas, com feixes de luz bem fracos vindos de cima, e
em volta o aro giratório de mergulho: escala de 60 minutos com números 10 a 50, o
triângulo de luminescência às 12 e o trecho de 0 a 15 minutos destacado. As horas são
índices grandes de luminescência (bolinhas, barras às 3, 6 e 9 e um triângulo às 12),
os ponteiros são espadas largas cheias de lume e o ponteiro de segundos, na cor de
destaque, tem o pirulito clássico. A cada 30 s sobem três bolhinhas pelo meio do
mostrador. Widget às 9 h e atalho de app às 3 h. No Always On, fundo preto e só o
contorno do lume aceso, num verde apagado, como um relógio de mergulho no escuro.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/mergulho.py
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "mergulho"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2
FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

CORES = [  # (chave, pt, en, es, destaque, aro, mostrador)
    ("cor_laranja", "Laranja", "Orange", "Naranja", "#ffff7a1f", "#ff15191f", "#ff0d1b2e"),
    ("cor_oceano", "Oceano", "Ocean", "Océano", "#ff3cb4ff", "#ff0f2752", "#ff081426"),
    ("cor_recife", "Recife", "Reef", "Arrecife", "#ff3ddc84", "#ff0e3424", "#ff08171a"),
    ("cor_vermelho", "Vermelho", "Red", "Rojo", "#ffff4a3a", "#ff2b1013", "#ff101317"),
    ("cor_amarelo", "Amarelo", "Yellow", "Amarillo", "#ffffd22e", "#ff1a1a1c", "#ff0e1012"),
]
NOME = ("Mergulho", "Dive", "Buceo")
COR_CONFIG = ("Cor do aro", "Bezel color", "Color del bisel")

R_ARO_IN = 172      # começo do aro de mergulho
R_ARO_OUT = 203     # fim do aro (depois dele, só a serrilha, que pode ser cortada)
R_IDX = 140         # centro dos índices das horas
LUME = (236, 241, 222)
METAL = (196, 201, 207)
CREME = (238, 236, 226)
LUME_AMB = (111, 168, 138)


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


def anel(r0, r1):
    """Máscara de um anel entre r0 e r1."""
    m = Image.new("L", (k(W), k(W)), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((k(C - r1), k(C - r1), k(C + r1), k(C + r1)), fill=255)
    d.ellipse((k(C - r0), k(C - r0), k(C + r0), k(C + r0)), fill=0)
    return m


# ---------------------------------------------------------------- mostrador

def sombra_mostrador():
    """Por cima da cor do mostrador (sem tint): feixes de luz fracos, vinheta e o vão do aro."""
    q = 150
    g = Image.new("RGBA", (q, q))
    px = g.load()
    for y in range(q):
        for x in range(q):
            dx, dy = (x + 0.5) / q * W - C, (y + 0.5) / q * W - C
            r = math.hypot(dx, dy) / R_ARO_IN
            # mais escuro para a borda e para baixo (mais fundo)
            a = 30 + 150 * min(1.0, r) ** 2.2 + 40 * max(0.0, dy / C)
            px[x, y] = (0, 2, 6, int(min(235, a)))
    im = g.resize((k(W), k(W)), Image.BICUBIC)
    # feixes de luz vindos de cima, bem fracos
    luz = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(luz)
    for ang, larg, a in [(-24, 16, 22), (-9, 10, 18), (6, 22, 20), (21, 12, 16), (33, 9, 12)]:
        topo = (C + ang * 2.2, -20)
        base = polar(360, 180 + ang, C + ang * 2.2, -20)
        t = math.radians(ang)
        ox, oy = math.cos(t) * larg, math.sin(t) * larg
        pts = [(topo[0] - ox * 0.4, topo[1]), (topo[0] + ox * 0.4, topo[1]),
               (base[0] + ox, base[1] + oy), (base[0] - ox, base[1] - oy)]
        d.polygon([(k(x), k(y)) for x, y in pts], fill=(170, 215, 255, a))
    luz = luz.filter(ImageFilter.GaussianBlur(k(6)))
    # feixes somem para baixo
    fade = Image.linear_gradient("L").resize((k(W), k(W)))
    fade = fade.point(lambda v: 255 - v)
    luz.putalpha(Image.composite(luz.getchannel("A"), Image.new("L", luz.size, 0), fade))
    im.alpha_composite(luz)
    # fora do mostrador fica transparente (lá entra o aro)
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).ellipse((k(C - R_ARO_IN), k(C - R_ARO_IN), k(C + R_ARO_IN), k(C + R_ARO_IN)), fill=255)
    im.putalpha(Image.composite(im.getchannel("A"), Image.new("L", im.size, 0), m))
    d = ImageDraw.Draw(im)
    # trilho dos minutos
    for mi in range(60):
        if mi % 5 == 0:
            continue
        x0, y0 = polar(158, mi * 6)
        x1, y1 = polar(165, mi * 6)
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=(200, 210, 220, 150), width=k(1.2))
    # vão escuro entre mostrador e aro
    d.ellipse((k(C - R_ARO_IN - 1), k(C - R_ARO_IN - 1), k(C + R_ARO_IN + 1), k(C + R_ARO_IN + 1)),
              outline=(0, 0, 0, 255), width=k(3))
    return im


def aro_corpo():
    """Inserto do aro em branco (recebe accent.1) e serrilha metálica escura por fora."""
    im = Image.new("RGBA", (k(W), k(W)), (255, 255, 255, 0))
    im.putalpha(anel(R_ARO_IN, R_ARO_OUT))
    return im


def aro_detalhes():
    """Sem tint, por cima do inserto: brilho, números, traços, triângulo e serrilha."""
    im, d = tela()
    # brilho do inserto: mais claro em cima, mais escuro embaixo
    g = Image.linear_gradient("L").resize((k(W), k(W)))
    claro = Image.new("RGBA", im.size, (255, 255, 255, 0))
    claro.putalpha(g.point(lambda v: int(max(0, 40 - v * 0.3))))
    escuro = Image.new("RGBA", im.size, (0, 0, 0, 0))
    escuro.putalpha(g.point(lambda v: int(max(0, (v - 110) * 0.45))))
    camada = Image.alpha_composite(claro, escuro)
    m = anel(R_ARO_IN, R_ARO_OUT)
    camada.putalpha(Image.composite(camada.getchannel("A"), Image.new("L", im.size, 0), m))
    im.alpha_composite(camada)
    d = ImageDraw.Draw(im)
    # bordas do inserto
    for r, cor in [(R_ARO_IN, (0, 0, 0, 200)), (R_ARO_OUT, (0, 0, 0, 220))]:
        d.ellipse((k(C - r), k(C - r), k(C + r), k(C + r)), outline=cor, width=k(1.6))
    # serrilha da luneta (pode ser cortada pela borda redonda)
    d.ellipse((k(C - 214), k(C - 214), k(C + 214), k(C + 214)), outline=(58, 62, 68, 255), width=k(11))
    for i in range(120):
        a = i * 3
        x0, y0 = polar(R_ARO_OUT + 1.5, a)
        x1, y1 = polar(R_ARO_OUT + 11, a)
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=(24, 26, 30, 255), width=k(1.4))
    d.ellipse((k(C - R_ARO_OUT - 1), k(C - R_ARO_OUT - 1), k(C + R_ARO_OUT + 1), k(C + R_ARO_OUT + 1)),
              outline=(150, 156, 164, 255), width=k(1.2))
    # traços: cada minuto de 1 a 14, depois só de 5 em 5 (mais pontinhos no meio)
    for mi in range(1, 60):
        if mi % 10 == 0:
            continue
        if mi < 15:
            r0, r1, lw = R_ARO_OUT - 11, R_ARO_OUT - 3, 1.8 if mi % 5 else 2.8
        elif mi % 5 == 0:
            r0, r1, lw = R_ARO_OUT - 14, R_ARO_OUT - 3, 3.2
        else:
            x, y = polar(R_ARO_OUT - 7, mi * 6)
            d.ellipse((k(x - 1.3), k(y - 1.3), k(x + 1.3), k(y + 1.3)), fill=CREME + (200,))
            continue
        x0, y0 = polar(r0, mi * 6)
        x1, y1 = polar(r1, mi * 6)
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=CREME + (255,), width=k(lw))
    # números 10 a 50, girados junto com o aro
    fonte = ImageFont.truetype(FONTE, k(17))
    for n in range(10, 60, 10):
        a = n * 6
        t = Image.new("RGBA", (k(40), k(26)), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((k(20), k(13)), str(n), font=fonte, fill=CREME + (255,), anchor="mm")
        rot = a if 90 < a < 270 else a
        if 90 < a < 270:
            rot = a + 180
        t = t.rotate(-rot, resample=Image.BICUBIC, expand=True)
        x, y = polar((R_ARO_IN + R_ARO_OUT) / 2, a)
        im.alpha_composite(t, (k(x) - t.width // 2, k(y) - t.height // 2))
    # triângulo às 12, com a pastilha de lume
    tri = [polar(R_ARO_IN + 5, 0), polar(R_ARO_OUT - 3, -6.5), polar(R_ARO_OUT - 3, 6.5)]
    d.polygon([(k(x), k(y)) for x, y in tri], fill=METAL + (255,), outline=(20, 22, 26, 255))
    x, y = polar(R_ARO_IN + 19, 0)
    d.ellipse((k(x - 4), k(y - 4), k(x + 4), k(y + 4)), fill=LUME + (255,), outline=(60, 64, 70, 255))
    return im


def zona_15():
    """Faixa fina de 0 a 15 minutos, por dentro do aro (recebe accent.0)."""
    im, d = tela()
    r = R_ARO_IN + 3
    d.arc((k(C - r), k(C - r), k(C + r), k(C + r)), -90, 0, fill=(255, 255, 255, 255), width=k(4))
    return im


# ---------------------------------------------------------------- índices

def forma_indice(d, h, cor, contorno=None, lw=1.6):
    a = h * 30
    if h == 0:
        pts = [polar(R_IDX - 14, 0), polar(R_IDX + 16, -6.2), polar(R_IDX + 16, 6.2)]
        pts = [(k(x), k(y)) for x, y in pts]
        if cor:
            d.polygon(pts, fill=cor, outline=contorno, width=k(lw))
        else:
            d.polygon(pts, outline=contorno, width=k(lw))
        return
    if h % 3 == 0:
        t = math.radians(a)
        ux, uy = math.sin(t), -math.cos(t)
        px, py = -uy, ux
        cx, cy = polar(R_IDX, a)
        L, M = 17, 7
        pts = [(cx + ux * L + px * M, cy + uy * L + py * M), (cx + ux * L - px * M, cy + uy * L - py * M),
               (cx - ux * L - px * M, cy - uy * L - py * M), (cx - ux * L + px * M, cy - uy * L + py * M)]
        pts = [(k(x), k(y)) for x, y in pts]
        if cor:
            d.polygon(pts, fill=cor, outline=contorno, width=k(lw))
        else:
            d.polygon(pts, outline=contorno, width=k(lw))
        return
    x, y = polar(R_IDX + 4, a)
    r = 10
    box = (k(x - r), k(y - r), k(x + r), k(y + r))
    if cor:
        d.ellipse(box, fill=cor, outline=contorno, width=k(lw))
    else:
        d.ellipse(box, outline=contorno, width=k(lw))


def indices():
    im, d = tela()
    sombra, ds = tela()
    for h in range(12):
        forma_indice(ds, h, (0, 0, 0, 150))
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(1.5)))
    im.alpha_composite(sombra, (k(1.2), k(2)))
    d = ImageDraw.Draw(im)
    for h in range(12):
        forma_indice(d, h, LUME + (255,), METAL + (255,), 2.2)
    return im


def indices_ambient():
    im, d = tela((0, 0, 0, 255))
    for h in range(12):
        forma_indice(d, h, None, LUME_AMB + (255,), 1.6)
    return im


# ---------------------------------------------------------------- ponteiros

def espada(larg, ponta, cauda, ambient=False):
    """Ponteiro em espada: moldura de metal e lume por dentro. Devolve imagem, (w, h), pivotY."""
    w, h = larg + 6, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, py = w / 2, ponta
    m = larg / 2
    corpo = [(cx, 2), (cx + m, 2 + ponta * 0.18), (cx + m * 0.72, py), (cx + 3, h - 2),
             (cx - 3, h - 2), (cx - m * 0.72, py), (cx - m, 2 + ponta * 0.18)]
    lume = [(cx, 2 + 7), (cx + m - 3.2, 2 + ponta * 0.2), (cx + m * 0.72 - 3, py - 26),
            (cx - m * 0.72 + 3, py - 26), (cx - m + 3.2, 2 + ponta * 0.2)]
    if ambient:
        d.polygon([(k(x), k(y)) for x, y in lume], outline=LUME_AMB + (255,), width=k(1.8))
        return im, (w, h), py / h
    d.polygon([(k(x), k(y)) for x, y in corpo], fill=METAL + (255,), outline=(14, 18, 24, 255))
    d.polygon([(k(x), k(y)) for x, y in lume], fill=LUME + (255,))
    d.line((k(cx), k(12), k(cx), k(py - 30)), fill=(206, 212, 196, 255), width=k(0.8))
    return im, (w, h), py / h


def segundos():
    """Ponteiro de segundos com pirulito (branco: recebe accent.0)."""
    ponta, cauda = 158, 38
    w, h = 22, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    d.line((k(cx), k(2), k(cx), k(h - 10)), fill=(255, 255, 255, 255), width=k(2.2))
    yb = 40
    d.ellipse((k(cx - 8), k(yb - 8), k(cx + 8), k(yb + 8)), fill=(255, 255, 255, 255))
    d.rounded_rectangle((k(cx - 3), k(h - 22), k(cx + 3), k(h - 2)), radius=k(3), fill=(255, 255, 255, 255))
    return im, (w, h), ponta / h


def segundos_lume():
    """Lume dentro do pirulito (sem tint)."""
    ponta, cauda = 158, 38
    w, h = 22, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, yb = w / 2, 40
    d.ellipse((k(cx - 5), k(yb - 5), k(cx + 5), k(yb + 5)), fill=LUME + (255,))
    return im, (w, h), ponta / h


def bolha():
    w = 16
    im = Image.new("RGBA", (k(w), k(w)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((k(1), k(1), k(w - 1), k(w - 1)), fill=(160, 215, 255, 50), outline=(215, 240, 255, 210), width=k(1.3))
    d.ellipse((k(4), k(3.5), k(7.5), k(7)), fill=(255, 255, 255, 220))
    return im


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, extra="", variante=""):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    return (f'        <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n{variante}        </{tag}>')


# Bolhas: ciclo de 30 s, sobem durante 3,5 s a partir do segundo 4 e do 34.
BOLHAS = [  # (x inicial, tamanho, atraso em s, balanço)
    (232, 12, 0.0, 4),
    (219, 9, 0.45, 3),
    (238, 7, 0.9, 3),
]


def xml_bolhas():
    linhas = []
    for x, tam, atraso, bal in BOLHAS:
        t = f"(([SECOND_MILLISECOND] % 30) - {4 + atraso:g})"
        y0 = 330
        linhas.append(f'''      <PartImage x="{x}" y="{y0}" width="{tam}" height="{tam}" alpha="0">
        <Image resource="bolha"/>
        <Transform target="y" value="{y0} - 215 * clamp({t} / 3.5, 0, 1)"/>
        <Transform target="x" value="{x} + {bal} * sin({t} * 5)"/>
        <Transform target="alpha" value="230 * clamp({t} * 4, 0, 1) * clamp((3.5 - {t}) * 2, 0, 1)"/>
      </PartImage>''')
    return "\n".join(linhas)


def xml(m):
    hora, minuto, seg, seg_lume, hora_a, minuto_a = m
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>'
                       for i, c in enumerate(CORES))
    sweep = '          <Sweep frequency="15"/>\n'
    cheio = 'x="0" y="0" width="450" height="450"'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Mergulho: analógico esportivo de mergulhador. Gerado por tools/mergulho.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_aro" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Mostrador, aro de mergulho e índices de lume (modo normal) -->
    <Group name="mostrador" {cheio}>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw {cheio}>
        <Ellipse x="50" y="50" width="350" height="350">
          <Fill color="[CONFIGURATION.accent.2]"/>
        </Ellipse>
      </PartDraw>
      <PartImage {cheio}>
        <Image resource="sombra"/>
      </PartImage>
      <PartImage {cheio} tintColor="[CONFIGURATION.accent.1]">
        <Image resource="aro"/>
      </PartImage>
      <PartImage {cheio}>
        <Image resource="aro_detalhes"/>
      </PartImage>
      <PartImage {cheio} tintColor="[CONFIGURATION.accent.0]">
        <Image resource="zona"/>
      </PartImage>
      <PartImage {cheio}>
        <Image resource="indices"/>
      </PartImage>
    </Group>
    <!-- Always On: só o contorno do lume, em verde apagado -->
    <Group name="mostrador_ambient" {cheio} alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage {cheio}>
        <Image resource="indices_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Três bolhinhas sobem pelo meio a cada 30 s -->
    <Group name="bolhas" {cheio}>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{xml_bolhas()}
    </Group>
    <!-- Ponteiros em espada com lume (modo normal) -->
    <Group name="ponteiros" {cheio}>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock {cheio}>
{mao("HourHand", "hora", hora)}
{mao("MinuteHand", "minuto", minuto)}
      </AnalogClock>
      <AnalogClock {cheio}>
{mao("SecondHand", "segundo", seg, ' tintColor="[CONFIGURATION.accent.0]"', sweep)}
      </AnalogClock>
      <AnalogClock {cheio}>
{mao("SecondHand", "segundo_lume", seg_lume, "", sweep)}
      </AnalogClock>
      <PartDraw x="214" y="214" width="22" height="22">
        <Ellipse x="1" y="1" width="20" height="20">
          <Fill color="[CONFIGURATION.accent.0]"/>
          <Stroke color="#ff0a0e14" thickness="1.5"/>
        </Ellipse>
      </PartDraw>
      <PartDraw x="221" y="221" width="8" height="8">
        <Ellipse x="0" y="0" width="8" height="8">
          <Fill color="#ffc4c9cf"/>
        </Ellipse>
      </PartDraw>
    </Group>
    <!-- Always On: ponteiros só com o contorno do lume -->
    <Group name="ponteiros_ambient" {cheio} alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <AnalogClock {cheio}>
{mao("HourHand", "hora_ambient", hora_a)}
{mao("MinuteHand", "minuto_ambient", minuto_a)}
      </AnalogClock>
      <PartDraw x="219" y="219" width="12" height="12">
        <Ellipse x="1" y="1" width="10" height="10">
          <Stroke color="#ff6fa88a" thickness="2"/>
        </Ellipse>
      </PartDraw>
    </Group>
  </Scene>
</WatchFace>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_aro">{COR_CONFIG[i]}</string>']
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
        "name": "Mergulho",
        "style": "Analógico esportivo, mergulho",
        "description": ("Um relógio de ponteiros de mergulhador: mostrador escuro de águas profundas, com feixes "
                        "de luz bem fracos vindos de cima, e o aro de mergulho em volta, com a escala de 60 minutos, "
                        "o triângulo às 12 e o trecho de 0 a 15 minutos destacado. As horas são índices grandes de "
                        "luminescência (bolinhas, barras às 3, 6 e 9 e um triângulo às 12), os ponteiros são espadas "
                        "cheias de lume e os segundos têm o pirulito clássico na cor de destaque. A cada 30 s sobem "
                        "três bolhinhas pelo meio do mostrador. Widget às 9 h e atalho de app às 3 h. 5 combinações "
                        "de destaque, aro e mostrador (laranja, oceano, recife, vermelho e amarelo). No Always On, "
                        "fundo preto e só o contorno do lume aceso, em verde apagado."),
        "categories": ["Esportivas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(sombra_mostrador(), "sombra")
    save(aro_corpo(), "aro")
    save(aro_detalhes(), "aro_detalhes")
    save(zona_15(), "zona")
    save(indices(), "indices")
    save(indices_ambient(), "indices_ambient")
    save(bolha(), "bolha")
    m = []
    for nome, img in [("hora", espada(22, 98, 20)), ("minuto", espada(16, 146, 22)),
                      ("segundo", segundos()), ("segundo_lume", segundos_lume()),
                      ("hora_ambient", espada(22, 98, 20, True)), ("minuto_ambient", espada(16, 146, 22, True))]:
        im, (w, h), p = img
        save(im, nome)
        m.append((w, h, p))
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
