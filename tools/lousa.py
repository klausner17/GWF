#!/usr/bin/env python3
"""Gera a face Lousa: relógio digital clássico, a hora escrita a giz numa lousa de café.

Uma lousa redonda com moldura de madeira torneada. No alto, uma xícara de café desenhada
a giz colorido, com três fiozinhos de vapor. No meio, a hora escrita à mão em giz (traço
único com falhas de giz), um sublinhado em onda e a data. Embaixo, um widget e o atalho
de app, cada um num contorno feito a giz, como os quadros de preço de um cardápio.
A cada 20 segundos o vapor sobe e some por 3 s, e volta devagar.
No Always On, fundo preto, a hora em traço fino cinza, a data e o contorno da xícara.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/lousa.py
"""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "lousa"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, giz da hora, lousa, giz colorido)
    ("cor_verde", "Verde", "Green", "Verde", "#fff4f1e4", "#ff1e3a2e", "#ffffd27a"),
    ("cor_grafite", "Grafite", "Graphite", "Grafito", "#fff2f2f0", "#ff26292b", "#ffff9fb4"),
    ("cor_ardosia", "Ardósia", "Slate", "Pizarra azul", "#ffeef3fb", "#ff1c2a3c", "#ff9fe0ff"),
    ("cor_amarelo", "Giz amarelo", "Yellow chalk", "Tiza amarilla", "#ffffe38a", "#ff1e3a2e", "#fff4f1e4"),
    ("cor_rosa", "Giz rosa", "Pink chalk", "Tiza rosa", "#ffffb6c8", "#ff2a2427", "#ffbfe6ff"),
]
NOME = ("Lousa", "Chalkboard", "Pizarra")
COR_CONFIG = ("Cor do giz", "Chalk color", "Color de la tiza")

R_LOUSA = 197                       # raio da lousa (a moldura vai daí até a borda)
PASSO, CH, DOIS = 52, 84, 24        # largura do algarismo, altura, largura dos dois pontos
DW, DH = 32, 60                     # caixa do traço dentro do algarismo
OX, OY = (PASSO - DW) / 2 + 1, (CH - DH) / 2
Y_HORA = 158
Y_DATA = 262
XIC = (175, 58, 100, 90)            # caixa da xícara: x, y, largura, altura
VAPOR = [(204, 0), (225, 1), (246, 2)]   # x do fio de vapor e semente
VAPOR_Y, VAPOR_H = 48, 50
SLOT_E = (124, 304, 100, 72)        # widget (caixa)
SLOT_A = (258, 312, 56, 56)         # atalho de app
CICLO, SOBE, ATRASO = 20, 3.0, 6    # vapor sobe 3 s a cada 20 s (no segundo 34 da prévia)


def k(v):
    return int(round(v * S))


