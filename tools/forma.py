#!/usr/bin/env python3
"""Gera a face Forma: relógio de ponteiros minimalista com geometria de escola de design.

Fundo grafite com um grande disco em tom escuro da cor escolhida, deslocado do centro.
As horas principais são formas puras: círculo às 12 (na cor de destaque), quadrado às 3,
triângulo às 6 e barra às 9; as outras horas são pontinhos. Ponteiros retos cor de
creme, de pontas quadradas, e segundos em fio fino na cor de destaque, com um anel na
cauda. No Always On, fundo preto, formas só em contorno e ponteiros vazados.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/forma.py
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ID = "forma"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, destaque, tom escuro do disco)
    ("cor_vermelho", "Vermelho", "Red", "Rojo", "#ffe0442f", "#ff3b1e19"),
    ("cor_azul", "Azul", "Blue", "Azul", "#ff3a78e0", "#ff17253f"),
    ("cor_amarelo", "Amarelo", "Yellow", "Amarillo", "#fff2b41e", "#ff3a2f14"),
    ("cor_verde", "Verde", "Green", "Verde", "#ff2fb08f", "#ff12302a"),
]
NOME = ("Forma", "Form", "Forma")
COR_CONFIG = ("Cor de destaque", "Accent color", "Color de acento")

R_MARCA = 186                 # distância das marcas das horas ao centro
FUNDO = (24, 24, 27)
CREME = (238, 230, 214)
CINZA = (120, 116, 108)
DISCO = (272, 166, 108)       # centro x, centro y e raio do disco de fundo


def k(v):
    return int(round(v * S))


def polar(r, a, cx=C, cy=C):
    """Ponto a r pixels do centro, no ângulo a (graus, 0 = 12 horas, sentido horário)."""
    t = math.radians(a)
    return cx + r * math.sin(t), cy - r * math.cos(t)


def tela(cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(W), k(W)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


# ---------------------------------------------------------------- mostrador

def formas(d, cor, linha=None, cinza=None):
    """Quadrado às 3, triângulo às 6, barra às 9 e pontinhos nas outras horas."""
    def poly(pts):
        pts = [(k(x), k(y)) for x, y in pts]
        if linha:
            d.polygon(pts, outline=cor, width=k(linha))
        else:
            d.polygon(pts, fill=cor)
    x, y = polar(R_MARCA, 90)
    q = 9
    poly([(x - q, y - q), (x + q, y - q), (x + q, y + q), (x - q, y + q)])
    x, y = polar(R_MARCA - 2, 180)
    t = 11
    poly([(x - t, y + t * 0.75), (x + t, y + t * 0.75), (x, y - t * 0.95)])
    x, y = polar(R_MARCA, 270)
    poly([(x - 12, y - 3.5), (x + 12, y - 3.5), (x + 12, y + 3.5), (x - 12, y + 3.5)])
    for h in range(12):
        if h % 3 == 0:
            continue
        x, y = polar(R_MARCA, h * 30)
        r = 3
        if linha:
            d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), outline=cinza or cor, width=k(linha * 0.8))
        else:
            d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), fill=cinza or cor)


def fundo():
    im, _ = tela(FUNDO + (255,))
    return im


def disco():
    """Disco branco (recebe o tom escuro da cor pelo tintColor)."""
    im, d = tela()
    x, y, r = DISCO
    d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), fill=(255, 255, 255, 255))
    return im


def circulo_topo(linha=None, cor=(255, 255, 255, 255)):
    im, d = tela()
    x, y = polar(R_MARCA, 0)
    r = 12
    if linha:
        d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), outline=cor, width=k(linha))
    else:
        d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), fill=cor)
    return im


def ambient():
    im, d = tela((0, 0, 0, 255))
    formas(d, (150, 145, 136, 255), linha=1.6, cinza=(95, 92, 86, 255))
    return im


# ---------------------------------------------------------------- ponteiros

def ponteiro(largura, ponta, cauda, cor=CREME, vazado=False):
    """Barra reta de pontas quadradas. Devolve imagem, (largura, altura) e pivotY."""
    w, h = largura + 4, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    caixa = (k(2), k(2), k(2 + largura) - 1, k(h - 2) - 1)
    if vazado:
        d.rectangle(caixa, outline=cor + (255,), width=k(1.8))
    else:
        d.rectangle(caixa, fill=cor + (255,))
    return im, (w, h), ponta / h


def segundos(ponta=172, cauda=40):
    """Segundos: fio fino com um anel na cauda. Branco, recebe a cor pelo tintColor."""
    w, h = 18, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    d.line((k(cx), k(2), k(cx), k(h - 18)), fill=(255, 255, 255, 255), width=k(2))
    d.ellipse((k(cx - 7), k(h - 17), k(cx + 7), k(h - 3)), outline=(255, 255, 255, 255), width=k(2.2))
    return im, (w, h), ponta / h


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, extra="", variante=""):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    return (f'      <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n{variante}      </{tag}>')


def xml(maos):
    hora, minuto, seg, hora_a, minuto_a = maos
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    sweep = '        <Sweep frequency="15"/>\n'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Forma: analógico minimalista com formas geométricas puras. Gerado por tools/forma.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Fundo grafite, disco no tom escuro da cor e as formas das horas (modo normal) -->
    <Group name="mostrador" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="fundo"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.1]">
        <Image resource="disco"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="formas"/>
      </PartImage>
      <!-- Círculo das 12, na cor escolhida -->
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="circulo"/>
      </PartImage>
    </Group>
    <!-- Always On: formas só em contorno -->
    <Group name="mostrador_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ambient"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="circulo_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Ponteiros cor de creme (modo normal) -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", hora)}
{mao("MinuteHand", "minuto", minuto)}
{mao("SecondHand", "segundo", seg, ' tintColor="[CONFIGURATION.accent.0]"', sweep)}
      </AnalogClock>
      <PartDraw x="215" y="215" width="20" height="20">
        <Ellipse x="1" y="1" width="18" height="18">
          <Fill color="[CONFIGURATION.accent.0]"/>
        </Ellipse>
      </PartDraw>
      <PartDraw x="221" y="221" width="8" height="8">
        <Ellipse x="0" y="0" width="8" height="8">
          <Fill color="#ff18181b"/>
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
      <PartDraw x="217" y="217" width="16" height="16">
        <Ellipse x="1" y="1" width="14" height="14">
          <Stroke color="#ffbdb5a8" thickness="2"/>
        </Ellipse>
      </PartDraw>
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
        "name": "Forma",
        "style": "Analógico minimalista, geometria",
        "description": ("Um relógio de ponteiros feito só de formas puras, como num cartaz de escola de design: "
                        "fundo grafite com um grande disco em tom escuro da cor escolhida, círculo colorido às 12, "
                        "quadrado às 3, triângulo às 6 e barra às 9. Ponteiros retos cor de creme, segundos em fio "
                        "fino com um anel na cauda e 1 widget redondo embaixo. São 4 cores (vermelho, azul, amarelo "
                        "e verde), e no Always On ficam só o contorno das formas e os ponteiros em traço claro."),
        "categories": ["Minimalistas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(fundo(), "fundo")
    save(disco(), "disco")
    im, d = tela()
    formas(d, CREME + (255,), cinza=CINZA + (255,))
    save(im, "formas")
    save(circulo_topo(), "circulo")
    save(ambient(), "ambient")
    save(circulo_topo(linha=1.8), "circulo_ambient")
    maos = []
    clara = (189, 181, 168)
    for nome, img in [("hora", ponteiro(12, 104, 18)), ("minuto", ponteiro(6, 162, 22)), ("segundo", segundos()),
                      ("hora_ambient", ponteiro(12, 104, 18, clara, True)),
                      ("minuto_ambient", ponteiro(6, 162, 22, clara, True))]:
        im, (w, h), p = img
        save(im, nome)
        maos.append((w, h, p))
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(maos)
    # mantém o espaço de widget já gerado por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
