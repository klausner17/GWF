#!/usr/bin/env python3
"""Gera a face Binário: digital minimalista, a hora em algarismos e em bits.

Um fundo liso e escuro com a hora no meio, em algarismos de máquina finos e claros
(sempre 24 horas, como nos relógios binários). Logo acima de cada algarismo há uma coluna
de quadradinhos que mostra o mesmo algarismo em binário (código BCD: de baixo para cima,
os quadradinhos valem 1, 2, 4 e 8; os acesos somam o algarismo). À esquerda, os pesos
8 4 2 1 bem apagados ajudam a ler. Embaixo da hora, uma fileira de 6 pontinhos conta os
segundos em binário (32 16 8 4 2 1). Em cima, a data pequena; embaixo, 1 widget.
No Always On: fundo preto, a hora em traço fino e os bits acesos em cinza, sem segundos.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/binario.py
"""
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "binario"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2
FONTE = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Light.ttf"
FONTE_PESO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf"

CORES = [  # (chave, pt, en, es, bit aceso, fundo, bit apagado, hora)
    ("cor_menta", "Menta", "Mint", "Menta", "#ff3ee8b0", "#ff0d1416", "#ff2a3a3e", "#fff1f7f4"),
    ("cor_ambar", "Âmbar", "Amber", "Ámbar", "#ffffb23e", "#ff15110c", "#ff40352a", "#fffff5e6"),
    ("cor_ciano", "Ciano", "Cyan", "Cian", "#ff4fd2ff", "#ff0b1220", "#ff26344c", "#ffedf5ff"),
    ("cor_coral", "Coral", "Coral", "Coral", "#ffff6f61", "#ff170e10", "#ff44302f", "#fffff0ee"),
    ("cor_papel", "Papel", "Paper", "Papel", "#ff2563d9", "#ffece8df", "#ffc6bfb2", "#ff1c1e22"),
]
NOME = ("Binário", "Binary", "Binario")
COR_CONFIG = ("Cor", "Color", "Color")
ESPACO = ("Embaixo", "Bottom", "Abajo")

CH = 64          # altura da caixa dos algarismos
TAM = 62         # tamanho da fonte (px na tela)
PASSO = 52       # largura de cada algarismo (todos iguais: as colunas de bits ficam em cima de cada um)
DOIS = 26        # largura dos dois-pontos
Y_HORA = 214
Y_DATA = 78
LARG = 4 * PASSO + DOIS
X0 = C - LARG / 2
COLUNAS = [X0 + PASSO / 2, X0 + 1.5 * PASSO, X0 + 2.5 * PASSO + DOIS, X0 + 3.5 * PASSO + DOIS]
# quantos bits cada algarismo precisa (HH até 23, mm até 59)
NBITS = [2, 4, 3, 4]
CEL = 16         # quadradinho de um bit
PASSO_BIT = 22
Y_BASE = 186     # topo do quadradinho de baixo (peso 1)
SEG_Y = 296      # centro da fileira dos segundos
SEG_D = 9        # diâmetro do pontinho dos segundos
SEG_PASSO = 17
X_PESO = COLUNAS[0] - 38   # coluna dos pesos 8 4 2 1
CINZA_A = (175, 175, 182)

HORA = "[HOUR_0_23]"
DIGITOS = [f"floor({HORA} / 10)", f"({HORA} % 10)", "floor([MINUTE] / 10)", "([MINUTE] % 10)"]


def k(v):
    return int(round(v * S))


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def y_bit(b):
    return Y_BASE - b * PASSO_BIT


def x_seg(i):
    # i = 0 é o bit de 32 (à esquerda), i = 5 o de 1
    return C + (i - 2.5) * SEG_PASSO


# ---------------------------------------------------------------- imagens

def mascara(ch):
    w = DOIS if ch == ":" else PASSO
    m = Image.new("L", (k(w), k(CH)), 0)
    d = ImageDraw.Draw(m)
    if ch == ":":
        for y in (CH * 0.36, CH * 0.66):
            d.rounded_rectangle((k(w / 2 - 3.6), k(y - 3.6), k(w / 2 + 3.6), k(y + 3.6)), radius=k(1.2), fill=255)
    else:
        d.text((k(w / 2), k(CH / 2)), ch, font=ImageFont.truetype(FONTE, k(TAM)), fill=255, anchor="mm")
    return m


