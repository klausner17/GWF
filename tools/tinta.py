#!/usr/bin/env python3
"""Gera a face Tinta: relógio de ponteiros minimalista em pincelada de tinta.

Uma folha de papel de fibra (cor escolhida) com um único círculo feito de uma só
pincelada, aberto no alto à direita, onde fica um pequeno carimbo vermelho, como a
assinatura de quem pintou. As horas são doze toques de pincel, um pouco maiores nas
12, 3, 6 e 9. Os ponteiros também são pinceladas: começam com o pincel apertado,
afinam até a ponta e terminam com o traço seco, com fiapos. No centro, um pingo
vermelho. A face não se mexe (nada de segundos), para ficar calma como o papel.

No Always On, fundo preto, o círculo em cinza apagado e os ponteiros em cinza claro.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/tinta.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "tinta"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, papel, tinta, carimbo)
    ("cor_arroz", "Arroz", "Rice", "Arroz", "#fff0e8d6", "#ff1c1a19", "#ffc4372c"),
    ("cor_cha", "Chá", "Tea", "Té", "#ffdfcba8", "#ff2b1e15", "#ffad3622"),
    ("cor_nevoa", "Névoa", "Mist", "Niebla", "#ffd6dad6", "#ff1d2427", "#ffbd3a3a"),
    ("cor_indigo", "Índigo", "Indigo", "Índigo", "#ffebe7dd", "#ff1e2d58", "#ffc4372c"),
    ("cor_noite", "Noite", "Night", "Noche", "#ff1a1b1f", "#ffebe5d8", "#ffd4503f"),
]
NOME = ("Tinta", "Ink", "Tinta")
COR_CONFIG = ("Papel e tinta", "Paper and ink", "Papel y tinta")

R_ENSO = 178         # raio do círculo de pincel
INICIO = 50          # ângulo onde o pincel encosta (graus, 0 = 12 h, sentido horário)
VOLTA = 328          # quanto o pincel anda; a abertura fica entre 18° e 50°
ANG_CARIMBO = 34     # carimbo no meio da abertura
R_MARCA = 156        # raio dos toques das horas

rng = np.random.default_rng(17)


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


def ruido1d(n, suave, semente):
    """Ruído suave em 1D, valores perto de 0..1."""
    g = np.random.default_rng(semente)
    v = g.random(n // suave + 3)
    x = np.arange(n) / suave
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return v[i] * (1 - f) + v[i + 1] * f


def de_alfa(alfa):
    """Imagem branca com a transparência dada (0..1), para pintar com tintColor."""
    a = (np.clip(alfa, 0, 1) * 255).astype(np.uint8)
    rgb = np.full(a.shape + (3,), 255, np.uint8)
    return Image.fromarray(np.dstack([rgb, a]), "RGBA")


# ---------------------------------------------------------------- papel

def papel():
    """Fibras do papel (escuras e claras, bem leves) e um vinco escuro na borda. Sem cor."""
    im = Image.new("RGBA", (W * 2, W * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(1400):
        x, y = rng.random(2) * W * 2
        ang = rng.random() * math.pi
        comp = 6 + rng.random() * 26
        pts = []
        for j in range(5):
            t = j / 4 * comp
            ang += (rng.random() - 0.5) * 0.5
            pts.append((x + math.cos(ang) * t, y + math.sin(ang) * t))
        if rng.random() < 0.6:
            cor = (60, 45, 30, int(10 + rng.random() * 16))
        else:
            cor = (255, 255, 250, int(14 + rng.random() * 20))
        d.line(pts, fill=cor, width=1)
    im = im.resize((W, W), Image.LANCZOS)
    # grão fino
    g = rng.normal(0, 1, (W, W))
    grao = np.zeros((W, W, 4), np.uint8)
    grao[..., :3] = np.where(g[..., None] > 0, 255, 40)
    grao[..., 3] = np.clip(np.abs(g) * 6, 0, 16).astype(np.uint8)
    im = Image.alpha_composite(Image.fromarray(grao, "RGBA"), im)
    # vinheta suave
    yy, xx = np.mgrid[0:W, 0:W]
    r = np.hypot(xx - C + 0.5, yy - C + 0.5) / C
    v = np.clip((r - 0.62) / 0.4, 0, 1) ** 1.6 * 70
    vin = np.zeros((W, W, 4), np.uint8)
    vin[..., 3] = v.astype(np.uint8)
    return Image.alpha_composite(im, Image.fromarray(vin, "RGBA"))


# ---------------------------------------------------------------- círculo de pincel

def enso(seco=True):
    n = k(W)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    xx = (xx + 0.5) / S - C
    yy = (yy + 0.5) / S - C
    rho = np.hypot(xx, yy)
    phi = (np.degrees(np.arctan2(xx, -yy)) + 360) % 360
    t = ((phi - INICIO) % 360) / VOLTA          # 0 no começo, 1 no fim
    dentro_volta = t <= 1.0
    tt = np.clip(t, 0, 1)
    # raio com leve oscilação da mão e o traço subindo um pouco no fim
    rr = R_ENSO + 2.2 * np.sin(tt * 7.1) + 1.4 * np.sin(tt * 17.3 + 1) + 3 * tt ** 3
    # largura: aperta no começo, fica larga, afina no fim
    larg = np.where(tt < 0.06, 20 - 1 * np.sin(tt / 0.06 * math.pi / 2),
                    19 - 7 * tt - 9 * np.clip((tt - 0.72) / 0.28, 0, 1) ** 1.4)
    larg = larg * (1 + 0.06 * np.sin(tt * 40))
    off = (rho - rr) / (larg / 2)                 # -1..1 de dentro para fora do traço
    # borda irregular do papel absorvendo a tinta
    borda = 1 + 0.07 * (ruido1d(4000, 40, 5)[(tt * 3999).astype(int)] - 0.5)
    alfa = np.clip((borda - np.abs(off)) * larg / 2 * S / 2.2, 0, 1)
    alfa = alfa * dentro_volta
    # gota arredondada onde o pincel encosta
    x0, y0 = polar(R_ENSO + 1.2, INICIO + 3, 0, 0)
    dist0 = np.hypot(xx - x0, yy - y0)
    alfa = np.maximum(alfa, np.clip((10.4 - dist0) * S / 2.2, 0, 1))
    if seco:
        # pincel seco: fiapos ao longo do traço, cada vez mais abertos no fim
        fiapos = ruido1d(2400, 7, 9)
        idx = np.clip(((off + 1.2) / 2.4 * 2399).astype(int), 0, 2399)
        f = fiapos[idx]
        sec = np.clip((tt - 0.55) / 0.45, 0, 1)
        corte = f < sec * 0.85
        alfa = np.where(corte, alfa * 0.08, alfa)
        # densidade da tinta: um pouco mais rala no meio do traço
        dens = 0.9 + 0.1 * ruido1d(4000, 80, 11)[(tt * 3999).astype(int)]
        alfa = alfa * np.where(np.abs(off) < 0.7, dens, 1.0)
    return de_alfa(alfa)


def marcas():
    """Doze toques de pincel; nas 12, 3, 6 e 9, um traço curto para dentro."""
    im = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for h in range(12):
        a = h * 30
        if h % 3 == 0:
            # traço curto e reto, mais grosso por fora, com a ponta de dentro arredondada
            ca = math.cos(math.radians(a))
            sa = math.sin(math.radians(a))
            pts = []
            for j in range(13):
                u = j / 12
                r = R_MARCA + 7 - u * 17
                w = 4.4 - 1.6 * u
                pts.append((r, w))
            lado1 = [polar(r, a) for r, w in pts]
            poli = [(k(x + ca * w), k(y + sa * w)) for (x, y), (r, w) in zip(lado1, pts)]
            poli += [(k(x - ca * w), k(y - sa * w)) for (x, y), (r, w) in reversed(list(zip(lado1, pts)))]
            d.polygon(poli, fill=(255, 255, 255, 255))
            for (x, y), (r, w) in ((lado1[0], pts[0]), (lado1[-1], pts[-1])):
                d.ellipse([k(x - w), k(y - w), k(x + w), k(y + w)], fill=(255, 255, 255, 255))
        else:
            x, y = polar(R_MARCA, a)
            w = 3.6 + rng.random() * 0.5
            d.ellipse([k(x - w), k(y - w * 0.85), k(x + w), k(y + w * 0.85)], fill=(255, 255, 255, 255))
    return im


# ---------------------------------------------------------------- carimbo

def carimbo():
    """Carimbo quadrado com bordas gastas e um desenho abstrato (sol sobre uma linha)."""
    lado = 28
    n = k(lado)
    m = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, n - 1, n - 1], radius=k(3), fill=255)
    # desenho em negativo
    c = n / 2
    d.ellipse([c - k(4.6), k(5.6), c + k(4.6), k(14.8)], fill=0)
    d.ellipse([c - k(2.4), k(7.8), c + k(2.4), k(12.6)], fill=255)
    d.rectangle([k(6), k(17.6), n - k(6), k(19.8)], fill=0)
    d.rectangle([k(9.5), k(21.6), n - k(9.5), k(23.2)], fill=0)
    d.rounded_rectangle([k(2), k(2), n - 1 - k(2), n - 1 - k(2)], radius=k(2), outline=0, width=k(1.1))
    a = np.asarray(m, np.float32) / 255
    # tinta falhada do carimbo
    g = np.random.default_rng(23).random(a.shape)
    g = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5)), np.float32) / 255
    a = a * np.where(g < 0.43, 0.35, 1.0) * 0.93
    im = de_alfa(a).resize((lado, lado), Image.LANCZOS)
    return im.rotate(-ANG_CARIMBO * 0.2, resample=Image.BICUBIC, expand=False), lado


# ---------------------------------------------------------------- ponteiros

def pincel(comp, cauda, larg, seco=True, semente=1):
    """Ponteiro em pincelada: aperto arredondado no centro, afina até a ponta, fiapos no fim.

    Devolve a imagem (branca) e (largura, altura, pivotY)."""
    w = int(math.ceil(larg + 8))
    h = int(comp + cauda + 6)
    n_w, n_h = k(w), k(h)
    yy, xx = np.mgrid[0:n_h, 0:n_w].astype(np.float32)
    x = (xx + 0.5) / S - w / 2
    y = (yy + 0.5) / S
    piv = 3 + comp                       # y do centro do relógio dentro da imagem
    u = (piv - y) / comp                 # 0 no centro, 1 na ponta, negativo na cauda
    # perfil: cauda curta e redonda, barriga logo depois do centro, ponta fina
    meia = np.where(u < 0, larg / 2 * 0.82 * np.sqrt(np.clip(1 - (u * comp / cauda) ** 2, 0, 1)),
                    larg / 2 * (0.82 + 0.3 * np.sin(np.clip(u, 0, 1) * math.pi * 0.9) ** 0.7)
                    * (1 - np.clip(u, 0, 1)) ** 0.62)
    curva = 0.9 * np.sin(np.clip(u, 0, 1) * math.pi) * (larg / 14)   # leve curva da mão
    ru = ruido1d(3000, 9, semente)[np.clip(((u + 0.3) / 1.3 * 2999).astype(int), 0, 2999)]
    meia = meia * (0.96 + 0.08 * ru)
    off = (x - curva) / np.maximum(meia, 1e-3)
    alfa = np.clip((1 - np.abs(off)) * meia * S / 1.6, 0, 1) * (u <= 1)
    if seco:
        fiapos = ruido1d(1200, 5, semente + 50)
        idx = np.clip(((off + 1.2) / 2.4 * 1199).astype(int), 0, 1199)
        sec = np.clip((u - 0.62) / 0.38, 0, 1)
        alfa = np.where(fiapos[idx] < sec * 0.8, alfa * 0.1, alfa)
    im = de_alfa(alfa)
    return im, (w, h, piv / h)


def pingo():
    lado = 16
    im = Image.new("RGBA", (k(lado), k(lado)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([k(2), k(2.3), k(lado - 2), k(lado - 1.8)], fill=(255, 255, 255, 255))
    return im


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, tint):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    return (f'        <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}" tintColor="{tint}">\n        </{tag}>')


def xml(dh, dm, lado_carimbo):
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>'
                       for i, c in enumerate(CORES))
    cx, cy = polar(R_ENSO, ANG_CARIMBO)
    xc, yc = int(round(cx - lado_carimbo / 2)), int(round(cy - lado_carimbo / 2))
    tinta = "[CONFIGURATION.accent.1]"
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Tinta: analógico minimalista em pincelada de tinta. Gerado por tools/tinta.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Papel na cor escolhida, fibras, círculo de pincel, toques das horas e carimbo -->
    <Group name="papel" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Rectangle x="0" y="0" width="450" height="450">
          <Fill color="[CONFIGURATION.accent.0]"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="fibras"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="{tinta}">
        <Image resource="enso"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="{tinta}">
        <Image resource="marcas"/>
      </PartImage>
      <PartImage x="{xc}" y="{yc}" width="{lado_carimbo}" height="{lado_carimbo}" tintColor="[CONFIGURATION.accent.2]">
        <Image resource="carimbo"/>
      </PartImage>
    </Group>
    <!-- Always On: só o círculo e os toques das horas, em cinza apagado -->
    <Group name="papel_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450" tintColor="#ff5e5e5e">
        <Image resource="enso_ambient"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="#ff7a7a7a">
        <Image resource="marcas"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Ponteiros de pincel e o pingo vermelho no centro -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", dh, tinta)}
{mao("MinuteHand", "minuto", dm, tinta)}
      </AnalogClock>
      <PartImage x="217" y="217" width="16" height="16" tintColor="[CONFIGURATION.accent.2]">
        <Image resource="pingo"/>
      </PartImage>
    </Group>
    <!-- Always On: ponteiros em cinza claro, sem fiapos -->
    <Group name="ponteiros_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_ambient", dh, "#ffc8c8c8")}
{mao("MinuteHand", "minuto_ambient", dm, "#ffdcdcdc")}
      </AnalogClock>
      <PartImage x="217" y="217" width="16" height="16" tintColor="#ff8a8a8a">
        <Image resource="pingo"/>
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
        (RES / pasta / "strings.xml").write_text(strings(i))
    (RES / "xml").mkdir(parents=True, exist_ok=True)
    (RES / "xml/watch_face_info.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<WatchFaceInfo>\n  <Preview value="@drawable/preview" />\n'
        '  <Editable value="true" />\n</WatchFaceInfo>\n')
    meta = {
        "name": "Tinta",
        "style": "Analógico minimalista, pincelada de tinta",
        "description": ("Um relógio de ponteiros pintado com pincel numa folha de papel de fibra: um único círculo "
                        "feito de uma só pincelada, que começa grosso e termina seco e com fiapos, aberto no alto à "
                        "direita, onde fica um carimbinho vermelho como assinatura. As horas são doze toques de "
                        "pincel, e os ponteiros também são pinceladas que afinam até a ponta, saindo de um pingo "
                        "vermelho. A face fica parada, sem segundos, calma como o papel. 1 widget redondo embaixo e "
                        "5 combinações de papel e tinta (arroz, chá, névoa, índigo e noite). No Always On ficam só "
                        "o círculo em cinza apagado e os ponteiros em cinza claro."),
        "categories": ["Minimalistas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(papel(), "fibras", reduz=False)
    save(enso(), "enso")
    save(enso(seco=False), "enso_ambient")
    save(marcas(), "marcas")
    im, lado = carimbo()
    save(im, "carimbo", reduz=False)
    save(pingo(), "pingo")
    hb, dh = pincel(98, 7, 17, semente=3)
    mb, dm = pincel(146, 5, 10, semente=7)
    save(hb, "hora")
    save(mb, "minuto")
    save(pincel(98, 7, 17, seco=False, semente=3)[0], "hora_ambient")
    save(pincel(146, 5, 10, seco=False, semente=7)[0], "minuto_ambient")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(dh, dm, lado)
    # mantém o espaço de widget já gerado por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
