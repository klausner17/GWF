"""Gera a face Recorte: digital minimalista, a hora recortada em papel.

A tela é uma folha de papel colorido (a cor escolhida). Os algarismos da hora são furos
recortados nessa folha, e por eles aparece uma segunda folha cor de creme, mais embaixo,
com a sombra da borda do recorte caindo para dentro. Um furinho redondo dá a volta na
borda marcando os segundos. Em cima fica a data e embaixo um widget.
No Always On sobra só o contorno do recorte, em cinza, e a data.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/recorte.py
"""
import json
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "recorte"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, papel)
    ("cor_terracota", "Terracota", "Terracotta", "Terracota", "#ff9a3c28"),
    ("cor_petroleo", "Petróleo", "Petrol", "Petróleo", "#ff1d4b57"),
    ("cor_oliva", "Oliva", "Olive", "Oliva", "#ff45522a"),
    ("cor_ameixa", "Ameixa", "Plum", "Ciruela", "#ff55284a"),
    ("cor_grafite", "Grafite", "Graphite", "Grafito", "#ff2c2f35"),
]
NOME = ("Recorte", "Cutout", "Recorte")
COR_CONFIG = ("Cor do papel", "Paper color", "Color del papel")

CREME = (241, 232, 214)
SOMBRA = (92, 70, 52)          # sombra do papel de cima dentro do furo
FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
PASSO, CH, DOIS = 60, 84, 26   # largura do algarismo, altura, largura dos dois-pontos
TAM_FONTE = 88
Y_HORA = 178
Y_DATA = 132
R_SEG = 200                    # raio do furinho dos segundos
D_SEG = 9                      # diâmetro do furinho


def k(v):
    return int(round(v * S))


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def mascara(ch):
    """Máscara (L) do furo de um caractere, no quadro do caractere, em 3x."""
    w = k(DOIS if ch == ":" else PASSO)
    m = Image.new("L", (w, k(CH)), 0)
    d = ImageDraw.Draw(m)
    if ch == ":":
        r = k(5.5)
        for cy in (CH * 0.36, CH * 0.70):
            d.rounded_rectangle([w / 2 - r, k(cy) - r, w / 2 + r, k(cy) + r], radius=k(2.5), fill=255)
        return m
    f = ImageFont.truetype(FONTE, k(TAM_FONTE))
    x0, y0, x1, y1 = d.textbbox((0, 0), ch, font=f)
    d.text(((w - (x1 - x0)) / 2 - x0, (k(CH) - (y1 - y0)) / 2 - y0), ch, font=f, fill=255)
    return m


