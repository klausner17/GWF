#!/usr/bin/env python3
"""Gera a face Vitrola: relógio de ponteiros divertido em cima de um disco de vinil.

Visto de cima: um prato prateado com pontinhos de estroboscópio na borda, um disco preto
com sulcos finos e faixas entre as músicas, e o selo do meio na cor escolhida, com a data.
O braço da agulha entra pelo canto de cima, à direita, e a agulha fica na beira do disco.
A cada 20 s saem duas notinhas musicais da agulha, sobem e somem. Ao inclinar o braço, o
brilho do vinil gira um pouco (Gyro), como luz de verdade num disco. O disco não gira.
No Always On: fundo preto, as marcas das horas em cinza, o contorno do selo e os ponteiros
em traço fino.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/vitrola.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "vitrola"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, selo/segundos/notas)
    ("cor_tomate", "Tomate", "Tomato", "Tomate", "#ffef5a44"),
    ("cor_mostarda", "Mostarda", "Mustard", "Mostaza", "#fff2b33d"),
    ("cor_menta", "Menta", "Mint", "Menta", "#ff4fc9b0"),
    ("cor_lavanda", "Lavanda", "Lavender", "Lavanda", "#ffb497f0"),
    ("cor_rosa", "Rosa", "Pink", "Rosa", "#fff57fa8"),
]
NOME = ("Vitrola", "Turntable", "Tocadiscos")
COR_CONFIG = ("Cor do selo", "Label color", "Color de la etiqueta")

R_PRATO = 210        # borda do prato
R_DISCO = 197        # borda do disco
R_SELO = 66          # selo do meio
CREME = (243, 235, 220)
AGULHA = (160, 45)   # raio e ângulo da ponta da agulha
CICLO, ATRASO = 20, 6  # notinhas a cada 20 s; +6 s para aparecerem aos 34 s da prévia animada


def k(v):
    return int(round(v * S))


def polar(r, a, cx=C, cy=C):
    """Ponto a r pixels do centro, no ângulo a (graus, 0 = 12 horas, sentido horário)."""
    t = math.radians(a)
    return cx + r * math.sin(t), cy - r * math.cos(t)


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name, reduz=True):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    if reduz:
        img = img.resize((img.width // S, img.height // S), Image.LANCZOS)
    img.save(p)


def circulo(d, cx, cy, r, **kw):
    d.ellipse([k(cx - r), k(cy - r), k(cx + r), k(cy + r)], **kw)


def grade():
    y, x = np.mgrid[0:W, 0:W].astype(np.float32)
    dx, dy = x + 0.5 - C, y + 0.5 - C
    return np.hypot(dx, dy), np.arctan2(dx, -dy)


# ---------------------------------------------------------------- fundo e disco

def base():
    """Madeira escura nos cantos, prato prateado com estroboscópio e o disco de vinil."""
    rng = np.random.default_rng(3)
    r, th = grade()
    y = np.mgrid[0:W, 0:W][0].astype(np.float32)
    # madeira: veios horizontais ondulados
    veio = np.sin(y * 0.21 + 3 * np.sin(np.mgrid[0:W, 0:W][1] * 0.013) + rng.normal(0, 0.15, (W, W))) * 0.5 + 0.5
    madeira = np.stack([58 + 22 * veio, 34 + 13 * veio, 22 + 8 * veio], -1)
    img = madeira.copy()
    # prato: alumínio escovado (anel entre o disco e a borda)
    escovado = 150 + 40 * np.cos(2 * th) ** 2 + rng.normal(0, 6, (W, W))
    prato = np.stack([escovado, escovado, escovado * 1.02], -1)
    m = (r <= R_PRATO)[..., None]
    img = np.where(m, prato, img)
    # sombra do prato na madeira
    sombra = np.clip((r - R_PRATO) / 10, 0, 1)[..., None]
    img = np.where(r[..., None] > R_PRATO, img * (0.55 + 0.45 * sombra), img)
    # vinil: preto com sulcos finos (ruído por raio) e faixas lisas entre as músicas
    perfil = rng.normal(0, 1, 2000)
    perfil = np.convolve(perfil, np.ones(3) / 3, "same")
    sulco = perfil[np.clip((r * 3).astype(int), 0, 1999)]
    faixa = np.zeros_like(r)
    for rf in (96, 121, 144, 166):
        faixa += np.clip(1 - np.abs(r - rf) / 1.6, 0, 1)
    v = 19 + 4 * sulco
    v = v * (1 - 0.55 * np.clip(faixa, 0, 1))
    borda_lisa = (r > 188)  # entrada da agulha: lisa e um pouco mais clara
    v = np.where(borda_lisa, 24 + 2 * sulco, v)
    vinil = np.stack([v, v, v * 1.08], -1)
    md = (r <= R_DISCO)[..., None]
    img = np.where(md, vinil, img)
    # sombra fina do disco sobre o prato
    sd = np.clip((r - R_DISCO) / 4, 0, 1)[..., None]
    img = np.where((r > R_DISCO)[..., None] & (r <= R_PRATO)[..., None], img * (0.5 + 0.5 * sd), img)
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    # pontinhos do estroboscópio no prato
    d = ImageDraw.Draw(out)
    for i in range(90):
        x, yy = polar(204, i * 4)
        d.ellipse([x - 1.3, yy - 1.3, x + 1.3, yy + 1.3], fill=(70, 72, 78))
    return out


def brilho():
    """Brilho do vinil (sem cor): duas cunhas de luz opostas, quebradas pelos sulcos.
    Gira um pouco com o Gyro."""
    r, th = grade()
    rng = np.random.default_rng(5)
    perfil = rng.normal(0, 1, 2000)
    sulco = perfil[np.clip((r * 3).astype(int), 0, 1999)]
    cunha = np.cos(th - math.radians(-35)) ** 2
    cunha = cunha ** 14
    a = cunha * (0.75 + 0.25 * sulco) * 70
    a *= np.clip((r - R_SELO - 4) / 8, 0, 1) * np.clip((R_DISCO - 1 - r) / 3, 0, 1)
    a2 = (np.cos(th - math.radians(-35)) ** 2) ** 3 * 12 * (r > R_SELO + 4) * (r < R_DISCO - 1)
    a = np.clip(a + a2, 0, 255).astype(np.uint8)
    rgb = np.full((W, W, 3), 255, np.uint8)
    return Image.fromarray(np.dstack([rgb, a]), "RGBA")


def marcas(cor=CREME, menor=(120, 116, 110), ambient=False):
    """Marcas das horas na entrada lisa do disco; pontinhos nos minutos."""
    im, d = tela()
    for i in range(60):
        a = i * 6
        if i % 5 == 0:
            larg = 6 if i % 15 == 0 else 4
            r0, r1 = (172, 186) if i % 15 == 0 else (175, 186)
            if ambient:
                larg -= 1
            p0, p1 = polar(r0, a), polar(r1, a)
            d.line([(k(p0[0]), k(p0[1])), (k(p1[0]), k(p1[1]))], fill=cor, width=k(larg))
            for p in (p0, p1):
                circulo(d, p[0], p[1], larg / 2, fill=cor)
        elif not ambient:
            x, y = polar(181, a)
            circulo(d, x, y, 1.3, fill=menor)
    return im


def selo_base():
    im, d = tela()
    circulo(d, C, C, R_SELO, fill=(255, 255, 255, 255))
    return im


def selo_detalhe():
    """Por cima do selo colorido: anéis impressos, sombra suave e o pino de metal."""
    r, th = grade()
    a = np.zeros((W, W), np.float32)
    rgb = np.zeros((W, W, 3), np.float32)
    dentro = r <= R_SELO
    # sombra leve pro lado de baixo e luz em cima
    luz = np.cos(th) * 0.5 + 0.5
    a += dentro * (1 - luz) * 40
    # anéis impressos (escuros)
    for rr, w in ((59, 0.9), (55, 0.5), (27, 0.7)):
        a += np.clip(1 - np.abs(r - rr) / w, 0, 1) * 150 * dentro
    # borda escura do selo
    a += np.clip(1 - np.abs(r - R_SELO) / 1.2, 0, 1) * 120
    out = np.dstack([rgb, np.clip(a, 0, 255)]).astype(np.uint8)
    im = Image.fromarray(out, "RGBA")
    d = ImageDraw.Draw(im)
    # traço impresso em cima: três linhas curtinhas, como o texto de um selo
    for rr, meio in ((45, 38), (39, 24)):
        d.arc([C - rr, C - rr, C + rr, C + rr], -90 - meio, -90 + meio, fill=(0, 0, 0, 105), width=2)
    return im


def selo_ambient():
    im, d = tela()
    circulo(d, C, C, R_SELO, outline=(255, 255, 255, 255), width=k(1.6))
    return im


# ---------------------------------------------------------------- braço da agulha

def braco():
    """Braço da agulha que entra pelo canto de cima, à direita. Desenho em 450 × 450."""
    im, d = tela()
    sx, sy = polar(*AGULHA)
    ang = math.radians(-50)       # direção do braço, saindo da agulha para fora da tela
    ux, uy = math.cos(ang), math.sin(ang)
    vx, vy = -uy, ux
    sombra, ds = tela()

    def tubo(dr, cor, larg, off=(0, 0)):
        ox, oy = off
        x0, y0 = sx + ux * 30 + ox, sy + uy * 30 + oy
        x1, y1 = sx + ux * 140 + ox, sy + uy * 140 + oy
        dr.line([(k(x0), k(y0)), (k(x1), k(y1))], fill=cor, width=k(larg))

    def cabeca(dr, cor, off=(0, 0), enc=0):
        ox, oy = off
        pts = []
        for a_, b_ in ((-2, -9), (34, -9 + enc), (34, 9 - enc), (-2, 9)):
            pts.append((k(sx + ux * a_ + vx * b_ + ox), k(sy + uy * a_ + vy * b_ + oy)))
        dr.polygon(pts, fill=cor)

    # sombra no disco
    tubo(ds, (0, 0, 0, 150), 7, (6, 8))
    cabeca(ds, (0, 0, 0, 150), (6, 8))
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(3)))
    im.alpha_composite(sombra)
    d = ImageDraw.Draw(im)
    tubo(d, (150, 152, 158, 255), 7)
    tubo(d, (225, 226, 230, 255), 2.4, (vx * -1.2, vy * -1.2))
    cabeca(d, (58, 58, 62, 255))
    cabeca(d, (96, 96, 102, 255), enc=4)
    # alavanquinha lateral e a ponta da agulha
    a0 = (sx + ux * 26 + vx * 9, sy + uy * 26 + vy * 9)
    a1 = (sx + ux * 30 + vx * 20, sy + uy * 30 + vy * 20)
    d.line([(k(a0[0]), k(a0[1])), (k(a1[0]), k(a1[1]))], fill=(170, 172, 178, 255), width=k(2.6))
    circulo(d, sx, sy, 1.8, fill=(230, 230, 230, 255))
    return im


def nota(dupla=False):
    """Notinha musical branca (tingida na cor do selo), 30 × 34."""
    w, h = 30, 34
    im, d = tela(w, h)
    if dupla:
        for cx in (8, 22):
            d.ellipse([k(cx - 6), k(24), k(cx + 5), k(31)], fill=(255, 255, 255, 255))
            d.line([(k(cx + 4), k(27)), (k(cx + 4), k(5))], fill=(255, 255, 255, 255), width=k(2.2))
        d.polygon([(k(11), k(3)), (k(27.2), k(1)), (k(27.2), k(6)), (k(11), k(8))], fill=(255, 255, 255, 255))
    else:
        d.ellipse([k(6), k(23), k(18), k(31)], fill=(255, 255, 255, 255))
        d.line([(k(16.8), k(27)), (k(16.8), k(4))], fill=(255, 255, 255, 255), width=k(2.4))
        d.line([(k(16.8), k(5)), (k(25), k(12)), (k(23), k(18))], fill=(255, 255, 255, 255), width=k(2.4))
    return im


# ---------------------------------------------------------------- ponteiros

def mao(larg, comp, cauda, ponta=True, ambient=False, cor=CREME, sombra=True):
    """Ponteiro em pé, com o pivô em (meio, comp). Retorna imagem e (x, y, w, h, pivotY)."""
    pad = 8
    w = int(math.ceil(larg + 2 * pad))
    h = int(math.ceil(comp + cauda + 2 * pad))
    py = pad + comp
    im, d = tela(w, h)
    cx = w / 2

    def forma(dr, fill, ox=0, oy=0, lw=None):
        pts = [(cx - larg / 2, py + cauda), (cx - larg / 2, pad + (larg if ponta else 0)),
               (cx, pad), (cx + larg / 2, pad + (larg if ponta else 0)), (cx + larg / 2, py + cauda)]
        pts = [(k(x + ox), k(y + oy)) for x, y in pts]
        if lw:
            dr.line(pts + [pts[0]], fill=fill, width=k(lw), joint="curve")
        else:
            dr.polygon(pts, fill=fill)

    if ambient:
        forma(d, (205, 200, 190, 255), lw=1.6)
    else:
        if sombra:
            s, ds = tela(w, h)
            forma(ds, (0, 0, 0, 170), 2.5, 3.5)
            im.alpha_composite(s.filter(ImageFilter.GaussianBlur(k(2.2))))
            d = ImageDraw.Draw(im)
        forma(d, cor + (255,))
        # aresta clara no meio, para parecer de metal pintado
        d.line([(k(cx), k(pad + larg + 2)), (k(cx), k(py - 6))], fill=(255, 252, 245, 255), width=k(1))
    x = int(C - w / 2)
    y = int(C - py)
    return im, (x, y, w, h, py / h)


def segundos():
    larg, comp, cauda = 2.4, 168, 34
    pad = 8
    w = 20
    h = int(comp + cauda + 2 * pad)
    py = pad + comp
    im, d = tela(w, h)
    cx = w / 2
    d.rounded_rectangle([k(cx - larg / 2), k(pad), k(cx + larg / 2), k(py + cauda)], radius=k(1), fill=(255, 255, 255, 255))
    circulo(d, cx, py + cauda - 4, 5, fill=(255, 255, 255, 255))
    return im, (int(C - w / 2), int(C - py), w, h, py / h)


def pino():
    w = 22
    im, d = tela(w, w)
    circulo(d, 11, 11, 8, fill=(40, 40, 44, 255))
    circulo(d, 11, 11, 6.5, fill=(205, 206, 212, 255))
    circulo(d, 10, 10, 2.4, fill=(250, 250, 252, 255))
    return im


def pino_ambient():
    w = 22
    im, d = tela(w, w)
    circulo(d, 11, 11, 5, outline=(205, 200, 190, 255), width=k(1.6))
    return im


# ---------------------------------------------------------------- XML

def notas_xml():
    sx, sy = polar(*AGULHA)
    partes = []
    for i, (res, atraso, dx, x0) in enumerate((("nota", 0.0, -24, -34), ("nota_dupla", 0.7, -14, -12))):
        t = f"((([SECOND_MILLISECOND] + {ATRASO}) % {CICLO}) - {atraso})"
        p = f"clamp({t} / 2.4, 0, 1)"
        bx, by = int(sx - 15 + x0), int(sy - 34)
        partes.append(f'''      <PartImage x="{bx}" y="{by}" width="30" height="34" alpha="0" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="{res}"/>
        <Transform target="x" value="{bx} + {dx} * {p} + 4 * sin({p} * 540)"/>
        <Transform target="y" value="{by} - 44 * {p}"/>
        <Transform target="alpha" value="255 * sin({p} * 180)"/>
      </PartImage>''')
    return "\n".join(partes)


def relogio(tag, res, dim, tint="", extra=""):
    x, y, w, h, pv = dim
    t = f' tintColor="{tint}"' if tint else ""
    return f'''      <AnalogClock x="0" y="0" width="450" height="450">
        <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" pivotY="{pv:.6f}"{t}>{extra}
        </{tag}>
      </AnalogClock>'''


def xml(dh, dm, ds):
    opcoes = "\n".join(
        f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]}"/>' for i, c in enumerate(CORES))
    a0 = "[CONFIGURATION.accent.0]"
    sweep = "\n          <Sweep frequency=\"15\"/>"
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Vitrola: analógico divertido em cima de um disco de vinil. Gerado por tools/vitrola.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Madeira, prato, disco, brilho (gira um pouco com o Gyro), selo e marcas (modo normal) -->
    <Group name="disco" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="base"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="brilho"/>
        <Transform target="angle" value="clamp([ACCELEROMETER_ANGLE_X], -30, 30) * 0.6"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="{a0}">
        <Image resource="selo"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="selo_detalhe"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="marcas"/>
      </PartImage>
      <PartText x="165" y="240" width="120" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="BOLD" color="#ff1c1712">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="braco"/>
      </PartImage>
      <!-- Notinhas musicais: saem da agulha a cada {CICLO} s, sobem e somem -->
{notas_xml()}
    </Group>
    <!-- Always On: marcas em cinza e o contorno do selo -->
    <Group name="disco_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="marcas_ambient"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" alpha="150" tintColor="{a0}">
        <Image resource="selo_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Ponteiros creme com sombra, segundos na cor do selo e o pino do disco -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{relogio("HourHand", "hora", dh)}
{relogio("MinuteHand", "minuto", dm)}
{relogio("SecondHand", "segundo", ds, a0, sweep)}
      <PartImage x="214" y="214" width="22" height="22">
        <Image resource="pino"/>
      </PartImage>
    </Group>
    <!-- Always On: ponteiros em traço fino -->
    <Group name="ponteiros_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{relogio("HourHand", "hora_ambient", dh)}
{relogio("MinuteHand", "minuto_ambient", dm)}
      <PartImage x="214" y="214" width="22" height="22">
        <Image resource="pino_ambient"/>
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
    base_ = ROOT / "faces" / "breu"
    (DIR / "src/main").mkdir(parents=True, exist_ok=True)
    (DIR / "build.gradle.kts").write_text((base_ / "build.gradle.kts").read_text().replace("breu", ID))
    (DIR / "src/main/AndroidManifest.xml").write_text((base_ / "src/main/AndroidManifest.xml").read_text())
    for i, pasta in enumerate(["values", "values-en", "values-es"]):
        p = RES / pasta / "strings.xml"
        p.parent.mkdir(parents=True, exist_ok=True)
        novo = strings(i)
        # mantém os nomes dos espaços de widget (espaco_*) já escritos
        if p.exists():
            extra = [l for l in p.read_text().splitlines() if 'name="espaco_' in l]
            if extra:
                novo = novo.replace("</resources>", "\n".join(extra) + "\n</resources>")
        p.write_text(novo)
    (RES / "xml").mkdir(parents=True, exist_ok=True)
    (RES / "xml/watch_face_info.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<WatchFaceInfo>\n  <Preview value="@drawable/preview" />\n'
        '  <Editable value="true" />\n</WatchFaceInfo>\n')
    meta = {
        "name": "Vitrola",
        "style": "Analógico divertido, toca-discos",
        "description": ("Um relógio de ponteiros em cima de um disco de vinil visto de cima: prato prateado com "
                        "pontinhos de estroboscópio, disco preto com sulcos e faixas entre as músicas e o selo do "
                        "meio na cor escolhida, com o dia da semana e o dia. O braço da agulha entra pelo canto e, "
                        "a cada 20 segundos, saem da agulha duas notinhas musicais que sobem e somem. Ao inclinar "
                        "o braço, o brilho do vinil gira um pouco. Ponteiros creme, segundos na cor do selo. "
                        "1 widget à esquerda, atalho de app à direita e 5 cores (tomate, mostarda, menta, lavanda "
                        "e rosa). No Always On ficam só as marcas, o contorno do selo e os ponteiros em traço fino."),
        "categories": ["Divertidas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(base(), "base", reduz=False)
    save(brilho(), "brilho", reduz=False)
    save(selo_base(), "selo")
    save(selo_detalhe(), "selo_detalhe", reduz=False)
    save(selo_ambient(), "selo_ambient")
    save(marcas(), "marcas")
    save(marcas(cor=(150, 146, 138), ambient=True), "marcas_ambient")
    save(braco(), "braco")
    save(nota(), "nota")
    save(nota(dupla=True), "nota_dupla")
    hora, dh = mao(11, 104, 20)
    minuto, dm = mao(7, 160, 24)
    save(hora, "hora")
    save(minuto, "minuto")
    save(mao(11, 104, 20, ambient=True)[0], "hora_ambient")
    save(mao(7, 160, 24, ambient=True)[0], "minuto_ambient")
    seg, ds = segundos()
    save(seg, "segundo")
    save(pino(), "pino")
    save(pino_ambient(), "pino_ambient")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(dh, dm, ds)
    # mantém os espaços de widget já gerados por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
