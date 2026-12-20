#!/usr/bin/env python3
"""Gera a face Leque: relógio digital clássico em estilo art déco.

Fundo de laca preta com riscas finas. No alto, um leque de raios (como os vitrais e
portas dos anos 20), embaixo dele a data, e a hora em algarismos altos e finos de
metal com um fio gravado no meio do traço, entre duas linhas duplas com pontas em
degrau. Embaixo, dois quadros com cantos chanfrados para os widgets e o atalho do
app favorito.

Tudo o que é metal (leque, molduras, algarismos) é desenhado em branco/cinza e
colorido pelo tintColor com o metal escolhido. Os algarismos são uma fonte em bitmap
desenhada aqui com linhas e arcos. No Always On, fundo preto e só a hora em contorno
fino, na cor apagada.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/leque.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "leque"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 4            # desenha em 4x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, metal, tom apagado para o Always On)
    ("cor_ouro", "Ouro", "Gold", "Oro", "#ffe2bc66", "#ff8a7340"),
    ("cor_champanhe", "Champanhe", "Champagne", "Champán", "#fff0dfb4", "#ff8c826a"),
    ("cor_prata", "Prata", "Silver", "Plata", "#ffd6dae2", "#ff7e8188"),
    ("cor_rose", "Ouro rosé", "Rose gold", "Oro rosa", "#ffeeb09a", "#ff8c665a"),
    ("cor_jade", "Jade", "Jade", "Jade", "#ff8fd8b8", "#ff527e6b"),
]
NOME = ("Leque", "Fan", "Abanico")
COR_CONFIG = ("Metal", "Metal", "Metal")

# Algarismos
DW, DH = 44, 92          # caixa do desenho do algarismo
TRACO = 8.5                # espessura do traço
PASSO = 60               # largura de cada caractere da fonte
CH = 104                 # altura do caractere
DOIS = 24                # espaço dos dois pontos
LARG = 4 * PASSO + DOIS
X0 = int((W - LARG) // 2)
Y0 = 168
XH, XM = X0, X0 + 2 * PASSO + DOIS

# Leque e data
LEQUE_C, LEQUE_R = (C, 120), 76
Y_DATA, H_DATA = 128, 26
# Linhas da moldura da hora
Y_LINHA = (Y0 - 6, Y0 + CH + 6)
# Quadros atrás dos widgets (mesmas posições de SLOTS["leque"] em complicacoes.py)
QUADROS = [(106, 292, 108, 70), (236, 292, 108, 70)]


def k(v):
    return int(round(v * S))


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


# ---------------------------------------------------------------- algarismos

def arco(cx, cy, rx, ry, a0, a1, n=48):
    """Pontos de um arco de elipse; ângulos em graus, 0 = direita, 90 = em cima."""
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy - ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def tracos(ch):
    """Cada algarismo é uma lista de linhas (listas de pontos) numa caixa DW x DH."""
    w, h = DW, DH
    if ch == "0":
        return [arco(w / 2, w / 2, w / 2, w / 2, 0, 180) + [(0, h - w / 2)] + arco(w / 2, h - w / 2, w / 2, w / 2, 180, 360) + [(w, w / 2)]]
    if ch == "1":
        return [[(w * 0.28, h * 0.16), (w * 0.62, 0), (w * 0.62, h)]]
    if ch == "2":
        return [arco(w / 2, w / 2, w / 2, w / 2, 165, -35) + [(0, h), (w, h)]]
    if ch == "3":
        return [arco(w / 2, 20, w / 2 - 3, 20, 155, -90),
                arco(w / 2, 40 + (h - 40) / 2, w / 2, (h - 40) / 2, 90, -155)]
    if ch == "4":
        return [[(w * 0.72, h), (w * 0.72, 0), (0, h * 0.68), (w, h * 0.68)]]
    if ch == "5":
        r = (h - 38) / 2
        return [[(w - 2, 0), (3, 0), (1, 44)] + arco(w / 2, 38 + r, w / 2, r, 152, -150)]
    if ch == "6":
        r = (h - 40) / 2
        return [arco(w / 2, 40 + r, w / 2, r, 0, 372, 60),
                [(0, 40 + r), (0, w / 2)] + arco(w / 2, w / 2, w / 2, w / 2, 180, 25)]
    if ch == "9":
        return [[(w - x, h - y) for x, y in l] for l in tracos("6")]
    if ch == "7":
        return [[(0, 0), (w, 0), (w * 0.3, h)], [(w * 0.3, h * 0.5), (w * 0.82, h * 0.5)]]
    if ch == "8":
        return [arco(w / 2, 21, w / 2 - 4, 21, 0, 372, 60),
                arco(w / 2, 42 + (h - 42) / 2, w / 2, (h - 42) / 2, 0, 372, 60)]
    raise ValueError(ch)


def mascara_digito(ch, espessura):
    m = Image.new("L", (k(PASSO), k(CH)), 0)
    d = ImageDraw.Draw(m)
    ox, oy = (PASSO - DW) / 2, (CH - DH) / 2
    for linha in tracos(ch):
        pts = [(k(x + ox), k(y + oy)) for x, y in linha]
        d.line(pts, fill=255, width=k(espessura), joint="curve")
        for p in (pts[0], pts[-1]):
            r = k(espessura) / 2
            d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=255)
    # fecha furinhos que o Pillow deixa nas juntas das linhas
    return m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))


def digitos():
    """Duas fontes: 'deco' (traço cheio com fio gravado no meio, brilho de metal) e
    'contorno' (só o contorno fino, para o Always On)."""
    y = np.linspace(0, 1, k(CH), dtype=np.float32)[:, None]
    luz = 0.86 + 0.14 * np.abs(np.cos(y * math.pi * 1.6))      # faixas de luz de metal polido
    for ch in "0123456789":
        cheio = mascara_digito(ch, TRACO)
        fio = mascara_digito(ch, 1.2)
        a = np.asarray(cheio, np.float32) / 255
        f = np.asarray(fio, np.float32) / 255
        cinza = np.clip(255 * luz * (1 - 0.55 * f), 0, 255).astype(np.uint8)
        img = Image.merge("RGBA", [Image.fromarray(cinza)] * 3 + [Image.fromarray((a * 255).astype(np.uint8))])
        save(img, f"d_{ch}")
        # contorno: traço cheio menos o miolo
        miolo = cheio.filter(ImageFilter.MinFilter(2 * k(1.6) + 1))
        borda = ImageChops.subtract(cheio, miolo)
        branco = Image.new("L", borda.size, 255)
        save(Image.merge("RGBA", [branco] * 3 + [borda]), f"c_{ch}")


# ---------------------------------------------------------------- fundo e ornamentos

def fundo():
    """Laca preta com riscas verticais bem fracas e um leve brilho no centro (cores fixas)."""
    n = W
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.hypot(xx - C, yy - C) / C
    base = 15 - 7 * np.clip(r, 0, 1) ** 2
    riscas = ((xx.astype(int) % 9) == 0) * 3.0
    rgb = np.stack([base + riscas, base + riscas + 0.5, base + riscas + 3], -1)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").save(RES / "drawable-nodpi/fundo.png")


def degrau(d, x0, x1, y, lado, cor, w):
    """Ponta em degrau art déco na linha dupla."""
    s = 1 if lado == "esq" else -1
    x = x0 if lado == "esq" else x1
    d.line([(k(x), k(y - 9)), (k(x), k(y + 9))], fill=cor, width=k(w))
    d.line([(k(x + s * 6), k(y - 6)), (k(x + s * 6), k(y + 6))], fill=cor, width=k(w))
    # losango na ponta
    lx = x - s * 8
    d.polygon([(k(lx), k(y - 5)), (k(lx + 5), k(y)), (k(lx), k(y + 5)), (k(lx - 5), k(y))], fill=cor)


def ornamentos():
    """Leque, linhas da moldura, quadros dos widgets e anel da borda, em tons de cinza
    (o tintColor dá a cor do metal). Mais apagados que os algarismos."""
    img = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    forte, medio, fraco = (235, 235, 235, 255), (175, 175, 175, 255), (110, 110, 110, 255)
    cx, cy = LEQUE_C
    R = LEQUE_R
    # raios do leque (entre o miolo e a borda), alternando comprido/curto
    for i, a in enumerate(range(15, 166, 10)):
        r1 = R if i % 2 == 0 else R - 16
        p0 = (cx + 20 * math.cos(math.radians(a)), cy - 20 * math.sin(math.radians(a)))
        p1 = (cx + r1 * math.cos(math.radians(a)), cy - r1 * math.sin(math.radians(a)))
        d.line([(k(p0[0]), k(p0[1])), (k(p1[0]), k(p1[1]))], fill=medio, width=k(1.6))
    # arcos do leque
    for r, cor, w in ((R + 6, forte, 2.2), (R + 11, fraco, 1.2), (44, fraco, 1.2)):
        d.arc((k(cx - r), k(cy - r), k(cx + r), k(cy + r)), 190, 350, fill=cor, width=k(w))
    # miolo: meio sol cheio
    d.pieslice((k(cx - 14), k(cy - 14), k(cx + 14), k(cy + 14)), 180, 360, fill=forte)
    # base do leque: linha fina com losangos
    d.line([(k(cx - R - 14), k(cy)), (k(cx - 22), k(cy))], fill=fraco, width=k(1.2))
    d.line([(k(cx + 22), k(cy)), (k(cx + R + 14), k(cy))], fill=fraco, width=k(1.2))
    # linhas duplas da moldura da hora
    x0, x1 = 58, W - 58
    for i, y in enumerate(Y_LINHA):
        d.line([(k(x0 + 14), k(y - 2.5)), (k(x1 - 14), k(y - 2.5))], fill=forte, width=k(1.6))
        d.line([(k(x0 + 14), k(y + 2.5)), (k(x1 - 14), k(y + 2.5))], fill=fraco, width=k(1.2))
        degrau(d, x0 + 14, x1 - 14, y, "esq", forte, 1.6)
        degrau(d, x0 + 14, x1 - 14, y, "dir", forte, 1.6)
    # dois pontos: losangos entre horas e minutos
    lx = XH + 2 * PASSO + DOIS / 2
    for ly in (Y0 + CH * 0.36, Y0 + CH * 0.64):
        d.polygon([(k(lx), k(ly - 7)), (k(lx + 5), k(ly)), (k(lx), k(ly + 7)), (k(lx - 5), k(ly))], fill=forte)
    # quadros dos widgets: cantos chanfrados
    for x, y, w, h in QUADROS:
        c = 10
        pts = [(x + c, y), (x + w - c, y), (x + w, y + c), (x + w, y + h - c), (x + w - c, y + h),
               (x + c, y + h), (x, y + h - c), (x, y + c), (x + c, y)]
        d.line([(k(px), k(py)) for px, py in pts], fill=fraco, width=k(1.4), joint="curve")
    # anel fino na borda com 4 losangos (decoração, pode ser cortada)
    for r, cor, w in ((212, fraco, 1.4), (206, (70, 70, 70, 255), 1)):
        d.ellipse((k(C - r), k(C - r), k(C + r), k(C + r)), outline=cor, width=k(w))
    for a in (0, 90, 180, 270):
        px, py = C + 209 * math.cos(math.radians(a)), C - 209 * math.sin(math.radians(a))
        d.polygon([(k(px), k(py - 6)), (k(px + 6), k(py)), (k(px), k(py + 6)), (k(px - 6), k(py))], fill=medio)
    return img


# ---------------------------------------------------------------- XML e módulo

def xml():
    cores = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>' for i, c in enumerate(CORES))
    fonte = lambda p: "\n".join(f'      <Character name="{ch}" resource="{p}_{ch}" width="{PASSO}" height="{CH}"/>' for ch in "0123456789")
    tempo = []
    for fam, tint, amb in (("deco", "[CONFIGURATION.accent.0]", False), ("contorno", "[CONFIGURATION.accent.1]", True)):
        var = ('alpha="0">\n        <Variant mode="AMBIENT" target="alpha" value="255"/>' if amb
               else '>\n        <Variant mode="AMBIENT" target="alpha" value="0"/>')
        for fmt, x, hf in (("hh", XH, ' hourFormat="SYNC_TO_DEVICE"'), ("mm", XM, "")):
            tempo.append(f'''      <TimeText format="{fmt}"{hf} align="START" x="{x}" y="{Y0}" width="{2 * PASSO}" height="{CH}" tintColor="{tint}" {var}
        <BitmapFont family="{fam}" size="{CH}"/>
      </TimeText>''')
    tempo = "\n".join(tempo)
    lx = int(XH + 2 * PASSO + DOIS / 2)
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Leque: digital clássico art déco. Gerado por tools/leque.py (não edite à mão, exceto entre os marcadores de complicações). -->
<WatchFace width="{W}" height="{W}">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{cores}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="deco">
{fonte("d")}
    </BitmapFont>
    <BitmapFont name="contorno">
{fonte("c")}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <Group name="salao" x="0" y="0" width="{W}" height="{W}">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="{W}" height="{W}">
        <Image resource="fundo"/>
      </PartImage>
      <PartImage x="0" y="0" width="{W}" height="{W}" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="ornamentos"/>
      </PartImage>
      <!-- Data embaixo do leque -->
      <PartText x="100" y="{Y_DATA}" width="250" height="{H_DATA}">
        <Text align="CENTER" ellipsis="TRUE">
          <Font family="SYNC_TO_DEVICE" size="20" weight="MEDIUM" color="#ffe8e0cc">
            <Template>%s  ·  %s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/><Parameter expression="[MONTH_S]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: dois pontos apagados -->
    <PartDraw x="{lx - 3}" y="{Y0 + 34}" width="6" height="36" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <RoundRectangle x="0" y="0" width="6" height="6" cornerRadiusX="3" cornerRadiusY="3">
        <Fill color="[CONFIGURATION.accent.1]"/>
      </RoundRectangle>
      <RoundRectangle x="0" y="30" width="6" height="6" cornerRadiusX="3" cornerRadiusY="3">
        <Fill color="[CONFIGURATION.accent.1]"/>
      </RoundRectangle>
    </PartDraw>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <DigitalClock x="0" y="0" width="{W}" height="{W}">
{tempo}
    </DigitalClock>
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
        "name": "Leque",
        "style": "Digital clássico, art déco",
        "description": ("Um relógio digital no estilo art déco dos anos 20: fundo de laca preta com riscas finas, "
                        "um leque de raios no alto, a data logo abaixo e a hora em algarismos altos e finos de metal, "
                        "com um fio gravado no meio do traço, entre duas linhas duplas com pontas em degrau. Embaixo, "
                        "dois quadros chanfrados com widgets e o atalho do seu app favorito. São 5 metais (ouro, "
                        "champanhe, prata, ouro rosé e jade), e no Always On fica só a hora em contorno fino."),
        "categories": ["Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    (RES / "drawable-nodpi").mkdir(parents=True, exist_ok=True)
    fundo()
    save(ornamentos(), "ornamentos")
    digitos()
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml()
    # mantém os espaços de widget já gerados por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
