#!/usr/bin/env python3
"""Gera a face Couro: relógio clássico de ponteiros num mostrador de couro costurado.

O mostrador é de couro granulado (tingido pela cor escolhida), com um anel em relevo
e uma costura em volta, na cor da linha. As horas são bastões de latão (duplo nas 12),
os ponteiros são "dauphine" de latão com duas faces de luz, e uma janelinha de latão
às 3 horas mostra o dia do mês. Segundos num fio fino da cor da linha.
No Always On, fundo preto, marcas apagadas e ponteiros só em traço claro.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/couro.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "couro"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 2            # desenha em 2x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cor do couro, cor da linha)
    ("cor_havana", "Havana", "Havana", "Habano", "#ff8a5230", "#ffeadcc0"),
    ("cor_preto", "Preto e laranja", "Black and orange", "Negro y naranja", "#ff3a3634", "#ffe8893a"),
    ("cor_verde", "Verde inglês", "British green", "Verde inglés", "#ff35584a", "#ffe8dcc0"),
    ("cor_marinho", "Marinho", "Navy", "Marino", "#ff304670", "#ffe8dcc0"),
    ("cor_bordo", "Bordô", "Burgundy", "Burdeos", "#ff74303c", "#ffead9bf"),
]
NOME = ("Couro", "Leather", "Cuero")
COR_CONFIG = ("Couro e linha", "Leather and thread", "Cuero y hilo")

R_RELEVO = 204      # borda do anel em relevo (pode ser cortada pela tela redonda)
R_COSTURA = 192     # raio da costura
R_MARCA = (150, 174)  # bastões das horas: de/até
LATAO = ((248, 226, 168), (214, 176, 98), (150, 110, 52))  # luz, meio, sombra


def k(v):
    return int(round(v * S))


def polar(r, a, cx=C, cy=C):
    """Ponto a r pixels do centro, no ângulo a (graus, 0 = 12 horas, sentido horário)."""
    t = math.radians(a)
    return cx + r * math.sin(t), cy - r * math.cos(t)


def noise(seed, cells, size):
    rng = np.random.default_rng(seed)
    a = (rng.random((cells, cells)) * 255).astype(np.uint8)
    return np.asarray(Image.fromarray(a, "L").resize(size, Image.BICUBIC), np.float32) / 255


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def blur(a, r):
    return np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), "L")
                      .filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


# ---------------------------------------------------------------- couro

def couro():
    """Textura de couro granulado em tons claros de cinza: recebe a cor pelo tintColor."""
    n = k(W)
    # grão: células pequenas com relevo (luz de cima à esquerda)
    g = noise(11, 150, (n, n)) * 0.6 + noise(12, 70, (n, n)) * 0.4
    gy, gx = np.gradient(g)
    relevo = -(gx + gy) * 60
    vinco = noise(13, 9, (n, n))
    lum = 0.86 + 0.07 * np.clip(relevo, -1, 1) + 0.06 * (vinco - 0.5) + 0.04 * (g - 0.5)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / S
    dist = np.hypot(xx - C, yy - C)
    # fora do anel em relevo o couro é um pouco mais escuro
    lum *= 1 - 0.12 * np.clip((dist - R_RELEVO) / 3, 0, 1)
    v = np.clip(lum * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(np.stack([v, v, v], -1), "RGB").convert("RGBA")


def pontos_costura():
    """Pontos da costura: cada um é um traço curto e inclinado (como linha de sela)."""
    n = 96
    out = []
    for i in range(n):
        a = i / n * 360
        a0, a1 = a - 1.4, a + 1.4
        p0 = polar(R_COSTURA - 1.6, a0)
        p1 = polar(R_COSTURA + 1.6, a1)
        out.append((p0, p1))
    return out


def relevo():
    """Sombras e luzes por cima do couro (sem cor): anel em relevo, furos da costura,
    vinheta e a sombra da janela da data."""
    n = k(W)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / S
    dist = np.hypot(xx - C, yy - C)
    ang = np.arctan2(yy - C, xx - C)
    escuro = np.zeros((n, n), np.float32)
    claro = np.zeros((n, n), np.float32)
    # sulco na borda do anel em relevo, com luz em cima à esquerda e sombra embaixo à direita
    lado = np.cos(ang - math.radians(-135))  # 1 = canto de cima à esquerda
    borda = np.exp(-((dist - R_RELEVO) / 2.2) ** 2)
    escuro += borda * 0.55
    claro += np.exp(-((dist - (R_RELEVO - 3.5)) / 1.8) ** 2) * np.clip(lado, 0, 1) * 0.35
    escuro += np.exp(-((dist - (R_RELEVO - 3.5)) / 1.8) ** 2) * np.clip(-lado, 0, 1) * 0.3
    # vinheta suave no centro, para os ponteiros saltarem
    escuro += 0.18 * np.clip((dist - 120) / 90, 0, 1)
    # furos e sombra dos pontos da costura
    m = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(m)
    for (x0, y0), (x1, y1) in pontos_costura():
        d.line((k(x0 + 0.8), k(y0 + 1.2), k(x1 + 0.8), k(y1 + 1.2)), fill=255, width=k(2.6))
        for x, y in ((x0, y0), (x1, y1)):
            d.ellipse((k(x - 1.3), k(y - 1.3), k(x + 1.3), k(y + 1.3)), fill=255)
    escuro += blur(np.asarray(m, np.float32) / 255, k(0.8)) * 0.55
    # sombra da janela da data
    jx, jy, jw, jh = JANELA
    s = Image.new("L", (n, n), 0)
    ImageDraw.Draw(s).rounded_rectangle((k(jx + 1), k(jy + 2), k(jx + jw + 1), k(jy + jh + 2)), radius=k(5), fill=255)
    escuro += blur(np.asarray(s, np.float32) / 255, k(2)) * 0.5
    img = np.zeros((n, n, 4), np.uint8)
    a_esc = np.clip(escuro, 0, 0.85)
    a_cla = np.clip(claro, 0, 0.6)
    # combina: preto onde escurece, branco onde clareia
    alpha = np.clip(a_esc + a_cla, 0, 0.9)
    branco = np.where(alpha > 0, a_cla / np.maximum(alpha, 1e-6), 0)
    img[..., 0] = img[..., 1] = img[..., 2] = (branco * 255).astype(np.uint8)
    img[..., 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


def costura():
    """A linha da costura, em branco: recebe a cor da linha pelo tintColor."""
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for (x0, y0), (x1, y1) in pontos_costura():
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=(255, 255, 255, 255), width=k(2.4))
        # leve sombra dentro da linha, para parecer torcida
        d.line((k(x0 + 0.5), k(y0 + 0.5), k(x1 + 0.5), k(y1 + 0.5)), fill=(205, 205, 205, 255), width=k(0.8))
    return im


# ---------------------------------------------------------------- latão

JANELA = (300, 210, 50, 30)  # janela da data às 3 horas: x, y, largura, altura


def bastoes():
    """Polígonos dos bastões das horas: lista de (metade clara, metade escura)."""
    out = []
    r0, r1 = R_MARCA
    for h in range(12):
        a = h * 30
        if h == 3:  # às 3 fica a janela da data
            continue
        larg = 3.4 if h % 3 else 4.2
        desloc = [-5.2, 5.2] if h == 0 else [0]
        for dl in desloc:
            t = math.radians(a)
            px, py = math.cos(t), math.sin(t)  # perpendicular ao raio
            def p(r, lado):
                x, y = polar(r, a)
                return x + px * (dl + lado), y + py * (dl + lado)
            meio = [p(r0, 0), p(r1, 0)]
            esq = [p(r0, -larg), p(r1, -larg), meio[1], meio[0]]
            dir_ = [meio[0], meio[1], p(r1, larg), p(r0, larg)]
            out.append((esq, dir_))
    return out


def marcas():
    """Bastões de latão com sombra, a moldura da janela da data e o fundo claro dela."""
    n = k(W)
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    som = Image.new("L", (n, n), 0)
    ds = ImageDraw.Draw(som)
    for esq, dir_ in bastoes():
        ds.polygon([(k(x + 1.2), k(y + 1.8)) for x, y in esq + dir_], fill=255)
    jx, jy, jw, jh = JANELA
    sombra = np.asarray(som.filter(ImageFilter.GaussianBlur(k(1.4))), np.float32) * 0.6
    arr = np.zeros((n, n, 4), np.uint8)
    arr[..., 3] = sombra.astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    d = ImageDraw.Draw(im)
    luz, meio, esc = LATAO
    for esq, dir_ in bastoes():
        d.polygon([(k(x), k(y)) for x, y in esq], fill=luz + (255,))
        d.polygon([(k(x), k(y)) for x, y in dir_], fill=esc + (255,))
    # janela da data: moldura de latão e papel claro dentro
    d.rounded_rectangle((k(jx), k(jy), k(jx + jw), k(jy + jh)), radius=k(5), fill=meio + (255,))
    d.rounded_rectangle((k(jx), k(jy), k(jx + jw), k(jy + jh / 2)), radius=k(5), fill=luz + (255,))
    d.rectangle((k(jx), k(jy + jh / 2 - 3), k(jx + jw), k(jy + jh / 2)), fill=meio + (255,))
    d.rounded_rectangle((k(jx + 3), k(jy + 3), k(jx + jw - 3), k(jy + jh - 3)), radius=k(3), fill=(246, 238, 220, 255))
    d.line((k(jx + 4), k(jy + 4), k(jx + jw - 4), k(jy + 4)), fill=(205, 195, 175, 255), width=k(1.2))
    return im


def ambient():
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    for esq, dir_ in bastoes():
        d.polygon([(k(x), k(y)) for x, y in esq + dir_], fill=(120, 112, 100, 255))
    return im


# ---------------------------------------------------------------- ponteiros

def dauphine(largura, ponta, cauda, vazado=False):
    """Ponteiro dauphine de latão: losango alongado com uma face clara e outra escura."""
    w, h = largura + 6, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    topo, larga, base = (cx, 2), ponta, h - 3
    esq = [topo, (cx - largura / 2, larga), (cx - largura * 0.22, base), (cx, base)]
    dir_ = [topo, (cx, base), (cx + largura * 0.22, base), (cx + largura / 2, larga)]
    contorno = [topo, (cx + largura / 2, larga), (cx + largura * 0.22, base),
                (cx - largura * 0.22, base), (cx - largura / 2, larga)]
    luz, meio, esc = LATAO
    if vazado:
        d.polygon([(k(x), k(y)) for x, y in contorno], outline=(190, 182, 168, 255), width=k(1.8))
    else:
        d.polygon([(k(x), k(y)) for x, y in contorno], fill=(60, 40, 18, 255))  # filete escuro em volta
        enc = 0.9
        def dentro(pts):
            return [(k(cx + (x - cx) * enc), k(larga + (y - larga) * (enc if y < larga else 0.96))) for x, y in pts]
        d.polygon(dentro(esq), fill=luz + (255,))
        d.polygon(dentro(dir_), fill=esc + (255,))
    return im, (w, h), ponta / h


def segundos(ponta=178, cauda=36):
    """Segundos: fio fino com contrapeso redondo. Branco, recebe a cor da linha."""
    w, h = 14, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    d.line((k(cx), k(2), k(cx), k(h - 10)), fill=(255, 255, 255, 255), width=k(1.8))
    d.ellipse((k(cx - 5), k(h - 15), k(cx + 5), k(h - 4)), fill=(255, 255, 255, 255))
    return im, (w, h), ponta / h


def centro(r=8):
    w = 2 * r + 4
    im = Image.new("RGBA", (k(w), k(w)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = w / 2
    luz, meio, esc = LATAO
    d.ellipse((k(c - r), k(c - r), k(c + r), k(c + r)), fill=(60, 40, 18, 255))
    d.ellipse((k(c - r + 1.2), k(c - r + 1.2), k(c + r - 1.2), k(c + r - 1.2)), fill=meio + (255,))
    d.ellipse((k(c - r * 0.55), k(c - r * 0.6), k(c), k(c - r * 0.1)), fill=luz + (255,))
    d.ellipse((k(c - 2), k(c - 2), k(c + 2), k(c + 2)), fill=esc + (255,))
    return im, w


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, extra="", variante=""):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    return (f'      <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n{variante}      </{tag}>')


def xml(maos, cw):
    hora, minuto, seg, hora_a, minuto_a = maos
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    sx = int(round(C - cw / 2))
    jx, jy, jw, jh = JANELA
    sweep = '        <Sweep frequency="15"/>\n'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Couro: relógio clássico de ponteiros num mostrador de couro costurado. Gerado por tools/couro.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Couro tingido, relevo, costura e latão (modo normal) -->
    <Group name="mostrador" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="couro"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="relevo"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.1]">
        <Image resource="costura"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="marcas"/>
      </PartImage>
      <!-- Dia do mês na janela das 3 horas -->
      <PartText x="{jx}" y="{jy + 1}" width="{jw}" height="{jh}">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="BOLD" color="#ff2a2018">
            <Template>%s<Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: só os bastões das horas, apagados -->
    <Group name="mostrador_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Ponteiros de latão (modo normal) -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", hora)}
{mao("MinuteHand", "minuto", minuto)}
{mao("SecondHand", "segundo", seg, ' tintColor="[CONFIGURATION.accent.1]"', sweep)}
      </AnalogClock>
      <PartImage x="{sx}" y="{sx}" width="{cw}" height="{cw}">
        <Image resource="centro"/>
      </PartImage>
    </Group>
    <!-- Always On: ponteiros vazados, em traço claro -->
    <Group name="ponteiros_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_ambient", hora_a)}
{mao("MinuteHand", "minuto_ambient", minuto_a)}
      </AnalogClock>
      <PartDraw x="217" y="217" width="16" height="16">
        <Ellipse x="2" y="2" width="12" height="12">
          <Stroke color="#ffbeb6a8" thickness="2"/>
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
        "name": "Couro",
        "style": "Analógico clássico, couro costurado",
        "description": ("Um relógio de ponteiros clássico num mostrador de couro granulado, com um anel em relevo "
                        "e uma costura de sela em volta. As horas são bastões de latão (duplo nas 12), os ponteiros "
                        "são de latão em forma de losango com uma face clara e outra escura, e uma janelinha às 3 "
                        "mostra o dia do mês. Segundos num fio da cor da linha, um widget às 9 e um atalho de app "
                        "às 6. São 5 combinações de couro e linha (havana, preto e laranja, verde inglês, marinho e "
                        "bordô), e no Always On ficam só as marcas apagadas e os ponteiros em traço claro."),
        "categories": ["Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(couro(), "couro")
    save(relevo(), "relevo")
    save(costura(), "costura")
    save(marcas(), "marcas")
    save(ambient(), "ambient")
    cimg, cw = centro()
    save(cimg, "centro")
    maos = []
    for nome, img in [("hora", dauphine(18, 100, 18)), ("minuto", dauphine(12, 160, 20)), ("segundo", segundos()),
                      ("hora_ambient", dauphine(18, 100, 18, True)),
                      ("minuto_ambient", dauphine(12, 160, 20, True))]:
        im, (w, h), p = img
        save(im, nome)
        maos.append((w, h, p))
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(maos, cw)
    # mantém os espaços de widget já gerados por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
