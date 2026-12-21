#!/usr/bin/env python3
"""Gera a face Mármore: relógio de ponteiros minimalista sobre uma placa de mármore polido.

O fundo é uma placa de mármore na cor escolhida: a cor base (PartDraw), os veios
desenhados em branco e pintados com tintColor, e uma camada sem cor com nuvens claras e
escuras da pedra, um brilho de polimento e uma vinheta. Por cima, só doze bastões finos
de metal (duplo nas 12) e dois ponteiros finos de metal, com uma sombra suave em volta
para se destacarem dos veios. No centro, um botão de metal. Um widget redondo embaixo,
dentro de um anel fino de metal. A face fica parada, sem segundos.

No Always On, fundo preto, os bastões em cinza apagado e os ponteiros em cinza claro.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/marmore.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "marmore"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, pedra, veios, metal, texto)
    ("cor_branco", "Branco", "White", "Blanco", "#ffe8e6e1", "#ff6f7680", "#ff765a22", "#ff34373c"),
    ("cor_negro", "Negro", "Black", "Negro", "#ff17181b", "#ffd9d6cf", "#ffd8b25e", "#ffe6e1d6"),
    ("cor_verde", "Verde", "Green", "Verde", "#ff1d3a2f", "#ffc9d8cd", "#ffd8b25e", "#ffe6eee8"),
    ("cor_rosa", "Rosa", "Pink", "Rosa", "#ffe6cfc8", "#ff9a6a60", "#ff7a4634", "#ff4a3430"),
    ("cor_azul", "Azul", "Blue", "Azul", "#ff1c2940", "#ffb9c6d8", "#ffd3d8df", "#ffe3e8ef"),
]
NOME = ("Mármore", "Marble", "Mármol")
COR_CONFIG = ("Pedra e metal", "Stone and metal", "Piedra y metal")

R_FORA = 191         # ponta de fora dos bastões
R_DENTRO = 171       # ponta de dentro dos bastões
SLOT = (180, 284, 90)  # espaço de widget redondo (x, y, lado)

rng = np.random.default_rng(23)


def k(v):
    return int(round(v * S))


def polar(r, a, cx=C, cy=C):
    """Ponto a r pixels do centro, no ângulo a (graus, 0 = 12 horas, sentido horário)."""
    t = math.radians(a)
    return cx + r * math.sin(t), cy - r * math.cos(t)


def save(img, name, reduz=True):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    if reduz:
        img = img.resize((img.width // S, img.height // S), Image.LANCZOS)
    img.save(p)


def de_alfa(alfa, cor=(255, 255, 255)):
    """Imagem de uma cor só com a transparência dada (0..1)."""
    a = (np.clip(alfa, 0, 1) * 255).astype(np.uint8)
    rgb = np.empty(a.shape + (3,), np.uint8)
    rgb[...] = cor
    return Image.fromarray(np.dstack([rgb, a]), "RGBA")


def ruido(n, celula, semente):
    """Ruído suave 2D (0..1): grade aleatória ampliada com interpolação bicúbica."""
    g = np.random.default_rng(semente)
    m = max(2, n // celula + 2)
    v = (g.random((m, m)) * 255).astype(np.uint8)
    im = Image.fromarray(v).resize((m * celula, m * celula), Image.BICUBIC)
    return np.asarray(im, np.float32)[:n, :n] / 255


def fractal(n, celula, oitavas, semente):
    tot, peso, a = np.zeros((n, n), np.float32), 0.0, 1.0
    for o in range(oitavas):
        tot += a * ruido(n, max(2, celula >> o), semente + o)
        peso += a
        a *= 0.5
    return tot / peso


# ---------------------------------------------------------------- pedra

def veios():
    """Veios do mármore (branco + alfa): um veio largo e macio na diagonal, veios finos e rachas leves."""
    n = W
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    turb = fractal(n, 170, 5, 3) - 0.5
    turb2 = fractal(n, 80, 4, 13) - 0.5

    def faixa(s, nucleo, macio, pot):
        dura = np.clip(1 - s / nucleo, 0, 1)
        mole = np.clip(1 - s / macio, 0, 1) ** pot
        return dura, mole

    # veio principal: faixa diagonal larga, com núcleo fino e uma nuvem em volta
    d1 = (xx * 0.62 + yy * 0.78) / n
    s1 = np.abs(np.sin((d1 * 1.5 + turb * 1.5) * math.pi))
    dura1, mole1 = faixa(s1, 0.035, 0.30, 2.2)
    # veios finos em outro ângulo, que somem e voltam
    d2 = (xx * -0.35 + yy * 0.94) / n
    s2 = np.abs(np.sin((d2 * 3.6 + turb2 * 1.6 + turb * 1.2) * math.pi))
    dura2, mole2 = faixa(s2, 0.03, 0.12, 2.0)
    some2 = np.clip((fractal(n, 110, 3, 31) - 0.42) / 0.25, 0, 1)
    # rachas bem fracas
    d3 = (xx * 0.9 + yy * -0.42) / n
    s3 = np.abs(np.sin((d3 * 6.0 + turb2 * 2.6) * math.pi))
    dura3 = np.clip(1 - s3 / 0.02, 0, 1)
    some3 = np.clip((fractal(n, 70, 3, 41) - 0.5) / 0.2, 0, 1)
    duro = np.maximum.reduce([dura1 * 0.75, dura2 * 0.5 * some2, dura3 * 0.22 * some3])
    mole = np.maximum(mole1 * 0.30, mole2 * 0.16 * some2)
    duro = np.asarray(Image.fromarray((duro * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)),
                      np.float32) / 255
    mole = np.asarray(Image.fromarray((mole * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)),
                      np.float32) / 255
    a = 1 - (1 - duro) * (1 - mole)
    # veios bem fracos dentro do widget, para o número ficar limpo
    x, y, lado = SLOT
    dist = np.hypot(xx - (x + lado / 2), yy - (y + lado / 2))
    a = a * (0.2 + 0.8 * np.clip((dist - lado / 2 + 4) / 14, 0, 1))
    return de_alfa(a * 0.8)


def nuvens():
    """Camada sem cor: nuvens claras e escuras da pedra, brilho de polimento e vinheta."""
    n = W
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    f = fractal(n, 150, 4, 7) - 0.5
    claro = np.clip(f, 0, None) * 0.30
    escuro = np.clip(-f, 0, None) * 0.30
    # brilho de polimento: faixa larga e suave no alto à esquerda
    t = (xx * 0.7 - yy * 0.7) / n
    brilho = np.exp(-((xx + yy) / n - 0.62) ** 2 / 0.045) * 0.10 * (1 + 0 * t)
    r = np.hypot(xx - C + 0.5, yy - C + 0.5) / C
    vin = np.clip((r - 0.62) / 0.4, 0, 1) ** 1.8 * 0.32
    # grão fino da pedra
    grao = rng.normal(0, 1, (n, n)).astype(np.float32)
    a_claro = np.clip(claro + brilho + np.clip(grao, 0, None) * 0.008, 0, 1)
    a_escuro = np.clip(escuro + vin + np.clip(-grao, 0, None) * 0.008, 0, 1)
    # junta: branco por cima de preto (pré-composto num só RGBA)
    alfa = 1 - (1 - a_claro) * (1 - a_escuro)
    luz = np.where(alfa > 0, a_claro / np.maximum(alfa, 1e-4), 0)
    rgb = (np.clip(luz, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, rgb, rgb, (alfa * 255).astype(np.uint8)]), "RGBA")


# ---------------------------------------------------------------- marcas de metal

def bastoes(sombra=False, anel=False):
    """Doze bastões finos (duplo nas 12) ou, com anel=True, o anel fino em volta do widget."""
    im = Image.new("L", (k(W), k(W)), 0)
    d = ImageDraw.Draw(im)
    for h in range(12):
        a = h * 30
        larg = 4.2 if h % 3 == 0 else 2.8
        dentro = R_DENTRO - (4 if h % 3 == 0 else 0)
        offs = [-4.5, 4.5] if h == 0 else [0]
        for o in offs:
            ox, oy = math.cos(math.radians(a)) * o, math.sin(math.radians(a)) * o
            p0 = polar(dentro, a)
            p1 = polar(R_FORA, a)
            d.line([(k(p0[0] + ox), k(p0[1] + oy)), (k(p1[0] + ox), k(p1[1] + oy))], fill=255, width=k(larg))
    if anel:
        im = Image.new("L", (k(W), k(W)), 0)
        d = ImageDraw.Draw(im)
        x, y, lado = SLOT
        cx, cy = x + lado / 2, y + lado / 2
        r = lado / 2 + 3
        d.ellipse([k(cx - r), k(cy - r), k(cx + r), k(cy + r)], outline=255, width=k(1.6))
    if sombra:
        im = im.resize((W, W), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2.2))
        a = np.asarray(im, np.float32) / 255 * 0.55
        sh = de_alfa(a, (0, 0, 0))
        out = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        out.paste(sh, (1, 2))
        return out
    return Image.merge("RGBA", (im, im, im, im)).resize((W, W), Image.LANCZOS)


def brilho_bastoes():
    """Fio claro de um lado de cada bastão, para parecer metal polido (sem cor)."""
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for h in range(12):
        a = h * 30
        dentro = R_DENTRO - (4 if h % 3 == 0 else 0)
        offs = [-4.5, 4.5] if h == 0 else [0]
        larg = 4.2 if h % 3 == 0 else 2.8
        for o in offs:
            o2 = o - larg * 0.22
            ox, oy = math.cos(math.radians(a)) * o2, math.sin(math.radians(a)) * o2
            p0, p1 = polar(dentro + 1, a), polar(R_FORA - 1, a)
            d.line([(k(p0[0] + ox), k(p0[1] + oy)), (k(p1[0] + ox), k(p1[1] + oy))],
                   fill=(255, 255, 255, 110), width=k(larg * 0.35))
    return im.resize((W, W), Image.LANCZOS)


# ---------------------------------------------------------------- ponteiros

def ponteiro(comp, cauda, larg):
    """Bastão fino que afina um pouco até a ponta arredondada. Devolve máscara 3x e dimensões."""
    w = int(math.ceil(larg + 14))
    h = int(comp + cauda + 14)
    piv = 7 + comp
    im = Image.new("L", (k(w), k(h)), 0)
    d = ImageDraw.Draw(im)
    cx = w / 2
    topo, base = 7, piv + cauda
    pts = [(cx - larg / 2, base), (cx - larg * 0.36, topo + larg * 0.4),
           (cx + larg * 0.36, topo + larg * 0.4), (cx + larg / 2, base)]
    d.polygon([(k(px), k(py)) for px, py in pts], fill=255)
    rr = larg * 0.36
    d.ellipse([k(cx - rr), k(topo + larg * 0.4 - rr), k(cx + rr), k(topo + larg * 0.4 + rr)], fill=255)
    d.ellipse([k(cx - larg / 2), k(base - larg / 2), k(cx + larg / 2), k(base + larg / 2)], fill=255)
    return im, (w, h, piv / h)


def mao_corpo(mask):
    return Image.merge("RGBA", (mask, mask, mask, mask)).resize((mask.width // S, mask.height // S), Image.LANCZOS)


def mao_luz(mask):
    """Metal: metade esquerda clara e metade direita um pouco escura (aresta no meio)."""
    m = np.asarray(mask, np.float32) / 255
    w = m.shape[1]
    x = np.arange(w)[None, :]
    esq = x < w / 2
    rgb = np.where(esq, 255, 0).astype(np.uint8)
    a = np.where(esq, 0.30, 0.22) * m
    rgb = np.broadcast_to(rgb, m.shape)
    im = Image.fromarray(np.dstack([rgb, rgb, rgb, (a * 255).astype(np.uint8)]), "RGBA")
    return im.resize((w // S, m.shape[0] // S), Image.LANCZOS)


def mao_sombra(mask):
    small = mask.resize((mask.width // S, mask.height // S), Image.LANCZOS).filter(ImageFilter.MaxFilter(3))
    small = small.filter(ImageFilter.GaussianBlur(2.6))
    a = np.asarray(small, np.float32) / 255 * 0.6
    return de_alfa(a, (0, 0, 0))


def botao():
    lado = 18
    im = Image.new("RGBA", (k(lado), k(lado)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([k(1), k(1), k(lado - 1), k(lado - 1)], fill=(255, 255, 255, 255))
    return im


def botao_luz():
    lado = 18
    im = Image.new("RGBA", (k(lado), k(lado)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([k(1), k(1), k(lado - 1), k(lado - 1)], outline=(0, 0, 0, 70), width=k(1.2))
    d.ellipse([k(5), k(4), k(10), k(9)], fill=(255, 255, 255, 110))
    d.ellipse([k(7.5), k(7.5), k(10.5), k(10.5)], fill=(0, 0, 0, 90))
    return im


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, tint=None):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    t = f' tintColor="{tint}"' if tint else ""
    return (f'        <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{t}>\n        </{tag}>')


def relogio(dh, dm, hora, minuto, tint=None, alfa=None):
    a = f' alpha="{alfa}"' if alfa is not None else ""
    return (f'      <AnalogClock x="0" y="0" width="450" height="450"{a}>\n'
            f'{mao("HourHand", hora, dh, tint)}\n{mao("MinuteHand", minuto, dm, tint)}\n'
            '      </AnalogClock>')


def xml(dh, dm):
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]} {c[7]}"/>'
                       for i, c in enumerate(CORES))
    metal = "[CONFIGURATION.accent.2]"
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Mármore: analógico minimalista numa placa de mármore polido. Gerado por tools/marmore.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Pedra na cor escolhida, veios, nuvens e brilho; bastões de metal com sombra -->
    <Group name="pedra" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Rectangle x="0" y="0" width="450" height="450">
          <Fill color="[CONFIGURATION.accent.0]"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.1]">
        <Image resource="veios"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="nuvens"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="bastoes_sombra"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="anel_sombra"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="{metal}">
        <Image resource="bastoes"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="{metal}">
        <Image resource="anel"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="bastoes_luz"/>
      </PartImage>
    </Group>
    <!-- Always On: só os bastões, em cinza apagado -->
    <Group name="pedra_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450" tintColor="#ff6e6e6e">
        <Image resource="bastoes"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Ponteiros finos de metal: sombra suave, corpo na cor do metal, aresta de luz -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{relogio(dh, dm, "hora_sombra", "minuto_sombra")}
{relogio(dh, dm, "hora", "minuto", metal)}
{relogio(dh, dm, "hora_luz", "minuto_luz")}
      <PartImage x="216" y="216" width="18" height="18" tintColor="{metal}">
        <Image resource="botao"/>
      </PartImage>
      <PartImage x="216" y="216" width="18" height="18">
        <Image resource="botao_luz"/>
      </PartImage>
    </Group>
    <!-- Always On: ponteiros em cinza claro -->
    <Group name="ponteiros_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", dh, "#ffc8c8c8")}
{mao("MinuteHand", "minuto", dm, "#ffdcdcdc")}
      </AnalogClock>
      <PartImage x="216" y="216" width="18" height="18" tintColor="#ff8a8a8a">
        <Image resource="botao"/>
      </PartImage>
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
        p = RES / pasta / "strings.xml"
        texto = strings(i)
        if p.exists():  # mantém os nomes dos espaços de widget (espaco_*) já traduzidos
            extra = [l for l in p.read_text().splitlines() if 'name="espaco_' in l]
            if extra:
                texto = texto.replace("</resources>", "\n".join(extra) + "\n</resources>")
        p.write_text(texto)
    (RES / "xml").mkdir(parents=True, exist_ok=True)
    (RES / "xml/watch_face_info.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<WatchFaceInfo>\n  <Preview value="@drawable/preview" />\n'
        '  <Editable value="true" />\n</WatchFaceInfo>\n')
    meta = {
        "name": "Mármore",
        "style": "Analógico minimalista, mármore polido",
        "description": ("Um relógio de ponteiros sobre uma placa de mármore polido, com um veio largo na diagonal, "
                        "veios finos e nuvens suaves da pedra. Só doze bastões finos de metal marcam as horas "
                        "(duplo nas 12), e os dois ponteiros são bastões finos de metal com uma aresta de luz e uma "
                        "sombra leve em volta, para se destacarem dos veios. A face fica parada, sem segundos. "
                        "1 widget redondo embaixo, dentro de um anel de metal, e 5 pedras: branco com dourado "
                        "envelhecido, negro, verde e azul com dourado ou prata, e rosa com cobre. No Always On "
                        "ficam só os bastões em cinza apagado e os ponteiros em cinza claro."),
        "categories": ["Minimalistas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(veios(), "veios", reduz=False)
    save(nuvens(), "nuvens", reduz=False)
    save(bastoes(), "bastoes", reduz=False)
    save(bastoes(sombra=True), "bastoes_sombra", reduz=False)
    save(brilho_bastoes(), "bastoes_luz", reduz=False)
    save(bastoes(anel=True), "anel", reduz=False)
    save(bastoes(sombra=True, anel=True), "anel_sombra", reduz=False)
    save(botao(), "botao")
    save(botao_luz(), "botao_luz")
    hm, dh = ponteiro(104, 16, 8.0)
    mm, dm = ponteiro(158, 20, 5.2)
    for nome, m in (("hora", hm), ("minuto", mm)):
        save(mao_corpo(m), nome, reduz=False)
        save(mao_luz(m), nome + "_luz", reduz=False)
        save(mao_sombra(m), nome + "_sombra", reduz=False)
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(dh, dm)
    # mantém o espaço de widget já gerado por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
