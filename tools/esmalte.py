#!/usr/bin/env python3
"""Gera a face Esmalte: relógio de bolso antigo com mostrador de esmalte.

Mostrador de esmalte liso e brilhante (cor escolhida), algarismos romanos pintados em volta
(virados para o centro, como nos relógios de bolso), trilha de minutos "de ferrovia", um
pequeno mostrador de segundos rebaixado às 6 e dois círculos pintados às 9 e às 3 para o
widget e o atalho de app. Ponteiros Breguet (haste fina com um anel perto da ponta) de aço
azulado, ou dourado no esmalte escuro. Caixa de ouro polido em volta.

O brilho do esmalte é uma camada à parte que escorrega um pouco quando a pessoa inclina o
braço (Gyro). Os segundos andam no mostradorzinho das 6.

Camadas (de baixo para cima): esmalte (PartDraw na cor accent.0), sombra e rebaixo (sem cor),
tinta (algarismos, trilha e círculos, tintColor accent.1), brilho (Gyro), caixa de ouro,
widgets, segundos e ponteiros (accent.2 + brilho + sombra).
No Always On: fundo preto, algarismos cinza apagado e ponteiros cinza com contorno.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/esmalte.py
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "esmalte"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, esmalte, tinta, ponteiros)
    ("cor_branco", "Branco", "White", "Blanco", "#fff3efe6", "#ff1e1e24", "#ff22418f"),
    ("cor_marfim", "Marfim", "Ivory", "Marfil", "#ffece0c4", "#ff3a2a1c", "#ff1f3a7c"),
    ("cor_negro", "Negro", "Black", "Negro", "#ff17171b", "#ffeae1c9", "#ffd9b66c"),
    ("cor_azul", "Azul real", "Royal blue", "Azul real", "#ff1c3466", "#fff0e9d6", "#ffe9e3d2"),
    ("cor_salmao", "Salmão", "Salmon", "Salmón", "#ffe4b199", "#ff2c1a14", "#ff1d2f68"),
]
NOME = ("Esmalte", "Enamel", "Esmalte")
COR_CONFIG = ("Cores", "Colors", "Colores")

R_ESMALTE = 207          # raio do mostrador (a caixa de ouro vai daí até a borda)
R_NUM = 160              # centro dos algarismos
SEG = (C, C + 96)        # mostrador de segundos (6 h)
R_SEG = 38
SUB = [(C - 96, C), (C + 96, C)]   # círculos pintados do widget (9 h) e do atalho (3 h)
R_SUB = 44
CINZA_A = (108, 108, 114)          # Always On
FONTE = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
ROMANOS = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]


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


def circ(d, cx, cy, r, **kw):
    d.ellipse((k(cx - r), k(cy - r), k(cx + r), k(cy + r)), **kw)


def linha_radial(d, r0, r1, a, cor, larg, cx=C, cy=C):
    x0, y0 = polar(r0, a, cx, cy)
    x1, y1 = polar(r1, a, cx, cy)
    d.line((k(x0), k(y0), k(x1), k(y1)), fill=cor, width=max(1, k(larg)))


# ---------------------------------------------------------------- mostrador

def sombra_esmalte():
    """Por cima da cor do esmalte, sem cor: leve escurecido na borda (o esmalte é abaulado),
    sombra da caixa e o rebaixo do mostrador de segundos (sombra em cima, brilho embaixo)."""
    n = W
    im = Image.new("RGBA", (n, n))
    ip = im.load()
    for y in range(n):
        for x in range(n):
            r = math.hypot(x - C, y - C)
            v = max(0.0, (r - 120) / (R_ESMALTE - 120)) ** 2.2
            ip[x, y] = (0, 0, 0, int(min(255, 60 * v)))
    im = im.resize((k(W), k(W)), Image.BICUBIC)
    # sombra da caixa no esmalte (de cima para baixo)
    sh, ds = tela()
    ds.ellipse((0, 0, k(W), k(W)), fill=(0, 0, 0, 150))
    circ(ds, C, C + 3, R_ESMALTE - 4, fill=(0, 0, 0, 0))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(k(3))))
    # rebaixo dos segundos
    sx, sy = SEG
    rb, dr = tela()
    circ(dr, sx, sy, R_SEG, fill=(0, 0, 0, 34))
    im = Image.alpha_composite(im, rb)
    d = ImageDraw.Draw(im)
    caixa = (k(sx - R_SEG), k(sy - R_SEG), k(sx + R_SEG), k(sy + R_SEG))
    lado, dl = tela()
    dl.arc(caixa, 190, 350, fill=(0, 0, 0, 120), width=k(2.6))
    dl.arc(caixa, 15, 165, fill=(255, 255, 255, 110), width=k(1.6))
    im = Image.alpha_composite(im, lado.filter(ImageFilter.GaussianBlur(k(0.8))))
    # limita ao círculo do esmalte
    m = Image.new("L", im.size, 0)
    circ(ImageDraw.Draw(m), C, C, R_ESMALTE + 1, fill=255)
    im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    return im


def numeral(txt, tam, cor):
    """Um algarismo romano em pé, recortado justo (em 3x)."""
    f = ImageFont.truetype(FONTE, k(tam))
    x0, y0, x1, y1 = f.getbbox(txt)
    im = Image.new("RGBA", (x1 - x0 + k(4), k(tam) + k(4)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # centraliza pela altura das maiúsculas (não pelo bbox de cada letra)
    asc = f.getbbox("X")
    d.text((k(2) - x0, k(2) - asc[1] + (k(tam) - (asc[3] - asc[1])) / 2), txt, font=f, fill=cor)
    return im


def tinta(ambient=False):
    """Pintura do mostrador (branca: recebe a cor da tinta pelo tintColor). Algarismos romanos
    virados para o centro, trilha de ferrovia, segundos e os círculos dos widgets.
    No Always On: só os algarismos, em cinza apagado."""
    cor = CINZA_A + (255,) if ambient else (255, 255, 255, 255)
    im, d = tela()
    for h, txt in enumerate(ROMANOS):
        if h == 6:
            continue           # lá fica o mostrador dos segundos
        n = numeral(txt, 33, cor)
        n = n.rotate(-h * 30, resample=Image.BICUBIC, expand=True)
        x, y = polar(R_NUM, h * 30)
        im.alpha_composite(n, (int(k(x) - n.width / 2), int(k(y) - n.height / 2)))
    if ambient:
        return im
    d = ImageDraw.Draw(im)
    # trilha de ferrovia: dois fios e um traço por minuto
    for r in (186, 197):
        circ(d, C, C, r, outline=cor, width=k(1.0))
    for m in range(60):
        if m % 5 == 0:
            linha_radial(d, 186, 197, m * 6, cor, 2.2)
            x, y = polar(203, m * 6)
            circ(d, x, y, 1.6, fill=cor)
        else:
            linha_radial(d, 186, 197, m * 6, cor, 0.9)
    # mostrador dos segundos
    sx, sy = SEG
    circ(d, sx, sy, R_SEG - 3, outline=cor, width=k(0.9))
    for s in range(60):
        if s % 15 == 0:
            linha_radial(d, R_SEG - 13, R_SEG - 4, s * 6, cor, 1.8, sx, sy)
        elif s % 5 == 0:
            linha_radial(d, R_SEG - 9, R_SEG - 4, s * 6, cor, 1.2, sx, sy)
        else:
            linha_radial(d, R_SEG - 6, R_SEG - 4, s * 6, cor, 0.6, sx, sy)
    # círculos pintados dos widgets: fio duplo fino
    for cx, cy in SUB:
        circ(d, cx, cy, R_SUB, outline=cor[:3] + (200,), width=k(1.0))
        circ(d, cx, cy, R_SUB - 4, outline=cor[:3] + (110,), width=k(0.6))
    return im


def brilho():
    """Reflexo do esmalte: meia-lua de luz suave em cima à esquerda e um fio embaixo à direita."""
    im, d = tela()
    circ(d, C - 22, C - 30, 168, fill=(255, 255, 255, 72))
    circ(d, C + 10, C + 6, 176, fill=(0, 0, 0, 0))
    im = im.filter(ImageFilter.GaussianBlur(k(10)))
    d = ImageDraw.Draw(im)
    fio, df = tela()
    caixa = (k(C - 190), k(C - 190), k(C + 190), k(C + 190))
    df.arc(caixa, 20, 70, fill=(255, 255, 255, 60), width=k(3))
    im = Image.alpha_composite(im, fio.filter(ImageFilter.GaussianBlur(k(2.5))))
    return im


def caixa():
    """Caixa de ouro polido: anel do raio do esmalte até a borda, com luz que muda com o ângulo,
    um friso fino e o degrau escuro do vidro."""
    n = W
    im = Image.new("RGBA", (n * 2, n * 2))
    ip = im.load()
    c2 = n
    for y in range(n * 2):
        for x in range(n * 2):
            r = math.hypot(x - c2, y - c2) / 2
            if r < R_ESMALTE - 1 or r > 230:
                continue
            a = math.atan2(y - c2, x - c2)
            luz = 0.5 + 0.35 * math.cos(a + math.radians(135)) + 0.15 * math.cos(3 * a)
            t = (r - R_ESMALTE) / (226 - R_ESMALTE)
            luz *= 0.75 + 0.35 * math.sin(math.pi * min(1, max(0, t)))
            luz = max(0.0, min(1.2, luz))
            base = (128, 92, 38)
            topo = (250, 224, 150)
            cor = tuple(int(base[i] + (topo[i] - base[i]) * min(1, luz)) for i in range(3))
            if luz > 1:
                cor = tuple(min(255, int(v + 40 * (luz - 1) / 0.2)) for v in cor)
            ip[x, y] = cor + (255,)
    im = im.resize((k(W), k(W)), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    circ(d, C, C, R_ESMALTE, outline=(60, 40, 14, 255), width=k(1.6))     # degrau do vidro
    circ(d, C, C, R_ESMALTE + 2.2, outline=(255, 240, 190, 150), width=k(0.8))
    circ(d, C, C, 219, outline=(90, 62, 22, 170), width=k(0.9))           # friso
    circ(d, C, C, 220.2, outline=(255, 236, 180, 110), width=k(0.6))
    return im


# ---------------------------------------------------------------- ponteiros

def breguet(ponta, cauda, haste, anel_pos, anel_r, anel_t, hub, parte):
    """Ponteiro Breguet: haste fina, um anel vazado perto da ponta e a ponta em lança.
    Devolve a imagem (em 3x), (largura, altura) e pivotY."""
    w = int(2 * max(anel_r + 2, hub) + 8)
    h = ponta + cauda
    cx, py = w / 2, ponta
    m = Image.new("L", (k(w), k(h)), 0)
    d = ImageDraw.Draw(m)
    ay = py - anel_pos                       # centro do anel
    # cauda e haste até o anel
    d.polygon([(k(cx - haste * 0.6), k(py + cauda - 2)), (k(cx + haste * 0.6), k(py + cauda - 2)),
               (k(cx + haste / 2), k(ay + anel_r - 1)), (k(cx - haste / 2), k(ay + anel_r - 1))], fill=255)
    # anel vazado
    circ(d, cx, ay, anel_r, fill=255)
    circ(d, cx, ay, anel_r - anel_t, fill=0)
    # lança do anel até a ponta
    d.polygon([(k(cx - haste * 0.75), k(ay - anel_r + 1)), (k(cx + haste * 0.75), k(ay - anel_r + 1)),
               (k(cx), k(2))], fill=255)
    # cubo central
    circ(d, cx, py, hub, fill=255)
    circ(d, cx, py + cauda - 3, haste * 0.9, fill=255)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if parte == "metal":
        im.paste((255, 255, 255, 255), mask=m)
    elif parte == "brilho":
        # fio de luz do lado esquerdo da haste e no alto do anel
        luz, dl = tela(w=w, h=h)
        dl.line((k(cx - haste * 0.25), k(py - hub), k(cx - haste * 0.2), k(ay + anel_r)), fill=(255, 255, 255, 120), width=k(0.8))
        dl.arc((k(cx - anel_r + anel_t / 2), k(ay - anel_r + anel_t / 2), k(cx + anel_r - anel_t / 2), k(ay + anel_r - anel_t / 2)),
               190, 280, fill=(255, 255, 255, 130), width=k(1.0))
        dl.arc((k(cx - anel_r + anel_t / 2), k(ay - anel_r + anel_t / 2), k(cx + anel_r - anel_t / 2), k(ay + anel_r - anel_t / 2)),
               10, 100, fill=(0, 0, 0, 90), width=k(1.0))
        circ(dl, cx - hub * 0.3, py - hub * 0.3, hub * 0.45, fill=(255, 255, 255, 70))
        luz.putalpha(ImageChops.multiply(luz.getchannel("A"), m))
        im = luz
    elif parte == "sombra":
        sm = Image.new("L", m.size, 0)
        sm.paste(m, (k(2), k(3)))
        im.paste((0, 0, 0, 130), mask=sm)
        im = im.filter(ImageFilter.GaussianBlur(k(1.6)))
    else:  # ambient: miolo escuro e contorno claro
        miolo = m.filter(ImageFilter.MinFilter(5))
        im.paste((48, 48, 52, 255), mask=m)
        borda = ImageChops.subtract(m, miolo)
        im.paste((176, 176, 182, 255), mask=borda)
    return im, (w, h), py / h


def segundo(parte):
    """Agulha dos segundos do mostradorzinho: fina, com contrapeso redondo."""
    w, ponta, cauda = 12, 34, 9
    h = ponta + cauda
    cx, py = w / 2, ponta
    im, d = tela(w=w, h=h)
    cor = (255, 255, 255, 255)
    d.line((k(cx), k(1.5), k(cx), k(py + cauda - 4)), fill=cor, width=k(1.3))
    circ(d, cx, py + cauda - 4, 2.6, fill=cor)
    circ(d, cx, py, 3.2, fill=cor)
    return im, (w, h), py / h


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, cx=C, cy=C, extra="", variante=""):
    w, h, p = dims
    x, y = int(round(cx - w / 2)), int(round(cy - h * p))
    return (f'      <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n{variante}      </{tag}>')


def xml(m):
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>'
                       for i, c in enumerate(CORES))
    tinta_ = ' tintColor="[CONFIGURATION.accent.1]"'
    aco = ' tintColor="[CONFIGURATION.accent.2]"'
    sweep = '        <Sweep frequency="5"/>\n'
    gyro = ('        <Gyro x="clamp([ACCELEROMETER_ANGLE_X], -35, 35) * 0.28" '
            'y="clamp([ACCELEROMETER_ANGLE_Y], -35, 35) * 0.22"/>\n')
    sx, sy = SEG
    ax, ay = int(sx - 40), int(sy - 40)

    def camada(res, extra="", interno=""):
        return (f'      <PartImage x="0" y="0" width="450" height="450"{extra}>\n'
                f'{interno}        <Image resource="{res}"/>\n      </PartImage>')

    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Esmalte: relógio de bolso com mostrador de esmalte e ponteiros Breguet. Gerado por tools/esmalte.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Esmalte: cor lisa, sombra e rebaixo, pintura, brilho que escorrega com o braço e a caixa de ouro -->
    <Group name="mostrador" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Ellipse x="{int(C - R_ESMALTE)}" y="{int(C - R_ESMALTE)}" width="{2 * R_ESMALTE}" height="{2 * R_ESMALTE}">
          <Fill color="[CONFIGURATION.accent.0]"/>
        </Ellipse>
      </PartDraw>
{camada("sombra")}
{camada("tinta", tinta_)}
{camada("brilho", "", gyro)}
{camada("caixa")}
    </Group>
    <!-- Always On: só os algarismos, em cinza apagado -->
    <Group name="mostrador_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{camada("tinta_ambient")}
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Segundos no mostradorzinho das 6 -->
    <Group name="segundos" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="{ax}" y="{ay}" width="80" height="80">
{mao("SecondHand", "segundo", m["segundo"], 40, 40, aco, sweep)}
      </AnalogClock>
    </Group>
    <!-- Ponteiros Breguet: sombra, aço (cor da opção) e brilho -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_sombra", m["hora"])}
{mao("MinuteHand", "minuto_sombra", m["minuto"])}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", m["hora"], extra=aco)}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_brilho", m["hora"])}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("MinuteHand", "minuto", m["minuto"], extra=aco)}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("MinuteHand", "minuto_brilho", m["minuto"])}
      </AnalogClock>
    </Group>
    <!-- Always On: ponteiros cinza com contorno claro, sem segundos -->
    <Group name="ponteiros_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_ambient", m["hora"])}
{mao("MinuteHand", "minuto_ambient", m["minuto"])}
      </AnalogClock>
    </Group>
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
        "name": "Esmalte",
        "style": "Analógico clássico, relógio de bolso",
        "description": ("Um relógio de bolso antigo: mostrador de esmalte liso e brilhante numa caixa de ouro "
                        "polido, algarismos romanos pintados virados para o centro (com o IIII dos relojoeiros), "
                        "trilha de minutos de ferrovia e ponteiros Breguet de aço azulado, com o anel vazado perto "
                        "da ponta. Os segundos andam num mostradorzinho rebaixado às 6, e o brilho do esmalte "
                        "escorrega de leve quando você inclina o braço. Às 9 e às 3 há dois círculos pintados com "
                        "1 widget e 1 atalho de app. São 5 esmaltes (branco, marfim, negro, azul real e salmão), "
                        "e no Always On ficam só os algarismos apagados e os ponteiros em contorno."),
        "categories": ["Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(sombra_esmalte(), "sombra")
    save(tinta(), "tinta")
    save(tinta(True), "tinta_ambient")
    save(brilho(), "brilho")
    save(caixa(), "caixa")
    m = {}
    for nome, args in (("hora", (110, 20, 6.0, 78, 10.5, 3.6, 8)), ("minuto", (180, 24, 4.2, 146, 8, 2.8, 6.5))):
        for parte, suf in (("metal", ""), ("brilho", "_brilho"), ("sombra", "_sombra"), ("ambient", "_ambient")):
            im, (w, h), p = breguet(*args, parte)
            save(im, nome + suf)
        m[nome] = (w, h, p)
    im, (w, h), p = segundo("metal")
    save(im, "segundo")
    m["segundo"] = (w, h, p)
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(m)
    # mantém os espaços de widget já gerados por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
