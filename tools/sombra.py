#!/usr/bin/env python3
"""Gera a face Sombra: digital minimalista, com uma sombra longa que marca os minutos.

Um fundo liso na cor escolhida e a hora no meio, em algarismos firmes e claros. Atrás dela,
uma sombra longa e chapada (o estilo "long shadow" do design plano) que sai dos algarismos
e se apaga aos poucos. A sombra aponta para o minuto, como um ponteiro escondido: às :00
ela cai para cima, às :15 para a direita, às :30 para baixo. Do lado oposto, perto da borda,
um pontinho de luz mostra de onde vem o "sol". Tudo muda só uma vez por minuto (nada se
mexe entre um minuto e outro). Em cima, a data pequena; embaixo, 1 widget. No Always On,
fundo preto, a hora em traço fino e a data em cinza, sem sombra.

A sombra é feita com várias cópias da hora (a mesma fonte bitmap, pintada com a cor da
sombra), cada uma um pouco mais longe na direção do minuto e mais transparente.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/sombra.py
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "sombra"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2
FONTE = "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf"

CORES = [  # (chave, pt, en, es, fundo, hora, sombra)
    ("cor_terracota", "Terracota", "Terracotta", "Terracota", "#ff9a3a24", "#fffff2e4", "#ff4a160a"),
    ("cor_petroleo", "Petróleo", "Teal", "Petróleo", "#ff0f4d5c", "#ffeefbfb", "#ff03222a"),
    ("cor_ameixa", "Ameixa", "Plum", "Ciruela", "#ff4b2452", "#fffcecff", "#ff1e0b22"),
    ("cor_oliva", "Oliva", "Olive", "Oliva", "#ff4a571d", "#fffbf7dc", "#ff1f2606"),
    ("cor_grafite", "Grafite", "Graphite", "Grafito", "#ff2a2c31", "#ffffcf5c", "#ff0b0c0e"),
]
NOME = ("Sombra", "Shadow", "Sombra")
COR_CONFIG = ("Cor", "Color", "Color")
ESPACO = ("Embaixo", "Bottom", "Abajo")

CH = 80          # altura da caixa dos algarismos
TAM = 74         # tamanho da fonte (px na tela)
PASSO = 50       # largura de cada algarismo (todos iguais, para a hora não pular)
DOIS = 24        # largura dos dois-pontos
Y_HORA = 165
Y_DATA = 96
N = 24           # cópias da sombra
DESLOC = 1.8     # px entre uma cópia e a próxima (sombra de ~43 px)
R_LUZ = 196      # raio do pontinho de luz
CINZA_A = (190, 190, 196)
ANG = "[MINUTE] * 0.1047198"   # minuto em radianos (6° por minuto)


def k(v):
    return int(round(v * S))


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


# ---------------------------------------------------------------- imagens

def mascara(ch):
    w = DOIS if ch == ":" else PASSO
    m = Image.new("L", (k(w), k(CH)), 0)
    d = ImageDraw.Draw(m)
    if ch == ":":
        for y in (CH * 0.38, CH * 0.64):
            d.ellipse((k(w / 2 - 4.6), k(y - 4.6), k(w / 2 + 4.6), k(y + 4.6)), fill=255)
    else:
        d.text((k(w / 2), k(CH / 2)), ch, font=ImageFont.truetype(FONTE, k(TAM)), fill=255, anchor="mm")
    return m


def digito(ch, fino=False):
    m = mascara(ch)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if fino:
        borda = m.filter(ImageFilter.MaxFilter(5))
        miolo = m.filter(ImageFilter.MinFilter(5))
        im.paste(CINZA_A + (255,), mask=ImageChops.subtract(borda, miolo))
    else:
        im.paste((255, 255, 255, 255), mask=m)
    return im


def relevo():
    """Sem cor: vinheta suave e uma luz leve no alto, por cima do fundo liso."""
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    v = Image.new("L", (W, W), 0)
    vd = ImageDraw.Draw(v)
    for i in range(80):
        r = 225 - i
        vd.ellipse([C - r, C - r, C + r, C + r], fill=int(80 * (1 - i / 80) ** 2))
    v = v.resize(im.size, Image.LANCZOS)
    im = Image.composite(Image.new("RGBA", im.size, (0, 0, 0, 255)), im, v)
    luz = Image.new("L", (W, W), 0)
    ImageDraw.Draw(luz).ellipse([80, -120, 370, 200], fill=18)
    luz = luz.filter(ImageFilter.GaussianBlur(45)).resize(im.size, Image.LANCZOS)
    return Image.alpha_composite(im, Image.merge("RGBA", (*[Image.new("L", im.size, 255)] * 3, luz)))


def luz():
    """O pontinho de luz: um miolo e um halo, em branco (pintado com a cor da hora)."""
    t = 36
    im = Image.new("RGBA", (k(t), k(t)), (0, 0, 0, 0))
    halo = Image.new("L", im.size, 0)
    ImageDraw.Draw(halo).ellipse([k(t / 2 - 9), k(t / 2 - 9), k(t / 2 + 9), k(t / 2 + 9)], fill=90)
    halo = halo.filter(ImageFilter.GaussianBlur(k(4)))
    im.paste((255, 255, 255, 255), mask=halo)
    d = ImageDraw.Draw(im)
    d.ellipse([k(t / 2 - 4.5), k(t / 2 - 4.5), k(t / 2 + 4.5), k(t / 2 + 4.5)], fill=(255, 255, 255, 255))
    return im, t


# ---------------------------------------------------------------- XML e módulo

def fonte_xml(nome, pref):
    chars = [f'      <Character name="{n}" resource="{pref}{n}" width="{PASSO}" height="{CH}"/>' for n in range(10)]
    chars.append(f'      <Character name=":" resource="{pref}dp" width="{DOIS}" height="{CH}"/>')
    return f'    <BitmapFont name="{nome}">\n' + "\n".join(chars) + '\n    </BitmapFont>'


def hora_xml(fonte, tint, extra="", ind="      "):
    return (f'{ind}<DigitalClock x="0" y="0" width="450" height="450">\n'
            f'{ind}  <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{Y_HORA}" '
            f'width="450" height="{CH}"{tint}{extra}>\n'
            f'{ind}    <BitmapFont family="{fonte}" size="{CH}"/>\n'
            f'{ind}  </TimeText>\n'
            f'{ind}</DigitalClock>')


def sombra_xml():
    """As cópias da hora que formam a sombra: a mais longe primeiro, a mais perto por último."""
    partes = []
    for i in range(N, 0, -1):
        t = (i - 1) / (N - 1)
        a = int(round(255 * (0.5 * (1 - t) ** 1.8 + 0.03)))
        d = i * DESLOC
        partes.append(
            f'      <Group name="sombra_{i}" x="0" y="0" width="450" height="450" alpha="{a}">\n'
            f'        <Transform target="x" value="{d:g} * sin({ANG})"/>\n'
            f'        <Transform target="y" value="-{d:g} * cos({ANG})"/>\n'
            f'{hora_xml("hora", chr(32) + "tintColor=\"[CONFIGURATION.accent.2]\"", ind="        ")}\n'
            f'      </Group>')
    return "\n".join(partes)


def data_xml(cor):
    return (f'      <PartText x="125" y="{Y_DATA}" width="200" height="30">\n'
            f'        <Text align="CENTER">\n'
            f'          <Font family="SYNC_TO_DEVICE" size="21" weight="MEDIUM" color="{cor}">\n'
            f'            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/>'
            f'<Parameter expression="[DAY]"/></Template>\n'
            f'          </Font>\n'
            f'        </Text>\n'
            f'      </PartText>')


def xml(t_luz):
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>'
                       for i, c in enumerate(CORES))
    full = 'x="0" y="0" width="450" height="450"'
    lx = int(C - t_luz / 2)
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Sombra: digital minimalista, sombra longa que aponta o minuto. Gerado por tools/sombra.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
{fonte_xml("hora", "h_")}
{fonte_xml("hora_fina", "ha_")}
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Modo normal: fundo liso, luz, sombra longa (muda a cada minuto), data e hora -->
    <Group name="mostrador" {full}>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw {full}>
        <Rectangle {full}>
          <Fill color="[CONFIGURATION.accent.0]"/>
        </Rectangle>
      </PartDraw>
      <PartImage {full}>
        <Image resource="relevo"/>
      </PartImage>
      <!-- o pontinho de luz, do lado oposto ao minuto -->
      <Group name="luz" x="{lx}" y="{int(C - t_luz / 2)}" width="{t_luz}" height="{t_luz}">
        <Transform target="x" value="{lx} - {R_LUZ} * sin({ANG})"/>
        <Transform target="y" value="{int(C - t_luz / 2)} + {R_LUZ} * cos({ANG})"/>
        <PartImage x="0" y="0" width="{t_luz}" height="{t_luz}" tintColor="[CONFIGURATION.accent.1]">
          <Image resource="luz"/>
        </PartImage>
      </Group>
{sombra_xml()}
{data_xml("[CONFIGURATION.accent.1]")}
{hora_xml("hora", ' tintColor="[CONFIGURATION.accent.1]"')}
    </Group>
    <!-- Always On: só a hora em traço fino e a data, em cinza, sem sombra -->
    <Group name="mostrador_ambient" {full} alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{data_xml("#ff8c8c92")}
{hora_xml("hora_fina", "")}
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
        "name": "Sombra",
        "style": "Digital minimalista, sombra longa",
        "description": ("Um fundo liso com a hora no meio, em algarismos firmes e claros, e atrás dela uma sombra "
                        "longa e chapada que se apaga aos poucos. A sombra aponta para o minuto, como um ponteiro "
                        "escondido (para cima às :00, para a direita às :15, para baixo às :30), e um pontinho de "
                        "luz perto da borda, do lado oposto, mostra de onde vem o sol. Tudo muda só uma vez por "
                        "minuto. Em cima, a data pequena; embaixo, 1 widget. São 5 cores (Terracota, Petróleo, "
                        "Ameixa, Oliva e Grafite com hora âmbar), e no Always On ficam só a hora em traço fino e "
                        "a data, em cinza, sem sombra."),
        "categories": ["Minimalistas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")]:
        save(digito(c), f"h_{n}")
        save(digito(c, True), f"ha_{n}")
    save(relevo(), "relevo")
    im, t = luz()
    save(im, "luz")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(t)
    # mantém o espaço de widget já gerado por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
