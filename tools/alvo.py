#!/usr/bin/env python3
"""Gera a face Alvo: relógio digital esportivo de tiro com arco.

No alto, um alvo de tiro com arco (cinco faixas: centro, meio e fora nas cores escolhidas,
mais a faixa preta e a branca) preso num fardo redondo de palha. Embaixo, a hora em
algarismos largos e firmes cor de creme sobre o fundo escuro do estande, a data e, no pé,
um widget e o atalho de app. A cada 20 segundos uma flecha chega voando do alto à direita,
crava perto do centro, treme um pouco, fica ali alguns segundos e some. A cada vez ela
acerta um ponto um pouco diferente.
No Always On, fundo preto, só o contorno fino das faixas do alvo, a hora em traço fino e
a data.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/alvo.py
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "alvo"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, centro, meio, fora)
    ("cor_olimpico", "Olímpico", "Olympic", "Olímpico", "#ffffd23c", "#ffe8433a", "#ff3b8ee0"),
    ("cor_brasa", "Brasa", "Ember", "Brasa", "#ffffe08a", "#ffff8f3a", "#ffc4321e"),
    ("cor_neon", "Neon", "Neon", "Neón", "#ffb8ff5a", "#ffff4fa8", "#ff3fd4ff"),
    ("cor_gelo", "Gelo", "Ice", "Hielo", "#ffd8f2ff", "#ff74bdf0", "#ff2f62b0"),
    ("cor_mata", "Mata", "Forest", "Bosque", "#ffe6e26a", "#ff86c45a", "#ff3b7c52"),
]
NOME = ("Alvo", "Target", "Diana")
COR_CONFIG = ("Cores do alvo", "Target colors", "Colores de la diana")

FONTE = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"   # licença livre (OFL)
PASSO, CH, DOIS = 50, 80, 24     # largura do algarismo, altura, largura dos dois pontos
Y_HORA = 204
Y_DATA = 286
AX, AY, R = 225, 116, 70         # centro e raio do alvo
FARDO = 86                       # raio do fardo de palha
CICLO, VOO = 20, 0.35            # segundos
ATRASO = 11                      # a flecha já está cravada às 10:08:32 da prévia
# flecha: imagem com a flecha já inclinada (vem do alto à direita, 30° com a horizontal)
ANG = math.radians(30)
FL = 118                          # comprimento visível da flecha (da ponta cravada à nock)
FPAD = 12
FW = int(FL * math.cos(ANG) + 2 * FPAD) + 4
FH = int(FL * math.sin(ANG) + 2 * FPAD) + 4
TX, TY = FPAD, FH - FPAD          # ponto cravado dentro da imagem
DIST = 330                        # de onde ela parte, ao longo da direção


def k(v):
    return int(round(v * S))


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


# ---------------------------------------------------------------- fundo e fardo

def fundo():
    """Estande escuro: degradê frio, luz suave atrás do alvo, piso com faixas de raia,
    vinheta na borda e o fardo redondo de palha (sem tintColor)."""
    im = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    for y in range(W):
        t = y / W
        d.line((0, y, W, y), fill=(int(24 - 10 * t), int(30 - 12 * t), int(34 - 12 * t), 255))
    luz = Image.new("L", (W, W), 0)
    ImageDraw.Draw(luz).ellipse((AX - 150, AY - 120, AX + 150, AY + 130), fill=60)
    luz = luz.filter(ImageFilter.GaussianBlur(40))
    im.paste((210, 220, 200, 255), mask=luz)
    vin = Image.new("L", (W, W), 0)
    dv = ImageDraw.Draw(vin)
    for i in range(90):
        r = 225 - i
        dv.ellipse((C - r, C - r, C + r, C + r), outline=int(170 * (1 - i / 90) ** 2.2), width=2)
    vin = vin.filter(ImageFilter.GaussianBlur(6))
    preto = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    preto.putalpha(vin)
    im.alpha_composite(preto)
    big = im.resize((k(W), k(W)), Image.BICUBIC)
    big.alpha_composite(fardo())
    return big


def fardo():
    """Fardo redondo de palha trançada atrás do alvo, com sombra no chão."""
    im, d = tela()
    sombra = Image.new("L", im.size, 0)
    ImageDraw.Draw(sombra).ellipse((k(AX - FARDO + 6), k(AY - FARDO + 12), k(AX + FARDO + 6), k(AY + FARDO + 12)), fill=200)
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(8)))
    im.paste((0, 0, 0, 255), mask=sombra)
    d = ImageDraw.Draw(im)
    d.ellipse((k(AX - FARDO), k(AY - FARDO), k(AX + FARDO), k(AY + FARDO)), fill=(168, 134, 72, 255))
    # palha em espiral: muitos fios curtos tangentes ao círculo
    rnd = random.Random(7)
    for _ in range(1800):
        r = rnd.uniform(R - 4, FARDO - 1.5)
        a = rnd.uniform(0, 2 * math.pi)
        da = rnd.uniform(0.06, 0.16)
        cor = rnd.choice([(196, 162, 92), (140, 108, 54), (214, 184, 118), (120, 92, 44)])
        pts = [(k(AX + r * math.cos(a + j * da / 4)), k(AY + r * math.sin(a + j * da / 4))) for j in range(5)]
        d.line(pts, fill=cor + (rnd.randint(120, 230),), width=k(rnd.uniform(0.6, 1.2)))
    # sulcos das voltas do fardo
    for r in (FARDO - 5, FARDO - 11):
        d.ellipse((k(AX - r), k(AY - r), k(AX + r), k(AY + r)), outline=(90, 66, 30, 150), width=k(1.2))
    # luz em cima, sombra embaixo (volume)
    vol = Image.new("L", im.size, 0)
    ImageDraw.Draw(vol).ellipse((k(AX - FARDO), k(AY - FARDO), k(AX + FARDO), k(AY + FARDO)), fill=255)
    esc = Image.new("L", im.size, 0)
    ImageDraw.Draw(esc).ellipse((k(AX - FARDO - 30), k(AY - FARDO - 60), k(AX + FARDO - 10), k(AY + FARDO - 30)), fill=255)
    esc = esc.filter(ImageFilter.GaussianBlur(k(18)))
    m = Image.composite(Image.new("L", im.size, 0), vol, esc).point(lambda v: v * 130 // 255)
    im.paste((30, 20, 8, 255), mask=m)
    return im


def faces_alvo():
    """Camada sem tintColor por cima das faixas pintadas: linhas finas entre as zonas,
    cruzinho no centro e um leve sombreado de papel."""
    im, d = tela(2 * R + 8, 2 * R + 8)
    cx = cy = R + 4
    for i in range(1, 11):
        r = R * i / 10
        # linha escura nas zonas claras, clara na zona preta
        cor = (255, 255, 255, 110) if i in (7, 8) else (0, 0, 0, 90)
        if i == 10:
            cor = (0, 0, 0, 120)
        w = 0.9 if i % 2 else 1.3
        d.ellipse((k(cx - r), k(cy - r), k(cx + r), k(cy + r)), outline=cor, width=k(w))
    s = 2.4
    d.line((k(cx - s), k(cy), k(cx + s), k(cy)), fill=(0, 0, 0, 150), width=k(0.8))
    d.line((k(cx), k(cy - s), k(cx), k(cy + s)), fill=(0, 0, 0, 150), width=k(0.8))
    # sombreado do papel: mais escuro embaixo à direita
    som = Image.new("L", im.size, 0)
    ImageDraw.Draw(som).ellipse((k(cx - R), k(cy - R), k(cx + R), k(cy + R)), fill=255)
    luz = Image.new("L", im.size, 0)
    ImageDraw.Draw(luz).ellipse((k(cx - R - 26), k(cy - R - 30), k(cx + R - 14), k(cy + R - 18)), fill=255)
    luz = luz.filter(ImageFilter.GaussianBlur(k(16)))
    m = Image.composite(Image.new("L", im.size, 0), som, luz).point(lambda v: v * 70 // 255)
    im.paste((0, 0, 0, 255), mask=m)
    # pinos que prendem o papel no fardo
    for a in (45, 135, 225, 315):
        x, y = cx + (R - 4) * math.cos(math.radians(a)), cy + (R - 4) * math.sin(math.radians(a))
        d.ellipse((k(x - 2.2), k(y - 2.2), k(x + 2.2), k(y + 2.2)), fill=(200, 200, 196, 255), outline=(60, 60, 60, 255), width=k(0.6))
    return im


def contorno_alvo():
    """Always On: só as bordas das cinco faixas, em cinza apagado, e o centro."""
    im, d = tela(2 * R + 8, 2 * R + 8)
    cx = cy = R + 4
    for i in (2, 4, 6, 8, 10):
        r = R * i / 10
        d.ellipse((k(cx - r), k(cy - r), k(cx + r), k(cy + r)), outline=(120, 120, 120, 255), width=k(1.4))
    r = 3
    d.ellipse((k(cx - r), k(cy - r), k(cx + r), k(cy + r)), fill=(120, 120, 120, 255))
    return im


# ---------------------------------------------------------------- flecha

def flecha(parte):
    """A flecha inclinada: 'haste' (sem tinta: haste de carbono, nock e a marca no papel)
    ou 'penas' (branca, colorida com tintColor)."""
    im, d = tela(FW, FH)
    ux, uy = math.cos(ANG), -math.sin(ANG)      # da ponta para a nock
    nx, ny = -uy, ux                            # perpendicular

    def p(t, o=0):
        return (k(TX + ux * t + nx * o), k(TY + uy * t + ny * o))

    if parte == "haste":
        # furinho escuro onde a flecha entrou
        d.ellipse((k(TX - 3), k(TY - 3), k(TX + 3), k(TY + 3)), fill=(20, 14, 8, 200))
        # sombra da haste
        d.line([(x + k(2), y + k(3)) for x, y in (p(2), p(FL - 4))], fill=(0, 0, 0, 90), width=k(4))
        d.line((p(1), p(FL - 6)), fill=(34, 36, 40, 255), width=k(3.4))
        d.line((p(1, -0.8), p(FL - 6, -0.8)), fill=(120, 126, 134, 255), width=k(1))
        # anel e nock no fim
        d.line((p(FL - 30), p(FL - 27)), fill=(200, 200, 200, 255), width=k(3.6))
        d.line((p(FL - 6), p(FL)), fill=(236, 232, 220, 255), width=k(4.2))
        return im
    # três penas curvas (vistas de lado: duas em cima e embaixo)
    for lado in (1, -1):
        pts = [p(FL - 8, 0), p(FL - 10, 7 * lado), p(FL - 26, 8 * lado), p(FL - 34, 2.5 * lado), p(FL - 34, 0)]
        d.polygon(pts, fill=(255, 255, 255, 255))
    d.line((p(FL - 9, 0), p(FL - 34, 0)), fill=(255, 255, 255, 255), width=k(2.6))
    return im


def flecha_detalhe():
    """Detalhe sem tinta por cima das penas: sombra e listra fina."""
    im, d = tela(FW, FH)
    ux, uy = math.cos(ANG), -math.sin(ANG)
    nx, ny = -uy, ux

    def p(t, o=0):
        return (k(TX + ux * t + nx * o), k(TY + uy * t + ny * o))
    d.polygon([p(FL - 9, 0), p(FL - 11, 6.5), p(FL - 26, 7.5), p(FL - 33, 2.5)], fill=(0, 0, 0, 60))
    d.line((p(FL - 12, 0), p(FL - 32, 0)), fill=(30, 30, 30, 200), width=k(1.2))
    return im


# ---------------------------------------------------------------- algarismos

def mascara_digito(ch, w):
    m = Image.new("L", (k(w), k(CH)), 0)
    dm = ImageDraw.Draw(m)
    if ch == ":":
        for y in (CH * 0.36, CH * 0.66):
            dm.rectangle((k(w / 2 - 5), k(y - 5), k(w / 2 + 5), k(y + 5)), fill=255)
    else:
        dm.text((k(w / 2), k(CH / 2 + 1)), ch, font=ImageFont.truetype(FONTE, k(76)), fill=255, anchor="mm")
    return m


def digito(ch, fino=False):
    w = DOIS if ch == ":" else PASSO
    m = mascara_digito(ch, w)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if fino:
        borda = m.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 128 else 0)
        miolo = m.filter(ImageFilter.MinFilter(3)).point(lambda v: 255 if v > 128 else 0)
        borda.paste(0, mask=miolo)
        im.paste((210, 210, 204, 255), mask=borda)
        return im
    sombra = Image.new("L", m.size, 0)
    sombra.paste(m, (k(1.5), k(3)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(1.6)))
    im.paste((0, 0, 0, 255), mask=sombra.point(lambda v: v * 220 // 255))
    grad = Image.new("RGBA", m.size)
    dg = ImageDraw.Draw(grad)
    for y in range(m.height):
        t = y / m.height
        dg.line((0, y, m.width, y), fill=(int(255 - 10 * t), int(250 - 18 * t), int(238 - 30 * t), 255))
    corpo = Image.new("RGBA", m.size, (0, 0, 0, 0))
    corpo.paste(grad, mask=m)
    im.alpha_composite(corpo)
    return im


# ---------------------------------------------------------------- XML e módulo

def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>'
                       for i, c in enumerate(CORES))
    chars = "\n".join(f'      <Character name="{c}" resource="d_{n}" width="{DOIS if c == ":" else PASSO}" height="{CH}"/>'
                      for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")])
    chars_a = chars.replace('resource="d_', 'resource="f_')
    faixas = []
    for i, cor in ((10, "#fff2efe6"), (8, "#ff24262a"), (6, "[CONFIGURATION.accent.2]"),
                   (4, "[CONFIGURATION.accent.1]"), (2, "[CONFIGURATION.accent.0]")):
        r = R * i // 10
        faixas.append(f'''        <Ellipse x="{AX - r}" y="{AY - r}" width="{2 * r}" height="{2 * r}">
          <Fill color="{cor}"/>
        </Ellipse>''')
    faixas = "\n".join(faixas)
    lado = 2 * R + 8
    # flecha: t = tempo no ciclo; p = 0 no início do voo, 1 quando crava
    t = f"(([SECOND_MILLISECOND] + {ATRASO}) % {CICLO})"
    p = f"clamp({t} / {VOO}, 0, 1)"
    ciclo = f"(floor(([SECOND] + {ATRASO}) / {CICLO}) % 3)"
    hx = f"({AX} + 9 * sin({ciclo} * 2.1 + 0.4))"
    hy = f"({AY} + 8 * cos({ciclo} * 2.6 + 0.9))"
    dx, dy = DIST * math.cos(ANG), DIST * math.sin(ANG)
    fx = f"{hx} - {TX} + {dx:.1f} * (1 - {p})"
    fy = f"{hy} - {TY} - {dy:.1f} * (1 - {p})"
    tremor = f"4 * sin(({t} - {VOO}) * 48) * clamp(({t} - {VOO}) * 1000, 0, 1) * clamp(1 - ({t} - {VOO}) / 0.8, 0, 1)"
    alfa = f"255 * clamp((7.5 - {t}) * 2.5, 0, 1)"
    pvx, pvy = TX / FW, TY / FH

    def parte_flecha(res, tinta=""):
        return f'''      <PartImage x="{AX}" y="{AY}" width="{FW}" height="{FH}" pivotX="{pvx:.4f}" pivotY="{pvy:.4f}"{tinta}>
        <Transform target="x" value="{fx}"/>
        <Transform target="y" value="{fy}"/>
        <Transform target="angle" value="{tremor}"/>
        <Transform target="alpha" value="{alfa}"/>
        <Image resource="{res}"/>
      </PartImage>'''
    flechas = "\n".join([parte_flecha("flecha_haste"),
                         parte_flecha("flecha_penas", ' tintColor="[CONFIGURATION.accent.1]"'),
                         parte_flecha("flecha_detalhe")])
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Alvo: digital esportivo, tiro com arco. Uma flecha crava no alvo a cada 20 s.
     Gerado por tools/alvo.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="alvo">
{chars}
    </BitmapFont>
    <BitmapFont name="fina">
{chars_a}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Estande, fardo de palha e o alvo com as faixas nas cores escolhidas -->
    <Group name="estande" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="fundo"/>
      </PartImage>
      <PartDraw x="0" y="0" width="450" height="450">
{faixas}
      </PartDraw>
      <PartImage x="{AX - R - 4}" y="{AY - R - 4}" width="{lado}" height="{lado}">
        <Image resource="linhas_alvo"/>
      </PartImage>
      <!-- A cada 20 s (aos 9, 29 e 49 s): a flecha voa do alto à direita, crava, treme e some depois de 7 s -->
{flechas}
      <PartText x="100" y="{Y_DATA}" width="250" height="30">
        <Text align="CENTER" ellipsis="TRUE">
          <Font family="SYNC_TO_DEVICE" size="21" weight="BOLD" color="#ffb9c2c6">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: contorno das faixas do alvo e a data apagada -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="{AX - R - 4}" y="{AY - R - 4}" width="{lado}" height="{lado}">
        <Image resource="contorno_alvo"/>
      </PartImage>
      <PartText x="100" y="{Y_DATA}" width="250" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="21" weight="MEDIUM" color="#ff8f9396">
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
        <BitmapFont family="alvo" size="{CH}"/>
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
        "name": "Alvo",
        "style": "Digital esportivo, tiro com arco",
        "description": ("Tiro com arco no pulso: no alto, um alvo de cinco faixas preso num fardo redondo de "
                        "palha, sobre o fundo escuro do estande. Embaixo, a hora em algarismos largos cor de "
                        "creme, a data e, no pé, um widget e o atalho de app. A cada 20 segundos uma flecha "
                        "chega voando do alto à direita, crava perto do centro, treme um pouco, fica ali alguns "
                        "segundos e some; a cada vez acerta um ponto um pouco diferente. São 5 combinações de "
                        "cores para as faixas do alvo e as penas da flecha: Olímpico, Brasa, Neon, Gelo e Mata. "
                        "No Always On ficam só o contorno fino das faixas, a hora em traço fino e a data."),
        "categories": ["Esportivas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(fundo(), "fundo")
    save(faces_alvo(), "linhas_alvo")
    save(contorno_alvo(), "contorno_alvo")
    save(flecha("haste"), "flecha_haste")
    save(flecha("penas"), "flecha_penas")
    save(flecha_detalhe(), "flecha_detalhe")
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
