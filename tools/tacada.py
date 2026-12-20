#!/usr/bin/env python3
"""Gera a face Tacada: relógio de ponteiros esportivo com tema de golfe.

O mostrador é um green visto de cima: grama aparada em faixas diagonais, com a borda
mais escura (o rough) onde ficam os traços dos minutos. As horas são bolinhas de golfe,
maiores às 3, 6 e 9; às 12 fica o buraco com a bandeira na cor escolhida. Ponteiros cor
de creme, e os segundos são uma haste fina na cor de destaque com uma bolinha branca na
ponta, que dá a volta no green. Widget às 3 e atalho de app às 6. No Always On, fundo
preto, bolinhas e bandeira só em contorno e ponteiros vazados.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/tacada.py
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "tacada"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cor da bandeira e dos segundos)
    ("cor_vermelho", "Vermelho", "Red", "Rojo", "#ffe8473a"),
    ("cor_amarelo", "Amarelo", "Yellow", "Amarillo", "#fff6c945"),
    ("cor_laranja", "Laranja", "Orange", "Naranja", "#ffff8c2e"),
    ("cor_azul", "Azul", "Blue", "Azul", "#ff4a9bff"),
    ("cor_rosa", "Rosa", "Pink", "Rosa", "#ffff6fa8"),
]
NOME = ("Tacada", "Tee Shot", "Golpe")
COR_CONFIG = ("Cor da bandeira", "Flag color", "Color de la bandera")

R_BOLA = 180                  # distância das bolinhas das horas ao centro
R_ROUGH = 197                 # onde começa o rough (borda mais escura)
GRAMA_A = (33, 88, 47)
GRAMA_B = (39, 101, 54)
ROUGH = (22, 60, 33)
CREME = (243, 237, 222)
BRANCO = (250, 250, 246)


def k(v):
    return int(round(v * S))


def polar(r, a, cx=C, cy=C):
    """Ponto a r pixels do centro, no ângulo a (graus, 0 = 12 horas, sentido horário)."""
    t = math.radians(a)
    return cx + r * math.sin(t), cy - r * math.cos(t)


def tela(cor=(0, 0, 0, 0), w=W, h=W):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


# ---------------------------------------------------------------- green

def fundo():
    """Green em faixas diagonais, rough escuro na borda e traços dos minutos."""
    w = k(W)
    # faixas de grama aparada (diagonais, 34 px)
    faixas = Image.new("RGB", (w, w), GRAMA_A)
    d = ImageDraw.Draw(faixas)
    passo = k(34)
    for i in range(-w, 2 * w, 2 * passo):
        d.polygon([(i, 0), (i + passo, 0), (i + passo - w, w), (i - w, w)], fill=GRAMA_B)
    # textura leve de grama
    rnd = random.Random(7)
    for _ in range(9000):
        x, y = rnd.randrange(w), rnd.randrange(w)
        v = rnd.choice((-10, -6, 6, 9))
        r, g, b = faixas.getpixel((x, y))
        d.line((x, y, x + rnd.randint(-2, 2), y - k(1.6)), fill=(r + v // 2, g + v, b + v // 2), width=2)
    # escurece suave em direção à borda
    sombra = Image.new("L", (w // 4, w // 4), 0)
    ds = ImageDraw.Draw(sombra)
    q = w // 4
    ds.ellipse((q * 0.08, q * 0.08, q * 0.92, q * 0.92), fill=255)
    sombra = sombra.filter(ImageFilter.GaussianBlur(q * 0.08)).resize((w, w), Image.BILINEAR)
    escuro = Image.new("RGB", (w, w), (18, 50, 28))
    im = Image.composite(faixas, escuro, sombra.point(lambda v: 90 + v * 165 // 255))
    # rough: anel escuro na borda
    mask = Image.new("L", (w, w), 255)
    ImageDraw.Draw(mask).ellipse((k(C - R_ROUGH), k(C - R_ROUGH), k(C + R_ROUGH), k(C + R_ROUGH)), fill=0)
    im = Image.composite(Image.new("RGB", (w, w), ROUGH), im, mask)
    d = ImageDraw.Draw(im)
    # franja: anel fino mais claro entre o green e o rough
    d.ellipse((k(C - R_ROUGH), k(C - R_ROUGH), k(C + R_ROUGH), k(C + R_ROUGH)), outline=(52, 120, 64), width=k(2))
    # traços dos minutos no rough
    for m in range(60):
        if m % 5 == 0:
            a, b, cor, lw = R_ROUGH + 4, R_ROUGH + 17, (226, 220, 200), 2.6
        else:
            a, b, cor, lw = R_ROUGH + 6, R_ROUGH + 12, (120, 150, 118), 1.4
        x0, y0 = polar(a, m * 6)
        x1, y1 = polar(b, m * 6)
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=cor, width=k(lw))
    return im.convert("RGBA")


def bola(d, x, y, r, contorno=None):
    """Bolinha de golfe: branca, sombreada embaixo à direita, com covinhas."""
    if contorno:
        d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), outline=contorno, width=k(1.5))
        return
    d.ellipse((k(x - r + 1.2), k(y - r + 2), k(x + r + 1.2), k(y + r + 2)), fill=(10, 30, 14, 110))
    d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), fill=(214, 216, 210, 255))
    d.ellipse((k(x - r), k(y - r), k(x + r * 0.7), k(y + r * 0.7)), fill=BRANCO + (255,))
    for dx, dy in [(-0.35, -0.3), (0.15, -0.45), (0.4, 0.05), (-0.1, 0.1), (-0.45, 0.25), (0.15, 0.45), (0.5, -0.35)]:
        cx, cy, rr = x + dx * r, y + dy * r, max(0.6, r * 0.11)
        d.ellipse((k(cx - rr), k(cy - rr), k(cx + rr), k(cy + rr)), fill=(196, 198, 192, 255))


def bolas(contorno=None):
    im, d = tela()
    for h in range(1, 12):
        x, y = polar(R_BOLA, h * 30)
        bola(d, x, y, 8.5 if h % 3 == 0 else 5.5, contorno)
    return im


BURACO = polar(R_BOLA - 20, 0)


def buraco(contorno=None):
    """Buraco às 12, com o mastro. A bandeira vem em outra imagem (tintColor)."""
    im, d = tela()
    x, y = BURACO
    if contorno:
        d.ellipse((k(x - 9), k(y - 4.5), k(x + 9), k(y + 4.5)), outline=contorno, width=k(1.5))
        d.line((k(x), k(y), k(x), k(y - 30)), fill=contorno, width=k(1.5))
        return im
    d.ellipse((k(x - 11), k(y - 5.5), k(x + 11), k(y + 5.5)), fill=(52, 120, 64, 255))
    d.ellipse((k(x - 9), k(y - 4.5), k(x + 9), k(y + 4.5)), fill=(8, 18, 10, 255))
    d.line((k(x + 1.5), k(y + 1), k(x + 1.5), k(y - 29)), fill=(8, 30, 14, 120), width=k(2.2))
    d.line((k(x), k(y), k(x), k(y - 30)), fill=CREME + (255,), width=k(2.2))
    return im


def bandeira(contorno=False):
    im, d = tela()
    x, y = BURACO
    pts = [(k(x + 1), k(y - 30)), (k(x + 22), k(y - 24)), (k(x + 1), k(y - 17))]
    if contorno:
        d.polygon(pts, outline=(255, 255, 255, 255), width=k(1.5))
    else:
        d.polygon(pts, fill=(255, 255, 255, 255))
    return im


# ---------------------------------------------------------------- ponteiros

def ponteiro(largura, ponta, cauda, cor=CREME, vazado=False):
    """Ponteiro afinando até a ponta arredondada, com contorno escuro. Devolve imagem, (w, h), pivotY."""
    w, h = largura + 6, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    meia, fina = largura / 2, largura * 0.4
    pts = [(cx - fina, 3 + fina), (cx + fina, 3 + fina), (cx + meia, h - 3), (cx - meia, h - 3)]
    pts = [(k(a), k(b)) for a, b in pts]
    if vazado:
        d.polygon(pts, outline=cor + (255,), width=k(1.8))
        return im, (w, h), ponta / h
    d.polygon(pts, fill=cor + (255,), outline=(16, 40, 22, 255), width=k(1.2))
    d.ellipse((k(cx - fina), k(3), k(cx + fina), k(3 + 2 * fina)), fill=cor + (255,))
    return im, (w, h), ponta / h


def segundos(ponta=150, cauda=34):
    """Haste fina dos segundos. Branca, recebe a cor da bandeira pelo tintColor."""
    w, h = 10, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    d.line((k(cx), k(8), k(cx), k(h - 2)), fill=(255, 255, 255, 255), width=k(2))
    d.rectangle((k(cx - 2.5), k(h - 22), k(cx + 2.5), k(h - 2)), fill=(255, 255, 255, 255))
    return im, (w, h), ponta / h


def bola_segundos(ponta=150, cauda=34):
    """Bolinha branca na ponta dos segundos (sem tintColor, gira junto)."""
    w, h = 20, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bola(d, w / 2, 8, 6.5)
    return im, (w, h), ponta / h


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, extra="", variante=""):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    return (f'        <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n{variante}        </{tag}>')


def xml(maos):
    hora, minuto, seg, bola_s, hora_a, minuto_a = maos
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]}"/>'
                       for i, c in enumerate(CORES))
    sweep = '          <Sweep frequency="15"/>\n'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Tacada: analógico esportivo com tema de golfe. Gerado por tools/tacada.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_bandeira" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Green, bolinhas das horas, buraco e bandeira (modo normal) -->
    <Group name="green" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="fundo"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="bolas"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="buraco"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="bandeira"/>
      </PartImage>
    </Group>
    <!-- Always On: bolinhas e bandeira só em contorno -->
    <Group name="green_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ambient"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="bandeira_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Ponteiros cor de creme e segundos com a bolinha (modo normal) -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", hora)}
{mao("MinuteHand", "minuto", minuto)}
{mao("SecondHand", "segundo", seg, ' tintColor="[CONFIGURATION.accent.0]"', sweep)}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("SecondHand", "bola_segundo", bola_s, "", sweep)}
      </AnalogClock>
      <PartDraw x="216" y="216" width="18" height="18">
        <Ellipse x="1" y="1" width="16" height="16">
          <Fill color="[CONFIGURATION.accent.0]"/>
        </Ellipse>
      </PartDraw>
      <PartDraw x="222" y="222" width="6" height="6">
        <Ellipse x="0" y="0" width="6" height="6">
          <Fill color="#fff3edde"/>
        </Ellipse>
      </PartDraw>
    </Group>
    <!-- Always On: ponteiros vazados, em traço claro -->
    <Group name="ponteiros_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_ambient", hora_a)}
{mao("MinuteHand", "minuto_ambient", minuto_a)}
      </AnalogClock>
      <PartDraw x="218" y="218" width="14" height="14">
        <Ellipse x="1" y="1" width="12" height="12">
          <Stroke color="#ffc8c2b2" thickness="2"/>
        </Ellipse>
      </PartDraw>
    </Group>
  </Scene>
</WatchFace>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_bandeira">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
    linhas.append(f'  <string name="espaco_0">{("Direita", "Right", "Derecha")[i]}</string>')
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
        "name": "Tacada",
        "style": "Analógico esportivo, golfe",
        "description": ("Um relógio de ponteiros para quem joga golfe: o mostrador é um green visto de cima, "
                        "com a grama aparada em faixas e o rough escuro na borda marcando os minutos. As horas "
                        "são bolinhas de golfe, e às 12 fica o buraco com a bandeira. Os segundos são uma haste "
                        "fina com uma bolinha branca na ponta, dando a volta no green. Widget às 3 e atalho de "
                        "app às 6. A bandeira e os segundos têm 5 cores (vermelho, amarelo, laranja, azul e "
                        "rosa); a grama fica sempre verde, porque é o tema. No Always On ficam só o contorno "
                        "das bolinhas, a bandeira e os ponteiros vazados."),
        "categories": ["Esportivas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(fundo(), "fundo")
    save(bolas(), "bolas")
    save(buraco(), "buraco")
    save(bandeira(), "bandeira")
    amb = bolas(contorno=(120, 124, 116, 255))
    amb.alpha_composite(buraco(contorno=(150, 146, 134, 255)))
    fundo_preto = Image.new("RGBA", amb.size, (0, 0, 0, 255))
    fundo_preto.alpha_composite(amb)
    save(fundo_preto, "ambient")
    save(bandeira(contorno=True), "bandeira_ambient")
    maos = []
    clara = (200, 194, 178)
    for nome, img in [("hora", ponteiro(18, 104, 20)), ("minuto", ponteiro(11, 156, 24)),
                      ("segundo", segundos()), ("bola_segundo", bola_segundos()),
                      ("hora_ambient", ponteiro(18, 104, 20, clara, True)),
                      ("minuto_ambient", ponteiro(11, 156, 24, clara, True))]:
        im, (w, h), p = img
        save(im, nome)
        maos.append((w, h, p))
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(maos)
    # mantém os espaços de widget já gerados por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
