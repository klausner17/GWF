#!/usr/bin/env python3
"""Gera a face Acervo: a coleção inteira do GWF vira um relógio.

As 64 faces feitas antes desta viram 64 ladrilhos redondos (miniaturas das prévias), em
três anéis em volta de um miolo escuro. Elas ficam na ordem em que nasceram, começando no
12 e seguindo no sentido horário, como uma linha do tempo do projeto.

Os ladrilhos são o ponteiro dos minutos: no começo de cada hora a coleção inteira está
apagada (cores fracas e acinzentadas) e, conforme a hora passa, uma fatia que cresce a
partir do 12 vai acendendo cada face com a cor de verdade, no ângulo exato do minuto.
Quando um ladrilho acende, ele dá um pulinho. A cada 20 s, um brilho corre pelos
ladrilhos acesos, do 12 até a ponta da fatia, e depois tudo descansa. Na virada da hora a
coleção apaga e recomeça, como a rotina que criou uma face nova a cada hora.

No miolo: a data pequena, a hora em algarismos médios e 1 widget em pílula.
Always On: fundo preto, a hora em traço fino, a data, um aro fino e um pontinho cinza
para cada face já "acesa" na hora (os outros ficam como pontinhos quase apagados).

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo. Depois
dele, rode tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/acervo.py
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "acervo"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3
W = 450
C = W / 2
FONTE = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"   # licença livre (OFL)
FONTE_FINA = "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf"

# As faces na ordem em que entraram no repositório (git log), da primeira à última.
FACES = ("alien bloco bolhas breu caminhada ciclismo codigo corrida costa futebol mare mtb musculacao orbita "
         "pista pulso tazo vidro escalada embarque arcos prosa seixo couro leque delirio forma tacada aquario "
         "gnomon fatia lume recorte colmeia varal regata sorte luar salto ponto mergulho cristal esmalte tecla "
         "alvo balao fliperama fio vitrola bolo lousa ampola regua pendulo tinta marmore chiclete ringue sombra "
         "buril vagalume binario cogumelo boliche").split()

CORES = [  # (chave, pt, en, es, destaque, hora)
    ("cor_ouro", "Ouro", "Gold", "Oro", "#ffffc857", "#fffff6e0"),
    ("cor_menta", "Menta", "Mint", "Menta", "#ff5ee6b8", "#ffeefcf6"),
    ("cor_coral", "Coral", "Coral", "Coral", "#ffff7a66", "#fffff0ec"),
    ("cor_lilas", "Lilás", "Lilac", "Lila", "#ffb69cff", "#fff4efff"),
    ("cor_gelo", "Gelo", "Ice", "Hielo", "#ff8fd3ff", "#ffeef8ff"),
]
NOME = ("Acervo", "Collection", "Colección")
COR_CONFIG = ("Cor", "Color", "Color")
ESPACO = ("Embaixo", "Bottom", "Abajo")

ANEIS = [(116, 15), (152, 22), (188, 27)]   # (raio, quantos ladrilhos): 64 no total
D = 32           # diâmetro de um ladrilho
R_MIOLO = 99     # raio do miolo escuro
CH = 54          # altura dos algarismos
PASSO = 35
DOIS = 15
Y_HORA = 184
Y_DATA = 146
ACENDE = 4       # segundos que um ladrilho leva para acender
CICLO = 20       # o brilho corre a cada 20 s
ATRASO = 6.5     # com a prévia em 10:08:32, o brilho passa 1,5 s depois do começo do GIF
CORRE = 1.6      # segundos que o brilho leva do 12 até a ponta da fatia

T_HORA = "([MINUTE] * 60 + [SECOND_MILLISECOND])"   # segundos desde o começo da hora
ANG = f"({T_HORA} * 0.1)"                            # ângulo do ponteiro dos minutos


def k(v):
    return int(round(v * S))


def save(img, name, reduz=True):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    if reduz:
        img = img.resize((img.width // S, img.height // S), Image.LANCZOS)
    img.save(p)


def ladrilhos():
    """Posição de cada ladrilho, ordenados pelo ângulo a partir do 12 (horário)."""
    pos = []
    for r, n in ANEIS:
        for i in range(n):
            a = (i + 0.5) * 360 / n
            pos.append((a, r))
    pos.sort()
    out = []
    for (a, r), face in zip(pos, FACES):
        x = C + r * math.sin(math.radians(a))
        y = C - r * math.cos(math.radians(a))
        out.append(dict(face=face, ang=a, x=x, y=y, x0=int(round(x - D / 2)), y0=int(round(y - D / 2))))
    assert len(out) == len(FACES) == 64
    return out


# ---------------------------------------------------------------- imagens

def mascara_disco(t):
    m = Image.new("L", (t, t), 0)
    ImageDraw.Draw(m).ellipse((0, 0, t - 1, t - 1), fill=255)
    return m


def miniatura(face):
    """A prévia da face em disco, com um aro fino claro (em 3x)."""
    t = k(D)
    src = Image.open(ROOT / "approval/faces" / face / "preview.png").convert("RGB")
    im = src.resize((t, t), Image.LANCZOS)
    out = Image.new("RGBA", (t, t), (0, 0, 0, 0))
    out.paste(im, mask=mascara_disco(t))
    ImageDraw.Draw(out).ellipse((1, 1, t - 2, t - 2), outline=(255, 255, 255, 120), width=k(1.1))
    return out


def apagada(mini):
    """A mesma miniatura sem vida: pouca cor e pouca luz."""
    rgb = mini.convert("RGB")
    rgb = ImageEnhance.Color(rgb).enhance(0.35)
    rgb = ImageEnhance.Brightness(rgb).enhance(0.34)
    out = Image.new("RGBA", mini.size, (0, 0, 0, 0))
    out.paste(rgb, mask=mini.getchannel("A"))
    ImageDraw.Draw(out).ellipse((1, 1, k(D) - 2, k(D) - 2), outline=(255, 255, 255, 34), width=k(1))
    return out


def fundo(tiles, minis):
    """Fundo quase preto com as 64 faces apagadas e o miolo escuro com um aro fino."""
    im = Image.new("RGBA", (k(W), k(W)), (8, 8, 10, 255))
    for t in tiles:
        a = apagada(minis[t["face"]])
        im.alpha_composite(a, (k(t["x"] - D / 2), k(t["y"] - D / 2)))
    d = ImageDraw.Draw(im)
    d.ellipse((k(C - R_MIOLO), k(C - R_MIOLO), k(C + R_MIOLO), k(C + R_MIOLO)), fill=(4, 4, 5, 255))
    return im


def aro():
    """Aro fino em volta do miolo (branco: pintado com a cor de destaque)."""
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    r = R_MIOLO - 2
    ImageDraw.Draw(im).ellipse((k(C - r), k(C - r), k(C + r), k(C + r)), outline=(255, 255, 255, 255), width=k(1.6))
    return im


def brilho():
    """Um anel de luz que passa por cima do ladrilho (branco, pintado com a cor de destaque)."""
    t = k(D + 8)
    m = Image.new("L", (t, t), 0)
    ImageDraw.Draw(m).ellipse((k(3), k(3), t - k(3), t - k(3)), outline=255, width=k(2.4))
    m = m.filter(ImageFilter.GaussianBlur(k(1.2)))
    cheio = Image.new("L", (t, t), 0)
    ImageDraw.Draw(cheio).ellipse((k(5), k(5), t - k(5), t - k(5)), fill=70)
    m = ImageChops.lighter(m, cheio)
    im = Image.new("RGBA", (t, t), (255, 255, 255, 0))
    im.putalpha(m)
    return im


def ponto(t, cor=(255, 255, 255, 255)):
    im = Image.new("RGBA", (k(t), k(t)), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((0, 0, k(t) - 1, k(t) - 1), fill=cor)
    return im


def grade_ambient(tiles):
    """Always On: um pontinho quase apagado para cada face e o aro do miolo, em cinza."""
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for t in tiles:
        d.ellipse((k(t["x"] - 2.2), k(t["y"] - 2.2), k(t["x"] + 2.2), k(t["y"] + 2.2)), fill=(58, 58, 62, 255))
    r = R_MIOLO - 2
    d.ellipse((k(C - r), k(C - r), k(C + r), k(C + r)), outline=(52, 52, 56, 255), width=k(1.2))
    return im


def mascara_digito(ch, w, fonte):
    m = Image.new("L", (k(w), k(CH)), 0)
    dm = ImageDraw.Draw(m)
    if ch == ":":
        for y in (CH * 0.36, CH * 0.66):
            dm.ellipse((k(w / 2 - 3.3), k(y - 3.3), k(w / 2 + 3.3), k(y + 3.3)), fill=255)
    else:
        dm.text((k(w / 2), k(CH / 2 + 1)), ch, font=ImageFont.truetype(fonte, k(52)), fill=255, anchor="mm")
    return m


def digito(ch, fino=False):
    w = DOIS if ch == ":" else PASSO
    m = mascara_digito(ch, w, FONTE_FINA if fino else FONTE)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if fino:
        borda = m.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 128 else 0)
        miolo = m.filter(ImageFilter.MinFilter(3)).point(lambda v: 255 if v > 128 else 0)
        borda.paste(0, mask=miolo)
        im.paste((200, 200, 204, 255), mask=borda)
        return im
    im.paste((255, 255, 255, 255), mask=m)
    return im


# ---------------------------------------------------------------- XML e módulo

def lim(t):
    """Segundo da hora em que o ladrilho acende (quando o ponteiro dos minutos passa por ele)."""
    return round(t["ang"] * 10, 2)


def ladrilhos_xml(tiles):
    partes = []
    for i, t in enumerate(tiles):
        s = lim(t)
        aceso = f"clamp(({T_HORA} - {s}) / {ACENDE}, 0, 1)"
        pulo = f"(1 + 0.22 * sin(clamp(({T_HORA} - {s}) / 1.4, 0, 1) * 180))"
        partes.append(f'''      <PartImage name="face_{i}" x="{t["x0"]}" y="{t["y0"]}" width="{D}" height="{D}" pivotX="0.5" pivotY="0.5">
        <Transform target="alpha" value="255 * {aceso}"/>
        <Transform target="scaleX" value="{pulo}"/>
        <Transform target="scaleY" value="{pulo}"/>
        <Image resource="f_{t["face"]}"/>
      </PartImage>''')
    return "\n".join(partes)


def brilhos_xml(tiles):
    """O brilho corre pelos acesos: chega a cada ladrilho num tempo proporcional ao ângulo dele."""
    tc = f"(([SECOND_MILLISECOND] + {ATRASO}) % {CICLO})"
    partes = []
    B = D + 8
    for i, t in enumerate(tiles):
        s = lim(t)
        chega = f"({CORRE} * {t['ang']:.2f} / clamp({ANG}, 1, 360))"
        a = (f"200 * clamp(1 - abs({tc} - {chega}) / 0.32, 0, 1) * clamp(({T_HORA} - {s}) / {ACENDE}, 0, 1)")
        x0, y0 = int(round(t["x"] - B / 2)), int(round(t["y"] - B / 2))
        partes.append(f'''      <PartImage name="brilho_{i}" x="{x0}" y="{y0}" width="{B}" height="{B}" tintColor="[CONFIGURATION.accent.0]">
        <Transform target="alpha" value="{a}"/>
        <Image resource="brilho"/>
      </PartImage>''')
    return "\n".join(partes)


def pontos_ambient_xml(tiles):
    partes = []
    for i, t in enumerate(tiles):
        s = lim(t)
        x0, y0 = int(round(t["x"] - 4)), int(round(t["y"] - 4))
        partes.append(f'''      <PartImage name="ponto_{i}" x="{x0}" y="{y0}" width="8" height="8" tintColor="#ff74747a">
        <Transform target="alpha" value="255 * clamp(([MINUTE] * 60 - {s}) + 1, 0, 1)"/>
        <Image resource="ponto"/>
      </PartImage>''')
    return "\n".join(partes)


def hora_xml(fonte, tint):
    return (f'      <DigitalClock x="0" y="0" width="450" height="450">\n'
            f'        <TimeText format="hh:mm" align="CENTER" x="0" y="{Y_HORA}" width="450" height="{CH}"{tint}>\n'
            f'          <BitmapFont family="{fonte}" size="{CH}"/>\n'
            f'        </TimeText>\n'
            f'      </DigitalClock>')


def data_xml(cor):
    return (f'      <PartText x="135" y="{Y_DATA}" width="180" height="28">\n'
            f'        <Text align="CENTER">\n'
            f'          <Font family="SYNC_TO_DEVICE" size="20" weight="MEDIUM" color="{cor}">\n'
            f'            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/>'
            f'<Parameter expression="[DAY]"/></Template>\n'
            f'          </Font>\n'
            f'        </Text>\n'
            f'      </PartText>')


def fonte_xml(nome, pref):
    chars = [f'      <Character name="{n}" resource="{pref}{n}" width="{PASSO}" height="{CH}"/>' for n in range(10)]
    chars.append(f'      <Character name=":" resource="{pref}dp" width="{DOIS}" height="{CH}"/>')
    return f'    <BitmapFont name="{nome}">\n' + "\n".join(chars) + '\n    </BitmapFont>'


def xml(tiles):
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    full = 'x="0" y="0" width="450" height="450"'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Acervo: as 64 faces do GWF viram o ponteiro dos minutos. Gerado por tools/acervo.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
{fonte_xml("hora", "d_")}
{fonte_xml("hora_fina", "a_")}
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Modo normal: as faces apagadas, a fatia acesa até o minuto, o brilho, o miolo com a hora -->
    <Group name="mostrador" {full}>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage {full}>
        <Image resource="fundo"/>
      </PartImage>
{ladrilhos_xml(tiles)}
{brilhos_xml(tiles)}
      <PartImage {full} tintColor="[CONFIGURATION.accent.0]" alpha="150">
        <Image resource="aro"/>
      </PartImage>
{data_xml("[CONFIGURATION.accent.0]")}
{hora_xml("hora", ' tintColor="[CONFIGURATION.accent.1]"')}
    </Group>
    <!-- Always On: hora em traço fino, data, aro e um pontinho por face já acesa na hora -->
    <Group name="mostrador_ambient" {full} alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage {full}>
        <Image resource="grade_a"/>
      </PartImage>
{pontos_ambient_xml(tiles)}
{data_xml("#ff8a8a90")}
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
        "name": "Acervo",
        "style": "Digital divertida, a coleção inteira vira o ponteiro dos minutos",
        "description": ("A última face da série e a única feita das outras: as 64 faces do GWF viram ladrilhos "
                        "redondos em três anéis, na ordem em que nasceram, do 12 no sentido horário. Elas são o "
                        "ponteiro dos minutos: no começo de cada hora estão todas apagadas e, conforme a hora "
                        "passa, uma fatia que cresce a partir do 12 acende cada face com a cor de verdade (cada "
                        "uma dá um pulinho ao acender). A cada 20 s um brilho corre pelas acesas e para. Na virada "
                        "da hora a coleção apaga e recomeça, como a rotina que criou uma face nova a cada hora. "
                        "No miolo escuro ficam a data, a hora e 1 widget. São 5 cores para o aro, a data e o "
                        "brilho (Ouro, Menta, Coral, Lilás e Gelo); as miniaturas mantêm as cores de cada face. "
                        "No Always On ficam só a hora em traço fino, a data e um pontinho cinza por face já acesa."),
        "categories": ["Divertidas", "Coloridas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    tiles = ladrilhos()
    minis = {f: miniatura(f) for f in FACES}
    for f, m in minis.items():
        save(m, f"f_{f}")
    save(fundo(tiles, minis).convert("RGB"), "fundo")
    save(aro(), "aro")
    save(brilho(), "brilho")
    save(ponto(8), "ponto")
    save(grade_ambient(tiles), "grade_a")
    for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")]:
        save(digito(c), f"d_{n}")
        save(digito(c, True), f"a_{n}")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(tiles)
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
