#!/usr/bin/env python3
"""Gera a face Régua: digital minimalista, com os minutos numa régua que corre.

Um fundo liso e escuro, na cor escolhida. No alto, a data pequena e a hora em algarismos
finos. Logo abaixo, uma régua horizontal com um traço por minuto e o número de cada minuto
embaixo. Um fio fixo no meio, na cor de destaque, marca o minuto atual: quando o minuto
vira, a régua anda um passo para a esquerda, num deslize de 0,7 s, e fica parada o resto do
minuto. As pontas da régua se apagam aos poucos, para o minuto do meio ficar em destaque.
Embaixo, 1 widget. No Always On, fundo preto, a hora em traço fino, a régua em cinza
apagado (sem deslize) e o fio da cor de destaque com pouco brilho.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/regua.py
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "regua"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2
FONTE_HORA = "/usr/share/fonts/opentype/inter/InterDisplay-Light.otf"
FONTE_MIN = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"

CORES = [  # (chave, pt, en, es, traço/hora, fundo, fio)
    ("cor_grafite", "Grafite", "Graphite", "Grafito", "#ffefebe3", "#ff1b1c20", "#ffff7a3d"),
    ("cor_marinho", "Marinho", "Navy", "Marino", "#ffe9eff8", "#ff101a2c", "#ffffd23f"),
    ("cor_floresta", "Floresta", "Forest", "Bosque", "#ffe7efe4", "#ff13231a", "#ffff6f61"),
    ("cor_vinho", "Vinho", "Wine", "Vino", "#fff6eadc", "#ff2a1419", "#ffffb35c"),
    ("cor_noite", "Noite", "Night", "Noche", "#fff4f4f4", "#ff09090b", "#ff3fd4ff"),
]
NOME = ("Régua", "Ruler", "Regla")
COR_CONFIG = ("Cor", "Color", "Color")
ESPACO = ("Embaixo", "Bottom", "Abajo")

# hora
CH_H = 96            # altura da caixa dos algarismos da hora
Y_HORA = 112
TAM_HORA = 92        # tamanho da fonte da hora (px na tela)
# régua
PASSO = 42           # pixels por minuto
M0, M1 = -5, 64      # minutos desenhados na régua (sobra dos dois lados)
RY, RH = 228, 80     # caixa da régua (y, altura)
BASE = 8             # linha de base da régua, dentro da caixa
TRACO = (12, 22)     # altura do traço de minuto e do traço de 5 minutos
TAM_MIN = 22         # números dos minutos
Y_NUM = 46           # centro dos números, dentro da caixa
FIO_X = C            # o fio fixo do minuto atual
DESLIZE = 0.7        # segundos do deslize na virada do minuto
CINZA_A = (150, 150, 156)
RW = (M1 - M0 + 1) * PASSO


def k(v):
    return int(round(v * S))


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- imagens

def regua(ambient=False):
    """A régua inteira, em branco (pintada com tintColor): linha de base, traços e números."""
    im, d = tela(RW, RH)
    fonte = ImageFont.truetype(FONTE_MIN, k(TAM_MIN))
    larg_base = 1.2 if ambient else 1.6
    d.line([0, k(BASE), k(RW), k(BASE)], fill=(255, 255, 255, 120 if not ambient else 150), width=k(larg_base))
    for m in range(M0, M1 + 1):
        x = k((m - M0) * PASSO + PASSO / 2)
        cinco = m % 5 == 0
        h = TRACO[1] if cinco else TRACO[0]
        larg = (2.4 if cinco else 1.6) if not ambient else (1.6 if cinco else 1.0)
        alfa = 255 if cinco else 190
        d.line([x, k(BASE), x, k(BASE + h)], fill=(255, 255, 255, alfa), width=k(larg))
        txt = f"{m % 60:02d}"
        bb = d.textbbox((0, 0), txt, font=fonte, anchor="mm")
        if ambient:
            d.text((x, k(Y_NUM)), txt, font=fonte, anchor="mm", fill=(0, 0, 0, 0),
                   stroke_width=k(0.9), stroke_fill=(255, 255, 255, 255))
        else:
            d.text((x, k(Y_NUM)), txt, font=fonte, anchor="mm", fill=(255, 255, 255, 255 if cinco else 225))
    return im


def mascara():
    """Esmaece as pontas da régua: branco (pintado com a cor do fundo) que some no meio."""
    im = Image.new("L", (W, RH), 0)
    px = im.load()
    for x in range(W):
        dx = abs(x + 0.5 - FIO_X)
        a = 0.55 * smooth(18, 60, dx) + 0.45 * smooth(60, 128, dx)
        for y in range(RH):
            px[x, y] = int(255 * a)
    im = im.resize((k(W), k(RH)), Image.BILINEAR)
    return Image.merge("RGBA", (*[Image.new("L", im.size, 255)] * 3, im))


def relevo():
    """Sombras do fundo (sem cor): vinheta suave e uma luz leve no alto."""
    im, _ = tela()
    v = Image.new("L", (W, W), 0)
    vd = ImageDraw.Draw(v)
    for i in range(70):
        r = 225 - i
        vd.ellipse([C - r, C - r, C + r, C + r], fill=int(110 * (1 - i / 70) ** 2))
    v = v.resize(im.size, Image.LANCZOS)
    im = Image.composite(Image.new("RGBA", im.size, (0, 0, 0, 255)), im, v)
    luz = Image.new("L", (W, W), 0)
    ImageDraw.Draw(luz).ellipse([70, -140, 380, 190], fill=20)
    luz = luz.filter(ImageFilter.GaussianBlur(45)).resize(im.size, Image.LANCZOS)
    return Image.alpha_composite(im, Image.merge("RGBA", (*[Image.new("L", im.size, 255)] * 3, luz)))


def fio(ambient=False):
    """O fio fixo do minuto atual: um traço vertical com um triângulo pequeno no alto."""
    w, h = 20, 42
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = k(w / 2)
    lg = 1.8 if ambient else 3
    d.polygon([(cx - k(6), 0), (cx + k(6), 0), (cx, k(8))], fill=(255, 255, 255, 255))
    d.rounded_rectangle([cx - k(lg / 2), k(4), cx + k(lg / 2), k(h - 2)], radius=k(lg / 2),
                        fill=(255, 255, 255, 255))
    return im, (w, h)


def algarismo(ch, ambient=False):
    """Um algarismo da hora, no tamanho da fonte bitmap (todos com a mesma largura)."""
    fonte = ImageFont.truetype(FONTE_HORA, k(TAM_HORA))
    larg = max(fonte.getbbox(str(n))[2] - fonte.getbbox(str(n))[0] for n in range(10)) + k(8)
    im = Image.new("RGBA", (larg, k(CH_H)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = k(CH_H) / 2
    if ambient:
        d.text((larg / 2, y), ch, font=fonte, anchor="mm", fill=(0, 0, 0, 0),
               stroke_width=k(1.3), stroke_fill=CINZA_A + (255,))
    else:
        d.text((larg / 2, y), ch, font=fonte, anchor="mm", fill=(255, 255, 255, 255))
    return im


# ---------------------------------------------------------------- XML e módulo

def fonte_xml(nome, pref, larg):
    chars = "\n".join(f'      <Character name="{n}" resource="{pref}{n}" width="{larg}" height="{CH_H}"/>'
                      for n in range(10))
    return f'    <BitmapFont name="{nome}">\n{chars}\n    </BitmapFont>'


def hora_xml(fonte, tint):
    return (f'      <DigitalClock x="0" y="0" width="450" height="450">\n'
            f'        <TimeText format="hh" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="105" y="{Y_HORA}" '
            f'width="240" height="{CH_H}"{tint}>\n'
            f'          <BitmapFont family="{fonte}" size="{CH_H}"/>\n'
            f'        </TimeText>\n'
            f'      </DigitalClock>')


def data_xml(cor):
    return (f'      <PartText x="125" y="78" width="200" height="30">\n'
            f'        <Text align="CENTER">\n'
            f'          <Font family="SYNC_TO_DEVICE" size="21" weight="MEDIUM" color="{cor}">\n'
            f'            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/>'
            f'<Parameter expression="[DAY]"/></Template>\n'
            f'          </Font>\n'
            f'        </Text>\n'
            f'      </PartText>')


def regua_xml(res, tint, pos):
    # o minuto p fica embaixo do fio quando x = FIO_X - ((p - M0) * PASSO + PASSO / 2)
    x0 = FIO_X - (-M0 * PASSO + PASSO / 2)
    return (f'      <PartImage x="0" y="{RY}" width="{RW}" height="{RH}" tintColor="{tint}">\n'
            f'        <Image resource="{res}"/>\n'
            f'        <Transform target="x" value="{x0:g} - {PASSO} * ({pos})"/>\n'
            f'      </PartImage>')


def xml(larg, fio_dims):
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>'
                       for i, c in enumerate(CORES))
    full = 'x="0" y="0" width="450" height="450"'
    t = f"clamp([SECOND_MILLISECOND] / {DESLIZE}, 0, 1)"
    pos = f"[MINUTE] - 1 + {t} * {t} * (3 - 2 * {t})"
    fw, fh = fio_dims
    fx, fy = int(FIO_X - fw / 2), RY - 8
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Régua: digital minimalista, minutos numa régua que corre. Gerado por tools/regua.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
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
    <!-- Modo normal: fundo liso, data, hora e a régua que anda um passo a cada minuto -->
    <Group name="mostrador" {full}>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw {full}>
        <Rectangle {full}>
          <Fill color="[CONFIGURATION.accent.1]"/>
        </Rectangle>
      </PartDraw>
{regua_xml("regua", "[CONFIGURATION.accent.0]", pos)}
      <PartImage x="0" y="{RY}" width="450" height="{RH}" tintColor="[CONFIGURATION.accent.1]">
        <Image resource="mascara"/>
      </PartImage>
      <PartImage {full}>
        <Image resource="relevo"/>
      </PartImage>
{data_xml("[CONFIGURATION.accent.0]")}
{hora_xml("hora", ' tintColor="[CONFIGURATION.accent.0]"')}
      <PartImage x="{fx}" y="{fy}" width="{fw}" height="{fh}" tintColor="[CONFIGURATION.accent.2]">
        <Image resource="fio"/>
      </PartImage>
    </Group>
    <!-- Always On: hora em traço fino, régua cinza parada e o fio apagado -->
    <Group name="mostrador_ambient" {full} alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{regua_xml("regua_ambient", "#ff8c8c92", "[MINUTE]")}
      <PartImage x="0" y="{RY}" width="450" height="{RH}" tintColor="#ff000000">
        <Image resource="mascara"/>
      </PartImage>
{data_xml("#ff8c8c92")}
{hora_xml("hora_contorno", "")}
      <PartImage x="{fx}" y="{fy}" width="{fw}" height="{fh}" tintColor="[CONFIGURATION.accent.2]" alpha="170">
        <Image resource="fio_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
  </Scene>
</WatchFace>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_destaque">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
    linhas.append(f'  <string name="espaco_0">{ESPACO[i]}</string>')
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
        "name": "Régua",
        "style": "Digital minimalista, régua de minutos",
        "description": ("Um fundo liso e escuro com a hora em algarismos finos no alto e, logo abaixo, uma régua "
                        "com um traço e um número para cada minuto. Um fio fixo no meio, na cor de destaque, "
                        "marca o minuto atual: na virada do minuto a régua desliza um passo para a esquerda e "
                        "fica parada o resto do tempo, e as pontas se apagam para o minuto do meio se destacar. "
                        "Em cima, a data pequena; embaixo, 1 widget. São 5 cores (grafite e laranja, marinho e "
                        "amarelo, floresta e coral, vinho e âmbar, noite e ciano), e no Always On ficam a hora "
                        "em traço fino, a régua em cinza apagado e o fio com pouco brilho."),
        "categories": ["Minimalistas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    for n in range(10):
        save(algarismo(str(n)), f"h_{n}")
        save(algarismo(str(n), True), f"ha_{n}")
    larg = Image.open(RES / "drawable-nodpi/h_0.png").width
    save(regua(), "regua")
    save(regua(True), "regua_ambient")
    save(mascara(), "mascara")
    save(relevo(), "relevo")
    im, dims = fio()
    save(im, "fio")
    save(fio(True)[0], "fio_ambient")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(larg, dims)
    # mantém o espaço de widget já gerado por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