def digito(ch, fino=False):
    m = mascara(ch)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if fino:
        borda = m.filter(ImageFilter.MaxFilter(3))
        miolo = m.filter(ImageFilter.MinFilter(5))
        im.paste(CINZA_A + (255,), mask=ImageChops.subtract(borda, miolo))
    else:
        im.paste((255, 255, 255, 255), mask=m)
    return im


def bit_cheio():
    """Um bit aceso: quadradinho cheio, em branco (pintado com a cor do bit)."""
    t = CEL
    im = Image.new("RGBA", (k(t), k(t)), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, k(t) - 1, k(t) - 1), radius=k(3.5), fill=(255, 255, 255, 255))
    return im


def ponto_cheio():
    t = SEG_D
    im = Image.new("RGBA", (k(t), k(t)), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((0, 0, k(t) - 1, k(t) - 1), fill=(255, 255, 255, 255))
    return im


def grade():
    """Os bits apagados (contorno) e os pesos 8 4 2 1, em branco."""
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x, n in zip(COLUNAS, NBITS):
        for b in range(n):
            y = y_bit(b)
            d.rounded_rectangle((k(x - CEL / 2), k(y), k(x + CEL / 2), k(y + CEL)), radius=k(3.5),
                                outline=(255, 255, 255, 255), width=k(1.6))
    f = ImageFont.truetype(FONTE_PESO, k(13))
    for b in range(4):
        d.text((k(X_PESO), k(y_bit(b) + CEL / 2)), str(2 ** b), font=f, fill=(255, 255, 255, 255), anchor="mm")
    return im


def trilho_seg():
    """Os 6 pontinhos apagados dos segundos (só na face normal), em branco."""
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(6):
        x = x_seg(i)
        d.ellipse((k(x - SEG_D / 2), k(SEG_Y - SEG_D / 2), k(x + SEG_D / 2), k(SEG_Y + SEG_D / 2)),
                  outline=(255, 255, 255, 255), width=k(1.4))
    return im


def relevo():
    """Sem cor: vinheta suave nas bordas e uma luz leve no alto."""
    v = Image.new("L", (W, W), 0)
    vd = ImageDraw.Draw(v)
    for i in range(70):
        r = 225 - i
        vd.ellipse([C - r, C - r, C + r, C + r], fill=int(45 * (1 - i / 70) ** 2))
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    im = Image.composite(Image.new("RGBA", im.size, (0, 0, 0, 255)), im, v)
    luz = Image.new("L", (W, W), 0)
    ImageDraw.Draw(luz).ellipse([90, -110, 360, 190], fill=14)
    luz = luz.filter(ImageFilter.GaussianBlur(45))
    im = Image.alpha_composite(im, Image.merge("RGBA", (*[Image.new("L", im.size, 255)] * 3, luz)))
    return im.resize((k(W), k(W)), Image.LANCZOS)


# ---------------------------------------------------------------- XML e módulo

def fonte_xml(nome, pref):
    chars = [f'      <Character name="{n}" resource="{pref}{n}" width="{PASSO}" height="{CH}"/>' for n in range(10)]
    chars.append(f'      <Character name=":" resource="{pref}dp" width="{DOIS}" height="{CH}"/>')
    return f'    <BitmapFont name="{nome}">\n' + "\n".join(chars) + '\n    </BitmapFont>'


def hora_xml(fonte, tint, ind="      "):
    return (f'{ind}<DigitalClock x="0" y="0" width="450" height="450">\n'
            f'{ind}  <TimeText format="hh:mm" hourFormat="24" align="CENTER" x="0" y="{Y_HORA}" '
            f'width="450" height="{CH}"{tint}>\n'
            f'{ind}    <BitmapFont family="{fonte}" size="{CH}"/>\n'
            f'{ind}  </TimeText>\n'
            f'{ind}</DigitalClock>')


def bits_xml(tint, nome, ind="      "):
    """Um quadradinho aceso por bit, visível só quando aquele bit do algarismo é 1."""
    partes = []
    for c, (x, n, expr) in enumerate(zip(COLUNAS, NBITS, DIGITOS)):
        for b in range(n):
            px, py = int(round(x - CEL / 2)), int(round(y_bit(b)))
            partes.append(
                f'{ind}<PartImage name="{nome}_{c}_{b}" x="{px}" y="{py}" width="{CEL}" height="{CEL}" tintColor="{tint}">\n'
                f'{ind}  <Transform target="alpha" value="255 * (floor({expr} / {2 ** b}) % 2)"/>\n'
                f'{ind}  <Image resource="bit"/>\n'
                f'{ind}</PartImage>')
    return "\n".join(partes)


def segundos_xml(ind="      "):
    partes = []
    for i in range(6):
        peso = 2 ** (5 - i)
        x = int(round(x_seg(i) - SEG_D / 2))
        y = int(round(SEG_Y - SEG_D / 2))
        partes.append(
            f'{ind}<PartImage name="seg_{peso}" x="{x}" y="{y}" width="{SEG_D}" height="{SEG_D}" '
            f'tintColor="[CONFIGURATION.accent.0]">\n'
            f'{ind}  <Transform target="alpha" value="255 * (floor([SECOND] / {peso}) % 2)"/>\n'
            f'{ind}  <Image resource="ponto"/>\n'
            f'{ind}</PartImage>')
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


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]} {c[7]}"/>'
                       for i, c in enumerate(CORES))
    full = 'x="0" y="0" width="450" height="450"'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Binário: digital minimalista, a hora em algarismos e em bits. Gerado por tools/binario.py. -->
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
    <!-- Modo normal: fundo liso, bits (mudam a cada minuto), segundos em binário, data e hora -->
    <Group name="mostrador" {full}>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw {full}>
        <Rectangle {full}>
          <Fill color="[CONFIGURATION.accent.1]"/>
        </Rectangle>
      </PartDraw>
      <PartImage {full}>
        <Image resource="relevo"/>
      </PartImage>
      <PartImage {full} tintColor="[CONFIGURATION.accent.2]">
        <Image resource="grade"/>
      </PartImage>
      <PartImage {full} tintColor="[CONFIGURATION.accent.2]">
        <Image resource="trilho_seg"/>
      </PartImage>
{bits_xml("[CONFIGURATION.accent.0]", "bit")}
{segundos_xml()}
{data_xml("[CONFIGURATION.accent.0]")}
{hora_xml("hora", ' tintColor="[CONFIGURATION.accent.3]"')}
    </Group>
    <!-- Always On: só a hora em traço fino e os bits acesos, em cinza; sem segundos -->
    <Group name="mostrador_ambient" {full} alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage {full} tintColor="#ff2c2c31">
        <Image resource="grade"/>
      </PartImage>
{bits_xml("#ff6a6a72", "bit_a")}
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
        "name": "Binário",
        "style": "Digital minimalista, hora em bits",
        "description": ("Um fundo liso e escuro com a hora no meio, em algarismos de máquina finos e claros, sempre "
                        "em 24 horas. Em cima de cada algarismo, uma coluna de quadradinhos mostra o mesmo número "
                        "em binário: de baixo para cima eles valem 1, 2, 4 e 8, e os acesos somam o algarismo (os "
                        "pesos ficam apagadinhos à esquerda). Embaixo da hora, 6 pontinhos contam os segundos em "
                        "binário. Em cima, a data pequena; embaixo, 1 widget. São 5 cores (Menta, Âmbar, Ciano, "
                        "Coral e Papel, a clara), e no Always On ficam só a hora em traço fino e os bits acesos, "
                        "em cinza, sobre os contornos bem apagados, sem segundos."),
        "categories": ["Minimalistas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")]:
        save(digito(c), f"h_{n}")
        save(digito(c, True), f"ha_{n}")
    save(relevo(), "relevo")
    save(grade(), "grade")
    save(trilho_seg(), "trilho_seg")
    save(bit_cheio(), "bit")
    save(ponto_cheio(), "ponto")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml()
    # mantém o espaço de widget já gerado por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
