#!/usr/bin/env python3
"""Gera a face Colmeia: relógio digital divertido num favo de mel.

O fundo é um favo de cera escura com alvéolos cheios de mel (na cor escolhida) e alguns
tampados de cera clara, mais para a borda. No meio, uma placa hexagonal escura com borda
de mel que escorre em três gotas embaixo. Dentro dela ficam a data, a hora em algarismos
gordinhos cor de creme (os dois pontos são dois hexágonos) e dois alvéolos com um widget
e o atalho de app. A cada 15 segundos uma abelhinha atravessa a tela batendo as asas:
por cima da placa, da esquerda para a direita, e depois por baixo, voltando.
No Always On, fundo preto, contorno fino da placa, hora em traço fino e a data.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/colmeia.py
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "colmeia"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cor do mel)
    ("cor_mel", "Mel", "Honey", "Miel", "#ffeca52c"),
    ("cor_ambar", "Âmbar", "Amber", "Ámbar", "#ffdc7424"),
    ("cor_laranjeira", "Laranjeira", "Orange blossom", "Azahar", "#fff4d460"),
    ("cor_lavanda", "Lavanda", "Lavender", "Lavanda", "#ffb890ea"),
    ("cor_menta", "Menta", "Mint", "Menta", "#ff72d8a6"),
]
NOME = ("Colmeia", "Hive", "Colmena")
COR_CONFIG = ("Cor do mel", "Honey color", "Color de la miel")

FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"   # licença livre
PASSO, CH, DOIS = 46, 74, 24     # largura do algarismo, altura, largura dos dois pontos
Y_HORA = 156
Y_DATA = 120
R_PLACA = 150                    # hexágono da placa (pontas à esquerda e à direita)
CY_PLACA = 225
R_FAVO = 27                      # alvéolos do fundo
ABELHA_W, ABELHA_H = 54, 44
CICLO = 30                       # segundos: por cima em 0..6, por baixo em 15..21
VOO = 6
Y_CIMA, Y_BAIXO = 44, 386        # topo da abelha nas duas passadas
WIDGET = (134, 248, 104, 72)     # mesmas posições dos SLOTS
APP = (254, 256, 56)


def k(v):
    return int(round(v * S))


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def hexa(cx, cy, r, rot=0):
    """Hexágono com pontas à esquerda e à direita (rot=0) ou em cima e embaixo (rot=30)."""
    return [(k(cx + r * math.cos(math.radians(a + rot))), k(cy + r * math.sin(math.radians(a + rot))))
            for a in range(0, 360, 60)]


def centros_favo():
    dx, dy = 1.5 * R_FAVO, math.sqrt(3) * R_FAVO
    for col in range(-1, int(W / dx) + 2):
        for lin in range(-1, int(W / dy) + 2):
            yield col * dx, lin * dy + (dy / 2 if col % 2 else 0)


def dentro_placa(x, y, folga=0):
    """O alvéolo fica escondido atrás da placa?"""
    dx, dy = abs(x - C), abs(y - CY_PLACA)
    r = R_PLACA + folga
    return dy <= r * math.sqrt(3) / 2 and dx <= r - dy / math.sqrt(3)


# ---------------------------------------------------------------- favo de fundo

def sorteio_favo():
    rnd = random.Random(7)
    cheios, tampados = [], []
    for x, y in centros_favo():
        if dentro_placa(x, y, -10):
            continue
        d = math.hypot(x - C, y - C)
        p = rnd.random()
        if d > 150 and p < 0.5:
            cheios.append((x, y, rnd.uniform(0.75, 1.0)))
        elif d > 150 and p < 0.64:
            tampados.append((x, y))
        elif d <= 150 and p < 0.3:
            cheios.append((x, y, rnd.uniform(0.55, 0.8)))
    return cheios, tampados


def favo(cheios, tampados):
    """Cera escura com alvéolos vazios e tampados (sem tintColor)."""
    im, d = tela(cor=(46, 34, 22, 255))
    for x, y in centros_favo():
        d.polygon(hexa(x, y, R_FAVO - 3), fill=(22, 16, 11, 255))
        d.polygon(hexa(x, y - 2, R_FAVO - 7), fill=(28, 21, 14, 255))
    for x, y in tampados:
        d.polygon(hexa(x, y, R_FAVO - 3), fill=(196, 168, 112, 255))
        d.polygon(hexa(x - 1, y - 2, R_FAVO - 9), fill=(214, 188, 132, 255))
        d.ellipse((k(x - 5), k(y - 6), k(x + 3), k(y)), fill=(232, 210, 160, 255))
    # escurece a borda (vinheta) para a placa e a hora ficarem na frente
    vin = Image.new("L", (W // 3, W // 3), 0)
    dv = ImageDraw.Draw(vin)
    for i in range(60):
        r = 75 - i * 0.35
        dv.ellipse((75 - r, 75 - r, 75 + r, 75 + r), outline=int(110 * (1 - i / 60) ** 2), width=2)
    vin = vin.filter(ImageFilter.GaussianBlur(3)).resize(im.size, Image.BICUBIC)
    preto = Image.new("RGBA", im.size, (0, 0, 0, 255))
    preto.putalpha(vin)
    im.alpha_composite(preto)
    return im


def mel(cheios):
    """Mel nos alvéolos em tons de cinza (recebe a cor pelo tintColor)."""
    im, d = tela()
    for x, y, nivel in cheios:
        v = int(135 + 85 * nivel)
        d.polygon(hexa(x, y, R_FAVO - 4), fill=(v - 30, v - 30, v - 30, 255))
        d.polygon(hexa(x - 2, y - 2, R_FAVO - 9), fill=(v, v, v, 255))
    return im


def brilho(cheios):
    """Reflexo branco no mel de cada alvéolo cheio (sem tintColor)."""
    im, d = tela()
    for x, y, _ in cheios:
        d.arc((k(x - 15), k(y - 15), k(x + 9), k(y + 9)), 200, 260, fill=(255, 255, 255, 150), width=k(2.6))
        d.ellipse((k(x + 4), k(y + 4), k(x + 8), k(y + 8)), fill=(255, 255, 255, 90))
    return im


# ---------------------------------------------------------------- placa do meio

GOTAS = [(176, 16, 9), (214, 24, 11), (262, 13, 8)]   # (x, comprimento, largura) no pé da placa


def placa():
    """Placa escura com sombra e os fundos dos dois widgets (sem tintColor)."""
    im, d = tela()
    sombra = Image.new("L", im.size, 0)
    ImageDraw.Draw(sombra).polygon(hexa(C + 3, CY_PLACA + 8, R_PLACA + 4), fill=190)
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(8)))
    im.paste((0, 0, 0, 255), mask=sombra)
    d = ImageDraw.Draw(im)
    d.polygon(hexa(C, CY_PLACA, R_PLACA), fill=(24, 18, 13, 255))
    d.polygon(hexa(C, CY_PLACA - 3, R_PLACA - 16), fill=(30, 23, 16, 255))
    x, y, w, h = WIDGET
    d.rounded_rectangle((k(x), k(y), k(x + w), k(y + h)), radius=k(16), fill=(17, 13, 9, 255))
    ax, ay, aw = APP
    d.polygon(hexa(ax + aw / 2, ay + aw / 2, aw / 2 + 7, 30), fill=(17, 13, 9, 255))
    return im


def borda(cor=(255, 255, 255, 255), larg=6, gotas=True):
    """Borda de mel da placa, com gotas escorrendo embaixo (recebe a cor pelo tintColor)."""
    im, d = tela()
    d.polygon(hexa(C, CY_PLACA, R_PLACA), outline=cor, width=k(larg))
    if gotas:
        base = CY_PLACA + R_PLACA * math.sqrt(3) / 2
        for x, comp, larg_g in GOTAS:
            r = larg_g / 2
            d.rectangle((k(x - r * 0.6), k(base - 2), k(x + r * 0.6), k(base + comp - r)), fill=cor)
            d.ellipse((k(x - r), k(base + comp - 2 * r), k(x + r), k(base + comp)), fill=cor)
            d.ellipse((k(x - r * 1.6), k(base - 4), k(x + r * 1.6), k(base + 5)), fill=cor)
    return im


def brilho_borda():
    """Reflexo branco nas gotas e no alto da borda (sem tintColor)."""
    im, d = tela()
    base = CY_PLACA + R_PLACA * math.sqrt(3) / 2
    for x, comp, larg_g in GOTAS:
        r = larg_g / 2
        d.ellipse((k(x - r * 0.55), k(base + comp - 1.6 * r), k(x - r * 0.05), k(base + comp - 0.9 * r)),
                  fill=(255, 255, 255, 190))
    topo = CY_PLACA - R_PLACA * math.sqrt(3) / 2
    d.line((k(C - 50), k(topo + 1), k(C + 20), k(topo + 1)), fill=(255, 255, 255, 120), width=k(1.6))
    return im


# ---------------------------------------------------------------- abelha

def abelha(asa, olhando="direita"):
    """Abelhinha original: corpo listrado, cabeça com olho grande e asas transparentes.
    asa = 0 (para cima) ou 1 (aberta para trás): os dois quadros do voo."""
    im, d = tela(ABELHA_W, ABELHA_H)
    cx, cy = 25, 28
    # asas atrás do corpo (quadro 0) e na frente (quadro 1)
    asas = Image.new("RGBA", im.size, (0, 0, 0, 0))
    da = ImageDraw.Draw(asas)
    if asa == 0:
        elipses = [(cx - 14, cy - 27, cx + 2, cy - 5), (cx - 3, cy - 29, cx + 11, cy - 8)]
    else:
        elipses = [(cx - 24, cy - 17, cx - 2, cy - 5), (cx - 18, cy - 22, cx + 2, cy - 8)]
    for e in elipses:
        da.ellipse(tuple(k(v) for v in e), fill=(226, 242, 255, 170), outline=(40, 40, 50, 230), width=k(1.3))
    # contorno escuro do corpo (para a abelha aparecer sobre o mel)
    d.ellipse((k(cx - 18), k(cy - 12), k(cx + 14), k(cy + 12)), fill=(30, 22, 14, 255))
    d.polygon([(k(cx - 16), k(cy - 3)), (k(cx - 25), k(cy + 1)), (k(cx - 16), k(cy + 4))], fill=(30, 22, 14, 255))
    corpo = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(corpo)
    dc.ellipse((k(cx - 16), k(cy - 10), k(cx + 12), k(cy + 10)), fill=(252, 200, 40, 255))
    listras = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(listras)
    for x0 in (cx - 10, cx - 1):
        dl.polygon([(k(x0), k(cy - 12)), (k(x0 + 5), k(cy - 12)), (k(x0 + 3), k(cy + 12)), (k(x0 - 2), k(cy + 12))],
                   fill=(34, 24, 16, 255))
    mascara = corpo.getchannel("A")
    corpo.paste(listras, mask=Image.composite(listras.getchannel("A"), Image.new("L", im.size, 0), mascara))
    dc.ellipse((k(cx - 12), k(cy - 8), k(cx + 2), k(cy - 3)), fill=(255, 232, 140, 200))
    im.alpha_composite(corpo)
    d = ImageDraw.Draw(im)
    # cabeça, olho, sorriso e antenas
    hx, hy = cx + 16, cy - 2
    d.ellipse((k(hx - 9), k(hy - 9), k(hx + 9), k(hy + 9)), fill=(34, 24, 16, 255))
    d.ellipse((k(hx - 1), k(hy - 6), k(hx + 6), k(hy + 1)), fill=(255, 255, 255, 255))
    d.ellipse((k(hx + 1.5), k(hy - 4.5), k(hx + 5.5), k(hy - 0.5)), fill=(20, 14, 10, 255))
    d.arc((k(hx - 1), k(hy - 1), k(hx + 7), k(hy + 6)), 20, 120, fill=(255, 210, 120, 255), width=k(1.3))
    for ax, ay in ((hx + 3, hy - 17), (hx + 9, hy - 14)):
        d.line((k(hx + 1), k(hy - 7), k(ax), k(ay)), fill=(34, 24, 16, 255), width=k(1.6))
        d.ellipse((k(ax - 2), k(ay - 2), k(ax + 2), k(ay + 2)), fill=(34, 24, 16, 255))
    if asa == 0:
        asas.alpha_composite(im)
        im = asas
    else:
        im.alpha_composite(asas)
    if olhando == "esquerda":
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return im


# ---------------------------------------------------------------- algarismos

def mascara_digito(ch, w):
    m = Image.new("L", (k(w), k(CH)), 0)
    dm = ImageDraw.Draw(m)
    if ch == ":":
        for y in (CH * 0.36, CH * 0.68):
            dm.polygon(hexa(w / 2, y, 7.5, 30), fill=255)
    else:
        dm.text((k(w / 2), k(CH / 2)), ch, font=ImageFont.truetype(FONTE, k(70)), fill=255, anchor="mm")
    return m


def digito(ch, fino=False):
    w = DOIS if ch == ":" else PASSO
    m = mascara_digito(ch, w)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if fino:
        borda_ = m.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 128 else 0)
        miolo = m.filter(ImageFilter.MinFilter(3)).point(lambda v: 255 if v > 128 else 0)
        borda_.paste(0, mask=miolo)
        im.paste((214, 200, 176, 255), mask=borda_)
        return im
    gorda = m.filter(ImageFilter.MaxFilter(5))
    sombra = Image.new("L", m.size, 0)
    sombra.paste(gorda, (k(1.5), k(3.5)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(1.2)))
    im.paste((0, 0, 0, 255), mask=sombra.point(lambda v: v * 200 // 255))
    grad = Image.new("RGBA", m.size)
    dg = ImageDraw.Draw(grad)
    for y in range(m.height):
        t = y / m.height
        dg.line((0, y, m.width, y), fill=(int(255 - 14 * t), int(246 - 26 * t), int(226 - 46 * t), 255))
    corpo = Image.new("RGBA", m.size, (0, 0, 0, 0))
    corpo.paste(grad, mask=gorda)
    im.alpha_composite(corpo)
    return im


# ---------------------------------------------------------------- XML e módulo

def t_ciclo():
    return f"([SECOND_MILLISECOND] % {CICLO})"


def janela(t, a, b):
    """Expressão 1 dentro de [a, b), 0 fora (com bordas de 1 ms)."""
    return f"clamp(({t} - {a}) * 1000, 0, 1) * clamp(({b} - {t}) * 1000, 0, 1)"


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]}"/>'
                       for i, c in enumerate(CORES))
    t = t_ciclo()
    meio = CICLO // 2
    distancia = W + ABELHA_W + 40
    passadas = [  # (lado, janela, x, y)
        ("d", janela(t, 0, VOO), f"-{ABELHA_W + 20} + {distancia} * ({t} / {VOO})",
         f"{Y_CIMA} + 9 * sin({t} * 3.1)"),
        ("e", janela(t, meio, meio + VOO), f"{W + 20} - {distancia} * (({t} - {meio}) / {VOO})",
         f"{Y_BAIXO} + 5 * sin({t} * 3.4)"),
    ]
    bate = "clamp((floor([SECOND_MILLISECOND] * 10) % 2) * 1000, 0, 1)"
    abelhas = []
    for lado, jan, x, y in passadas:
        for q, quadro in (("0", bate), ("1", f"(1 - {bate})")):
            abelhas.append(f'''      <PartImage x="0" y="0" width="{ABELHA_W}" height="{ABELHA_H}">
        <Transform target="x" value="{x}"/>
        <Transform target="y" value="{y}"/>
        <Transform target="alpha" value="255 * {jan} * {quadro}"/>
        <Image resource="abelha_{lado}{q}"/>
      </PartImage>''')
    chars = "\n".join(f'      <Character name="{c}" resource="d_{n}" width="{DOIS if c == ":" else PASSO}" height="{CH}"/>'
                      for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")])
    chars_a = chars.replace('resource="d_', 'resource="f_')
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Colmeia: digital divertido, favo de mel com uma abelhinha que passa com pausa.
     Gerado por tools/colmeia.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="favo">
{chars}
    </BitmapFont>
    <BitmapFont name="fina">
{chars_a}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Favo de cera, mel na cor escolhida e a placa do meio -->
    <Group name="colmeia" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="favo"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="mel"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="brilho"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="placa"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="borda"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="brilho_borda"/>
      </PartImage>
      <!-- Abelha: atravessa a cada 15 s (6 s voando, 9 s de pausa), asas em 2 quadros -->
{chr(10).join(abelhas)}
      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="BOLD" color="[CONFIGURATION.accent.0]">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: contorno fino da placa e a data apagada -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="borda_ambient"/>
      </PartImage>
      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="MEDIUM" color="#ff9a9080">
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
        <BitmapFont family="favo" size="{CH}"/>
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
        "name": "Colmeia",
        "style": "Digital divertido, favo de mel",
        "description": ("Um favo de mel no pulso: em volta, alvéolos de cera escura cheios de mel brilhante "
                        "e alguns tampados de cera clara. No meio, uma placa hexagonal escura com borda de mel "
                        "que escorre em três gotinhas, e dentro dela a data, a hora em algarismos gordinhos cor "
                        "de creme (os dois pontos são dois hexágonos) e dois alvéolos com um widget e o atalho "
                        "de app. A cada 15 segundos uma abelhinha atravessa a tela batendo as asas, por cima "
                        "da placa e depois por baixo, de volta. São 5 cores de mel: Mel, Âmbar, Laranjeira, "
                        "Lavanda e Menta. No Always On ficam só o contorno fino da placa, a hora em traço fino "
                        "e a data."),
        "categories": ["Divertidas", "Coloridas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    cheios, tampados = sorteio_favo()
    save(favo(cheios, tampados), "favo")
    save(mel(cheios), "mel")
    save(brilho(cheios), "brilho")
    save(placa(), "placa")
    save(borda(), "borda")
    save(brilho_borda(), "brilho_borda")
    save(borda(cor=(255, 255, 255, 120), larg=2.5, gotas=False), "borda_ambient")
    for lado, olhando in (("d", "direita"), ("e", "esquerda")):
        for q in (0, 1):
            save(abelha(q, olhando), f"abelha_{lado}{q}")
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
