#!/usr/bin/env python3
"""Gera a face Pêndulo: relógio de parede de pêndulo, com caixa de madeira.

Uma caixa de madeira (veios desenhados aqui) ocupa a tela toda. Em cima, um mostrador de
papel creme com algarismos romanos em pé, trilha de minutos e aro de latão; embaixo, uma
janelinha de vidro em arco mostra o pêndulo de latão. Dos lados da janela há dois furos com
aro de metal para o widget e o atalho de app.

Movimento: a cada 20 s o pêndulo ganha um empurrão e balança (um vaivém por segundo) até
parar em 12 s; depois descansa. Ele também pende para baixo quando a pessoa inclina o
braço (Gyro), como um pêndulo de verdade.

Camadas (de baixo para cima): fundo da janela (sem cor), pêndulo (tintColor accent.1) e o
brilho dele, caixa de madeira com o furo da janela (tons de cinza, tintColor accent.0),
sombras, vidro, mostrador creme, metais (tintColor accent.1), widgets e ponteiros.
No Always On: fundo preto, anel e marcas cinza apagado e ponteiros em contorno.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/pendulo.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "pendulo"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, madeira, metal)
    ("cor_nogueira", "Nogueira", "Walnut", "Nogal", "#ffa8744c", "#ffe6c475"),
    ("cor_cerejeira", "Cerejeira", "Cherry", "Cerezo", "#ffb8644a", "#ffeccd86"),
    ("cor_carvalho", "Carvalho", "Oak", "Roble", "#ffcfa977", "#ffdfe3e8"),
    ("cor_ebano", "Ébano", "Ebony", "Ébano", "#ff5a5250", "#ffe4e7ec"),
    ("cor_verde", "Verde inglês", "British green", "Verde inglés", "#ff3f7a5e", "#ffe6c475"),
]
NOME = ("Pêndulo", "Pendulum", "Péndulo")
COR_CONFIG = ("Cores", "Colors", "Colores")

DC = (C, 168)            # centro do mostrador
R_PAPEL = 124            # papel creme
R_ARO = 136              # aro de latão
R_NUM = 105              # borda de fora dos algarismos
JAN = (182, 314, 268, 408)   # janela do pêndulo (x0, y0, x1, y1), topo em arco
PIVO = (C, 120)          # ponto onde o pêndulo pende (atrás do mostrador)
L_PEND = 252             # do pivô ao centro da lentilha
R_LENT = 22              # raio da lentilha
FUROS = [(112, 332, 42), (338, 332, 28)]   # widget e atalho de app (cx, cy, r)
CREME = (241, 232, 210)
TINTA = (32, 28, 26)
CINZA_A = (112, 112, 118)
FONTE = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
ROMANOS = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]


def k(v):
    return int(round(v * S))


def polar(r, a, cx=DC[0], cy=DC[1]):
    t = math.radians(a)
    return cx + r * math.sin(t), cy - r * math.cos(t)


def tela(cor=(0, 0, 0, 0), w=W, h=W):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name, reduz=True):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    if reduz:
        img = img.resize((img.width // S, img.height // S), Image.LANCZOS)
    img.save(p)


def circ(d, cx, cy, r, **kw):
    d.ellipse((k(cx - r), k(cy - r), k(cx + r), k(cy + r)), **kw)


def janela(d, folga=0.0, **kw):
    """Desenha a forma da janela (retângulo com topo em arco), aumentada de 'folga' px."""
    x0, y0, x1, y1 = JAN
    x0, y0, x1, y1 = x0 - folga, y0 - folga, x1 + folga, y1 + folga
    r = (x1 - x0) / 2
    d.ellipse((k(x0), k(y0), k(x1), k(y0 + 2 * r)), **kw)
    d.rectangle((k(x0), k(y0 + r), k(x1), k(y1)), **kw)


def mascara(fn, blur=0):
    m = Image.new("L", (k(W), k(W)), 0)
    fn(ImageDraw.Draw(m))
    if blur:
        m = m.filter(ImageFilter.GaussianBlur(k(blur)))
    return m


# ---------------------------------------------------------------- madeira

def veios():
    """Tons de cinza da madeira (1x): veios verticais ondulados, com nós suaves."""
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:W, 0:W].astype(np.float32)
    onda = 9 * np.sin(y / 61 + 1.3) + 5 * np.sin(y / 23 + x / 140) + 3 * np.sin(y / 9.5)
    # dois nós que desviam os veios
    for nx, ny, nr in ((92, 120, 40), (360, 250, 34)):
        dd = np.hypot(x - nx, (y - ny) * 0.55)
        onda += 18 * np.exp(-(dd / nr) ** 2) * np.sign(x - nx)
    u = x + onda
    v = (0.5 + 0.5 * np.sin(u / 3.1)) ** 3 * 0.35
    v += (0.5 + 0.5 * np.sin(u / 11.7 + 0.8)) * 0.35
    v += (0.5 + 0.5 * np.sin(u / 29 + 2.0)) * 0.2
    ruido = rng.normal(0, 1, (W // 3 + 1, W)).astype(np.float32)
    ruido = np.repeat(ruido, 3, axis=0)[:W]
    v += ruido * 0.05
    g = 255 - v * 95
    return np.clip(g, 0, 255).astype(np.uint8)


def caixa():
    """Caixa de madeira em cinza (recebe a cor da madeira): veios, moldura em volta do mostrador
    e da janela, e o furo da janela. Em 3x."""
    g = Image.fromarray(veios(), "L").resize((k(W), k(W)), Image.BICUBIC)
    im = Image.merge("RGBA", (g, g, g, Image.new("L", g.size, 255)))
    d = ImageDraw.Draw(im)
    # moldura torneada em volta do aro: anel claro e um fio escuro
    luz, dl = tela()
    circ(dl, *DC, R_ARO + 14, outline=(255, 255, 255, 70), width=k(5))
    circ(dl, *DC, R_ARO + 20, outline=(0, 0, 0, 70), width=k(1.6))
    janela(dl, 14, outline=(255, 255, 255, 60), width=k(4))
    janela(dl, 19, outline=(0, 0, 0, 60), width=k(1.4))
    im = Image.alpha_composite(im, luz.filter(ImageFilter.GaussianBlur(k(1.2))))
    # furo da janela
    furo = mascara(lambda dm: janela(dm, 0, fill=255))
    im.putalpha(ImageChops.subtract(im.getchannel("A"), furo))
    return im


def sombras():
    """Sombras sem cor: borda da caixa escurecida, rebaixo da janela e dos furos, sombra do aro."""
    im, d = tela()
    # vinheta da caixa
    v = Image.new("L", (W, W))
    y, x = np.mgrid[0:W, 0:W]
    r = np.hypot(x - C, y - C)
    a = np.clip((r - 150) / 75, 0, 1) ** 1.8 * 150
    v = Image.fromarray(a.astype(np.uint8), "L").resize((k(W), k(W)), Image.BICUBIC)
    preto = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 255))
    preto.putalpha(v)
    im = Image.alpha_composite(im, preto)
    # sombra do aro e da moldura da janela sobre a madeira
    sh, ds = tela()
    circ(ds, DC[0] + 2, DC[1] + 5, R_ARO + 4, fill=(0, 0, 0, 120))
    janela(ds, 7, fill=(0, 0, 0, 110))
    for cx, cy, rr in FUROS:
        circ(ds, cx + 1, cy + 3, rr + 6, fill=(0, 0, 0, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(k(4)))
    im = Image.alpha_composite(im, sh)
    # fundo escuro dos furos (rebaixo)
    d = ImageDraw.Draw(im)
    for cx, cy, rr in FUROS:
        circ(d, cx, cy, rr, fill=(26, 18, 14, 255))
    rb, dr = tela()
    for cx, cy, rr in FUROS:
        dr.arc((k(cx - rr + 2), k(cy - rr + 2), k(cx + rr - 2), k(cy + rr - 2)), 190, 350,
               fill=(0, 0, 0, 200), width=k(5))
    im = Image.alpha_composite(im, rb.filter(ImageFilter.GaussianBlur(k(2))))
    return im


# ---------------------------------------------------------------- janela e pêndulo

def fundo_janela():
    """O fundo da caixa visto pela janela: madeira escura, com sombra nas bordas."""
    im, d = tela()
    janela(d, 2, fill=(46, 30, 20, 255))
    # tábua do fundo: listras verticais suaves
    tb, dt = tela()
    for i, x in enumerate(range(JAN[0] - 4, JAN[2] + 4, 7)):
        dt.line((k(x), 0, k(x), k(W)), fill=(255, 220, 180, 10 + (i * 37) % 14), width=k(3))
    tb.putalpha(ImageChops.multiply(tb.getchannel("A"), im.getchannel("A")))
    im = Image.alpha_composite(im, tb)
    # sombra interna das bordas e do topo
    borda = mascara(lambda dm: janela(dm, 2, fill=255))
    dentro = mascara(lambda dm: janela(dm, -12, fill=255), blur=7)
    sm = ImageChops.subtract(borda, dentro)
    preto = Image.new("RGBA", im.size, (0, 0, 0, 0))
    preto.paste((8, 4, 2, 210), mask=sm)
    return Image.alpha_composite(im, preto)


def pendulo(parte):
    """Pêndulo: haste fina de latão e a lentilha. Imagem com o pivô no meio do topo.
    parte = metal (branco/cinza, recebe a cor do metal) ou luz (brilhos sem cor)."""
    w, h = 100, L_PEND + R_LENT + 4
    cx, ly = w / 2, L_PEND
    im, d = tela(w=w, h=h)
    if parte == "metal":
        d.rectangle((k(cx - 1.6), 0, k(cx + 1.6), k(ly)), fill=(214, 214, 214, 255))
        d.line((k(cx - 0.6), 0, k(cx - 0.6), k(ly)), fill=(255, 255, 255, 255), width=k(0.8))
        # porca de regulagem logo acima da lentilha
        d.rectangle((k(cx - 3.6), k(ly - R_LENT - 9), k(cx + 3.6), k(ly - R_LENT - 2)), fill=(190, 190, 190, 255))
        # lentilha: disco com degradê (luz em cima à esquerda)
        n = 2 * R_LENT * S
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / S - R_LENT
        rr = np.hypot(xx, yy)
        luz = 0.62 + 0.38 * (-(xx * 0.6 + yy * 0.8) / R_LENT)
        luz -= 0.25 * np.clip((rr - R_LENT * 0.78) / (R_LENT * 0.22), 0, 1)   # borda chanfrada
        anel = np.abs(rr - R_LENT * 0.55) < 0.9
        luz[anel] -= 0.18
        g = np.clip(175 + 90 * luz, 0, 255).astype(np.uint8)
        a = np.clip((R_LENT - rr) * S, 0, 1) * 255
        disco = Image.merge("RGBA", [Image.fromarray(g)] * 3 + [Image.fromarray(a.astype(np.uint8))])
        im.alpha_composite(disco, (k(cx - R_LENT), k(ly - R_LENT)))
    else:
        circ(d, cx - 7, ly - 8, 7, fill=(255, 255, 255, 120))
        im = im.filter(ImageFilter.GaussianBlur(k(3)))
        d = ImageDraw.Draw(im)
        d.arc((k(cx - R_LENT + 3), k(ly - R_LENT + 3), k(cx + R_LENT - 3), k(ly + R_LENT - 3)), 200, 250,
              fill=(255, 255, 255, 150), width=k(1.2))
        # sombra da lentilha no fundo (deslocada)
    return im, (w, h)


def vidro():
    """Reflexo no vidro da janela e no vidro do mostrador."""
    im, d = tela()
    x0, y0, x1, y1 = JAN
    d.polygon([(k(x0 + 8), k(y1 - 6)), (k(x0 + 22), k(y1 - 6)), (k(x0 + 48), k(y0 + 18)), (k(x0 + 34), k(y0 + 26))],
              fill=(255, 255, 255, 26))
    m = mascara(lambda dm: janela(dm, 0, fill=255))
    im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    # meia-lua de luz no vidro do mostrador
    lua, dl = tela()
    circ(dl, DC[0] - 18, DC[1] - 26, R_PAPEL - 8, fill=(255, 255, 255, 30))
    circ(dl, DC[0] + 2, DC[1] + 2, R_PAPEL - 4, fill=(0, 0, 0, 0))
    lua = lua.filter(ImageFilter.GaussianBlur(k(6)))
    return Image.alpha_composite(im, lua)


# ---------------------------------------------------------------- mostrador

def numeral(txt, tam, cor):
    f = ImageFont.truetype(FONTE, k(tam))
    x0, _, x1, _ = f.getbbox(txt)
    asc = f.getbbox("X")
    im = Image.new("RGBA", (x1 - x0 + k(4), k(tam) + k(4)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((k(2) - x0, k(2) - asc[1] + (k(tam) - (asc[3] - asc[1])) / 2), txt, font=f, fill=cor)
    return im


def marcas(d, cor, fino=True):
    """Trilha de minutos: dois fios e um traço por minuto (mais grosso nas horas)."""
    for r in (110, 119):
        circ(d, *DC, r, outline=cor, width=k(0.9 if fino else 1.4))
    for m in range(60):
        a = m * 6
        x0, y0 = polar(110, a)
        x1, y1 = polar(119, a)
        lg = 2.4 if m % 5 == 0 else 0.9
        if m % 5 or fino:
            d.line((k(x0), k(y0), k(x1), k(y1)), fill=cor, width=max(1, k(lg)))


def mostrador(ambient=False):
    """Papel creme envelhecido nas bordas, algarismos romanos em pé e trilha de minutos.
    No Always On: só um anel fino, as marcas das horas e os algarismos, em cinza apagado."""
    im, d = tela()
    if ambient:
        cor = CINZA_A + (255,)
        circ(d, *DC, 119, outline=cor, width=k(1.2))
        for h in range(12):
            x0, y0 = polar(110, h * 30)
            x1, y1 = polar(119, h * 30)
            d.line((k(x0), k(y0), k(x1), k(y1)), fill=cor, width=k(2.2))
    else:
        cor = TINTA + (255,)
        yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
        rr = np.hypot(xx - DC[0], yy - DC[1])
        tom = 1 - 0.13 * np.clip((rr - 70) / (R_PAPEL - 70), 0, 1) ** 2
        rng = np.random.default_rng(3)
        tom += rng.normal(0, 0.012, tom.shape)
        rgb = np.stack([np.clip(c * tom - (1 - tom) * k2, 0, 255) for c, k2 in zip(CREME, (0, 25, 60))], -1)
        a = np.clip((R_PAPEL + 0.5 - rr), 0, 1) * 255
        papel = Image.fromarray(np.dstack([rgb, a]).astype(np.uint8), "RGBA").resize((k(W), k(W)), Image.BICUBIC)
        im = Image.alpha_composite(im, papel)
        d = ImageDraw.Draw(im)
        marcas(d, cor)
    for h, txt in enumerate(ROMANOS):
        n = numeral(txt, 21, cor)
        # em pé: afasta da trilha pela meia-largura (ou meia-altura) que aponta para fora
        a = math.radians(h * 30)
        meio = abs(math.sin(a)) * n.width / 2 / S + abs(math.cos(a)) * (n.height / 2 / S - 2)
        x, y = polar(R_NUM - meio, h * 30)
        im.alpha_composite(n, (int(k(x) - n.width / 2), int(k(y) - n.height / 2)))
    return im


def metais():
    """Aro do mostrador, moldura da janela e aros dos furos, em tons de cinza (recebem a cor do
    metal). A luz muda com o ângulo, como metal polido."""
    n = k(W)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / S
    out = np.zeros((n, n), np.float32)
    alfa = np.zeros((n, n), np.float32)

    def anel(cx, cy, r0, r1):
        rr = np.hypot(xx - cx, yy - cy)
        ang = np.arctan2(yy - cy, xx - cx)
        t = np.clip((rr - r0) / (r1 - r0), 0, 1)
        luz = 0.62 + 0.3 * np.cos(ang + math.radians(135)) * np.cos(math.pi * (t - 0.5))
        luz += 0.18 * np.sin(math.pi * t) - 0.12
        m = np.clip(rr - r0 + 0.5, 0, 1) * np.clip(r1 + 0.5 - rr, 0, 1)
        return luz, m

    luz, m = anel(*DC, R_PAPEL, R_ARO)
    out += luz * m
    alfa = np.maximum(alfa, m)
    for cx, cy, rr in FUROS:
        luz, m = anel(cx, cy, rr, rr + 5)
        out = out * (1 - m) + luz * m
        alfa = np.maximum(alfa, m)
    g = np.clip(out * 255, 0, 255).astype(np.uint8)
    im = Image.merge("RGBA", [Image.fromarray(g)] * 3 + [Image.fromarray((alfa * 255).astype(np.uint8))])
    # moldura da janela: faixa de 5 px em volta do furo
    fora = mascara(lambda dm: janela(dm, 5, fill=255))
    dentro = mascara(lambda dm: janela(dm, 0, fill=255))
    faixa = ImageChops.subtract(fora, dentro)
    gm = Image.new("L", (n, n), 0)
    dg = ImageDraw.Draw(gm)
    for i in range(6):     # mais clara em cima à esquerda
        janela(dg, 5 - i, outline=int(150 + 18 * i), width=k(1))
    lado = Image.linear_gradient("L").resize((n, n)).rotate(45)
    gm = ImageChops.add(ImageChops.multiply(gm, Image.eval(lado, lambda v: 255 - v // 4)), Image.new("L", (n, n), 0))
    moldura = Image.merge("RGBA", [gm] * 3 + [faixa])
    im = Image.alpha_composite(im, moldura)
    # fio escuro no encontro do aro com o papel
    d = ImageDraw.Draw(im)
    circ(d, *DC, R_PAPEL, outline=(70, 70, 70, 255), width=k(1.0))
    return im


# ---------------------------------------------------------------- ponteiros

def espada(ponta, cauda, haste, folha_pos, folha_r, hub, parte):
    """Ponteiro de espada (estilo relógio de parede): haste, uma folha em forma de ás de
    espadas perto da ponta e a ponta fina. Devolve imagem (3x), (w, h) e pivotY."""
    w = int(2 * max(folha_r + 2, hub) + 8)
    h = ponta + cauda
    cx, py = w / 2, ponta
    m = Image.new("L", (k(w), k(h)), 0)
    d = ImageDraw.Draw(m)
    fy = py - folha_pos
    d.polygon([(k(cx - haste * 0.7), k(py + cauda - 2)), (k(cx + haste * 0.7), k(py + cauda - 2)),
               (k(cx + haste / 2), k(fy)), (k(cx - haste / 2), k(fy))], fill=255)
    # folha: dois lóbulos e a ponta
    circ(d, cx - folha_r * 0.52, fy + folha_r * 0.1, folha_r * 0.62, fill=255)
    circ(d, cx + folha_r * 0.52, fy + folha_r * 0.1, folha_r * 0.62, fill=255)
    d.polygon([(k(cx - folha_r * 1.08), k(fy)), (k(cx + folha_r * 1.08), k(fy)),
               (k(cx + haste * 0.45), k(fy - folha_r * 2.0)), (k(cx - haste * 0.45), k(fy - folha_r * 2.0))], fill=255)
    d.polygon([(k(cx - haste * 0.45), k(fy - folha_r * 2.0)), (k(cx + haste * 0.45), k(fy - folha_r * 2.0)),
               (k(cx), k(1.5))], fill=255)
    # recorte em gota no meio da folha
    circ(d, cx, fy - folha_r * 0.45, folha_r * 0.32, fill=0)
    circ(d, cx, py, hub, fill=255)
    circ(d, cx, py + cauda - 3, haste * 1.2, fill=255)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if parte == "aco":
        im.paste((30, 28, 34, 255), mask=m)
        luz, dl = tela(w=w, h=h)
        dl.line((k(cx - haste * 0.2), k(py - hub), k(cx - haste * 0.2), k(fy)), fill=(150, 150, 170, 120), width=k(0.7))
        luz.putalpha(ImageChops.multiply(luz.getchannel("A"), m))
        im = Image.alpha_composite(im, luz)
    elif parte == "sombra":
        sm = Image.new("L", m.size, 0)
        sm.paste(m, (k(2), k(3)))
        im.paste((0, 0, 0, 110), mask=sm)
        im = im.filter(ImageFilter.GaussianBlur(k(1.5)))
    else:  # ambient: miolo escuro e contorno claro
        miolo = m.filter(ImageFilter.MinFilter(5))
        im.paste((40, 40, 44, 255), mask=m)
        im.paste((180, 180, 186, 255), mask=ImageChops.subtract(m, miolo))
    return im, (w, h), py / h


def cubo():
    """Botão de latão no centro dos ponteiros (recebe a cor do metal)."""
    im, d = tela(w=16, h=16)
    circ(d, 8, 8, 6, fill=(200, 200, 200, 255))
    circ(d, 7, 7, 3, fill=(255, 255, 255, 255))
    circ(d, 8, 8, 6, outline=(120, 120, 120, 255), width=k(0.8))
    return im


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, extra=""):
    w, h, p = dims
    x, y = int(round(DC[0] - w / 2)), int(round(DC[1] - h * p))
    return (f'      <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n      </{tag}>')


ATRASO = 10   # o empurrão cai no segundo 30 (e 10, 50): na prévia animada (10:08:32) ele já balança


def xml(m, pw, ph):
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    madeira = ' tintColor="[CONFIGURATION.accent.0]"'
    metal = ' tintColor="[CONFIGURATION.accent.1]"'
    t = f"(([SECOND_MILLISECOND] + {ATRASO}) % 20)"
    angulo = (f"clamp(4 * clamp(1 - {t} / 12, 0, 1) * sin(3.14159 * {t}) "
              f"- clamp([ACCELEROMETER_ANGLE_X], -30, 30) * 0.12, -4.5, 4.5)")
    px, py = int(PIVO[0] - pw / 2), int(PIVO[1])
    cx, cy = int(DC[0] - 8), int(DC[1] - 8)

    def camada(res, extra=""):
        return (f'      <PartImage x="0" y="0" width="450" height="450"{extra}>\n'
                f'        <Image resource="{res}"/>\n      </PartImage>')

    def pend(res, extra=""):
        return (f'      <PartImage x="{px}" y="{py}" width="{pw}" height="{ph}" pivotX="0.5" pivotY="0"{extra}>\n'
                f'        <Transform target="angle" value="{angulo}"/>\n'
                f'        <Image resource="{res}"/>\n      </PartImage>')

    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Pêndulo: relógio de parede de pêndulo numa caixa de madeira. Gerado por tools/pendulo.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Janela: fundo da caixa e o pêndulo, que balança 12 s a cada 20 s e pende com o braço -->
    <Group name="janela" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{camada("fundo_janela")}
{pend("pendulo", metal)}
{pend("pendulo_luz")}
    </Group>
    <!-- Caixa de madeira (furo da janela), sombras, vidro, mostrador e metais -->
    <Group name="caixa" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{camada("caixa", madeira)}
{camada("sombras")}
{camada("mostrador")}
{camada("metais", metal)}
{camada("vidro")}
    </Group>
    <!-- Always On: anel, marcas das horas e algarismos em cinza apagado -->
    <Group name="mostrador_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{camada("mostrador_ambient")}
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Ponteiros de espada em aço escuro, com sombra, e o botão de latão no centro -->
    <Group name="ponteiros" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora_sombra", m["hora"])}
{mao("MinuteHand", "minuto_sombra", m["minuto"])}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450">
{mao("HourHand", "hora", m["hora"])}
{mao("MinuteHand", "minuto", m["minuto"])}
      </AnalogClock>
      <PartImage x="{cx}" y="{cy}" width="16" height="16"{metal}>
        <Image resource="cubo"/>
      </PartImage>
    </Group>
    <!-- Always On: ponteiros em contorno, sem pêndulo -->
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
        p = RES / pasta / "strings.xml"
        novo = strings(i)
        if p.exists():   # mantém os nomes dos espaços de widget (espaco_*)
            extra = [ln for ln in p.read_text().splitlines() if 'name="espaco_' in ln]
            if extra:
                novo = novo.replace("</resources>", "\n".join(extra) + "\n</resources>")
        p.write_text(novo)
    (RES / "xml").mkdir(parents=True, exist_ok=True)
    (RES / "xml/watch_face_info.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<WatchFaceInfo>\n  <Preview value="@drawable/preview" />\n'
        '  <Editable value="true" />\n</WatchFaceInfo>\n')
    meta = {
        "name": "Pêndulo",
        "style": "Analógico clássico, relógio de pêndulo",
        "description": ("Um relógio de parede antigo numa caixa de madeira com veios: mostrador de papel creme "
                        "com algarismos romanos em pé, trilha de minutos e aro de latão, e ponteiros de espada "
                        "em aço escuro. Embaixo, pela janelinha de vidro em arco, aparece o pêndulo de latão: a "
                        "cada 20 segundos ele ganha um empurrão e balança até parar, e pende para o lado quando "
                        "você inclina o braço. Dos lados da janela ficam 1 widget e 1 atalho de app. São 5 "
                        "madeiras (nogueira, cerejeira, carvalho, ébano e verde inglês, cada uma com seu metal), "
                        "e no Always On ficam só o anel, os algarismos apagados e os ponteiros em contorno."),
        "categories": ["Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(caixa(), "caixa")
    save(sombras(), "sombras")
    save(fundo_janela(), "fundo_janela")
    save(vidro(), "vidro")
    save(mostrador(), "mostrador")
    save(mostrador(True), "mostrador_ambient")
    save(metais(), "metais")
    save(cubo(), "cubo")
    for parte, nome in (("metal", "pendulo"), ("luz", "pendulo_luz")):
        im, (pw, ph) = pendulo(parte)
        save(im, nome)
    m = {}
    for nome, args in (("hora", (66, 16, 5.0, 40, 9, 7.5)), ("minuto", (104, 20, 3.6, 70, 6.5, 6))):
        for parte, suf in (("aco", ""), ("sombra", "_sombra"), ("ambient", "_ambient")):
            im, (w, h), p = espada(*args, parte)
            save(im, nome + suf)
        m[nome] = (w, h, p)
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(m, pw, ph)
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