def save(img, name, reduz=True):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    if reduz:
        img = img.resize((img.width // S, img.height // S), Image.LANCZOS)
    img.save(p)


def arco(cx, cy, rx, ry, a0, a1, n=40):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def giz(mascara, semente, forte=1.0):
    """Transforma uma máscara lisa (1x) em traço de giz: grão, falhas e borda irregular.
    Devolve a máscara alfa (L)."""
    rnd = np.random.default_rng(semente)
    m = np.asarray(mascara, dtype=np.float32) / 255
    h, w = m.shape
    grao = rnd.random((h, w)).astype(np.float32)
    # falhas maiores: ruído em baixa resolução ampliado
    grosso = rnd.random((max(2, h // 3), max(2, w // 3))).astype(np.float32)
    grosso = np.asarray(Image.fromarray((grosso * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                        dtype=np.float32) / 255
    a = m * (0.5 + 0.5 * grao) * (0.62 + 0.38 * grosso)
    a = np.where(grao < 0.1 * forte, a * 0.25, a)
    a = np.clip(a * 1.25, 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8))


def pincel(pontos, w, h, largura, semente, tremor=0.7):
    """Polilinhas desenhadas em 3x com um tremido de mão; devolve a máscara já em 1x."""
    m = Image.new("L", (k(w), k(h)), 0)
    d = ImageDraw.Draw(m)
    rnd = random.Random(semente)
    for linha in pontos:
        f1, f2 = rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)
        pts = []
        for i, (x, y) in enumerate(linha):
            t = i / max(1, len(linha) - 1)
            pts.append((k(x + tremor * math.sin(f1 + t * 7)), k(y + tremor * math.cos(f2 + t * 6))))
        d.line(pts, fill=255, width=k(largura), joint="curve")
        for p in (pts[0], pts[-1]):
            r = k(largura) / 2
            d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=255)
    return m.resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- algarismos

def tracos(ch):
    """Traço único de cada algarismo, escrito à mão, na caixa DW x DH."""
    w, h = DW, DH
    if ch == "0":
        return [arco(w / 2, h / 2, w / 2, h / 2, -100, 268, 70)]
    if ch == "1":
        return [[(w * 0.18, h * 0.22), (w * 0.6, 0), (w * 0.58, h)]]
    if ch == "2":
        return [arco(w / 2, w * 0.52, w / 2, w * 0.52, 195, 360 + 30) + [(w * 0.04, h), (w * 1.02, h * 0.98)]]
    if ch == "3":
        r1, r2 = h * 0.23, h * 0.27
        return [arco(w / 2, r1, w * 0.44, r1, 205, 445) + arco(w / 2, h - r2, w / 2, r2, 275, 515)]
    if ch == "4":
        return [[(w * 0.7, h), (w * 0.72, 0), (0, h * 0.66), (w * 1.02, h * 0.66)]]
    if ch == "5":
        r = h * 0.3
        return [[(w * 0.95, 0), (w * 0.12, h * 0.02), (w * 0.05, h * 0.44)] + arco(w / 2, h - r, w / 2, r, 228, 505)[2:]]
    if ch == "6":
        r = w / 2
        topo = [(w * 0.88, h * 0.03), (w * 0.42, h * 0.12), (w * 0.1, h * 0.42), (0, h - r)]
        return [topo + arco(w / 2, h - r, r, r, 180, 535, 70)[1:]]
    if ch == "7":
        return [[(0, h * 0.02), (w, 0), (w * 0.34, h)], [(w * 0.2, h * 0.5), (w * 0.8, h * 0.48)]]
    if ch == "8":
        r1, r2 = h * 0.22, h * 0.28
        return [arco(w / 2, r1, w * 0.42, r1, 90, 450, 50) + arco(w / 2, h - r2, w / 2, r2, -90, 270, 60)]
    if ch == "9":
        r = w / 2
        return [arco(w / 2, r, r, r, 5, 370, 70) + [(w * 0.98, r + 4), (w * 0.9, h * 0.6), (w * 0.62, h * 0.9), (w * 0.16, h)]]
    return []


def inclina(linhas, larg):
    """Inclina para a direita (letra de mão) e põe no quadro do algarismo."""
    return [[(OX + x + (DH - y) * 0.12 - 3, OY + y) for x, y in l] for l in linhas]


def digito(ch, n, fino=False):
    w = DOIS if ch == ":" else PASSO
    if ch == ":":
        linhas = [[(w / 2 + 1.5, CH * 0.36), (w / 2 + 1.3, CH * 0.37)], [(w / 2 - 0.5, CH * 0.68), (w / 2 - 0.3, CH * 0.69)]]
    else:
        linhas = inclina(tracos(ch), w)
    if fino:
        m = pincel(linhas, w, CH, 2.6, 100 + n, tremor=0.5)
        im = Image.new("RGBA", (w, CH), (0, 0, 0, 0))
        im.paste((168, 168, 164, 255), mask=m)
        return im
    m = pincel(linhas, w, CH, 8.4 if ch != ":" else 9.5, 100 + n)
    a = giz(m, 200 + n)
    im = Image.new("RGBA", (w, CH), (255, 255, 255, 0))
    im.putalpha(a)
    return im


# ---------------------------------------------------------------- lousa e moldura

def textura():
    """Por cima da cor da lousa (sem tintColor): poeira de giz, restos apagados, vinheta,
    os contornos dos widgets feitos a giz e a sombra da moldura."""
    rnd = np.random.default_rng(7)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    r = np.hypot(xx - C, yy - C)
    # poeira fina
    po = rnd.random((W, W)).astype(np.float32)
    clara = (po ** 6) * 26
    # manchas de giz apagado (ruído grosso)
    gros = rnd.random((12, 12)).astype(np.float32)
    gros = np.asarray(Image.fromarray((gros * 255).astype(np.uint8)).resize((W, W), Image.BICUBIC), np.float32) / 255
    clara += np.clip(gros - 0.45, 0, 1) * 34
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    branco = Image.new("RGBA", (W, W), (236, 236, 230, 255))
    img.paste(branco, mask=Image.fromarray(np.clip(clara, 0, 255).astype(np.uint8)))
    # restos de escrita apagada: arcos largos e borrados
    apag = Image.new("L", (W, W), 0)
    da = ImageDraw.Draw(apag)
    rr = random.Random(3)
    for _ in range(7):
        x, y = rr.uniform(90, 360), rr.uniform(90, 380)
        a0 = rr.uniform(0, 360)
        da.arc((x - 60, y - 24, x + 60, y + 24), a0, a0 + rr.uniform(90, 200), fill=30, width=14)
    apag = apag.filter(ImageFilter.GaussianBlur(9))
    img.paste((236, 236, 230, 255), mask=apag)
    d = ImageDraw.Draw(img)
    # contornos dos widgets, a giz
    cont = Image.new("L", (W, W), 0)
    x, y, w, h = SLOT_E
    caixa = [(x - 4, y - 3), (x + w + 4, y - 4), (x + w + 5, y + h + 3), (x - 3, y + h + 4), (x - 4, y - 1)]
    cont.paste(pincel([caixa], W, W, 2.2, 31, tremor=0.8))
    x, y, w, h = SLOT_A
    circ = arco(x + w / 2, y + h / 2, w / 2 + 6, h / 2 + 6, -80, 290, 60)
    cont = Image.fromarray(np.maximum(np.asarray(cont), np.asarray(pincel([circ], W, W, 2.2, 32, tremor=0.8))))
    cont = giz(cont, 33)
    img.paste((236, 236, 230, 255), mask=cont.point(lambda v: v * 150 // 255))
    # vinheta e sombra da moldura sobre a lousa
    som = np.clip((r - (R_LOUSA - 70)) / 70, 0, 1) ** 2 * 120 + np.clip((r - (R_LOUSA - 10)) / 10, 0, 1) * 120
    sombra = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    sombra.putalpha(Image.fromarray(np.clip(som, 0, 255).astype(np.uint8)))
    img.alpha_composite(sombra)
    # só dentro da lousa
    a = np.asarray(img.getchannel("A"), np.float32) * np.clip(R_LOUSA + 0.5 - r, 0, 1)
    img.putalpha(Image.fromarray(a.astype(np.uint8)))
    return img


def moldura():
    """Anel de madeira torneada da borda da lousa até fora da tela, com veios e brilho."""
    rnd = np.random.default_rng(11)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    r = np.hypot(xx - C, yy - C)
    ang = np.arctan2(yy - C, xx - C)
    # veios: anéis com ondulação
    veio = np.sin(r * 1.9 + np.sin(ang * 3 + 1) * 2.4 + np.sin(ang * 11) * 0.6) * 0.5 + 0.5
    fino = rnd.random((W, W)).astype(np.float32)
    t = (R_LOUSA + 26 - r) / 26          # 1 junto à lousa, 0 lá fora
    perfil = 0.55 + 0.45 * np.sin(np.clip(t, 0, 1) * math.pi)    # aro abaulado
    luz = 0.85 + 0.25 * np.cos(ang + 2.3)                        # luz do alto à esquerda
    base = np.array([112, 70, 38], np.float32)
    claro = np.array([170, 112, 62], np.float32)
    mix = (0.35 + 0.4 * veio + 0.1 * fino)[..., None]
    cor = (base * (1 - mix) + claro * mix) * (perfil * luz)[..., None]
    # filete escuro na junção com a lousa
    cor *= (1 - 0.55 * np.clip(1 - np.abs(r - (R_LOUSA + 1.5)) / 2.5, 0, 1))[..., None]
    a = np.clip(r - R_LOUSA + 0.5, 0, 1) * 255
    rgba = np.dstack([np.clip(cor, 0, 255), a]).astype(np.uint8)
    img = Image.fromarray(rgba, "RGBA")
    return img


# ---------------------------------------------------------------- xícara e vapor

def xicara(fino=False):
    x0, y0, w, h = XIC
    cx = w / 2
    linhas = [
        # corpo da xícara
        [(cx - 30, 22), (cx - 27, 52), (cx - 18, 66), (cx + 18, 66), (cx + 27, 52), (cx + 30, 22)],
        arco(cx, 22, 30, 6, 180, 540, 40),
        # asa
        arco(cx + 32, 38, 10, 11, -80, 110, 24),
        # pires
        arco(cx, 72, 46, 7, 0, 180, 40),
        [(cx - 46, 72), (cx + 46, 72)],
    ]
    if fino:
        m = pincel(linhas, w, h, 2.0, 41, tremor=0.4)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        im.paste((120, 120, 116, 255), mask=m)
        return im
    m = pincel(linhas, w, h, 3.4, 41)
    # um pouco de "café" riscado dentro da boca da xícara
    hach = Image.new("L", (k(w), k(h)), 0)
    dh = ImageDraw.Draw(hach)
    for i in range(-6, 7):
        xx = cx + i * 4
        dh.line((k(xx - 2), k(19), k(xx + 2), k(25)), fill=150, width=k(1.4))
    hm = Image.new("L", (k(w), k(h)), 0)
    ImageDraw.Draw(hm).ellipse((k(cx - 27), k(18), k(cx + 27), k(26)), fill=255)
    hach = Image.composite(hach, Image.new("L", hach.size, 0), hm).resize((w, h), Image.LANCZOS)
    m = Image.fromarray(np.maximum(np.asarray(m), np.asarray(hach)))
    im = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    im.putalpha(giz(m, 42, 0.6))
    return im


def vapor(semente):
    w, h = 20, VAPOR_H
    pts = [(w / 2 + 5 * math.sin(t * 5.2 + semente), h - 4 - t * (h - 10)) for t in (i / 30 for i in range(31))]
    m = pincel([pts], w, h, 2.6, 50 + semente)
    # mais fraco no alto
    g = np.linspace(0.25, 1, h, dtype=np.float32)[:, None]
    a = np.asarray(giz(m, 60 + semente, 0.5), np.float32) * g
    im = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    im.putalpha(Image.fromarray(a.astype(np.uint8)))
    return im


def sublinhado():
    w, h = 210, 16
    pts = [(6 + t * (w - 12), h / 2 + 3 * math.sin(t * 9.4) - 2 * t) for t in (i / 60 for i in range(61))]
    m = pincel([pts], w, h, 2.6, 70)
    im = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    im.putalpha(giz(m, 71, 0.6))
    return im


# ---------------------------------------------------------------- XML e módulo

def env():
    """0 parado; vai a 1 e volta (seno) nos primeiros SOBE segundos de cada CICLO."""
    t = f"(([SECOND_MILLISECOND] + {ATRASO}) % {CICLO})"
    return f"(clamp(({SOBE} - {t}) * 1000, 0, 1) * sin(clamp({t} / {SOBE}, 0, 1) * 3.14159))"


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>'
                       for i, c in enumerate(CORES))
    e = env()
    chars = "\n".join(f'      <Character name="{c}" resource="d_{n}" width="{DOIS if c == ":" else PASSO}" height="{CH}"/>'
                      for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")])
    chars_a = chars.replace('resource="d_', 'resource="f_')
    xx, xy, xw, xh = XIC
    vap = "\n".join(f'''        <PartImage x="{x - 10}" y="{VAPOR_Y}" width="20" height="{VAPOR_H}" tintColor="[CONFIGURATION.accent.2]" alpha="170">
          <Transform target="y" value="{VAPOR_Y} - 12 * {e}"/>
          <Transform target="alpha" value="170 * (1 - {e})"/>
          <Image resource="vapor_{s}"/>
        </PartImage>''' for x, s in VAPOR)
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Lousa: digital clássico, a hora escrita a giz numa lousa de café.
     Gerado por tools/lousa.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="giz">
{chars}
    </BitmapFont>
    <BitmapFont name="fina">
{chars_a}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Lousa na cor escolhida, poeira de giz, moldura de madeira, xícara e data -->
    <Group name="lousa" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Ellipse x="{C - R_LOUSA - 1:.0f}" y="{C - R_LOUSA - 1:.0f}" width="{2 * R_LOUSA + 2}" height="{2 * R_LOUSA + 2}">
          <Fill color="[CONFIGURATION.accent.1]"/>
        </Ellipse>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="textura"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="moldura"/>
      </PartImage>
      <PartImage x="{xx}" y="{xy}" width="{xw}" height="{xh}" tintColor="[CONFIGURATION.accent.2]">
        <Image resource="xicara"/>
      </PartImage>
      <!-- Vapor: a cada 20 s sobe e some (3 s), depois volta -->
      <Group name="vapor" x="0" y="0" width="450" height="450">
{vap}
      </Group>
      <PartImage x="120" y="{Y_HORA + CH - 4}" width="210" height="16" tintColor="[CONFIGURATION.accent.2]" alpha="210">
        <Image resource="sublinhado"/>
      </PartImage>
      <PartText x="100" y="{Y_DATA + 2}" width="250" height="32">
        <Text align="CENTER" ellipsis="TRUE">
          <Font family="SYNC_TO_DEVICE" size="24" weight="MEDIUM" color="[CONFIGURATION.accent.0]">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: contorno da xícara e a data apagada -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="{xx}" y="{xy}" width="{xw}" height="{xh}">
        <Image resource="xicara_fina"/>
      </PartImage>
      <PartText x="100" y="{Y_DATA + 2}" width="250" height="32">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="24" weight="MEDIUM" color="#ff8e8e8a">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <DigitalClock x="0" y="0" width="450" height="450">
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{Y_HORA}" width="450" height="{CH}" tintColor="[CONFIGURATION.accent.0]">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <BitmapFont family="giz" size="{CH}"/>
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
        "name": "Lousa",
        "style": "Digital clássico, lousa de café",
        "description": ("A hora escrita a giz na lousa de um café: uma lousa redonda com moldura de madeira "
                        "torneada, poeira de giz e restos de escrita apagada. No alto, uma xícara de café "
                        "desenhada a giz colorido, com três fiozinhos de vapor que sobem e somem a cada 20 "
                        "segundos. No meio, a hora em letra de mão com as falhas do giz, um sublinhado em "
                        "onda e a data. Embaixo, um widget e o atalho de app em contornos feitos a giz, como "
                        "num cardápio. São 5 opções: Verde, Grafite, Ardósia, Giz amarelo e Giz rosa. No "
                        "Always On ficam a hora em traço fino cinza, a data e o contorno da xícara."),
        "categories": ["Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(textura(), "textura", reduz=False)
    save(moldura(), "moldura", reduz=False)
    save(xicara(), "xicara", reduz=False)
    save(xicara(fino=True), "xicara_fina", reduz=False)
    for _, s in VAPOR:
        save(vapor(s), f"vapor_{s}", reduz=False)
    save(sublinhado(), "sublinhado", reduz=False)
    for n, c in enumerate([str(i) for i in range(10)] + [":"]):
        nome = "dp" if c == ":" else c
        save(digito(c, n), f"d_{nome}", reduz=False)
        save(digito(c, n, fino=True), f"f_{nome}", reduz=False)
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
