#!/usr/bin/env python3
"""Gera a face Salto: minimalista de hora saltante (jump hour).

Uma placa lisa, na cor escolhida, com uma única janela no alto. Na janela, um tambor de
papel claro mostra o número da hora (1 a 12) em algarismos escuros: na virada da hora o
número novo salta para a janela. Os minutos não têm ponteiro: um marcador curto, na cor de destaque,
corre pela escala fina de minutos perto da borda. Embaixo, 1 widget. No Always On, fundo
preto, o número da hora em traço cinza dentro do contorno da janela, a escala só nas
horas cheias e o marcador apagado.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/salto.py
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "salto"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2
FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

CORES = [  # (chave, pt, en, es, marcador, placa)
    ("cor_ardosia", "Ardósia e laranja", "Slate and orange", "Pizarra y naranja", "#ffff8a3d", "#ff2b2f36"),
    ("cor_noite", "Azul-noite", "Midnight blue", "Azul noche", "#ff7fc4ff", "#ff16233a"),
    ("cor_musgo", "Musgo", "Moss", "Musgo", "#ffd6e36a", "#ff1f2c22"),
    ("cor_vinho", "Vinho", "Wine", "Vino", "#ffffb3a1", "#ff3a1b22"),
    ("cor_areia", "Areia", "Sand", "Arena", "#ffe0563a", "#ff5a5045"),
]
NOME = ("Salto", "Jump", "Salto")
COR_CONFIG = ("Cor", "Color", "Color")

JAN_W, JAN_H = 104, 76          # janela da hora
JAN_CY = 96                    # centro da janela (y)
CH_H = 76                      # altura dos algarismos da hora (fonte bitmap)
CREME = (241, 236, 226)
TINTA = (30, 30, 34)
CINZA_A = (150, 150, 156)      # traço do Always On
R_ESCALA = (186, 196)          # escala de minutos (de dentro, de fora)
MARCA = (176, 203, 12)         # marcador dos minutos: de, até, largura


def k(v):
    return int(round(v * S))


def polar(r, a):
    """Ponto a r pixels do centro, no ângulo a (graus, 0 = 12 horas, sentido horário)."""
    t = math.radians(a)
    return C + r * math.sin(t), C - r * math.cos(t)


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def janela_box(pad=0):
    x0, y0 = C - JAN_W / 2 - pad, JAN_CY - JAN_H / 2 - pad
    return [k(x0), k(y0), k(x0 + JAN_W + 2 * pad), k(y0 + JAN_H + 2 * pad)]


def furo(im, pad=0):
    """Abre a janela (transparente) na imagem."""
    m = Image.new("L", im.size, 255)
    ImageDraw.Draw(m).rounded_rectangle(janela_box(pad), radius=k(16 + pad), fill=0)
    a = Image.composite(im.getchannel("A"), Image.new("L", im.size, 0), m)
    im.putalpha(a)
    return im


# ---------------------------------------------------------------- imagens

def placa():
    """Placa lisa (branca, pintada com tintColor), com a janela aberta."""
    im, _ = tela(cor=(255, 255, 255, 255))
    return furo(im)


def relevo():
    """Sombras e luz da placa (sem cor): vinheta suave, sombra dentro da janela e aro."""
    im, d = tela()
    # vinheta: escurece a borda
    v = Image.new("L", (W, W), 0)
    vd = ImageDraw.Draw(v)
    for i in range(60):
        r = 225 - i
        vd.ellipse([C - r, C - r, C + r, C + r], fill=int(70 * (1 - i / 60) ** 2))
    v = v.resize(im.size, Image.LANCZOS)
    im = Image.composite(Image.new("RGBA", im.size, (0, 0, 0, 255)), im, v)
    # luz leve no alto
    luz = Image.new("L", (W, W), 0)
    ImageDraw.Draw(luz).ellipse([60, -120, 390, 200], fill=26)
    luz = luz.filter(ImageFilter.GaussianBlur(40)).resize(im.size, Image.LANCZOS)
    im = Image.alpha_composite(im, Image.merge("RGBA", (*[Image.new("L", im.size, 255)] * 3, luz)))
    d = ImageDraw.Draw(im)
    # aro fino em volta da janela (luz embaixo, sombra em cima)
    d.rounded_rectangle(janela_box(4), radius=k(20), outline=(255, 255, 255, 46), width=k(1.6))
    d.rounded_rectangle(janela_box(1.5), radius=k(17), outline=(0, 0, 0, 120), width=k(2))
    im = furo(im)
    # sombra que a placa joga dentro da janela (em cima e dos lados)
    sh = Image.new("L", im.size, 0)
    sd = ImageDraw.Draw(sh)
    b = janela_box()
    sd.rectangle([0, 0, im.width, im.height], fill=200)
    sd.rounded_rectangle([b[0] + k(3), b[1] + k(9), b[2] - k(3), b[3] + k(4)], radius=k(16), fill=0)
    sh = sh.filter(ImageFilter.GaussianBlur(k(5)))
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle(b, radius=k(16), fill=255)
    sh = Image.composite(sh, Image.new("L", im.size, 0), m)
    sombra = Image.merge("RGBA", (*[Image.new("L", im.size, 0)] * 3, sh))
    return Image.alpha_composite(im, sombra)


def escala(cor=(230, 230, 232), ambient=False):
    """Escala de minutos: 60 traços finos, mais fortes nas horas cheias."""
    im, d = tela()
    for i in range(60):
        cheia = i % 5 == 0
        if ambient and not cheia:
            continue
        r0 = R_ESCALA[0] - (4 if cheia else 0)
        alfa = 230 if cheia else 110
        larg = 3 if cheia else 1.4
        if ambient:
            alfa, larg = 200, 2
        a = i * 6
        d.line([tuple(map(k, polar(r0, a))), tuple(map(k, polar(R_ESCALA[1], a)))],
               fill=cor + (alfa,), width=k(larg))
    return im


def tambor():
    """Fundo da janela: um tambor de papel claro, mais escuro em cima e embaixo, como se girasse."""
    im, d = tela()
    x0, y0, x1, y1 = janela_box(2)
    alt = y1 - y0
    for j in range(alt):
        t = (j / alt) * 2 - 1                    # -1 em cima, 1 embaixo
        f = 1 - 0.30 * t ** 4 - 0.06 * t ** 2
        cor = tuple(int(c * f) for c in CREME)
        d.line([x0, y0 + j, x1, y0 + j], fill=cor + (255,))
    # dois fios: as bordas das placas de cima e de baixo
    for t in (0.1, 0.9):
        y = y0 + int(alt * t)
        d.line([x0, y, x1, y], fill=(0, 0, 0, 40), width=k(1))
    return im


def algarismo(ch, ambient=False):
    """Um algarismo da hora, no tamanho da fonte bitmap."""
    fonte = ImageFont.truetype(FONTE, k(54))
    bb = fonte.getbbox("0")
    w = bb[2] - bb[0] + k(4)
    im = Image.new("RGBA", (w, k(CH_H)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    gb = d.textbbox((0, 0), ch, font=fonte)
    x = (w - (gb[2] - gb[0])) / 2 - gb[0]
    y = (k(CH_H) - (bb[3] - bb[1])) / 2 - bb[1]
    if ambient:
        d.text((x, y), ch, font=fonte, fill=(0, 0, 0, 0), stroke_width=k(1.6), stroke_fill=CINZA_A + (255,))
    else:
        d.text((x, y), ch, font=fonte, fill=TINTA + (255,))
    return im


def contorno():
    """Always On: contorno fino da janela."""
    im, d = tela()
    d.rounded_rectangle(janela_box(3), radius=k(19), outline=CINZA_A + (200,), width=k(2))
    return im


def marcador(ambient=False):
    """Marcador dos minutos: barra curta de pontas redondas perto da borda (imagem do ponteiro)."""
    r0, r1, larg = MARCA
    w, h = 20, int(2 * r1) + 4
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = k(w / 2)
    topo, base = k(h / 2 - r1), k(h / 2 - r0)
    if ambient:
        d.rounded_rectangle([cx - k(larg / 2), topo, cx + k(larg / 2), base], radius=k(larg / 2),
                            outline=(255, 255, 255, 255), width=k(2))
    else:
        d.rounded_rectangle([cx - k(larg / 2), topo, cx + k(larg / 2), base], radius=k(larg / 2),
                            fill=(255, 255, 255, 255))
    return im, (w, h, 0.5)


def sombra_marcador():
    """Sombra suave do marcador (sem cor), um pouco deslocada para baixo."""
    r0, r1, larg = MARCA
    w, h = 20, int(2 * r1) + 4
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = k(w / 2)
    d.rounded_rectangle([cx - k(larg / 2 + 1), k(h / 2 - r1 + 1), cx + k(larg / 2 + 1), k(h / 2 - r0 + 3)],
                        radius=k(larg / 2), fill=(0, 0, 0, 110))
    return im.filter(ImageFilter.GaussianBlur(k(2))), (w, h, 0.5)


# ---------------------------------------------------------------- XML e módulo

def mao(res, dims, extra=""):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    return (f'        <MinuteHand resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n        </MinuteHand>')


def fonte_xml(nome, pref, larg):
    chars = "\n".join(f'      <Character name="{n}" resource="{pref}{n}" width="{larg}" height="{CH_H}"/>'
                       for n in range(10))
    return f'    <BitmapFont name="{nome}">\n{chars}\n    </BitmapFont>'


def hora_xml(fonte):
    y = int(JAN_CY - CH_H / 2)
    return (f'      <DigitalClock x="0" y="0" width="450" height="450">\n'
            f'        <TimeText format="h" hourFormat="12" align="CENTER" x="{int(C - JAN_W / 2)}" y="{y}" '
            f'width="{JAN_W}" height="{CH_H}">\n'
            f'          <BitmapFont family="{fonte}" size="{CH_H}"/>\n'
            f'        </TimeText>\n'
            f'      </DigitalClock>')


def xml(m, ms, ma, larg):
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    full = 'x="0" y="0" width="450" height="450"'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Salto: minimalista de hora saltante. Gerado por tools/salto.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
{fonte_xml("hora", "h_", larg)}
{fonte_xml("hora_contorno", "ha_", larg)}
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Modo normal: tambor claro e o número da hora por baixo, placa lisa com a janela por cima -->
    <Group name="mostrador" {full}>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage {full}>
        <Image resource="tambor"/>
      </PartImage>
{hora_xml("hora")}
      <PartImage {full} tintColor="[CONFIGURATION.accent.1]">
        <Image resource="placa"/>
      </PartImage>
      <PartImage {full}>
        <Image resource="relevo"/>
      </PartImage>
      <PartImage {full}>
        <Image resource="escala"/>
      </PartImage>
    </Group>
    <!-- Always On: número em traço cinza dentro do contorno da janela -->
    <Group name="mostrador_ambient" {full} alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{hora_xml("hora_contorno")}
      <PartImage {full}>
        <Image resource="contorno"/>
      </PartImage>
      <PartImage {full}>
        <Image resource="escala_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Marcador dos minutos, na cor de destaque (modo normal) -->
    <Group name="minutos" {full}>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock {full}>
{mao("marcador_sombra", ms)}
{mao("marcador", m, ' tintColor="[CONFIGURATION.accent.0]"')}
      </AnalogClock>
    </Group>
    <!-- Always On: marcador vazado e apagado -->
    <Group name="minutos_ambient" {full} alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <AnalogClock {full}>
{mao("marcador_ambient", ma, ' tintColor="#ffa0a0a6"')}
      </AnalogClock>
    </Group>
  </Scene>
</WatchFace>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_destaque">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
    linhas.append(f'  <string name="espaco_0">{("Embaixo", "Bottom", "Abajo")[i]}</string>')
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
        "name": "Salto",
        "style": "Minimalista, hora saltante",
        "description": ("Uma placa lisa com uma única janela no alto, como os relógios de hora saltante: na janela, "
                        "um tambor de papel claro mostra a hora de 1 a 12 em algarismos escuros, e na virada da hora "
                        "o número novo salta para lá. Os minutos não têm ponteiro: um marcador curto corre pela escala fina perto da "
                        "borda. Embaixo, 1 widget. São 5 cores (ardósia e laranja, azul-noite, musgo, vinho e "
                        "areia), e no Always On ficam só o número em traço cinza, o contorno da janela, as marcas "
                        "das horas e o marcador vazado."),
        "categories": ["Minimalistas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(tambor(), "tambor")
    for n in range(10):
        save(algarismo(str(n)), f"h_{n}")
        save(algarismo(str(n), True), f"ha_{n}")
    larg = Image.open(RES / "drawable-nodpi/h_0.png").width
    save(placa(), "placa")
    save(relevo(), "relevo")
    save(escala(), "escala")
    save(escala(CINZA_A, ambient=True), "escala_ambient")
    save(contorno(), "contorno")
    dims = []
    for nome, (im, dd) in [("marcador", marcador()), ("marcador_sombra", sombra_marcador()),
                           ("marcador_ambient", marcador(True))]:
        save(im, nome)
        dims.append(dd)
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(*dims, larg)
    # mantém o espaço de widget já gerado por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