def furo(m):
    """Papel creme visto pelo furo, com a sombra da borda caindo para dentro (cima e esquerda)."""
    deslocada = ImageChops.offset(m, k(3), k(4))
    # Parte do furo que o papel de cima cobre quando deslocado: é onde cai a sombra.
    sombra = ImageChops.subtract(m, deslocada).filter(ImageFilter.GaussianBlur(k(1.6)))
    sombra = ImageChops.multiply(sombra, m)
    base = Image.new("RGB", m.size, CREME)
    escura = Image.new("RGB", m.size, SOMBRA)
    rgb = Image.composite(escura, base, sombra.point(lambda v: int(v * 0.75)))
    # Fibra leve no papel de baixo.
    rnd = random.Random(7)
    px = rgb.load()
    for _ in range(m.size[0] * m.size[1] // 90):
        x, y = rnd.randrange(m.size[0]), rnd.randrange(m.size[1])
        r, g, b = px[x, y]
        t = rnd.choice((-10, -6, 6))
        px[x, y] = (r + t, g + t, b + t)
    img = rgb.convert("RGBA")
    img.putalpha(m)
    return img


def contorno(m):
    """Só o contorno do recorte, para o Always On."""
    grossa = m.filter(ImageFilter.MaxFilter(2 * k(1.2) + 1))
    fina = m.filter(ImageFilter.MinFilter(2 * k(1.2) + 1))
    borda = ImageChops.subtract(grossa, fina)
    img = Image.new("RGBA", m.size, (150, 144, 134, 0))
    img.putalpha(borda)
    return img


def textura():
    """Fibra do papel de cima e uma sombra suave perto da borda redonda (sem cor: vai por cima da cor)."""
    rnd = random.Random(3)
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    px = img.load()
    for _ in range(W * W // 14):
        x, y = rnd.randrange(W), rnd.randrange(W)
        px[x, y] = (255, 255, 255, rnd.randint(6, 16)) if rnd.random() < 0.5 else (0, 0, 0, rnd.randint(8, 20))
    d = ImageDraw.Draw(img)
    for _ in range(140):  # fibras compridas, bem claras
        x, y = rnd.uniform(0, W), rnd.uniform(0, W)
        dx, dy = rnd.uniform(-9, 9), rnd.uniform(-3, 3)
        d.line([(x, y), (x + dx, y + dy)], fill=(255, 255, 255, 14), width=1)
    v = Image.new("L", (W // 4, W // 4), 0)
    dv = ImageDraw.Draw(v)
    for i in range(40):
        r = W / 8 - i * 0.7
        dv.ellipse([W / 8 - r, W / 8 - r, W / 8 + r, W / 8 + r], fill=int(70 * (1 - i / 40) ** 2))
    v = v.resize((W, W), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
    escuro = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    escuro.putalpha(v)
    return Image.alpha_composite(escuro, img)


def segundo():
    """Ponteiro dos segundos: só um furinho redondo na ponta (imagem alta, centro em baixo)."""
    w, h = 16, R_SEG + D_SEG
    m = Image.new("L", (k(w), k(h)), 0)
    r = k(D_SEG / 2)
    cx, cy = k(w / 2), k(D_SEG / 2) + k(1)
    ImageDraw.Draw(m).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    return furo(m), (w, h)


def hora(fonte, y=Y_HORA):
    return f'''      <DigitalClock x="0" y="0" width="450" height="450">
        <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{y}" width="450" height="{CH}">
          <BitmapFont family="{fonte}" size="{CH}"/>
        </TimeText>
      </DigitalClock>'''


def data(cor):
    return f'''      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="21" weight="BOLD" color="{cor}">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>'''


def fonte_xml(nome, pref):
    chars = "\n".join(
        f'      <Character name="{c}" resource="{pref}_{"dp" if c == ":" else c}" '
        f'width="{DOIS if c == ":" else PASSO}" height="{CH}"/>' for c in "0123456789:")
    return f'    <BitmapFont name="{nome}">\n{chars}\n    </BitmapFont>'


def xml(seg_wh):
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]}"/>'
                       for i, c in enumerate(CORES))
    sw, sh = seg_wh
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Recorte: digital minimalista, a hora recortada numa folha de papel colorido.
     Gerado por tools/recorte.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
{fonte_xml("furo", "f")}
{fonte_xml("contorno", "c")}
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Folha de cima: papel na cor escolhida, com fibra e sombra suave na borda -->
    <Group name="papel" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Rectangle x="0" y="0" width="450" height="450">
          <Fill color="[CONFIGURATION.accent.0]"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="textura"/>
      </PartImage>
{data("#fff1e8d6")}
      <!-- A hora: furos na folha, com o papel creme aparecendo por baixo -->
{hora("furo")}
      <!-- Segundos: um furinho redondo que dá a volta perto da borda -->
      <AnalogClock x="0" y="0" width="450" height="450">
        <SecondHand resource="segundo" x="{(W - sw) // 2}" y="{int(C - R_SEG - D_SEG / 2 - 1)}" width="{sw}" height="{sh}" pivotX="0.5" pivotY="{(R_SEG + D_SEG / 2 + 1) / sh:.6f}"/>
      </AnalogClock>
    </Group>
    <!-- Always On: só o contorno do recorte, em cinza, e a data -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{data("#ff7c776e")}
{hora("contorno")}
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
        "name": "Recorte",
        "style": "Digital minimalista, papel recortado",
        "description": ("A tela é uma folha de papel colorido, e a hora é recortada nela: pelos furos dos "
                        "algarismos aparece uma folha cor de creme mais embaixo, com a sombra da borda do "
                        "recorte caindo para dentro. Um furinho redondo dá a volta perto da borda marcando "
                        "os segundos. Em cima fica a data e embaixo um widget. São 5 cores de papel: "
                        "Terracota, Petróleo, Oliva, Ameixa e Grafite. No Always On sobra só o contorno do "
                        "recorte, em cinza, e a data."),
        "categories": ["Minimalistas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    p = RES / "drawable-nodpi" / "textura.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    textura().save(p)
    for c in "0123456789:":
        n = "dp" if c == ":" else c
        m = mascara(c)
        save(furo(m), f"f_{n}")
        save(contorno(m), f"c_{n}")
    img, wh = segundo()
    save(img, "segundo")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(wh)
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
