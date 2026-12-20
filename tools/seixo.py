#!/usr/bin/env python3
"""Gera a face Seixo: relógio de ponteiros minimalista num jardim zen de areia.

A areia clara tem sulcos de ancinho em anéis em volta de um seixo escuro no centro,
que é o eixo dos ponteiros; mais longe, os sulcos viram linhas retas. As 12 marcas
das horas são seixos pequenos e lisos (o do topo é maior e leva a cor escolhida).
Ponteiros finos cor de carvão e um ponteiro de segundos fino na cor de destaque.
No Always On, fundo preto, contorno dos seixos e ponteiros só em traço claro.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/seixo.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "seixo"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 2            # desenha em 2x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cor)
    ("cor_musgo", "Musgo", "Moss", "Musgo", "#ff5d7a36"),
    ("cor_terracota", "Terracota", "Terracotta", "Terracota", "#ffb4532c"),
    ("cor_indigo", "Índigo", "Indigo", "Índigo", "#ff34508e"),
    ("cor_ameixa", "Ameixa", "Plum", "Ciruela", "#ff7a3a6a"),
]
NOME = ("Seixo", "Seixo", "Seixo")
COR_CONFIG = ("Cor de destaque", "Accent color", "Color de acento")

R_SEIXO = 184        # distância dos seixos das horas ao centro
R_ANEIS = 92         # até onde vão os anéis em volta do seixo central
TINTA = (42, 39, 36)  # cor de carvão dos ponteiros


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


# ---------------------------------------------------------------- seixos

def contorno(rng, r, alongar, giro, pontas=8, irregular=0.08):
    """Contorno liso de seixo: elipse levemente irregular."""
    raios = 1 + irregular * (rng.random(pontas) - 0.5) * 2
    pts = []
    n = pontas * 8
    for i in range(n):
        t = i / n * pontas
        j = int(t) % pontas
        f = (1 - math.cos((t - int(t)) * math.pi)) / 2
        rr = r * (raios[j] * (1 - f) + raios[(j + 1) % pontas] * f)
        a = i / n * 2 * math.pi
        x, y = rr * math.cos(a) * alongar, rr * math.sin(a)
        pts.append((x * math.cos(giro) - y * math.sin(giro), x * math.sin(giro) + y * math.cos(giro)))
    return pts


def seixos():
    """Lista de seixos das horas: (cx, cy, contorno, raio). O primeiro é o do topo."""
    rng = np.random.default_rng(23)
    out = []
    for h in range(12):
        r = 11 if h == 0 else (7.5 if h % 3 == 0 else 6)
        cx, cy = polar(R_SEIXO, h * 30)
        giro = math.radians(h * 30 + 90) + rng.random() * 0.6 - 0.3
        out.append((cx, cy, contorno(rng, r, 1.35 if h == 0 else 1.2, giro), r))
    return out


def mascara(lista, dx=0.0, dy=0.0, linha=None):
    m = Image.new("L", (k(W), k(W)), 0)
    d = ImageDraw.Draw(m)
    for cx, cy, pts, _ in lista:
        poly = [(k(cx + x + dx), k(cy + y + dy)) for x, y in pts]
        if linha:
            d.polygon(poly, outline=255, width=k(linha))
        else:
            d.polygon(poly, fill=255)
    return np.asarray(m, np.float32) / 255


def sombreado(lista, base):
    """Seixos com luz de cima à esquerda. base: tom (0-255) do meio da pedra."""
    m = mascara(lista)
    dentro = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(k(3))),
                        np.float32) / 255
    luz = np.roll(np.roll(dentro, k(2), 0), k(2), 1)
    lum = base * (0.72 + 0.5 * np.clip(luz - (1 - dentro) * 0.6, 0, 1))
    img = np.zeros((k(W), k(W), 4), np.uint8)
    img[..., 0] = img[..., 1] = img[..., 2] = np.clip(lum, 0, 255).astype(np.uint8)
    img[..., 3] = (np.clip(m, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


# ---------------------------------------------------------------- areia

def areia(lista):
    n = k(W)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / S
    dist = np.hypot(xx - C, yy - C)
    passo = 8.0
    # anéis em volta do centro; fora deles, linhas retas que contornam o círculo
    aneis = np.cos(dist / passo * 2 * math.pi)
    retas = np.cos((yy - C) / passo * 2 * math.pi)
    t = np.clip((dist - R_ANEIS) / 10, 0, 1)
    sulco = aneis * (1 - t) + retas * t
    sulco[dist < 22] = 0
    base = np.array([222, 211, 189], np.float32)
    grao = np.random.default_rng(3).random((n, n)).astype(np.float32)
    var = noise(4, 12, (n, n))
    lum = 1 + 0.035 * sulco + 0.035 * (grao - 0.5) + 0.03 * (var - 0.5)
    # mais escuro perto da borda, como uma vinheta suave
    lum *= 1 - 0.10 * np.clip((dist - 170) / 55, 0, 1)
    img = np.clip(base[None, None, :] * lum[..., None], 0, 255).astype(np.uint8)
    im = Image.fromarray(img, "RGB").convert("RGBA")
    # sombra dos seixos das horas (exceto o do topo, que vem tingido em outra camada)
    sombra = mascara(lista, 1.5, 2)
    sombra = np.asarray(Image.fromarray((sombra * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(k(2))),
                        np.float32) / 255 * 0.35
    arr = np.asarray(im, np.float32)
    arr[..., :3] *= (1 - sombra[..., None])
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    im = Image.alpha_composite(im, sombreado(lista[1:], 96))
    return im


def ambient(lista):
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 255))
    arr = np.asarray(im, np.float32)
    m = mascara(lista[1:], linha=1.4)
    topo = mascara(lista[:1], linha=1.8)
    arr[..., :3] = np.maximum(m * 110, topo * 165)[..., None]
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- ponteiros

def ponteiro(largura, ponta, cauda, cor=TINTA, vazado=False):
    """Ponteiro afilado de ponta arredondada. Devolve imagem, (largura, altura) e pivotY."""
    w, h = largura + 4, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    base, topo = largura / 2, largura * 0.22
    pts = [(cx - topo, 2 + topo), (cx + topo, 2 + topo), (cx + base, ponta), (cx + base * 0.6, h - 2),
           (cx - base * 0.6, h - 2), (cx - base, ponta)]
    poly = [(k(x), k(y)) for x, y in pts]
    if vazado:
        d.polygon(poly, outline=cor + (255,), width=k(1.8))
    else:
        d.polygon(poly, fill=cor + (255,))
        d.ellipse((k(cx - topo), k(2), k(cx + topo), k(2 + 2 * topo)), fill=cor + (255,))
    return im, (w, h), ponta / h


def segundos(ponta=176, cauda=34):
    """Segundos: fio fino com um seixinho na cauda. Branco, recebe a cor pelo tintColor."""
    w, h = 14, ponta + cauda
    im = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    d.line((k(cx), k(2), k(cx), k(h - 10)), fill=(255, 255, 255, 255), width=k(2))
    d.ellipse((k(cx - 5), k(h - 15), k(cx + 5), k(h - 3)), fill=(255, 255, 255, 255))
    return im, (w, h), ponta / h


def seixo_central(r=15, cor=(58, 54, 50), luz=(110, 104, 96)):
    """Seixo do eixo central, com reflexo em cima à esquerda."""
    w = 2 * r + 4
    im = Image.new("RGBA", (k(w), k(w)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = w / 2
    d.ellipse((k(c - r), k(c - r * 0.88), k(c + r), k(c + r * 0.88)), fill=cor + (255,))
    d.ellipse((k(c - r * 0.55), k(c - r * 0.62), k(c - r * 0.05), k(c - r * 0.28)), fill=luz + (255,))
    return im.filter(ImageFilter.GaussianBlur(0.6)), w


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, extra="", variante=""):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    return (f'      <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n{variante}      </{tag}>')


def xml(maos, cw):
    hora, minuto, seg, hora_a, minuto_a = maos
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]}"/>' for i, c in enumerate(CORES))
    tx, ty = polar(R_SEIXO, 0)
    sx = int(round(C - cw / 2))
    sweep = '        <Sweep frequency="15"/>\n'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Seixo: analógico minimalista num jardim zen de areia. Gerado por tools/seixo.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Areia com sulcos e os seixos das horas (modo normal) -->
    <Group name="jardim" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="areia"/>
      </PartImage>
      <!-- Seixo das 12, na cor escolhida -->
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="seixo_topo"/>
      </PartImage>
    </Group>
    <!-- Always On: só o contorno dos seixos -->
    <Group name="jardim_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Ponteiros de carvão (modo normal) -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", hora)}
{mao("MinuteHand", "minuto", minuto)}
{mao("SecondHand", "segundo", seg, ' tintColor="[CONFIGURATION.accent.0]"', sweep)}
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
        "name": "Seixo",
        "style": "Analógico minimalista, jardim zen",
        "description": ("Um relógio de ponteiros num jardim zen de areia clara: os sulcos do ancinho fazem anéis "
                        "em volta de um seixo escuro no centro, que segura os ponteiros, e mais longe viram linhas "
                        "retas. As horas são 12 seixos pequenos, com o maior no topo. Ponteiros finos cor de carvão, "
                        "segundos em fio fino e 1 widget embaixo. São 4 cores de destaque (musgo, terracota, índigo e "
                        "ameixa), e no Always On ficam só o contorno dos seixos e os ponteiros em traço claro."),
        "categories": ["Minimalistas", "Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    lista = seixos()
    save(areia(lista), "areia")
    save(sombreado(lista[:1], 235), "seixo_topo")
    save(ambient(lista), "ambient")
    centro, cw = seixo_central()
    save(centro, "centro")
    maos = []
    clara = (189, 181, 168)
    for nome, img in [("hora", ponteiro(15, 98, 20)), ("minuto", ponteiro(8, 156, 24)), ("segundo", segundos()),
                      ("hora_ambient", ponteiro(15, 98, 20, clara, True)),
                      ("minuto_ambient", ponteiro(8, 156, 24, clara, True))]:
        im, (w, h), p = img
        save(im, nome)
        maos.append((w, h, p))
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(maos, cw)
    # mantém o espaço de widget já gerado por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
