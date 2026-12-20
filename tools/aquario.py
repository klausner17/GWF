#!/usr/bin/env python3
"""Gera a face Aquário: relógio digital divertido dentro de um aquário.

A hora fica no meio da água, em algarismos gordinhos e claros com sombra. Embaixo,
um peixinho atravessa o aquário a cada 15 segundos (vai para a direita, pausa, volta
para a esquerda), balançando o rabo. Entre as passadas sobem três bolhinhas do lado
esquerdo. No fundo há areia, algas e duas pedras escuras onde ficam os widgets
(um widget e o atalho de app). A cor da água e a do peixe mudam juntas nas opções.
No Always On, fundo preto, hora em traço fino e um peixinho em contorno, parado.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/aquario.py
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "aquario"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, água, peixe)
    ("cor_oceano", "Oceano", "Ocean", "Océano", "#ff2a78c8", "#ffff8a2a"),
    ("cor_turquesa", "Turquesa", "Turquoise", "Turquesa", "#ff1fa8a0", "#ffffd23a"),
    ("cor_lagoa", "Lagoa", "Lagoon", "Laguna", "#ff4a9a52", "#ffff7a9a"),
    ("cor_noite", "Noite", "Night", "Noche", "#ff5a4ab8", "#ffffb347"),
    ("cor_coral", "Coral", "Coral", "Coral", "#ffc8566a", "#ff7ae0ff"),
]
NOME = ("Aquário", "Aquarium", "Acuario")
COR_CONFIG = ("Água e peixe", "Water and fish", "Agua y pez")

FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"   # licença livre
PASSO, CH, DOIS = 50, 86, 22     # largura do algarismo, altura, largura dos dois pontos
Y_HORA = 134
Y_DATA = 92
AREIA_Y = 334                    # começo da areia
PEIXE_W, PEIXE_H = 66, 42
PEIXE_Y = 252                    # faixa onde o peixe nada (abaixo da hora)
CICLO = 30                       # segundos: direita em 0..7, esquerda em 15..22
NADO = 7
PEDRAS = [(134, 318, 110, 74), (260, 328, 56, 56)]   # mesmas posições dos SLOTS


def k(v):
    return int(round(v * S))


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


# ---------------------------------------------------------------- água e fundo

def agua():
    """Água em tons de cinza (recebe a cor pelo tintColor): clara na superfície, escura no fundo,
    com raios de luz suaves vindos de cima."""
    w = W // 2
    g = Image.new("L", (w, w))
    for y in range(w):
        t = y / w
        v = 205 - 95 * min(1, t / 0.22) if t < 0.22 else 110 - 30 * (t - 0.22) / 0.78
        ImageDraw.Draw(g).line((0, y, w, y), fill=int(v))
    raios = Image.new("L", (w, w), 0)
    dr = ImageDraw.Draw(raios)
    for x0, larg, forca in [(40, 16, 26), (95, 10, 20), (150, 20, 24), (190, 8, 16)]:
        dr.polygon([(x0, 0), (x0 + larg, 0), (x0 + larg - 40, w * 0.8), (x0 - 48, w * 0.8)], fill=forca)
    raios = raios.filter(ImageFilter.GaussianBlur(6))
    fade = Image.linear_gradient("L").resize((w, w)).point(lambda v: 255 - v)
    raios = Image.composite(raios, Image.new("L", (w, w), 0), fade)
    g = Image.eval(Image.merge("RGB", (g, g, g)), lambda v: v)
    g = Image.composite(Image.new("RGB", (w, w), (255, 255, 255)), g, raios.point(lambda v: v))
    g = g.resize((k(W), k(W)), Image.BICUBIC)
    # linha da superfície, com ondinhas
    d = ImageDraw.Draw(g)
    pts = [(k(x), k(60 + 4.4 * math.sin(x / 18))) for x in range(0, W + 1)]
    d.line(pts, fill=(235, 235, 235), width=k(2.5), joint="curve")
    return g.convert("RGBA")


def alga(d, x, base, altura, larg, cor, fase):
    """Alga ondulada: uma faixa que afina até a ponta."""
    esq, dir_ = [], []
    n = 24
    for i in range(n + 1):
        t = i / n
        y = base - altura * t
        cx = x + 9 * math.sin(t * 5.5 + fase) * t
        meia = larg * (1 - t * 0.85) / 2
        esq.append((k(cx - meia), k(y)))
        dir_.append((k(cx + meia), k(y)))
    d.polygon(esq + dir_[::-1], fill=cor)


def pedra(d, x, y, w, h, cor=(44, 50, 58, 255)):
    d.ellipse((k(x), k(y + 6), k(x + w), k(y + h + 6)), fill=(20, 22, 18, 120))
    d.rounded_rectangle((k(x), k(y), k(x + w), k(y + h)), radius=k(min(w, h) * 0.45), fill=cor)
    d.rounded_rectangle((k(x + 6), k(y + 4), k(x + w - 10), k(y + h * 0.4)), radius=k(min(w, h) * 0.2),
                        fill=(58, 65, 74, 255))


def fundo_aquario():
    """Areia, algas, conchinhas e as pedras dos widgets (sem tintColor)."""
    im, d = tela()
    rnd = random.Random(11)
    # algas atrás da areia
    for x, alt, larg, cor, f in [(52, 120, 14, (46, 120, 70, 255), 0.3), (74, 150, 11, (62, 146, 82, 255), 1.6),
                                 (96, 96, 12, (40, 104, 62, 255), 2.4), (356, 112, 13, (46, 120, 70, 255), 3.1),
                                 (378, 146, 11, (62, 146, 82, 255), 0.9), (398, 94, 12, (40, 104, 62, 255), 2.0)]:
        alga(d, x, AREIA_Y + 18, alt, larg, cor, f)
    # areia com ondulação no topo
    pts = [(k(x), k(AREIA_Y + 6 * math.sin(x / 38) + 3 * math.sin(x / 13))) for x in range(0, W + 1, 3)]
    d.polygon(pts + [(k(W), k(W)), (0, k(W))], fill=(196, 172, 124, 255))
    for _ in range(2600):
        x, y = rnd.uniform(0, W), rnd.uniform(AREIA_Y + 4, W)
        v = rnd.choice((-22, -12, 10, 18))
        r = rnd.uniform(0.6, 1.4)
        d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), fill=(196 + v, 172 + v, 124 + v, 255))
    # sombra suave da água sobre a areia (mais funda embaixo)
    sombra = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ds = ImageDraw.Draw(sombra)
    for y in range(AREIA_Y - 10, W):
        a = int(40 + 80 * (y - AREIA_Y) / (W - AREIA_Y))
        ds.line((0, k(y), k(W), k(y)), fill=(20, 40, 60, max(0, a)), width=k(1) + 1)
    areia = im.copy()
    im.alpha_composite(sombra)
    im.putalpha(areia.getchannel("A"))
    d = ImageDraw.Draw(im)
    # conchinha e estrela
    cx, cy = 112, 404
    d.pieslice((k(cx - 11), k(cy - 11), k(cx + 11), k(cy + 11)), 180, 360, fill=(236, 200, 180, 255))
    for a in range(200, 360, 32):
        t = math.radians(a)
        d.line((k(cx), k(cy), k(cx + 11 * math.cos(t)), k(cy + 11 * math.sin(t))), fill=(196, 150, 132, 255), width=k(1.2))
    sx, sy = 340, 404
    estrela = []
    for i in range(10):
        r = 11 if i % 2 == 0 else 4.5
        t = math.radians(-90 + i * 36)
        estrela.append((k(sx + r * math.cos(t)), k(sy + r * math.sin(t))))
    d.polygon(estrela, fill=(236, 140, 96, 255))
    for x, y, w, h in PEDRAS:
        pedra(d, x, y, w, h)
    return im


# ---------------------------------------------------------------- peixe e bolhas

def peixe(rabo, contorno=None, olhando="direita"):
    """Peixe branco/cinza (recebe a cor pelo tintColor), com olho e barbatanas.
    rabo = -1 ou 1: o rabo para cima ou para baixo (dois quadros do nado)."""
    im, d = tela(PEIXE_W, PEIXE_H)
    cx, cy = 40, PEIXE_H / 2
    rx, ry = 22, 14
    cauda = [(cx - rx + 4, cy), (cx - rx - 16, cy - 13 + 5 * rabo), (cx - rx - 12, cy + 1 * rabo),
             (cx - rx - 16, cy + 13 + 5 * rabo)]
    cauda = [(k(x), k(y)) for x, y in cauda]
    corpo = (k(cx - rx), k(cy - ry), k(cx + rx), k(cy + ry))
    if contorno:
        d.polygon(cauda, outline=contorno, width=k(1.4))
        d.ellipse(corpo, fill=(0, 0, 0, 255), outline=contorno, width=k(1.4))
        d.ellipse((k(cx + 9), k(cy - 5), k(cx + 14), k(cy)), outline=contorno, width=k(1.2))
    else:
        d.polygon(cauda, fill=(225, 225, 225, 255))
        d.polygon([(k(cx - 8), k(cy - ry + 2)), (k(cx - 2), k(cy - ry - 8)), (k(cx + 9), k(cy - ry + 2))],
                  fill=(225, 225, 225, 255))
        d.ellipse(corpo, fill=(255, 255, 255, 255))
        d.ellipse((k(cx - rx + 6), k(cy + 2), k(cx + rx - 4), k(cy + ry)), fill=(232, 232, 232, 255))
        for dx in (-6, 2):
            d.arc((k(cx + dx - 6), k(cy - 9), k(cx + dx + 6), k(cy + 9)), 300, 60, fill=(200, 200, 200, 255), width=k(1.4))
        d.polygon([(k(cx - 2), k(cy + 3)), (k(cx - 10), k(cy + 10)), (k(cx + 2), k(cy + 8))], fill=(210, 210, 210, 255))
    olho = Image.new("RGBA", im.size, (0, 0, 0, 0))
    do = ImageDraw.Draw(olho)
    if not contorno:
        do.ellipse((k(cx + 8), k(cy - 6), k(cx + 15), k(cy + 1)), fill=(255, 255, 255, 255))
        do.ellipse((k(cx + 10), k(cy - 4.5), k(cx + 14.5), k(cy)), fill=(20, 24, 30, 255))
        do.ellipse((k(cx + 10.6), k(cy - 4), k(cx + 12), k(cy - 2.6)), fill=(255, 255, 255, 255))
    if olhando == "esquerda":
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        olho = olho.transpose(Image.FLIP_LEFT_RIGHT)
    return im, olho


def bolha(r=6):
    im, d = tela(2 * r + 2, 2 * r + 2)
    d.ellipse((k(1), k(1), k(2 * r + 1), k(2 * r + 1)), outline=(235, 248, 255, 230), width=k(1.4))
    d.ellipse((k(r * 0.6), k(r * 0.5), k(r * 1.0), k(r * 0.9)), fill=(255, 255, 255, 230))
    return im


# ---------------------------------------------------------------- algarismos

def digito(ch, fino=False):
    w = DOIS if ch == ":" else PASSO
    fonte = ImageFont.truetype(FONTE, k(74))
    m = Image.new("L", (k(w), k(CH)), 0)
    dm = ImageDraw.Draw(m)
    dm.text((k(w / 2), k(CH / 2)), ch, font=fonte, fill=255, anchor="mm")
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if fino:
        borda = m.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 128 else 0)
        miolo = m.filter(ImageFilter.MinFilter(5)).point(lambda v: 255 if v > 128 else 0)
        linha = Image.eval(borda, lambda v: v)
        linha.paste(0, mask=miolo)
        im.paste((176, 206, 226, 255), mask=linha)
        return im
    gorda = m.filter(ImageFilter.MaxFilter(5))
    sombra = Image.new("L", m.size, 0)
    sombra.paste(gorda, (k(2), k(4)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(1.5)))
    im.paste((6, 18, 36, 255), mask=sombra.point(lambda v: v * 150 // 255))
    corpo = Image.new("RGBA", m.size, (0, 0, 0, 0))
    grad = Image.new("RGBA", m.size)
    dg = ImageDraw.Draw(grad)
    for y in range(m.height):
        t = y / m.height
        dg.line((0, y, m.width, y), fill=(int(250 - 28 * t), int(253 - 18 * t), 255, 255))
    corpo.paste(grad, mask=gorda)
    im.alpha_composite(corpo)
    return im


# ---------------------------------------------------------------- XML e módulo

def t_ciclo(offset=0):
    return f"(([SECOND_MILLISECOND] + {offset}) % {CICLO})"


def janela(t, a, b):
    """Expressão 1 dentro de [a, b), 0 fora (com bordas de 1 ms)."""
    return f"clamp(({t} - {a}) * 1000, 0, 1) * clamp(({b} - {t}) * 1000, 0, 1)"


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    t = t_ciclo()
    ida = janela(t, 0, NADO)
    volta = janela(t, CICLO / 2, CICLO / 2 + NADO)
    distancia = W + PEIXE_W + 40
    x_ida = f"-{PEIXE_W + 20} + {distancia} * ({t} / {NADO})"
    x_volta = f"{W + 20} - {distancia} * (({t} - {CICLO // 2}) / {NADO})"
    y = f"{PEIXE_Y} + 6 * sin({t} * 2.4)"
    bate = "clamp((floor([SECOND_MILLISECOND] * 4) % 2) * 1000, 0, 1)"
    nao_bate = f"(1 - {bate})"

    def peixe_xml(res, x, janela_expr, quadro, tinta=True):
        tint = ' tintColor="[CONFIGURATION.accent.1]"' if tinta else ""
        return f'''      <PartImage x="0" y="{PEIXE_Y}" width="{PEIXE_W}" height="{PEIXE_H}"{tint}>
        <Transform target="x" value="{x}"/>
        <Transform target="y" value="{y}"/>
        <Transform target="alpha" value="255 * {janela_expr} * {quadro}"/>
        <Image resource="{res}"/>
      </PartImage>'''

    peixes = []
    for lado, x, jan in [("d", x_ida, ida), ("e", x_volta, volta)]:
        for q, quadro in [("1", bate), ("2", nao_bate)]:
            peixes.append(peixe_xml(f"peixe_{lado}{q}", x, jan, quadro))
        peixes.append(peixe_xml(f"olho_{lado}", x, jan, "1", tinta=False))
    bolhas = []
    for i, (bx, r, atraso) in enumerate([(84, 6, 0.0), (96, 4, 0.5), (78, 5, 1.0)]):
        tb = f"(([SECOND_MILLISECOND] + {CICLO // 2 - 9} - {atraso}) % {CICLO // 2})"
        subida = f"clamp({tb} / 3.5, 0, 1)"
        bolhas.append(f'''      <PartImage x="{bx}" y="{AREIA_Y - 10}" width="{2 * r + 2}" height="{2 * r + 2}">
        <Transform target="y" value="{AREIA_Y - 10} - 110 * {subida}"/>
        <Transform target="x" value="{bx} + 4 * sin({tb} * 5)"/>
        <Transform target="alpha" value="220 * {janela(tb, 0, 3.5)} * (1 - {subida} * 0.7)"/>
        <Image resource="bolha_{r}"/>
      </PartImage>''')
    chars = "\n".join(f'      <Character name="{c}" resource="d_{n}" width="{DOIS if c == ":" else PASSO}" height="{CH}"/>'
                      for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")])
    chars_a = chars.replace('resource="d_', 'resource="f_')
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Aquário: digital divertido, um peixinho que atravessa o aquário com pausa.
     Gerado por tools/aquario.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="bolhuda">
{chars}
    </BitmapFont>
    <BitmapFont name="fina">
{chars_a}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Água (na cor escolhida), areia, algas e pedras -->
    <Group name="aquario" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="agua"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="fundo"/>
      </PartImage>
      <!-- Peixe: atravessa a cada 15 s (7 s nadando, 8 s de pausa), rabo em 2 quadros -->
{chr(10).join(peixes)}
      <!-- Bolhinhas: sobem entre as passadas do peixe -->
{chr(10).join(bolhas)}
      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="BOLD" color="#ffeaf6ff">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: data apagada e um peixinho em contorno, parado -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="MEDIUM" color="#ff8a9aa6">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
      <PartImage x="{int(C - PEIXE_W / 2)}" y="{PEIXE_Y + 8}" width="{PEIXE_W}" height="{PEIXE_H}" tintColor="[CONFIGURATION.accent.1]">
        <Image resource="peixe_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <DigitalClock x="0" y="0" width="450" height="450">
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{Y_HORA}" width="450" height="{CH}">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <BitmapFont family="bolhuda" size="{CH}"/>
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
        "name": "Aquário",
        "style": "Digital divertido, aquário",
        "description": ("Um aquário no pulso: a hora fica no meio da água, em algarismos gordinhos e claros, e "
                        "a cada 15 segundos um peixinho atravessa a tela balançando o rabo (vai para um lado, "
                        "descansa e volta). Entre uma passada e outra sobem bolhinhas perto das algas. No fundo "
                        "tem areia, conchinha, estrela-do-mar e duas pedras com um widget e o atalho de app. "
                        "São 5 combinações de água e peixe: Oceano, Turquesa, Lagoa, Noite e Coral. No Always "
                        "On ficam só a hora em traço fino, a data e o peixinho em contorno, parado."),
        "categories": ["Divertidas", "Coloridas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(agua(), "agua")
    save(fundo_aquario(), "fundo")
    for lado in ("d", "e"):
        olhando = "direita" if lado == "d" else "esquerda"
        for q, rabo in (("1", -1), ("2", 1)):
            corpo, olho = peixe(rabo, olhando=olhando)
            save(corpo, f"peixe_{lado}{q}")
        save(olho, f"olho_{lado}")
    corpo, _ = peixe(0, contorno=(255, 255, 255, 255))
    corpo = Image.eval(corpo, lambda v: v)
    # contorno: tira o preto de dentro do corpo
    px = corpo.load()
    for yy in range(corpo.height):
        for xx in range(corpo.width):
            r, g, b, a = px[xx, yy]
            if a and r < 40:
                px[xx, yy] = (0, 0, 0, 0)
            elif a:
                px[xx, yy] = (150, 150, 150, a)
    save(corpo, "peixe_ambient")
    for r in (4, 5, 6):
        save(bolha(r), f"bolha_{r}")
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
