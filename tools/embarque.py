#!/usr/bin/env python3
"""Gera a face Embarque: relógio digital clássico de placas (split-flap) de estação.

A hora fica em 4 placas escuras com o vinco no meio, como nos painéis antigos de
partidas de trem e aeroporto. Os algarismos são uma fonte em bitmap desenhada aqui
(branca, colorida pelo tintColor com a cor escolhida). Cada caractere tem a largura de
uma placa mais o espaço entre placas, então "hh" e "mm" caem certinhos nas placas.
Em cima, duas plaquinhas com o dia da semana e a data; embaixo, dois widgets e o atalho
do app favorito.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/embarque.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "embarque"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 2            # desenha em 2x e reduz (bordas suaves)
W = 450
C = W / 2
FONTE = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"

CORES = [  # (chave, pt, en, es, cor do algarismo, tom apagado para o Always On)
    ("cor_creme", "Creme", "Cream", "Crema", "#fff3ead6", "#ff8a8478"),
    ("cor_amarelo", "Amarelo estação", "Station yellow", "Amarillo estación", "#ffffd23c", "#ff8f7622"),
    ("cor_ambar", "Âmbar", "Amber", "Ámbar", "#ffffa53a", "#ff8f5c20"),
    ("cor_verde", "Verde sinal", "Signal green", "Verde señal", "#ff7fe39a", "#ff467f56"),
    ("cor_branco", "Branco", "White", "Blanco", "#ffffffff", "#ff8c8c8c"),
]
NOME = ("Embarque", "Departures", "Embarque")
COR_CONFIG = ("Cor dos números", "Digit color", "Color de los números")

# Placas da hora
PW, PH = 64, 100        # placa
GAP = 6                 # entre as duas placas de um par
PASSO = PW + GAP        # largura de cada caractere da fonte
DOIS = 26               # espaço entre horas e minutos (os dois pontos)
LARG = 4 * PW + 2 * GAP + DOIS
X0 = int((W - LARG) // 2)           # 78
Y0 = 158
XH = X0                              # placas das horas
XM = X0 + 2 * PW + GAP + DOIS        # placas dos minutos
PLACAS = [XH, XH + PASSO, XM, XM + PASSO]

# Plaquinhas do topo (dia da semana e data)
TOPO_Y, TOPO_H = 108, 34
TOPO = [(130, 86), (234, 86)]        # (x, largura)

# Painéis atrás dos widgets (mesmas posições de SLOTS["embarque"] em complicacoes.py)
PAINEIS = [(104, 282, 112, 74), (234, 282, 112, 74)]


def k(v):
    return int(round(v * S))


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def gradiente_v(w, h, cima, baixo):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    a = np.array(cima, np.float32)[None, None, :]
    b = np.array(baixo, np.float32)[None, None, :]
    return np.broadcast_to(a * (1 - t) + b * t, (h, w, 3))


def placa(w, h, raio, vinco=True):
    """Uma placa escura: metade de cima um pouco mais clara, vinco no meio, sombra embaixo."""
    w2, h2 = k(w), k(h)
    meio = h2 // 2
    rgb = np.zeros((h2, w2, 3), np.float32)
    rgb[:meio] = gradiente_v(w2, meio, (46, 47, 51), (34, 35, 38))
    rgb[meio:] = gradiente_v(w2, h2 - meio, (30, 31, 34), (22, 23, 25))
    if vinco:
        # sombra da aba de cima caindo sobre a de baixo
        som = np.linspace(0.55, 1, k(6), dtype=np.float32)[:, None, None]
        rgb[meio:meio + k(6)] *= som
    img = Image.fromarray(rgb.astype(np.uint8), "RGB").convert("RGBA")
    m = Image.new("L", (w2, h2), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w2 - 1, h2 - 1), k(raio), fill=255)
    img.putalpha(m)
    d = ImageDraw.Draw(img)
    # brilho fino na borda de cima
    d.line((k(raio), k(1), w2 - k(raio), k(1)), fill=(78, 80, 86, 255), width=k(1))
    return img


def fundo():
    img = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 255))
    # quadro do painel: carvão com vinheta
    yy, xx = np.mgrid[0:k(W), 0:k(W)].astype(np.float32)
    r = np.hypot(xx - k(C), yy - k(C)) / k(C)
    base = np.clip(1 - r ** 2 * 0.55, 0, 1)
    cor = np.stack([18 + 8 * base, 19 + 8 * base, 22 + 9 * base], -1)
    # textura fina de chapa (ruído leve)
    rng = np.random.default_rng(7)
    cor += (rng.random(cor.shape[:2]) - 0.5)[..., None] * 3
    bg = Image.fromarray(np.clip(cor, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    img.alpha_composite(bg)
    d = ImageDraw.Draw(img)
    # trilho escuro atrás das placas da hora
    d.rectangle((0, k(Y0 - 12), k(W), k(Y0 + PH + 12)), fill=(9, 9, 11, 255))
    d.line((0, k(Y0 - 12), k(W), k(Y0 - 12)), fill=(44, 45, 50, 255), width=k(1))
    d.line((0, k(Y0 + PH + 12), k(W), k(Y0 + PH + 12)), fill=(44, 45, 50, 255), width=k(1))
    # parafusos nas pontas do trilho
    for x in (40, W - 40):
        for y in (Y0 + 8, Y0 + PH - 8):
            d.ellipse((k(x - 4), k(y - 4), k(x + 4), k(y + 4)), fill=(40, 41, 45, 255))
            d.line((k(x - 2.5), k(y), k(x + 2.5), k(y)), fill=(16, 16, 18, 255), width=k(1.2))
    # anel fino perto da borda (decoração, pode ser cortado)
    d.ellipse((k(8), k(8), k(W - 8), k(W - 8)), outline=(38, 39, 43, 255), width=k(2))
    # sombra das placas
    som = Image.new("L", (k(W), k(W)), 0)
    ds = ImageDraw.Draw(som)
    for x in PLACAS:
        ds.rounded_rectangle((k(x), k(Y0 + 3), k(x + PW), k(Y0 + PH + 4)), k(6), fill=200)
    for x, w in TOPO:
        ds.rounded_rectangle((k(x), k(TOPO_Y + 2), k(x + w), k(TOPO_Y + TOPO_H + 3)), k(5), fill=170)
    for x, y, w, h in PAINEIS:
        ds.rounded_rectangle((k(x), k(y + 2), k(x + w), k(y + h + 3)), k(8), fill=150)
    som = som.filter(ImageFilter.GaussianBlur(k(3)))
    preto = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 255))
    preto.putalpha(som)
    img.alpha_composite(preto)
    for x in PLACAS:
        img.alpha_composite(placa(PW, PH, 6), (k(x), k(Y0)))
    for x, w in TOPO:
        img.alpha_composite(placa(w, TOPO_H, 5), (k(x), k(TOPO_Y)))
    for x, y, w, h in PAINEIS:
        p = placa(w, h, 8, vinco=False)
        img.alpha_composite(p, (k(x), k(y)))
    return img.convert("RGB")


def vincos():
    """Por cima dos algarismos: o vinco das placas e as dobradiças dos lados."""
    img = Image.new("RGBA", (k(LARG), k(PH)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    meio = k(PH / 2)
    for x in PLACAS:
        x = k(x - X0)
        d.rectangle((x, meio - k(1), x + k(PW) - 1, meio + k(1)), fill=(6, 6, 7, 255))
        # sombra leve logo abaixo do vinco (passa por cima do algarismo)
        for i in range(k(5)):
            a = int(110 * (1 - i / k(5)))
            d.line((x, meio + k(1) + i, x + k(PW) - 1, meio + k(1) + i), fill=(0, 0, 0, a))
        # dobradiças
        for dx in (k(-1), k(PW) - k(3)):
            d.rectangle((x + dx, meio - k(5), x + dx + k(4), meio + k(5)), fill=(58, 60, 66, 255))
            d.rectangle((x + dx + k(1), meio - k(1), x + dx + k(3), meio + k(1)), fill=(14, 14, 16, 255))
    return img


def digitos():
    """Fonte em bitmap: um algarismo branco por placa, centrado nos primeiros PW pixels."""
    f = ImageFont.truetype(FONTE, k(78))
    for ch in "0123456789":
        img = Image.new("RGBA", (k(PASSO), k(PH)), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = d.textbbox((0, 0), ch, font=f)
        d.text((k(PW) / 2 - (x0 + x1) / 2, k(PH) / 2 - (y0 + y1) / 2), ch, font=f, fill=(255, 255, 255, 255))
        save(img, f"d_{ch}")


def xml():
    cores = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>' for i, c in enumerate(CORES))
    chars = "\n".join(f'      <Character name="{ch}" resource="d_{ch}" width="{PASSO}" height="{PH}"/>' for ch in "0123456789")
    topo = []
    for (x, w), expr in zip(TOPO, ['%s<Parameter expression="[DAY_OF_WEEK_S]"/>',
                                   '%s %s<Parameter expression="[DAY]"/><Parameter expression="[MONTH_S]"/>']):
        topo.append(f'''      <PartText x="{x}" y="{TOPO_Y}" width="{w}" height="{TOPO_H}">
        <Text align="CENTER" ellipsis="TRUE">
          <Font family="SYNC_TO_DEVICE" size="20" weight="BOLD" color="#ffded8ca">
            <Template>{expr}</Template>
          </Font>
        </Text>
      </PartText>''')
    topo = "\n".join(topo)
    cx = int(C) - 4
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Embarque: placas de estação (split-flap). Gerado por tools/embarque.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{cores}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="placas">
{chars}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Painel com as placas (modo normal) -->
    <Group name="painel" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="fundo"/>
      </PartImage>
      <!-- Dia da semana e data nas plaquinhas de cima -->
{topo}
      <!-- Dois pontos entre horas e minutos -->
      <PartDraw x="{cx}" y="{Y0 + 30}" width="8" height="40">
        <RoundRectangle x="0" y="0" width="8" height="8" cornerRadiusX="2" cornerRadiusY="2">
          <Fill color="[CONFIGURATION.accent.0]"/>
        </RoundRectangle>
        <RoundRectangle x="0" y="32" width="8" height="8" cornerRadiusX="2" cornerRadiusY="2">
          <Fill color="[CONFIGURATION.accent.0]"/>
        </RoundRectangle>
      </PartDraw>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <DigitalClock x="0" y="0" width="450" height="450">
      <TimeText format="hh" hourFormat="SYNC_TO_DEVICE" align="START" x="{XH}" y="{Y0}" width="{2 * PASSO}" height="{PH}" tintColor="[CONFIGURATION.accent.0]">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <BitmapFont family="placas" size="{PH}"/>
      </TimeText>
      <TimeText format="mm" align="START" x="{XM}" y="{Y0}" width="{2 * PASSO}" height="{PH}" tintColor="[CONFIGURATION.accent.0]">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <BitmapFont family="placas" size="{PH}"/>
      </TimeText>
      <!-- Always On: só a hora, em traço fino e cor apagada -->
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{Y0}" width="450" height="{PH}" alpha="0">
        <Variant mode="AMBIENT" target="alpha" value="255"/>
        <Font family="SYNC_TO_DEVICE" size="84" weight="LIGHT" color="[CONFIGURATION.accent.1]"/>
      </TimeText>
    </DigitalClock>
    <!-- Vinco das placas por cima dos algarismos -->
    <PartImage x="{X0}" y="{Y0}" width="{LARG}" height="{PH}">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <Image resource="vincos"/>
    </PartImage>
  </Scene>
</WatchFace>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_destaque">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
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
        "name": "Embarque",
        "style": "Digital clássico, placas de estação",
        "description": ("Como os painéis antigos de partidas de trem e aeroporto: a hora aparece em quatro placas "
                        "escuras com o vinco no meio e as dobradiças dos lados, num trilho preto parafusado. Em cima, "
                        "duas plaquinhas com o dia da semana e a data; embaixo, dois widgets e o atalho do seu app "
                        "favorito. São 5 cores para os números, e no Always On fica só a hora em traço fino."),
        "categories": ["Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(fundo(), "fundo")
    save(vincos(), "vincos")
    digitos()
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml()
    # mantém os espaços de widget já gerados por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
