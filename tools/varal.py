#!/usr/bin/env python3
"""Gera a face Varal: relógio de ponteiros divertido, com roupas penduradas num varal.

Um varal redondo corre perto da borda, num céu azul de fim de tarde com nuvens. Nas 12
horas há 12 peças de roupa presas por prendedores de madeira (camisetas, meias, toalhas,
shorts, vestidos e uma bandana), todas penduradas para baixo, como num varal de verdade.
As roupas alternam as duas cores da opção escolhida. Os ponteiros são prendedores de
madeira (horas curto e largo, minutos longo e fino), os segundos são uma linha fina na
cor de destaque, e no centro fica um botão de camisa.

Movimento: a cada 20 s passa uma rajada de vento de 3 s e as roupas balançam presas no
prendedor, uma depois da outra, dando a volta no varal. Depois, pausa.
No Always On: fundo preto, varal fino em cinza, só os prendedores nas horas, a data
apagada e os ponteiros vazados.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/varal.py
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "varal"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cor A, cor B)
    ("cor_praia", "Praia", "Beach", "Playa", "#ffff7d6b", "#ff52d3c6"),
    ("cor_limonada", "Limonada", "Lemonade", "Limonada", "#ffffd65e", "#ff8fdc6a"),
    ("cor_algodao", "Algodão-doce", "Cotton candy", "Algodón de azúcar", "#ffff9ccd", "#ffb9a6ff"),
    ("cor_marinheiro", "Marinheiro", "Sailor", "Marinero", "#ffff5e5e", "#ff86b8ff"),
    ("cor_tangerina", "Tangerina", "Tangerine", "Mandarina", "#ffffa24c", "#ff5cc6ea"),
]
NOME = ("Varal", "Clothesline", "Tendedero")
COR_CONFIG = ("Cor das roupas", "Clothes colors", "Color de la ropa")
ESPACOS = [("Esquerda", "Left", "Izquierda"), ("Atalho de app", "App shortcut", "Acceso directo")]

R_CORDA = 170
CEU_CENTRO = (40, 70, 104)
CEU_BORDA = (18, 34, 58)
CORDA = (226, 214, 190)
MADEIRA = (228, 190, 132)
MADEIRA_ESCURA = (150, 108, 60)
CONTORNO = (52, 36, 20)
CINZA_A = (96, 96, 100)    # Always On
LINHA_A = (190, 184, 172)

# Peça de cada hora (0 = 12 horas) e a cor (0 = cor A, 1 = cor B).
PECAS = ["camiseta", "meia", "toalha", "vestido", "short", "meia",
         "camiseta", "toalha", "meia", "vestido", "short", "bandana"]
TAM = {"camiseta": (42, 40), "vestido": (36, 44), "toalha": (30, 38), "short": (32, 32),
       "meia": (24, 34), "bandana": (34, 30)}

RAJADA = 20       # segundos entre uma rajada e a outra
DURA = 3.0        # duração da rajada
ATRASO = 0.12     # atraso entre uma peça e a próxima (a rajada dá a volta no varal)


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


# ---------------------------------------------------------------- céu e varal

def corda(d, r, cor, largura):
    d.ellipse((k(C - r), k(C - r), k(C + r), k(C + r)), outline=cor, width=k(largura))


def ceu():
    """Céu de fim de tarde: degradê do centro para a borda e nuvens macias. O varal por cima."""
    im = Image.new("RGB", (W, W))
    px = im.load()
    for y in range(W):
        for x in range(W):
            t = min(1.0, math.hypot(x - C, y - C * 0.9) / 260)
            px[x, y] = tuple(int(a + (b - a) * t) for a, b in zip(CEU_CENTRO, CEU_BORDA))
    nuvens = Image.new("L", (W // 2, W // 2), 0)
    dn = ImageDraw.Draw(nuvens)
    rnd = random.Random(11)
    for cx, cy, n in [(70, 70, 6), (150, 52, 5), (60, 160, 5), (165, 150, 6)]:
        for _ in range(n):
            ox, oy, r = rnd.uniform(-22, 22), rnd.uniform(-6, 6), rnd.uniform(9, 16)
            dn.ellipse((cx + ox - r, cy + oy - r * 0.7, cx + ox + r, cy + oy + r * 0.7), fill=60)
    nuvens = nuvens.filter(ImageFilter.GaussianBlur(6)).resize((W, W), Image.BICUBIC)
    branco = Image.new("RGB", (W, W), (190, 210, 230))
    im = Image.composite(branco, im, nuvens)
    im = im.convert("RGBA").resize((k(W), k(W)), Image.BICUBIC)
    d = ImageDraw.Draw(im)
    # sombra da corda, a corda e um trançado de risquinhos
    corda(d, R_CORDA + 1.5, (0, 0, 0, 70), 3.2)
    corda(d, R_CORDA, CORDA + (255,), 2.6)
    for i in range(240):
        a = i * 1.5
        x0, y0 = polar(R_CORDA - 1.2, a)
        x1, y1 = polar(R_CORDA + 1.2, a + 1.0)
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=(150, 136, 110, 255), width=k(0.6))
    return im


def ambient():
    im, d = tela((0, 0, 0, 255))
    corda(d, R_CORDA, CINZA_A + (255,), 1.2)
    for h in range(12):  # só os prendedores nas horas
        x, y = polar(R_CORDA, h * 30)
        a, b = (4, 11) if h % 3 == 0 else (3, 8)
        d.rounded_rectangle((k(x - a / 2), k(y - b / 2 - 2), k(x + a / 2), k(y + b / 2 - 2)), radius=k(1),
                            fill=(150, 146, 138, 255) if h % 3 == 0 else (110, 108, 104, 255))
    return im


# ---------------------------------------------------------------- roupas

def forma(peca, w, h):
    """Silhueta da peça (lista de polígonos), presa no alto, no meio da largura."""
    m = w / 2
    if peca == "camiseta":
        return [[(m - 9, 2), (m - 20, 8), (2, 17), (8, 23), (m - 12, 18), (m - 12, h - 1), (m + 12, h - 1),
                 (m + 12, 18), (w - 8, 23), (w - 2, 17), (m + 20, 8), (m + 9, 2), (m + 5, 6), (m - 5, 6)]]
    if peca == "vestido":
        return [[(m - 7, 2), (m - 10, 4), (m - 9, 15), (2, h - 1), (w - 2, h - 1), (m + 9, 15), (m + 10, 4),
                 (m + 7, 2), (m + 4, 8), (m - 4, 8)]]
    if peca == "toalha":
        return [[(2, 2), (w - 2, 2), (w - 2, h - 1), (2, h - 1)]]
    if peca == "short":
        return [[(2, 2), (w - 2, 2), (w - 1, h - 1), (m + 2, h - 1), (m, 14), (m - 2, h - 1), (1, h - 1)]]
    if peca == "meia":
        return [[(m - 6, 2), (m + 6, 2), (m + 6, h - 12), (w - 1, h - 6), (w - 2, h - 1), (m - 4, h - 1),
                 (m - 6, h - 6)]]
    return [[(2, 2), (w - 2, 2), (m, h - 1)]]  # bandana


def detalhes(peca, w, h, d):
    """Dobras, costuras e listras, em tons claros e escuros por cima da cor."""
    m = w / 2
    esc, cla = (0, 0, 0, 70), (255, 255, 255, 80)
    if peca == "camiseta":
        d.arc((k(m - 5), k(1), k(m + 5), k(10)), 0, 180, fill=esc, width=k(1.2))
        d.line((k(m + 4), k(20), k(m + 2), k(h - 4)), fill=esc, width=k(0.9))
        d.rectangle((k(m - 12), k(26), k(m + 12), k(30)), fill=cla)
    elif peca == "vestido":
        for x in (m - 6, m, m + 6):
            d.line((k(x), k(17), k(x + (x - m) * 1.3), k(h - 3)), fill=esc, width=k(0.9))
        d.rectangle((k(m - 9), k(13), k(m + 9), k(16)), fill=cla)
    elif peca == "toalha":
        for y in (8, h - 9):
            d.rectangle((k(2), k(y), k(w - 2), k(y + 3)), fill=(255, 255, 255, 120))
        for x in range(4, int(w) - 2, 3):  # franjas
            d.line((k(x), k(h - 3), k(x), k(h - 1)), fill=esc, width=k(0.8))
    elif peca == "short":
        d.rectangle((k(2), k(2), k(w - 2), k(7)), fill=esc)
        d.line((k(m), k(7), k(m), k(14)), fill=esc, width=k(0.9))
    elif peca == "meia":
        d.rectangle((k(m - 6), k(2), k(m + 6), k(8)), fill=cla)
        d.rectangle((k(m - 6), k(10), k(m + 6), k(12)), fill=cla)
        d.ellipse((k(w - 9), k(h - 8), k(w - 1), k(h)), fill=esc)
    else:
        for x, y in [(m - 7, 7), (m + 5, 9), (m - 1, 15), (m + 1, 6), (m - 3, 22)]:
            d.ellipse((k(x - 1.5), k(y - 1.5), k(x + 1.5), k(y + 1.5)), fill=(255, 255, 255, 160))


def prendedor(d, x, y, esc=1.0):
    """Prendedor de madeira visto de frente, preso na corda."""
    a, b = 3.2 * esc, 11 * esc
    d.rounded_rectangle((k(x - a), k(y - b * 0.55), k(x + a), k(y + b * 0.45)), radius=k(1.2),
                        fill=MADEIRA + (255,), outline=CONTORNO + (255,), width=k(0.7))
    d.line((k(x), k(y - b * 0.5), k(x), k(y + b * 0.4)), fill=MADEIRA_ESCURA + (255,), width=k(0.6))
    d.rectangle((k(x - a - 0.6), k(y - 1.2), k(x + a + 0.6), k(y + 0.6)), fill=(170, 170, 176, 255))


def roupa(peca):
    """Duas imagens do mesmo tamanho: a peça em branco (recebe a cor pelo tintColor) e os
    detalhes sem cor por cima (sombra, contorno, dobras e o prendedor)."""
    w, h = TAM[peca]
    pad = 4                      # folga para a sombra
    W2, H2 = w + 2 * pad, h + 2 * pad + 4
    ox, oy = pad, pad + 4        # o prendedor fica no alto, a peça começa 4 px abaixo
    polys = [[(k(x + ox), k(y + oy)) for x, y in p] for p in forma(peca, w, h)]
    cor, dc = tela(w=W2, h=H2)
    for p in polys:
        dc.polygon(p, fill=(255, 255, 255, 255))
    mascara = cor.split()[3]
    # detalhes: sombra fora da peça + contorno + dobras + prendedor
    det, dd = tela(w=W2, h=H2)
    sombra = Image.new("L", det.size, 0)
    ds = ImageDraw.Draw(sombra)
    for p in polys:
        ds.polygon([(x + k(2), y + k(2.5)) for x, y in p], fill=120)
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(1.4)))
    sombra = ImageChops.subtract(sombra, mascara)
    det.paste((0, 0, 0, 255), (0, 0), sombra)
    marcas, dm = tela(w=W2, h=H2)
    detalhes(peca, w, h, dm)
    # os detalhes só valem dentro da peça (desloca a origem para a peça)
    marcas2, _ = tela(w=W2, h=H2)
    marcas2.paste(marcas.crop((0, 0, k(W2 - ox), k(H2 - oy))), (k(ox), k(oy)))
    marcas2.putalpha(ImageChops.multiply(marcas2.split()[3], mascara))
    det = Image.alpha_composite(det, marcas2)
    dd = ImageDraw.Draw(det)
    for p in polys:
        dd.polygon(p, outline=(0, 0, 0, 90), width=k(0.8))
    cx = W2 / 2
    if peca in ("camiseta", "toalha", "short", "bandana"):   # peças largas: dois prendedores
        dx = w / 2 - 6
        prendedor(dd, cx - dx, 5)
        prendedor(dd, cx + dx, 5)
    else:
        prendedor(dd, cx, 5)
    return cor, det, (W2, H2)


# ---------------------------------------------------------------- ponteiros

def pino(ponta, cauda, largura, vazado=False):
    """Ponteiro em forma de prendedor de madeira: duas hastes com a mola no pivô."""
    w, h = largura + 6, ponta + cauda
    cx, py = w / 2, ponta
    im, d = tela(w=w, h=h)
    a = largura / 2
    corpo = [(cx - a * 0.55, 3), (cx + a * 0.55, 3), (cx + a, py - 10), (cx + a, h - 3), (cx - a, h - 3),
             (cx - a, py - 10)]
    pts = [(k(x), k(y)) for x, y in corpo]
    if vazado:
        d.polygon(pts, outline=LINHA_A + (255,), width=k(1.6))
        d.line((k(cx), k(8), k(cx), k(h - 6)), fill=LINHA_A + (150,), width=k(0.9))
        return im, (w, h), py / h
    d.polygon(pts, fill=MADEIRA + (255,), outline=CONTORNO + (255,), width=k(1.2))
    d.line((k(cx), k(7), k(cx), k(h - 6)), fill=MADEIRA_ESCURA + (255,), width=k(1.0))  # fenda entre as hastes
    for y in range(int(py) - 40, 10, -26):  # veios da madeira
        d.line((k(cx - a * 0.55), k(y), k(cx - a * 0.25), k(y - 7)), fill=MADEIRA_ESCURA + (150,), width=k(0.6))
    d.rounded_rectangle((k(cx - a - 1.5), k(py - 4), k(cx + a + 1.5), k(py + 4)), radius=k(2),
                        fill=(178, 180, 186, 255), outline=(60, 60, 66, 255), width=k(0.8))  # mola
    return im, (w, h), py / h


def segundo():
    """Segundos: linha fina branca (recebe a cor pelo tintColor) com uma bolinha na ponta."""
    w, ponta, cauda = 12, 156, 26
    h = ponta + cauda
    im, d = tela(w=w, h=h)
    cx = w / 2
    d.rounded_rectangle((k(cx - 1.2), k(6), k(cx + 1.2), k(h - 2)), radius=k(1.2), fill=(255, 255, 255, 255))
    d.ellipse((k(cx - 4), k(2), k(cx + 4), k(10)), fill=(255, 255, 255, 255))
    return im, (w, h), ponta / h


def botao(parte="cor"):
    """Botão de camisa no centro: 4 furos. "cor" recebe o tintColor, "luz" é o contorno sem cor."""
    w = 24
    im, d = tela(w=w, h=w)
    c = w / 2
    if parte == "cor":
        d.ellipse((k(1), k(1), k(w - 1), k(w - 1)), fill=(255, 255, 255, 255))
    elif parte == "luz":
        d.ellipse((k(1), k(1), k(w - 1), k(w - 1)), outline=(0, 0, 0, 150), width=k(1.2))
        d.ellipse((k(4), k(4), k(w - 4), k(w - 4)), outline=(0, 0, 0, 70), width=k(0.8))
        for dx, dy in [(-3, -3), (3, -3), (-3, 3), (3, 3)]:
            d.ellipse((k(c + dx - 1.6), k(c + dy - 1.6), k(c + dx + 1.6), k(c + dy + 1.6)), fill=(30, 24, 20, 255))
    else:  # vazado, Always On
        d.ellipse((k(2), k(2), k(w - 2), k(w - 2)), outline=LINHA_A + (255,), width=k(1.4))
    return im


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, extra="", variante=""):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    return (f'      <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n{variante}      </{tag}>')


def balanco(i):
    """Ângulo da peça i durante a rajada: balança e para, com a peça seguinte um pouco atrás."""
    t = f"(([SECOND_MILLISECOND] + {RAJADA - i * ATRASO:.2f}) % {RAJADA})"
    amp = 11 if i % 2 == 0 else 9
    return f"{amp} * sin({t} * 7.5) * sin(3.1416 * clamp({t} / {DURA}, 0, 1))"


def roupas_xml(dims):
    linhas = []
    for i, peca in enumerate(PECAS):
        w2, h2 = dims[peca]
        x, y = polar(R_CORDA, i * 30)
        px, py = int(round(x - w2 / 2)), int(round(y - 5))
        piv = 5 / h2
        tinta = f"[CONFIGURATION.accent.{i % 2}]"
        for res, extra in [(f"roupa_{peca}", f' tintColor="{tinta}"'), (f"roupa_{peca}_detalhe", "")]:
            linhas.append(
                f'      <PartImage x="{px}" y="{py}" width="{w2}" height="{h2}" pivotX="0.5" pivotY="{piv:.4f}"{extra}>\n'
                f'        <Transform target="angle" value="{balanco(i)}"/>\n'
                f'        <Image resource="{res}"/>\n      </PartImage>')
    return "\n".join(linhas)


def xml(maos, dims):
    hora, minu, seg, hora_a, minu_a = maos
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    tinta = ' tintColor="[CONFIGURATION.accent.0]"'
    sweep = '        <Sweep frequency="15"/>\n'
    data = '''      <PartText x="0" y="{y}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="{peso}" color="{cor}">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>'''
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Varal: roupas penduradas num varal redondo, com prendedores como ponteiros. Gerado por tools/varal.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Céu e varal (modo normal) -->
    <Group name="ceu" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ceu"/>
      </PartImage>
    </Group>
    <!-- As 12 roupas (cor + detalhes); a cada {RAJADA} s uma rajada de vento de {DURA:g} s as faz balançar -->
    <Group name="roupas" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{roupas_xml(dims)}
{data.format(y=118, peso="BOLD", cor="#fff4ecdc")}
    </Group>
    <!-- Always On: varal fino, prendedores nas horas e a data apagada -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ambient"/>
      </PartImage>
{data.format(y=118, peso="MEDIUM", cor="#ff8a8680")}
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Prendedores (horas e minutos), linha dos segundos e o botão no centro -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", hora)}
{mao("MinuteHand", "minuto", minu)}
{mao("SecondHand", "segundo", seg, tinta, sweep)}
      </AnalogClock>
      <PartImage x="213" y="213" width="24" height="24" tintColor="[CONFIGURATION.accent.1]">
        <Image resource="botao"/>
      </PartImage>
      <PartImage x="213" y="213" width="24" height="24">
        <Image resource="botao_luz"/>
      </PartImage>
    </Group>
    <!-- Always On: ponteiros vazados e o botão só em contorno -->
    <Group name="ponteiros_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_ambient", hora_a)}
{mao("MinuteHand", "minuto_ambient", minu_a)}
      </AnalogClock>
      <PartImage x="213" y="213" width="24" height="24">
        <Image resource="botao_ambient"/>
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
        "name": "Varal",
        "style": "Analógico divertido, varal de roupas",
        "description": ("Um varal redondo num céu de fim de tarde: nas 12 horas ficam 12 peças de roupa presas "
                        "por prendedores de madeira (camisetas, meias, toalhas, shorts, vestidos e uma bandana), "
                        "que marcam as horas. Os ponteiros são prendedores de madeira, os segundos uma linha fina "
                        "e, no centro, um botão de camisa. A cada 20 segundos passa uma rajada de vento e as roupas "
                        "balançam uma depois da outra, dando a volta no varal. São 5 pares de cores para as roupas "
                        "(praia, limonada, algodão-doce, marinheiro e tangerina), 1 widget à esquerda e 1 atalho "
                        "de app à direita, e no Always On ficam só o varal fino, os prendedores, a data apagada e "
                        "os ponteiros vazados."),
        "categories": ["Divertidas", "Coloridas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(ceu(), "ceu")
    save(ambient(), "ambient")
    dims = {}
    for peca in TAM:
        cor, det, (w2, h2) = roupa(peca)
        save(cor, f"roupa_{peca}")  # prefixo: "short" é palavra reservada do Java
        save(det, f"roupa_{peca}_detalhe")
        dims[peca] = (w2, h2)
    save(botao("cor"), "botao")
    save(botao("luz"), "botao_luz")
    save(botao("vazado"), "botao_ambient")
    maos = []
    for nome, img in [("hora", pino(88, 22, 16)), ("minuto", pino(128, 26, 11)), ("segundo", segundo()),
                      ("hora_ambient", pino(88, 22, 16, vazado=True)),
                      ("minuto_ambient", pino(128, 26, 11, vazado=True))]:
        im, (w, h), p = img
        save(im, nome)
        maos.append((w, h, p))
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(maos, dims)
    # mantém os espaços de widget já gerados por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
