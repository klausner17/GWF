"""Gera a face Lume: digital minimalista, a hora em tubo de néon.

A hora é escrita com algarismos de traço único, como um letreiro de néon pendurado por
dois fios finos num fundo preto. O tubo tem um miolo claro e um brilho na cor escolhida,
que também acende de leve a "parede" atrás. A cada 20 segundos o néon dá uma piscadinha
de menos de 1 segundo, como um tubo de verdade. Em cima fica a data e embaixo um widget.
No Always On sobra só o traço do tubo, apagado, e a data.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/lume.py
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "lume"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, brilho, miolo, apagado)
    ("cor_rosa", "Rosa", "Pink", "Rosa", "#ffff3d8b", "#ffffd6e7", "#ffc0608a"),
    ("cor_ciano", "Ciano", "Cyan", "Cian", "#ff22c8ff", "#ffd9f6ff", "#ff5aa6c0"),
    ("cor_ambar", "Âmbar", "Amber", "Ámbar", "#ffff9426", "#ffffe7c4", "#ffc08a46"),
    ("cor_lima", "Lima", "Lime", "Lima", "#ff6cff4a", "#ffe0ffd6", "#ff70ae60"),
    ("cor_violeta", "Violeta", "Violet", "Violeta", "#ffa76bff", "#ffeddfff", "#ff957ec2"),
]
NOME = ("Lume", "Lume", "Lume")
COR_CONFIG = ("Cor do néon", "Neon color", "Color del neón")

# Algarismo: caixa de 38 x 66 desenhada dentro de um quadro de 56 x 96 (sobra para o brilho).
PASSO, CH, DOIS = 56, 96, 26
DW, DH = 38, 66
OX, OY = (PASSO - DW) / 2, (CH - DH) / 2
Y_HORA = 178
Y_DATA = 128
FIOS = (150, 300)   # x dos dois fios que seguram o letreiro


def k(v):
    return int(round(v * S))


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def arco(cx, cy, rx, ry, a0, a1, n=40):
    """Pontos de um arco de elipse (graus, 0 = direita, sentido horário na tela)."""
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def tracos(ch):
    """Traço único de cada algarismo: lista de polilinhas na caixa DW x DH."""
    w, h = DW, DH
    if ch == "0":
        return [arco(w / 2, h / 2, w / 2, h / 2, 0, 360, 80)]
    if ch == "1":
        return [[(w * 0.22, h * 0.18), (w * 0.58, 0), (w * 0.58, h)]]
    if ch == "2":
        return [arco(w / 2, w / 2, w / 2, w / 2, 200, 360 + 28) + [(0, h), (w, h)]]
    if ch == "3":
        r1, r2 = h * 0.24, h * 0.27
        return [arco(w / 2, r1, w * 0.46, r1, 205, 450) + arco(w / 2, h - r2, w / 2, r2, 270, 515)]
    if ch == "4":
        return [[(w * 0.74, h), (w * 0.74, 0), (0, h * 0.68), (w, h * 0.68)]]
    if ch == "5":
        r = h * 0.3
        return [[(w * 0.94, 0), (w * 0.1, 0), (w * 0.04, h * 0.43)] + arco(w / 2, h - r, w / 2, r, 230, 510)[2:]]
    if ch == "6":
        r = w / 2
        topo = [(w * 0.86, h * 0.02 + 1), (w * 0.4, h * 0.12), (w * 0.08, h * 0.42), (0, h - r)]
        return [topo, arco(w / 2, h - r, r, r, 180, 540, 80)]
    if ch == "7":
        return [[(0, 0), (w, 0), (w * 0.32, h)]]
    if ch == "8":
        r1, r2 = h * 0.22, h * 0.28
        return [arco(w / 2, r1, w * 0.42, r1, 90, 450, 60), arco(w / 2, h - r2, w / 2, r2, -90, 270, 60)]
    if ch == "9":
        r = w / 2
        return [arco(w / 2, r, r, r, 0, 360, 80),
                [(w, r), (w * 0.92, h * 0.58), (w * 0.6, h * 0.88), (w * 0.14, h * 0.98)]]
    raise ValueError(ch)


def mascara(ch, larg, w):
    """Máscara (L) do traço com a largura dada, no quadro do caractere."""
    m = Image.new("L", (k(w), k(CH)), 0)
    d = ImageDraw.Draw(m)
    if ch == ":":
        for cy in (CH / 2 - 14, CH / 2 + 14):
            r = larg / 2 + 0.8
            d.ellipse((k(w / 2 - r), k(cy - r), k(w / 2 + r), k(cy + r)), fill=255)
        return m
    for pl in tracos(ch):
        pts = [(k(OX + x), k(OY + y)) for x, y in pl]
        d.line(pts, fill=255, width=k(larg), joint="curve")
        for x, y in (pts[0], pts[-1]):
            r = k(larg) / 2
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return m


def branco(alpha):
    im = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
    im.putalpha(alpha)
    return im


def glifo(ch, tipo):
    """tipo: 'brilho' (luz em volta, recebe accent.0), 'tubo' (miolo claro, recebe accent.1)
    ou 'apagado' (só o traço fino, para o Always On, recebe accent.2)."""
    w = DOIS if ch == ":" else PASSO
    if tipo == "brilho":
        largo = mascara(ch, 7, w).filter(ImageFilter.GaussianBlur(k(4.5))).point(lambda v: min(255, v * 2) * 190 // 255)
        perto = mascara(ch, 5, w).filter(ImageFilter.GaussianBlur(k(1.6))).point(lambda v: v * 235 // 255)
        a = ImageChops.lighter(largo, perto)
        return branco(a)
    if tipo == "tubo":
        corpo = mascara(ch, 4.2, w).point(lambda v: v * 150 // 255)
        miolo = mascara(ch, 2.0, w)
        return branco(Image.composite(miolo, corpo, miolo))
    return branco(mascara(ch, 3.0, w))


def halo():
    """Luz do néon na parede: elipse bem suave atrás da hora (recebe accent.0)."""
    w = W // 3
    m = Image.new("L", (w, w), 0)
    d = ImageDraw.Draw(m)
    cy = (Y_HORA + CH / 2) / 3
    d.ellipse((w / 2 - 52, cy - 22, w / 2 + 52, cy + 22), fill=60)
    m = m.filter(ImageFilter.GaussianBlur(14)).resize((k(W), k(W)), Image.BICUBIC)
    return branco(m)


def fios():
    """Dois fios finos que descem da borda e seguram o letreiro, com presilhas."""
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x in FIOS:
        d.line((k(x), 0, k(x), k(Y_HORA + 4)), fill=(58, 58, 64, 255), width=k(1.4))
        d.rounded_rectangle((k(x - 3), k(Y_HORA + 2), k(x + 3), k(Y_HORA + 12)), radius=k(1.5),
                            fill=(78, 78, 86, 255))
    return im


def janela(t, a, b):
    """Expressão 1 dentro de [a, b), 0 fora (com bordas de 1 ms)."""
    return f"clamp(({t} - {a}) * 1000, 0, 1) * clamp(({b} - {t}) * 1000, 0, 1)"


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>'
                       for i, c in enumerate(CORES))
    t = "([SECOND_MILLISECOND] % 20)"
    pisca = [(0.08, 0.22, 1.0), (0.32, 0.52, 1.0), (0.68, 0.84, 0.6)]
    brilho_a = "255" + "".join(f" - {int(230 * f)} * {janela(t, a, b)}" for a, b, f in pisca)
    tubo_a = "255" + "".join(f" - {int(150 * f)} * {janela(t, a, b)}" for a, b, f in pisca)

    def fonte(nome, pref):
        chars = "\n".join(f'      <Character name="{c}" resource="{pref}_{n}" width="{DOIS if c == ":" else PASSO}" height="{CH}"/>'
                          for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")])
        return f'    <BitmapFont name="{nome}">\n{chars}\n    </BitmapFont>'

    def hora(fam, tint, extra=""):
        return f'''      <DigitalClock x="0" y="0" width="450" height="450">
        <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{Y_HORA}" width="450" height="{CH}" tintColor="{tint}"{extra}>
          <BitmapFont family="{fam}" size="{CH}"/>
        </TimeText>
      </DigitalClock>'''

    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Lume: digital minimalista, a hora em tubo de néon que pisca de leve a cada 20 s.
     Gerado por tools/lume.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
{fonte("brilho", "b")}
{fonte("tubo", "t")}
{fonte("apagado", "a")}
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Parede escura: luz suave do néon e os dois fios do letreiro -->
    <Group name="parede" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="halo"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="fios"/>
      </PartImage>
      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="21" weight="MEDIUM" color="#ff9a9aa2">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Néon aceso: brilho na cor escolhida e o miolo claro do tubo; pisca de leve a cada 20 s -->
    <Group name="brilho" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <Group name="brilho_pisca" x="0" y="0" width="450" height="450">
        <Transform target="alpha" value="{brilho_a}"/>
{hora("brilho", "[CONFIGURATION.accent.0]")}
      </Group>
    </Group>
    <Group name="tubo" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <Group name="tubo_pisca" x="0" y="0" width="450" height="450">
        <Transform target="alpha" value="{tubo_a}"/>
{hora("tubo", "[CONFIGURATION.accent.1]")}
      </Group>
    </Group>
    <!-- Always On: só o traço do tubo, apagado, e a data -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="21" weight="MEDIUM" color="#ff6e6e74">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
{hora("apagado", "[CONFIGURATION.accent.2]")}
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
        "name": "Lume",
        "style": "Digital minimalista, tubo de néon",
        "description": ("A hora escrita em tubo de néon, com algarismos de traço único, como um letreiro "
                        "pendurado por dois fios finos numa parede escura. O tubo tem o miolo claro e um "
                        "brilho na cor escolhida, que acende de leve a parede atrás. A cada 20 segundos o "
                        "néon dá uma piscadinha de menos de 1 segundo, como um tubo de verdade. Em cima fica "
                        "a data e embaixo um widget. São 5 cores de néon: Rosa, Ciano, Âmbar, Lima e "
                        "Violeta. No Always On sobra só o traço do tubo, apagado, e a data."),
        "categories": ["Minimalistas", "Escuras"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(halo(), "halo")
    save(fios(), "fios")
    for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")]:
        for tipo, pref in (("brilho", "b"), ("tubo", "t"), ("apagado", "a")):
            save(glifo(c, tipo), f"{pref}_{n}")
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
