#!/usr/bin/env python3
"""Gera a face Fio: relógio de ponteiros minimalista feito de linha de costura.

Um pano escuro de trama fina (cor escolhida) com uma volta de ponto alinhavo em volta,
pontos em cruz nas horas e uma cruz dupla na cor de destaque às 12. Os ponteiros são
fios esticados: o das horas é um fio grosso e torcido na cor de destaque, o dos
minutos é um fio fino e claro, e os dois saem de um botão de quatro furos no centro.
Os segundos são uma agulhinha que corre por dentro do alinhavo, puxando um rabinho de
linha. No Always On, fundo preto, só as cruzes das horas e os fios em traço fino.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/fio.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "fio"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, fio das horas, fio dos minutos, pano)
    ("cor_carmim", "Carmim", "Crimson", "Carmín", "#ffe2463f", "#fff2e9d6", "#ff1c2331"),
    ("cor_mostarda", "Mostarda", "Mustard", "Mostaza", "#ffeab22e", "#fff1eadb", "#ff24221f"),
    ("cor_anil", "Anil", "Indigo", "Añil", "#ff5c9cf2", "#fff1eee6", "#ff1d2320"),
    ("cor_musgo", "Musgo", "Moss", "Musgo", "#ff86c46c", "#fff3ebda", "#ff2a231f"),
    ("cor_rosa", "Rosa", "Pink", "Rosa", "#fff27aa6", "#fff6efe6", "#ff232230"),
]
NOME = ("Fio", "Thread", "Hilo")
COR_CONFIG = ("Cor da linha", "Thread color", "Color del hilo")

R_PONTO = 194        # raio do alinhavo
CREME = (238, 230, 214)


def k(v):
    return int(round(v * S))


def polar(r, a, cx=C, cy=C):
    """Ponto a r pixels do centro, no ângulo a (graus, 0 = 12 horas, sentido horário)."""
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


# ---------------------------------------------------------------- pano

def trama():
    """Textura sem cor: trama de tecido (claro/escuro em alpha) e vinheta nas bordas.
    Fica por cima de um retângulo na cor do pano."""
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:W, 0:W].astype(np.float32)
    # fios da trama: listras finas em x e y, alternando por cima e por baixo
    fx = np.sin(x * math.pi / 2.0)
    fy = np.sin(y * math.pi / 2.0)
    xadrez = ((np.floor(x / 2) + np.floor(y / 2)) % 2) * 2 - 1
    luz = 0.5 * (fx * (xadrez > 0) + fy * (xadrez < 0))
    luz += rng.normal(0, 0.35, (W, W)).astype(np.float32)
    # variação lenta (fio mais grosso aqui e ali)
    lento = Image.fromarray((rng.random((W // 15, W // 15)) * 255).astype(np.uint8)).resize((W, W), Image.BICUBIC)
    luz += (np.asarray(lento, np.float32) / 255 - 0.5) * 0.6
    claro = np.clip(luz, 0, None) * 22
    escuro = np.clip(-luz, 0, None) * 30
    # vinheta: escurece a borda redonda
    r = np.hypot(x - C + 0.5, y - C + 0.5) / C
    vinheta = np.clip((r - 0.62) / 0.4, 0, 1) ** 1.6 * 150
    a_esc = np.clip(escuro + vinheta, 0, 255)
    rgba = np.zeros((W, W, 4), np.uint8)
    # onde clareia, branco com alpha; onde escurece, preto com alpha
    branco = claro > a_esc
    rgba[..., :3] = np.where(branco[..., None], 255, 0)
    rgba[..., 3] = np.where(branco, claro, a_esc).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def cruz(d, x, y, t, cor, larg):
    d.line((k(x - t), k(y - t), k(x + t), k(y + t)), fill=cor, width=k(larg))
    d.line((k(x - t), k(y + t), k(x + t), k(y - t)), fill=cor, width=k(larg))


def pontos(cor=CREME + (225,), sombra=True):
    """Alinhavo (60 pontinhos) com pontos em cruz nas horas. A cruz das 12 fica à parte."""
    im, d = tela()
    som, ds = tela()
    for m in range(60):
        if m % 5 == 0:
            continue
        a0, a1 = m * 6 - 1.9, m * 6 + 1.9
        for dd, c, off in ((ds, (0, 0, 0, 170), 1.4), (d, cor, 0)):
            p0 = polar(R_PONTO, a0)
            p1 = polar(R_PONTO, a1)
            dd.line((k(p0[0] + off * .5), k(p0[1] + off), k(p1[0] + off * .5), k(p1[1] + off)), fill=c, width=k(2.6))
    for h in range(1, 12):
        x, y = polar(R_PONTO, h * 30)
        t = 6.5 if h % 3 == 0 else 5
        cruz(ds, x + .7, y + 1.4, t, (0, 0, 0, 170), 2.8)
        cruz(d, x, y, t, cor, 2.8)
    if sombra:
        som = som.filter(ImageFilter.GaussianBlur(k(1.2)))
        som.alpha_composite(im)
        return som
    return im


def cruz_topo(linha=2.8, sombra=True):
    """Cruz dupla das 12 (branca, recebe a cor pelo tintColor)."""
    im, d = tela()
    x, y = polar(R_PONTO, 0)
    for dx in (-7, 7):
        cruz(d, x + dx, y, 7, (255, 255, 255, 255), linha)
    return im


def cruz_topo_sombra():
    im, d = tela()
    x, y = polar(R_PONTO, 0)
    for dx in (-7, 7):
        cruz(d, x + dx + .7, y + 1.4, 7, (0, 0, 0, 170), 3)
    return im.filter(ImageFilter.GaussianBlur(k(1.2)))


def ambient():
    im, d = tela((0, 0, 0, 255))
    for h in range(1, 12):
        x, y = polar(R_PONTO, h * 30)
        cruz(d, x, y, 6 if h % 3 == 0 else 4.5, (110, 106, 98, 255), 1.8)
    return im


# ---------------------------------------------------------------- ponteiros (fios)

def fio(largura, ponta, cauda, no=0.0):
    """Fio esticado ao longo do eixo vertical do ponteiro. Devolve as camadas
    (halo, base branca para tintColor, torção) e (w, h, pivotY).
    O halo é uma sombra suave em volta; a torção são riscos diagonais e um brilho."""
    m = 10
    w = int(math.ceil(largura + 2 * m + no))
    w += w % 2
    h = ponta + cauda + 2 * m
    cx = w / 2
    y0, y1 = m, m + ponta + cauda           # topo (ponta) e pé (cauda)

    def forma(d, cor, extra=0.0):
        r = largura / 2 + extra
        d.rounded_rectangle((k(cx - r), k(y0 - extra), k(cx + r), k(y1 + extra)), radius=k(r), fill=cor)
        if no:
            rn = no / 2 + largura / 2 + extra
            d.ellipse((k(cx - rn), k(y0 + 1 - rn + largura / 2), k(cx + rn), k(y0 + 1 + rn + largura / 2)), fill=cor)

    halo, dh = tela(w=w, h=h)
    forma(dh, (0, 0, 0, 150), 1.5)
    halo = halo.filter(ImageFilter.GaussianBlur(k(2.2)))
    base, db = tela(w=w, h=h)
    forma(db, (255, 255, 255, 255))
    # torção: riscos diagonais escuros e um brilho claro, recortados na forma do fio
    tor, dt = tela(w=w, h=h)
    passo = max(2.6, largura * 0.55)
    yy = y0 - largura
    while yy < y1 + largura:
        dt.line((k(cx - largura), k(yy + largura * .9), k(cx + largura), k(yy - largura * .9)),
                fill=(0, 0, 0, 95), width=k(max(0.9, largura * 0.16)))
        yy += passo
    dt.line((k(cx - largura * .18), k(y0 + 2), k(cx - largura * .18), k(y1 - 2)),
            fill=(255, 255, 255, 70), width=k(max(0.8, largura * 0.18)))
    if no:   # o nó da ponta: sombra no lado de baixo
        rn = no / 2 + largura / 2
        cyn = y0 + 1 + largura / 2
        dt.ellipse((k(cx - rn * .5), k(cyn - rn * .7), k(cx + rn * .2), k(cyn - rn * .1)), fill=(255, 255, 255, 60))
    a = np.asarray(tor).copy()
    mask = np.asarray(base)[..., 3]
    a[..., 3] = (a[..., 3].astype(np.uint16) * mask // 255).astype(np.uint8)
    tor = Image.fromarray(a, "RGBA")
    p = (m + ponta) / h
    return (halo, base, tor), (w, h, p)


def fio_ambient(largura, ponta, cauda, no=0.0):
    """Fio só em contorno fino, para o Always On (branco: cor vem do tintColor ou alpha)."""
    (halo, base, tor), dims = fio(largura, ponta, cauda, no)
    a = np.asarray(base)[..., 3]
    er = np.asarray(Image.fromarray(a).filter(ImageFilter.MinFilter(2 * k(1.6) + 1)))
    out = np.zeros(a.shape + (4,), np.uint8)
    out[..., :3] = 255
    out[..., 3] = np.clip(a.astype(np.int16) - er, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA"), dims


def agulha():
    """Segundos: agulhinha prateada entre r 146 e r 184 (ponta para fora), com o
    buraco perto do centro. Devolve (agulha, linha branca para tintColor) e dims."""
    w = 26
    ponta, cauda = 186, 0
    h = ponta + cauda + 4
    cx = w / 2
    yc = 2 + ponta                     # centro do relógio na imagem

    def y(r):
        return yc - r
    ag, d = tela(w=w, h=h)
    som, ds = tela(w=w, h=h)
    # sombra
    ds.polygon([(k(cx + 1), k(y(184) + 1.5)), (k(cx + 2.9), k(y(176) + 1.5)), (k(cx + 2.9), k(y(148) + 1.5)),
                (k(cx - 0.9), k(y(148) + 1.5)), (k(cx - 0.9), k(y(176) + 1.5))], fill=(0, 0, 0, 160))
    som = som.filter(ImageFilter.GaussianBlur(k(1.1)))
    # corpo da agulha: ponta afinada, corpo e cabeça arredondada com o buraco
    d.polygon([(k(cx), k(y(184))), (k(cx + 1.9), k(y(174))), (k(cx + 1.9), k(y(152))),
               (k(cx - 1.9), k(y(152))), (k(cx - 1.9), k(y(174)))], fill=(205, 210, 216, 255))
    d.rounded_rectangle((k(cx - 2.4), k(y(156)), k(cx + 2.4), k(y(145))), radius=k(2.4), fill=(205, 210, 216, 255))
    d.line((k(cx - 1.0), k(y(182)), k(cx - 1.0), k(y(147))), fill=(250, 252, 255, 255), width=k(0.9))
    d.line((k(cx + 1.2), k(y(176)), k(cx + 1.2), k(y(148))), fill=(130, 136, 146, 255), width=k(0.9))
    d.rounded_rectangle((k(cx - 0.8), k(y(154)), k(cx + 0.8), k(y(147.5))), radius=k(0.8), fill=(0, 0, 0, 0))
    som.alpha_composite(ag)
    # rabinho de linha: sai do buraco e faz uma curva para o lado
    ln, dl = tela(w=w, h=h)
    pts = []
    for i in range(31):
        t = i / 30
        r = 151 - t * 22
        xx = cx + math.sin(t * math.pi * 1.1) * 7 * t + t * 3
        pts.append((k(xx), k(y(r))))
    dl.line(pts, fill=(255, 255, 255, 255), width=k(2.2), joint="curve")
    p = ponta / h
    return som, ln, (w, h, p)


def botao():
    """Botão de quatro furos no centro (creme, com sombra)."""
    w = 40
    im, d = tela(w=w, h=w)
    c = w / 2
    sh, dsh = tela(w=w, h=w)
    dsh.ellipse((k(c - 13), k(c - 12), k(c + 13), k(c + 14)), fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(k(2)))
    d.ellipse((k(c - 13), k(c - 13), k(c + 13), k(c + 13)), fill=(226, 216, 196, 255))
    d.ellipse((k(c - 10.5), k(c - 10.5), k(c + 10.5), k(c + 10.5)), fill=(240, 232, 216, 255))
    d.ellipse((k(c - 13), k(c - 13), k(c + 13), k(c + 13)), outline=(190, 178, 156, 255), width=k(1))
    for dx, dy in ((-3.6, -3.6), (3.6, -3.6), (-3.6, 3.6), (3.6, 3.6)):
        d.ellipse((k(c + dx - 1.9), k(c + dy - 1.9), k(c + dx + 1.9), k(c + dy + 1.9)), fill=(120, 108, 90, 255))
    sh.alpha_composite(im)
    return sh


def botao_ambient():
    w = 40
    im, d = tela(w=w, h=w)
    c = w / 2
    d.ellipse((k(c - 10), k(c - 10), k(c + 10), k(c + 10)), outline=(160, 154, 144, 255), width=k(1.8))
    for dx, dy in ((-3.2, -3.2), (3.2, -3.2), (-3.2, 3.2), (3.2, 3.2)):
        d.ellipse((k(c + dx - 1.3), k(c + dy - 1.3), k(c + dx + 1.3), k(c + dy + 1.3)), fill=(130, 124, 116, 255))
    return im


# ---------------------------------------------------------------- XML e módulo

def mao(tag, res, dims, extra="", variante=""):
    w, h, p = dims
    x, y = int(round(C - w / 2)), int(round(C - h * p))
    return (f'        <{tag} resource="{res}" x="{x}" y="{y}" width="{w}" height="{h}" pivotX="0.5" '
            f'pivotY="{p:.6f}"{extra}>\n{variante}        </{tag}>')


def relogio(*maos):
    return '      <AnalogClock x="0" y="0" width="450" height="450">\n' + "\n".join(maos) + '\n      </AnalogClock>'


def xml(dh, dm, ds):
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>'
                       for i, c in enumerate(CORES))
    sweep = '          <Sweep frequency="15"/>\n'
    a0 = ' tintColor="[CONFIGURATION.accent.0]"'
    a1 = ' tintColor="[CONFIGURATION.accent.1]"'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Fio: analógico minimalista de linha de costura. Gerado por tools/fio.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <!-- Pano na cor escolhida, trama, alinhavo e cruzes das horas (modo normal) -->
    <Group name="pano" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Rectangle x="0" y="0" width="450" height="450">
          <Fill color="[CONFIGURATION.accent.2]"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="trama"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="pontos"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="cruz_sombra"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450"{a0}>
        <Image resource="cruz"/>
      </PartImage>
    </Group>
    <!-- Always On: só as cruzes das horas, em cinza -->
    <Group name="pano_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="ambient"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" alpha="150"{a0}>
        <Image resource="cruz_ambient"/>
      </PartImage>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <!-- Fios: sombra, fio na cor e torção, primeiro o das horas e depois o dos minutos -->
    <Group name="fios" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{relogio(mao("HourHand", "hora_halo", dh))}
{relogio(mao("HourHand", "hora", dh, a0))}
{relogio(mao("HourHand", "hora_torcao", dh))}
{relogio(mao("MinuteHand", "minuto_halo", dm))}
{relogio(mao("MinuteHand", "minuto", dm, a1))}
{relogio(mao("MinuteHand", "minuto_torcao", dm))}
      <!-- Segundos: agulhinha que corre por dentro do alinhavo, com um rabinho de linha -->
{relogio(mao("SecondHand", "agulha_linha", ds, a0, sweep))}
{relogio(mao("SecondHand", "agulha", ds, "", sweep))}
      <PartImage x="205" y="205" width="40" height="40">
        <Image resource="botao"/>
      </PartImage>
    </Group>
    <!-- Always On: fios em traço fino e o botão em contorno -->
    <Group name="fios_ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <AnalogClock x="0" y="0" width="450" height="450" alpha="190">
{mao("HourHand", "hora_ambient", dh, a0)}
      </AnalogClock>
      <AnalogClock x="0" y="0" width="450" height="450" alpha="200">
{mao("MinuteHand", "minuto_ambient", dm)}
      </AnalogClock>
      <PartImage x="205" y="205" width="40" height="40">
        <Image resource="botao_ambient"/>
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
        "name": "Fio",
        "style": "Analógico minimalista, linha de costura",
        "description": ("Um relógio de ponteiros feito de linha de costura: um pano escuro de trama fina com uma "
                        "volta de alinhavo, pontos em cruz nas horas e uma cruz dupla colorida às 12. Os ponteiros "
                        "são fios esticados que saem de um botão de quatro furos: o das horas é um fio grosso e "
                        "torcido na cor escolhida, o dos minutos é um fio fino e claro. Os segundos são uma "
                        "agulhinha que corre por dentro do alinhavo puxando um rabinho de linha. 1 widget redondo "
                        "embaixo e 5 cores (carmim, mostarda, anil, musgo e rosa), cada uma com o seu pano. No "
                        "Always On ficam só as cruzes das horas e os fios em traço fino."),
        "categories": ["Minimalistas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(trama(), "trama", reduz=False)
    save(pontos(), "pontos")
    save(cruz_topo(), "cruz")
    save(cruz_topo_sombra(), "cruz_sombra")
    save(ambient(), "ambient")
    save(cruz_topo(linha=1.8), "cruz_ambient")
    (hh, hb, ht), dh = fio(9.5, 108, 16, no=4)
    (mh, mb, mt), dm = fio(4.4, 168, 20, no=3)
    for nome, im in (("hora_halo", hh), ("hora", hb), ("hora_torcao", ht),
                     ("minuto_halo", mh), ("minuto", mb), ("minuto_torcao", mt)):
        save(im, nome)
    save(fio_ambient(8, 108, 16, no=4)[0], "hora_ambient")
    save(fio_ambient(4.4, 168, 20, no=3)[0], "minuto_ambient")
    ag, ln, ds = agulha()
    save(ag, "agulha")
    save(ln, "agulha_linha")
    save(botao(), "botao")
    save(botao_ambient(), "botao_ambient")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(dh, dm, ds)
    # mantém o espaço de widget já gerado por tools/complicacoes.py
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
