#!/usr/bin/env python3
"""Gera a face Escalada: mostrador analógico numa parede de escalada.

As 12 marcas das horas são agarras de resina (desenhadas em cinza e coloridas pelo
tintColor com a cor escolhida). A parede é escura, com placas de madeira e furos de
parafuso, e fica ainda mais escura no meio, atrás dos ponteiros. Do lado esquerdo, um
arco sobe da base ao topo conforme você chega na meta de passos, com um ponto que é o
escalador e uma bandeirinha no cume.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/escalada.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "escalada"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 2            # desenha em 2x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cor)
    ("cor_laranja", "Laranja", "Orange", "Naranja", "#ffff7a2e"),
    ("cor_limao", "Verde-limão", "Lime", "Lima", "#ffc6f432"),
    ("cor_ciano", "Ciano", "Cyan", "Cian", "#ff3cd2f2"),
    ("cor_rosa", "Rosa", "Pink", "Rosa", "#ffff62a8"),
    ("cor_amarelo", "Amarelo", "Yellow", "Amarillo", "#ffffd23f"),
]
NOME = ("Escalada", "Climb", "Escalada")
COR_CONFIG = ("Cor das agarras", "Hold color", "Color de las presas")

R_AGARRA = 176          # distância das agarras ao centro
R_ARCO = 201            # arco de subida (meta de passos)
ARCO_INI, ARCO_FIM = 225, 315   # de baixo (7h30) até em cima (10h30), pelo lado esquerdo


def k(v):
    return int(round(v * S))


def polar(r, a, cx=C, cy=C):
    """Ponto a r pixels do centro, no ângulo a (graus, 0 = 12 horas, sentido horário)."""
    t = math.radians(a)
    return cx + r * math.sin(t), cy - r * math.cos(t)


def blur(arr, r):
    img = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), "L")
    return np.asarray(img.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


def noise(seed, cells, size):
    rng = np.random.default_rng(seed)
    a = (rng.random((cells, cells)) * 255).astype(np.uint8)
    return np.asarray(Image.fromarray(a, "L").resize(size, Image.BICUBIC), np.float32) / 255


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


# ---------------------------------------------------------------- agarras

def blob(rng, r, pontas=9, irregular=0.28, alongar=1.0, giro=0.0):
    """Contorno de uma agarra: polígono suave com raio variando."""
    raios = 1 + irregular * (rng.random(pontas) - 0.5) * 2
    pts = []
    for i in range(pontas * 6):
        t = i / (pontas * 6) * pontas
        j = int(t) % pontas
        f = t - int(t)
        f = (1 - math.cos(f * math.pi)) / 2
        rr = r * (raios[j] * (1 - f) + raios[(j + 1) % pontas] * f)
        a = i / (pontas * 6) * 2 * math.pi
        x, y = rr * math.cos(a) * alongar, rr * math.sin(a)
        pts.append((x * math.cos(giro) - y * math.sin(giro), x * math.sin(giro) + y * math.cos(giro)))
    return pts


def agarras():
    """Lista de agarras: (centro x, y, contorno, raio)."""
    rng = np.random.default_rng(17)
    out = []
    for h in range(12):
        a = h * 30
        if h == 0:
            r, along = 19, 1.45          # cume: agarra grande e larga
        elif h % 3 == 0:
            r, along = 15, 1.15
        else:
            r, along = 12, 1.0 + rng.random() * 0.25
        cx, cy = polar(R_AGARRA if h else R_AGARRA - 4, a)
        giro = math.radians(a) + (0 if h == 0 else rng.random() * 1.2 - 0.6)
        out.append((cx, cy, blob(rng, r, pontas=7 + h % 4, alongar=along, giro=giro if h else 0), r))
    return out


def desenha_mascara(lista, escala=1.0, contorno=None):
    m = Image.new("L", (k(W), k(W)), 0)
    d = ImageDraw.Draw(m)
    for cx, cy, pts, _ in lista:
        poly = [(k(cx + x * escala), k(cy + y * escala)) for x, y in pts]
        if contorno:
            d.polygon(poly, outline=255, width=k(contorno))
        else:
            d.polygon(poly, fill=255)
    return np.asarray(m, np.float32) / 255


def imagem_agarras(lista):
    """Agarras em cinza (o tintColor dá a cor): luz de cima à esquerda, furo do parafuso."""
    m = desenha_mascara(lista)
    m = blur(m, 0.8)
    dentro = blur(m, k(4))
    luz = np.roll(np.roll(dentro, k(2), 0), k(2), 1)      # mais claro onde o lado de cima/esquerda está
    sombra = np.roll(np.roll(dentro, -k(2), 0), -k(2), 1)
    lum = 0.62 + 0.38 * np.clip(luz * 1.2 - (1 - sombra) * 0.5, 0, 1)
    grao = noise(5, 90, (k(W), k(W)))
    lum = np.clip(lum - 0.06 * grao, 0, 1)
    img = np.zeros((k(W), k(W), 4), np.uint8)
    img[..., 0] = img[..., 1] = img[..., 2] = (lum * 255).astype(np.uint8)
    img[..., 3] = (m * 255).astype(np.uint8)
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for cx, cy, _, r in lista:
        x, y = k(cx), k(cy)
        rw, rf = k(5.5 if r > 13 else 4.5), k(2.6)
        d.ellipse((x - rw, y - rw, x + rw, y + rw), fill=(175, 175, 175, 255))
        d.ellipse((x - rf, y - rf, x + rf, y + rf), fill=(28, 28, 28, 255))
    return im


# ---------------------------------------------------------------- parede

def parede(lista):
    n = k(W)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / S
    dist = np.hypot(xx - C, yy - C)
    base = np.array([30, 33, 38], np.float32)
    var = noise(1, 14, (n, n)) * 0.6 + noise(2, 60, (n, n)) * 0.4
    img = base[None, None, :] * (0.86 + 0.28 * var[..., None])
    # escurece o miolo, atrás dos ponteiros
    miolo = np.clip((dist - 70) / 90, 0, 1)
    img *= (0.62 + 0.38 * miolo)[..., None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    over = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    # emendas das placas (triângulos de compensado)
    linhas = [((0, 140), (450, 40)), ((0, 330), (450, 420)), ((150, 0), (95, 450)), ((310, 0), (360, 450))]
    for (x0, y0), (x1, y1) in linhas:
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=(12, 13, 16, 200), width=k(2))
        d.line((k(x0), k(y0) + k(2), k(x1), k(y1) + k(2)), fill=(58, 62, 70, 70), width=k(1))
    # furos dos parafusos (porcas-garra), em grade alternada
    passo = 30
    for j in range(-1, 17):
        for i in range(-1, 17):
            x = i * passo + (passo / 2 if j % 2 else 0)
            y = j * passo
            dd = math.hypot(x - C, y - C)
            if dd > 224:
                continue
            a = 70 if dd > 150 else 40
            d.ellipse((k(x - 4), k(y - 4), k(x + 4), k(y + 4)), fill=(56, 60, 68, a))
            d.ellipse((k(x - 2.4), k(y - 2.4), k(x + 2.4), k(y + 2.4)), fill=(8, 9, 11, a + 80))
    im = Image.alpha_composite(im, over)

    # pó de magnésio embaixo de algumas agarras e sombra das agarras na parede
    giz = np.zeros((n, n), np.float32)
    gd = Image.new("L", (n, n), 0)
    g = ImageDraw.Draw(gd)
    for idx, (cx, cy, _, r) in enumerate(lista):
        if idx % 2 == 0:
            g.ellipse((k(cx - r * 1.3), k(cy - r * 0.2), k(cx + r * 1.3), k(cy + r * 1.8)), fill=255)
    giz = blur(np.asarray(gd, np.float32) / 255, k(6)) * 0.10
    sombra = blur(np.roll(np.roll(desenha_mascara(lista), k(3), 0), k(2), 1), k(2.5)) * 0.75
    arr = np.asarray(im, np.float32)
    arr[..., :3] = arr[..., :3] * (1 - sombra[..., None]) + 235 * giz[..., None]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

    # trilho do arco de subida e bandeirinha do cume
    d = ImageDraw.Draw(im)
    box = (k(C - R_ARCO), k(C - R_ARCO), k(C + R_ARCO), k(C + R_ARCO))
    # Pillow: 0° = 3 horas, sentido horário. Nosso: 0° = 12 horas.
    d.arc(box, ARCO_INI - 90, ARCO_FIM - 90, fill=(46, 50, 57, 255), width=k(7))
    for a in range(ARCO_INI + 9, ARCO_FIM, 9):        # marquinhas a cada 10%
        x0, y0 = polar(R_ARCO - 6, a)
        x1, y1 = polar(R_ARCO - 10, a)
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=(70, 75, 84, 255), width=k(1.5))
    fx, fy = polar(R_ARCO - 16, ARCO_FIM + 4)
    d.line((k(fx), k(fy - 7), k(fx), k(fy + 7)), fill=(200, 200, 205, 255), width=k(1.6))
    d.polygon([(k(fx), k(fy - 7)), (k(fx + 10), k(fy - 3.5)), (k(fx), k(fy))], fill=(200, 200, 205, 255))
    return im


def parede_ambient(lista):
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 255))
    m = desenha_mascara(lista[1:], contorno=1.6)
    topo = desenha_mascara(lista[:1], contorno=2.0)
    arr = np.asarray(im, np.float32)
    arr[..., :3] = np.maximum(m * 105, topo * 150)[..., None]
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- ponteiros

def ponteiro(largura, ponta, cauda, cor=(244, 238, 226), contorno=(16, 18, 22)):
    """Ponteiro afilado. Devolve imagem, (largura, altura) e pivotY."""
    w, h = largura + 6, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    base = largura / 2
    topo = largura * 0.24
    pts = [(cx - topo, 3), (cx + topo, 3), (cx + base, ponta + cauda * 0.15), (cx + base * 0.7, h - 2),
           (cx - base * 0.7, h - 2), (cx - base, ponta + cauda * 0.15)]
    d.polygon([(k(x), k(y)) for x, y in pts], fill=cor + (255,), outline=contorno + (255,), width=k(2))
    # canaleta escura no meio, para separar das agarras
    d.line((k(cx), k(ponta * 0.18), k(cx), k(ponta * 0.72)), fill=(70, 66, 60, 255), width=k(max(2, largura * 0.14)))
    return im, (w, h), ponta / h


def segundos(ponta=184, cauda=40):
    """Segundos: fio fino com um mosquetão (argola oval) na cauda. Branco, recebe a cor."""
    w, h = 16, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    d.line((k(cx), k(2), k(cx), k(ponta + cauda - 18)), fill=(255, 255, 255, 255), width=k(2.6))
    d.ellipse((k(cx - 6), k(h - 22), k(cx + 6), k(h - 2)), outline=(255, 255, 255, 255), width=k(2.6))
    return im, (w, h), ponta / h


# ---------------------------------------------------------------- XML e módulo

def xml(maos):
    (hw, hh, hp), (mw, mh, mp), (sw, sh, sp) = maos
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]}"/>' for i, c in enumerate(CORES))
    passos = "clamp([STEP_PERCENT], 0, 100) * 0.9"
    fx = lambda w: int(round(C - w / 2))
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Escalada: analógico numa parede de escalada. Gerado por tools/escalada.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Parede (modo normal) -->
    <Group name="parede" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="parede"/>
      </PartImage>
      <!-- Agarras: as marcas das horas, na cor escolhida -->
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="agarras"/>
      </PartImage>
      <!-- Subida até a meta de passos: arco do lado esquerdo e o escalador na ponta -->
      <PartDraw x="0" y="0" width="450" height="450">
        <Arc centerX="225" centerY="225" width="{2 * R_ARCO}" height="{2 * R_ARCO}" startAngle="{ARCO_INI}" endAngle="{ARCO_INI}">
          <Transform target="endAngle" value="{ARCO_INI} + {passos}"/>
          <Stroke color="[CONFIGURATION.accent.0]" thickness="7" cap="ROUND"/>
        </Arc>
        <Arc centerX="225" centerY="225" width="{2 * R_ARCO}" height="{2 * R_ARCO}" startAngle="{ARCO_INI}" endAngle="{ARCO_INI + 0.5}">
          <Transform target="startAngle" value="{ARCO_INI} + {passos}"/>
          <Transform target="endAngle" value="{ARCO_INI} + 0.5 + {passos}"/>
          <Stroke color="#fff4eee2" thickness="11" cap="ROUND"/>
        </Arc>
      </PartDraw>
      <!-- Data às 3 horas -->
      <PartDraw x="286" y="208" width="80" height="34">
        <RoundRectangle x="0" y="0" width="80" height="34" cornerRadiusX="17" cornerRadiusY="17">
          <Fill color="#ff15171b"/>
          <Stroke color="#ff3a3f47" thickness="2"/>
        </RoundRectangle>
      </PartDraw>
      <PartText x="286" y="208" width="80" height="34">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="BOLD" color="#fff4eee2">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: só o contorno das agarras -->
    <Group name="parede_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="parede_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <AnalogClock x="0" y="0" width="450" height="450">
      <HourHand resource="hora" x="{fx(hw)}" y="{int(round(C - hh * hp))}" width="{hw}" height="{hh}" pivotX="0.5" pivotY="{hp:.6f}">
        <Variant mode="AMBIENT" target="alpha" value="170"/>
      </HourHand>
      <MinuteHand resource="minuto" x="{fx(mw)}" y="{int(round(C - mh * mp))}" width="{mw}" height="{mh}" pivotX="0.5" pivotY="{mp:.6f}">
        <Variant mode="AMBIENT" target="alpha" value="170"/>
      </MinuteHand>
      <SecondHand resource="segundo" x="{fx(sw)}" y="{int(round(C - sh * sp))}" width="{sw}" height="{sh}" pivotX="0.5" pivotY="{sp:.6f}" tintColor="[CONFIGURATION.accent.0]">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <Sweep frequency="15"/>
      </SecondHand>
    </AnalogClock>
    <!-- Eixo central: chapeleta do parafuso -->
    <PartDraw x="214" y="214" width="22" height="22">
      <Ellipse x="0" y="0" width="22" height="22">
        <Fill color="[CONFIGURATION.accent.0]"/>
      </Ellipse>
      <Ellipse x="7" y="7" width="8" height="8">
        <Fill color="#ff101114"/>
      </Ellipse>
    </PartDraw>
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
        "name": "Escalada",
        "style": "Analógico, parede de escalada",
        "description": ("Um relógio de ponteiros numa parede de escalada escura, com placas de madeira e furos de "
                        "parafuso. As marcas das horas são agarras de resina, com a maior no topo, e o ponteiro dos "
                        "segundos leva um mosquetão na ponta. Do lado esquerdo, um arco sobe da base até a bandeirinha "
                        "do cume conforme você chega na meta de passos. Tem a data às 3, um widget às 9, o atalho do "
                        "seu app favorito às 6 e 5 cores para as agarras."),
        "categories": ["Esportivas", "Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    lista = agarras()
    save(parede(lista), "parede")
    save(imagem_agarras(lista), "agarras")
    save(parede_ambient(lista), "parede_ambient")
    maos = []
    for nome, img in [("hora", ponteiro(22, 108, 22)), ("minuto", ponteiro(14, 158, 26)), ("segundo", segundos())]:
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
