#!/usr/bin/env python3
"""Gera a face Regata: relógio de ponteiros esportivo com tema de vela.

O mostrador é o mar azul-marinho visto de cima, com marolas leves, e a borda é um anel
escuro com os traços dos minutos, como o aro de uma bússola de barco. As horas são boias
de regata na cor escolhida (maiores às 3, 6 e 9, e uma boia triangular às 12), ligadas
por uma linha tracejada que é o percurso da prova. Os segundos são um veleiro com a vela
na cor de destaque, que dá a volta no percurso deixando uma esteira. Ponteiros cor de
creme. Widget à esquerda e atalho de app à direita, abaixo do centro. No Always On,
fundo preto, boias só em contorno, ponteiros vazados e nenhum barco.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/regata.py
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "regata"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cor das boias e da vela)
    ("cor_laranja", "Laranja", "Orange", "Naranja", "#ffff7a1f"),
    ("cor_amarelo", "Amarelo", "Yellow", "Amarillo", "#ffffd23a"),
    ("cor_vermelho", "Vermelho", "Red", "Rojo", "#ffff4d3d"),
    ("cor_lima", "Lima", "Lime", "Lima", "#ffb8e640"),
    ("cor_rosa", "Rosa", "Pink", "Rosa", "#ffff70b0"),
]
NOME = ("Regata", "Regatta", "Regata")
COR_CONFIG = ("Cor das boias", "Buoy color", "Color de las boyas")

R_BOIA = 178                  # distância das boias das horas ao centro
R_ARO = 196                   # onde começa o aro escuro dos minutos
R_BARCO = 144                 # raio do percurso do veleiro dos segundos
MAR_CENTRO = (24, 58, 94)
MAR_BORDA = (9, 26, 48)
ARO = (6, 15, 28)
CREME = (244, 239, 226)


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


# ---------------------------------------------------------------- mar

def fundo():
    """Mar em degradê radial, marolas leves, percurso tracejado e aro com os minutos."""
    q = 150  # degradê em tamanho pequeno, depois ampliado
    g = Image.new("RGB", (q, q))
    px = g.load()
    for y in range(q):
        for x in range(q):
            t = min(1.0, math.hypot(x - q / 2 + 0.5, y - q / 2 + 0.5) / (q / 2))
            t = t ** 1.6
            px[x, y] = tuple(int(MAR_CENTRO[i] + (MAR_BORDA[i] - MAR_CENTRO[i]) * t) for i in range(3))
    w = k(W)
    im = g.resize((w, w), Image.BICUBIC).convert("RGBA")
    # marolas: arquinhos claros e muito suaves espalhados
    ondas = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(ondas)
    rnd = random.Random(11)
    for _ in range(520):
        x, y = rnd.uniform(0, W), rnd.uniform(0, W)
        if math.hypot(x - C, y - C) > R_ARO - 6:
            continue
        lw = rnd.uniform(5, 13)
        a = rnd.randint(14, 34)
        d.arc((k(x - lw), k(y - lw * 0.45), k(x + lw), k(y + lw * 0.45)), 200, 340,
              fill=(150, 200, 235, a), width=k(1.1))
    ondas = ondas.filter(ImageFilter.GaussianBlur(k(0.4)))
    im.alpha_composite(ondas)
    d = ImageDraw.Draw(im)
    # percurso da regata: círculo tracejado ligando as boias
    for i in range(120):
        if i % 2:
            continue
        a0, a1 = i * 3, i * 3 + 1.6
        d.arc((k(C - R_BOIA), k(C - R_BOIA), k(C + R_BOIA), k(C + R_BOIA)), a0 - 90, a1 - 90,
              fill=(205, 225, 240, 70), width=k(1.4))
    # aro escuro com os minutos
    aro = Image.new("RGBA", (w, w), ARO + (255,))
    mask = Image.new("L", (w, w), 255)
    ImageDraw.Draw(mask).ellipse((k(C - R_ARO), k(C - R_ARO), k(C + R_ARO), k(C + R_ARO)), fill=0)
    im = Image.composite(aro, im, mask)
    d = ImageDraw.Draw(im)
    d.ellipse((k(C - R_ARO), k(C - R_ARO), k(C + R_ARO), k(C + R_ARO)), outline=(70, 120, 160, 255), width=k(1.6))
    for m in range(60):
        if m % 5 == 0:
            a, b, cor, lw = R_ARO + 5, R_ARO + 18, CREME, 2.6
        else:
            a, b, cor, lw = R_ARO + 6, R_ARO + 12, (96, 130, 160), 1.4
        x0, y0 = polar(a, m * 6)
        x1, y1 = polar(b, m * 6)
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=cor + (255,), width=k(lw))
    return im


# ---------------------------------------------------------------- boias

def tamanho(h):
    return 9.5 if h % 3 == 0 else 6.5


def triangulo(x, y, r):
    return [(x, y - r * 1.15), (x + r * 1.05, y + r * 0.7), (x - r * 1.05, y + r * 0.7)]


def boias_marolas():
    """Anel de água clara em volta de cada boia (fica no fundo, sem cor)."""
    im, d = tela()
    for h in range(12):
        x, y = polar(R_BOIA, h * 30)
        r = tamanho(h) + 4.5
        d.ellipse((k(x - r), k(y - r * 0.8 + 2), k(x + r), k(y + r * 0.8 + 2)), outline=(190, 225, 245, 90), width=k(1.2))
        d.ellipse((k(x - r + 1), k(y - r * 0.8 + 4), k(x + r + 1), k(y + r * 0.8 + 4)), fill=(0, 8, 18, 80))
    return im


def boias(contorno=False):
    """Corpo das boias em branco: recebe a cor de destaque pelo tintColor."""
    im, d = tela()
    for h in range(12):
        x, y = polar(R_BOIA, h * 30)
        r = tamanho(h)
        if h == 0:
            pts = [(k(a), k(b)) for a, b in triangulo(x, y, r + 1.5)]
            if contorno:
                d.polygon(pts, outline=(255, 255, 255, 255), width=k(1.6))
            else:
                d.polygon(pts, fill=(255, 255, 255, 255))
        elif contorno:
            d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), outline=(255, 255, 255, 255), width=k(1.6))
        else:
            d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), fill=(255, 255, 255, 255))
    return im


def boias_luz():
    """Sombra, faixa branca e brilho das boias (sem tintColor, por cima do corpo)."""
    im, d = tela()
    for h in range(12):
        x, y = polar(R_BOIA, h * 30)
        r = tamanho(h)
        camada, dc = tela()
        if h == 0:
            pts = [(k(a), k(b)) for a, b in triangulo(x, y, r + 1.5)]
            dc.polygon(pts, fill=(255, 255, 255, 255))
        else:
            dc.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), fill=(255, 255, 255, 255))
        mask = camada.getchannel("A")
        luz, dl = tela()
        # sombra embaixo à direita
        dl.ellipse((k(x - r * 0.6), k(y - r * 0.5), k(x + r * 1.9), k(y + r * 2.1)), fill=(20, 10, 0, 95))
        # faixa branca
        dl.rectangle((k(x - r * 2), k(y - r * 0.18), k(x + r * 2), k(y + r * 0.18)), fill=(255, 255, 255, 230))
        # brilho
        dl.ellipse((k(x - r * 0.62), k(y - r * 0.75), k(x - r * 0.12), k(y - r * 0.38)), fill=(255, 255, 255, 170))
        luz.putalpha(Image.composite(luz.getchannel("A"), Image.new("L", luz.size, 0), mask))
        im.alpha_composite(luz)
        dd = ImageDraw.Draw(im)
        if h == 0:
            dd.polygon(pts, outline=(40, 20, 0, 120), width=k(0.8))
        else:
            dd.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), outline=(40, 20, 0, 120), width=k(0.8))
    return im


# ---------------------------------------------------------------- ponteiros

def ponteiro(largura, ponta, cauda, cor=CREME, vazado=False):
    """Ponteiro em forma de folha, com contorno escuro. Devolve imagem, (w, h), pivotY."""
    w, h = largura + 6, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    meia = largura / 2
    pts = [(cx, 3), (cx + meia, 3 + ponta * 0.42), (cx + meia * 0.55, h - 3),
           (cx - meia * 0.55, h - 3), (cx - meia, 3 + ponta * 0.42)]
    pts = [(k(a), k(b)) for a, b in pts]
    if vazado:
        d.polygon(pts, outline=cor + (255,), width=k(1.8))
        return im, (w, h), ponta / h
    d.polygon(pts, fill=cor + (255,), outline=(6, 18, 34, 255), width=k(1.3))
    # vinco central, dá volume
    d.line((k(cx), k(6), k(cx), k(3 + ponta * 0.9)), fill=(200, 192, 176, 255), width=k(1))
    return im, (w, h), ponta / h


def barco(parte, ponta=R_BARCO + 26):
    """Veleiro visto de cima, apontando no sentido horário (para a direita, às 12).

    parte = "casco" (casco creme, mastro e esteira, sem cor) ou "vela" (branca, recebe tintColor).
    """
    w, h = 96, ponta + 4
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = w / 2, ponta - R_BARCO
    B = 1.35  # escala do barco

    def p(x, y):
        return k(cx + x * B), k(cy + y * B)

    if parte == "casco":
        # esteira: duas linhas que abrem para trás, sumindo
        for i in range(14):
            t = i / 13
            a = int(150 * (1 - t))
            x0 = -13 - t * 22
            for s in (-1, 1):
                d.line((*p(x0, s * (2 + t * 6)), *p(x0 - 2, s * (2.4 + (t + 0.08) * 6))),
                       fill=(225, 240, 250, a), width=k(1.3))
        casco = casco_pts()
        d.polygon([p(x + 0.8, y + 1.6) for x, y in casco], fill=(0, 8, 20, 120))
        d.polygon([p(x, y) for x, y in casco], fill=CREME + (255,), outline=(6, 18, 34, 255))
        d.line((*p(-9, 0), *p(9, 0)), fill=(150, 140, 122, 255), width=k(0.9))
        d.ellipse((*p(1.6, -1.6), *p(4.8, 1.6)), fill=(40, 40, 46, 255))
    else:
        # vela grande (do mastro para trás, enfunada pelo vento) e buja na frente
        d.polygon([p(3.2, -0.6), p(-4, -7.6), p(-14, -9.6), p(-10, -3.2)], fill=(255, 255, 255, 255))
        d.polygon([p(4.4, -0.8), p(10, -5.4), p(14.5, -0.6)], fill=(255, 255, 255, 255))
    return im, (w, h), ponta / h


def casco_pts():
    pts = []
    for i in range(21):
        t = i / 20                          # 0 = popa, 1 = proa
        x = -14 + 29 * t
        meia = 5.4 * math.sin(math.pi * (0.18 + 0.82 * t)) ** 0.7 if t < 1 else 0
        pts.append((x, -meia))
    for x, y in reversed(pts[:-1]):
        pts.append((x, -y))
    return pts


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, extra="", variante=""):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    return (f'        <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n{variante}        </{tag}>')


def xml(maos):
    hora, minuto, casco, vela, hora_a, minuto_a = maos
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]}"/>'
                       for i, c in enumerate(CORES))
    sweep = '          <Sweep frequency="15"/>\n'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Regata: analógico esportivo com tema de vela. Gerado por tools/regata.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_boias" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Mar, percurso, aro dos minutos e boias (modo normal) -->
    <Group name="mar" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="fundo"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="marolas"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="boias"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="boias_luz"/>
      </PartImage>
    </Group>
    <!-- Always On: traços das horas e boias só em contorno -->
    <Group name="mar_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ambient"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]" alpha="170">
        <Image resource="boias_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Veleiro dos segundos: casco e esteira, depois a vela na cor de destaque -->
    <Group name="veleiro" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("SecondHand", "barco_casco", casco, "", sweep)}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("SecondHand", "barco_vela", vela, ' tintColor="[CONFIGURATION.accent.0]"', sweep)}
      </AnalogClock>
    </Group>
    <!-- Ponteiros cor de creme (modo normal) -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", hora)}
{mao("MinuteHand", "minuto", minuto)}
      </AnalogClock>
      <PartDraw x="215" y="215" width="20" height="20">
        <Ellipse x="1" y="1" width="18" height="18">
          <Fill color="[CONFIGURATION.accent.0]"/>
          <Stroke color="#ff061222" thickness="1.5"/>
        </Ellipse>
      </PartDraw>
      <PartDraw x="221" y="221" width="8" height="8">
        <Ellipse x="0" y="0" width="8" height="8">
          <Fill color="#fff4efe2"/>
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
          <Stroke color="#ffc8c4b8" thickness="2"/>
        </Ellipse>
      </PartDraw>
    </Group>
  </Scene>
</WatchFace>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_boias">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
    linhas.append(f'  <string name="espaco_0">{("Esquerda", "Left", "Izquierda")[i]}</string>')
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
        "name": "Regata",
        "style": "Analógico esportivo, vela",
        "description": ("Um relógio de ponteiros para quem veleja: o mostrador é o mar azul-marinho visto de "
                        "cima, com marolas leves, e o aro escuro marca os minutos como o de uma bússola de barco. "
                        "As horas são boias de regata (uma triangular às 12), ligadas pela linha tracejada do "
                        "percurso, e os segundos são um veleirinho que dá a volta na prova deixando a esteira. "
                        "Ponteiros cor de creme. Widget à esquerda e atalho de app à direita. As boias e a vela "
                        "têm 5 cores (laranja, amarelo, vermelho, lima e rosa); o mar fica sempre azul, porque é "
                        "o tema. No Always On ficam só os traços das horas, o contorno das boias e os ponteiros "
                        "vazados."),
        "categories": ["Esportivas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def ambient():
    """Fundo preto com os traços das horas em cinza."""
    im, d = tela((0, 0, 0, 255))
    for h in range(12):
        x0, y0 = polar(R_ARO + 5, h * 30)
        x1, y1 = polar(R_ARO + 15, h * 30)
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=(120, 124, 130, 255), width=k(2))
    return im


def main():
    modulo()
    save(fundo(), "fundo")
    save(boias_marolas(), "marolas")
    save(boias(), "boias")
    save(boias_luz(), "boias_luz")
    save(ambient(), "ambient")
    save(boias(contorno=True), "boias_ambient")
    maos = []
    clara = (200, 196, 184)
    for nome, img in [("hora", ponteiro(20, 100, 20)), ("minuto", ponteiro(13, 150, 24)),
                      ("barco_casco", barco("casco")), ("barco_vela", barco("vela")),
                      ("hora_ambient", ponteiro(20, 100, 20, clara, True)),
                      ("minuto_ambient", ponteiro(13, 150, 24, clara, True))]:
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
