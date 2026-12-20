#!/usr/bin/env python3
"""Gera a face Gnômon: relógio de sol clássico, de ponteiros, numa placa de ardósia.

A placa é de pedra escura com as linhas das horas gravadas como num relógio de sol de
jardim, algarismos romanos cor de creme e uma trilha de minutos na borda. O ponteiro das
horas é o gnômon, a lâmina de metal do relógio de sol (na cor escolhida), que projeta a
sua sombra na pedra. O ponteiro dos minutos é uma lança fina cor de creme, os segundos são
um pontinho de sol que corre pela trilha da borda, e no centro fica um sol de metal.
No Always On: fundo preto, algarismos e marcas em cinza apagado e ponteiros vazados.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/gnomon.py
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "gnomon"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2
FONTE = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"

CORES = [  # (chave, pt, en, es, cor do metal)
    ("cor_ouro", "Ouro", "Gold", "Oro", "#ffe6b54e"),
    ("cor_cobre", "Cobre", "Copper", "Cobre", "#ffe27c4c"),
    ("cor_patina", "Pátina", "Patina", "Pátina", "#ff74c6aa"),
    ("cor_prata", "Prata", "Silver", "Plata", "#ffd9dde2"),
    ("cor_lapis", "Lápis-lazúli", "Lapis lazuli", "Lapislázuli", "#ff86a8ec"),
]
NOME = ("Gnômon", "Gnomon", "Gnomon")
COR_CONFIG = ("Cor do metal", "Metal color", "Color del metal")
ESPACOS = [("Esquerda", "Left", "Izquierda"), ("Atalho de app", "App shortcut", "Acceso directo")]

ROMANOS = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
R_NUM = 160          # centro dos algarismos
R_TRILHA = 196       # trilha dos minutos e dos segundos
PEDRA = (34, 37, 40)
CREME = (234, 222, 196)
CINZA_A = (112, 108, 100)   # Always On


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


# ---------------------------------------------------------------- placa de pedra

def pedra():
    """Ardósia escura: ruído fino, veios suaves e um leve clarão no alto à esquerda."""
    rnd = random.Random(7)
    base = Image.new("L", (W, W), 0)
    px = base.load()
    for y in range(W):
        for x in range(W):
            px[x, y] = 128 + rnd.randint(-9, 9)
    veios = Image.new("L", (W // 3, W // 3), 128)
    vp = veios.load()
    for y in range(W // 3):
        for x in range(W // 3):
            vp[x, y] = 128 + rnd.randint(-30, 30)
    veios = veios.filter(ImageFilter.GaussianBlur(4)).resize((W, W), Image.BICUBIC)
    textura = Image.blend(base, veios, 0.5)
    im = Image.new("RGB", (W, W))
    ip = im.load()
    tp = textura.load()
    for y in range(W):
        for x in range(W):
            luz = 1.12 - 0.22 * math.hypot(x - 150, y - 130) / 320
            v = (tp[x, y] - 128) * 0.35
            ip[x, y] = tuple(int(max(0, min(255, (c + v) * luz))) for c in PEDRA)
    return im.convert("RGBA").resize((k(W), k(W)), Image.BICUBIC)


def gravado(d, desenho, claro=(255, 255, 255, 34), escuro=(0, 0, 0, 120)):
    """Efeito de pedra gravada: sombra em cima à esquerda e brilho embaixo à direita."""
    desenho(d, -0.8, -0.8, escuro)
    desenho(d, 0.8, 0.8, claro)


def linhas_sol(d, dx, dy, cor, largura=1.2):
    """As linhas das horas gravadas, como num relógio de sol, e o anel que as fecha."""
    for h in range(12):
        a = h * 30
        x0, y0 = polar(46, a)
        x1, y1 = polar(132, a)
        d.line((k(x0 + dx), k(y0 + dy), k(x1 + dx), k(y1 + dy)), fill=cor, width=k(largura))
        for m in (10, 20):  # meias marcas, mais curtas
            x0, y0 = polar(118, a + m)
            x1, y1 = polar(132, a + m)
            d.line((k(x0 + dx), k(y0 + dy), k(x1 + dx), k(y1 + dy)), fill=cor, width=k(largura * 0.8))
    r = 136
    d.ellipse((k(C - r + dx), k(C - r + dy), k(C + r + dx), k(C + r + dy)), outline=cor, width=k(largura))


def trilha(d, dx, dy, cor, fator=1.0):
    """Trilha dos minutos na borda: 60 risquinhos, os de 5 em 5 mais longos."""
    for m in range(60):
        a = m * 6
        r0 = R_TRILHA - (7 if m % 5 == 0 else 3)
        x0, y0 = polar(r0, a)
        x1, y1 = polar(R_TRILHA + (7 if m % 5 == 0 else 3), a)
        d.line((k(x0 + dx), k(y0 + dy), k(x1 + dx), k(y1 + dy)), fill=cor,
               width=k((2.0 if m % 5 == 0 else 1.1) * fator))
    for r in (R_TRILHA - 11, R_TRILHA + 11):
        d.ellipse((k(C - r + dx), k(C - r + dy), k(C + r + dx), k(C + r + dy)), outline=cor, width=k(1.0 * fator))


def numeros(d, cor, sombra=None, contorno=0):
    fonte = ImageFont.truetype(FONTE, k(27))
    for h, txt in enumerate(ROMANOS):
        x, y = polar(R_NUM, h * 30)
        if sombra:
            d.text((k(x + 1.2), k(y + 1.6)), txt, font=fonte, fill=sombra, anchor="mm")
        d.text((k(x), k(y)), txt, font=fonte, fill=cor, anchor="mm",
               stroke_width=k(contorno) if contorno else 0, stroke_fill=cor)


def mostrador():
    im = pedra()
    d = ImageDraw.Draw(im)
    gravado(d, lambda d, dx, dy, c: linhas_sol(d, dx, dy, c))
    linhas_sol(d, 0, 0, (16, 18, 20, 80))
    gravado(d, lambda d, dx, dy, c: trilha(d, dx, dy, c), claro=(255, 255, 255, 40))
    trilha(d, 0, 0, (150, 144, 130, 255))
    numeros(d, CREME + (255,), sombra=(0, 0, 0, 170))
    return im


def ambient():
    im, d = tela((0, 0, 0, 255))
    numeros(d, CINZA_A + (255,))
    for h in range(12):  # só as 12 marcas das horas na trilha
        x0, y0 = polar(R_TRILHA - 7, h * 30)
        x1, y1 = polar(R_TRILHA + 5, h * 30)
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=(80, 77, 72, 255), width=k(2))
    return im


# ---------------------------------------------------------------- ponteiros

def gnomon(ponta=116, cauda=16, parte="lamina"):
    """Hora: a lâmina do relógio de sol. Três imagens do mesmo tamanho, uma em cima da outra:
    "sombra" (projetada na pedra, sem cor), "lamina" (branca, recebe a cor pelo tintColor),
    "bisel" (meia lâmina escura por cima, para dar volume) e "vazado" (Always On).
    Devolve imagem, (largura, altura) e pivotY."""
    w, h = 52, ponta + cauda
    cx, py = w / 2, ponta
    base = 16
    im, d = tela(w=w, h=h)
    lamina = [(cx - base, py + 4), (cx, 6), (cx + base, py + 4), (cx, py + cauda - 2)]
    if parte == "vazado":
        d.polygon([(k(x), k(y)) for x, y in lamina], outline=(200, 192, 178, 255), width=k(1.8))
    elif parte == "sombra":
        d.polygon([(k(x), k(y)) for x, y in [(cx - 2, py + 6), (cx + 7, 10), (cx + base + 6, py + 6)]],
                  fill=(0, 0, 0, 160))
        im = im.filter(ImageFilter.GaussianBlur(k(1.2)))
    elif parte == "bisel":
        d.polygon([(k(x), k(y)) for x, y in [lamina[1], lamina[2], lamina[3]]], fill=(0, 0, 0, 95))
        d.line((k(cx), k(8), k(cx), k(py + cauda - 4)), fill=(0, 0, 0, 120), width=k(0.8))
    else:
        d.polygon([(k(x), k(y)) for x, y in lamina], fill=(255, 255, 255, 255))
    return im, (w, h), py / h


def minuto(ponta=172, cauda=26, vazado=False):
    """Minutos: lança fina cor de creme com contorno escuro e contrapeso redondo."""
    w, h = 22, ponta + cauda
    cx, py = w / 2, ponta
    im, d = tela(w=w, h=h)
    corpo = [(cx - 5, py), (cx - 1.5, 4), (cx + 1.5, 4), (cx + 5, py), (cx + 2.5, py + cauda - 12),
             (cx - 2.5, py + cauda - 12)]
    pts = [(k(x), k(y)) for x, y in corpo]
    r = 6
    if vazado:
        d.polygon(pts, outline=(200, 192, 178, 255), width=k(1.6))
        d.ellipse((k(cx - r), k(h - 2 - 2 * r), k(cx + r), k(h - 2)), outline=(200, 192, 178, 255), width=k(1.6))
        return im, (w, h), py / h
    d.polygon(pts, fill=CREME + (255,), outline=(30, 28, 26, 255), width=k(1.0))
    d.ellipse((k(cx - r), k(h - 2 - 2 * r), k(cx + r), k(h - 2)), fill=CREME + (255,),
              outline=(30, 28, 26, 255), width=k(1.0))
    return im, (w, h), py / h


def segundo():
    """Segundos: um pontinho de sol na trilha da borda (branco, recebe a cor pelo tintColor)."""
    r = 5.5
    w, ponta, cauda = 16, R_TRILHA + 8, 4
    h = ponta + cauda
    im, d = tela(w=w, h=h)
    cy = 8
    brilho, db = tela(w=w, h=h)
    db.ellipse((k(w / 2 - r - 2), k(cy - r - 2), k(w / 2 + r + 2), k(cy + r + 2)), fill=(255, 255, 255, 110))
    im = brilho.filter(ImageFilter.GaussianBlur(k(1.5)))
    d = ImageDraw.Draw(im)
    d.ellipse((k(w / 2 - r), k(cy - r), k(w / 2 + r), k(cy + r)), fill=(255, 255, 255, 255))
    return im, (w, h), ponta / h


def sol(vazado=False):
    """Sol de metal no centro, que segura os ponteiros (recebe a cor pelo tintColor)."""
    w = 60
    im, d = tela(w=w, h=w)
    c = w / 2
    raios = []
    for i in range(16):
        a = i * 22.5
        r = 27 if i % 2 == 0 else 20
        p = polar(r, a, c, c)
        e = polar(10, a - 9, c, c)
        f = polar(10, a + 9, c, c)
        raios.append([e, p, f])
    cor = (200, 192, 178, 255) if vazado else (225, 225, 225, 255)
    for tri in raios:
        pts = [(k(x), k(y)) for x, y in tri]
        if vazado:
            d.line(pts, fill=cor, width=k(1.4))
        else:
            d.polygon(pts, fill=cor)
    r = 11
    if vazado:
        d.ellipse((k(c - r), k(c - r), k(c + r), k(c + r)), outline=cor, width=k(1.6))
    else:
        d.ellipse((k(c - r), k(c - r), k(c + r), k(c + r)), fill=(255, 255, 255, 255), outline=(120, 120, 120, 255),
                  width=k(1.2))
        d.ellipse((k(c - 3), k(c - 3), k(c + 3), k(c + 3)), fill=(60, 60, 60, 255))
    return im


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, extra="", variante=""):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    return (f'      <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n{variante}      </{tag}>')


def xml(maos):
    hora, minu, seg, hora_a, minu_a = maos[:5]
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]}"/>'
                       for i, c in enumerate(CORES))
    tinta = ' tintColor="[CONFIGURATION.accent.0]"'
    sweep = '        <Sweep frequency="15"/>\n'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Gnômon: relógio de sol clássico numa placa de ardósia. Gerado por tools/gnomon.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Placa de ardósia com as linhas do relógio de sol e os algarismos (modo normal) -->
    <Group name="placa" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="placa"/>
      </PartImage>
    </Group>
    <!-- Always On: só os algarismos e as marcas das horas, em cinza apagado -->
    <Group name="placa_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Gnômon (horas, com a sombra), lança (minutos) e sol que corre na borda (segundos) -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_sombra", hora)}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", hora, tinta)}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_bisel", hora)}
{mao("MinuteHand", "minuto", minu)}
{mao("SecondHand", "segundo", seg, tinta, sweep)}
      </AnalogClock>
      <PartImage x="195" y="195" width="60" height="60"{tinta}>
        <Image resource="sol"/>
      </PartImage>
    </Group>
    <!-- Always On: ponteiros vazados e o sol só em contorno -->
    <Group name="ponteiros_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_ambient", hora_a)}
{mao("MinuteHand", "minuto_ambient", minu_a)}
      </AnalogClock>
      <PartImage x="195" y="195" width="60" height="60">
        <Image resource="sol_ambient"/>
      </PartImage>
    </Group>
  </Scene>
</WatchFace>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_destaque">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
    linhas += [f'  <string name="espaco_{n}">{e[i]}</string>' for n, e in enumerate(ESPACOS)]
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
        "name": "Gnômon",
        "style": "Analógico clássico, relógio de sol",
        "description": ("Um relógio de sol de jardim no pulso: placa de ardósia escura com as linhas das horas "
                        "gravadas e algarismos romanos cor de creme. O ponteiro das horas é o gnômon, a lâmina de "
                        "metal do relógio de sol, que projeta a sua sombra na pedra; os minutos são uma lança fina "
                        "cor de creme e os segundos, um pontinho de sol que corre pela trilha da borda. No centro, "
                        "um sol de metal. São 5 cores de metal (ouro, cobre, pátina, prata e lápis-lazúli), 1 "
                        "widget à esquerda e 1 atalho de app à direita, e no Always On ficam só os algarismos em "
                        "cinza e os ponteiros vazados."),
        "categories": ["Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(mostrador(), "placa")
    save(ambient(), "ambient")
    save(sol(), "sol")
    save(sol(vazado=True), "sol_ambient")
    maos = []
    for nome, img in [("hora", gnomon()), ("minuto", minuto()), ("segundo", segundo()),
                      ("hora_ambient", gnomon(parte="vazado")),
                      ("hora_sombra", gnomon(parte="sombra")), ("hora_bisel", gnomon(parte="bisel")), ("minuto_ambient", minuto(vazado=True))]:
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
