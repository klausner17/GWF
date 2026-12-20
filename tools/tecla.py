"""Gera a face Tecla: digital clássico, máquina de escrever.

Uma folha de papel creme sai do rolo de borracha de uma máquina de escrever antiga, com
corpo laqueado e um filete dourado. A hora está datilografada na folha, com tipos de
máquina (Courier 10 Pitch, da Bitstream, de uso livre): cada tipo tem a tinta um pouco
irregular e fica um tiquinho torto, como numa máquina de verdade. Acima da hora, a data
está batida na metade vermelha da fita. Embaixo da hora ficam a guia dos tipos e a fita;
a cada 15 segundos uma haste de tipo sobe, bate na fita e volta (0,4 s). Na frente da
máquina, duas teclas redondas são os widgets: a da esquerda mostra um dado (passos) e a
da direita é o atalho de app.
As opções de cor trocam a tinta da fita e a laca do corpo. No Always On só ficam a hora
e a data em cinza, no fundo preto, sem nada se mexer.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/tecla.py
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "tecla"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 4            # desenha em 4x e reduz (bordas suaves)
W = 450
C = W / 2
FONTE = "/usr/share/fonts/X11/Type1/c0583bt_.pfb"   # Courier 10 Pitch Bold (Bitstream, livre)

CORES = [  # (chave, pt, en, es, tinta, laca)
    ("cor_preto", "Preto clássico", "Classic black", "Negro clásico", "#ff1b1b20", "#ff17171a"),
    ("cor_verde", "Verde inglês", "British green", "Verde inglés", "#ff163c2a", "#ff1d3a2b"),
    ("cor_vinho", "Vinho", "Burgundy", "Vino", "#ff2b1519", "#ff4a1520"),
    ("cor_marinho", "Azul-marinho", "Navy", "Azul marino", "#ff1d2d68", "#ff1a2540"),
    ("cor_violeta", "Violeta", "Violet", "Violeta", "#ff47287e", "#ff2b2a31"),
]
NOME = ("Tecla", "Keystroke", "Tecla")
COR_CONFIG = ("Tinta e corpo", "Ink and body", "Tinta y cuerpo")
VERMELHO = (178, 34, 38)
CINZA = "#ffa4a4a4"
CINZA_DATA = (122, 122, 122)

# Papel, rolo e frente da máquina
PX1, PX2, PY2 = 90, 360, 252
ROLO_Y1, ROLO_Y2 = 244, 298
FRENTE_Y = 302
# Hora (tipos grandes) e data (tipos pequenos)
GW, GH, DPW = 52, 72, 30
HX, HY = (W - (4 * GW + DPW)) // 2, 132
DW, DH, DPTW = 22, 32, 14
DY = 90
# Haste de tipo: descansa atrás da frente, sobe até a fita
HASTE_X, HASTE_W, HASTE_H = 219, 12, 100
HASTE_Y0, HASTE_SOBE = 310, 72
FITA_X, FITA_Y, FITA_W, FITA_H = 199, 231, 52, 14


def k(v):
    return int(round(v * S))


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def ruido(w, h, semente, lo, hi, blur=1.2):
    rnd = random.Random(semente)
    m = Image.new("L", (w // 4 + 1, h // 4 + 1))
    m.putdata([rnd.randint(lo, hi) for _ in range(m.width * m.height)])
    return m.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur * S))


# ---------- tipos datilografados ----------

def tipo(ch, w, h, tam, semente, cor=(255, 255, 255), forte=1.0):
    """Um caractere batido à máquina: tinta irregular, um pouco torto e fora da linha."""
    rnd = random.Random(semente)
    f = ImageFont.truetype(FONTE, k(tam))
    m = Image.new("L", (k(w), k(h)), 0)
    d = ImageDraw.Draw(m)
    dy = rnd.uniform(-1.6, 1.6) if ch not in ":." else 0
    dx = rnd.uniform(-0.8, 0.8)
    d.text((k(w / 2 + dx), k(h / 2 + dy)), ch, font=f, fill=255, anchor="mm")
    m = m.rotate(rnd.uniform(-1.4, 1.4), resample=Image.BICUBIC, center=(k(w / 2), k(h / 2)))
    # a tinta espalha um pouco no papel
    m = m.filter(ImageFilter.GaussianBlur(S * 0.35)).point(lambda v: min(255, int(v * 1.25)))
    # tinta irregular: pontos mais fracos e um lado batido com menos força
    tex = ruido(k(w), k(h), semente + 7, 205, 255, 0.5)
    lado = Image.linear_gradient("L").rotate(rnd.choice([0, 90, 180, 270])).resize((k(w), k(h)))
    lado = lado.point(lambda v: int(255 - v * rnd.uniform(0.10, 0.22)))
    from PIL import ImageChops
    a = ImageChops.multiply(ImageChops.multiply(m, tex), lado)
    a = a.point(lambda v: min(255, int(v * 1.12 * forte)))
    img = Image.new("RGBA", m.size, cor + (0,))
    img.putalpha(a)
    return img


def fonte_xml(nome, pref, chars, w, h, wp):
    linhas = []
    for c in chars:
        res = {":": "dp", ".": "pt"}.get(c, c)
        linhas.append(f'      <Character name="{c}" resource="{pref}_{res}" width="{wp if c in ":." else w}" height="{h}"/>')
    return f'    <BitmapFont name="{nome}">\n' + "\n".join(linhas) + "\n    </BitmapFont>"


# ---------- máquina ----------

def corpo():
    """Sombreado da laca (sem tinta): vinheta, brilho em cima e o filete dourado."""
    img = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    a = Image.new("L", (k(W), k(W)), 0)
    d = ImageDraw.Draw(a)
    for i in range(60, 0, -1):
        r = 240 * i / 60
        d.ellipse([k(C - r), k(C - r + 20), k(C + r), k(C + r + 20)], fill=int(170 * (i / 60) ** 2.2))
    img.putalpha(a)
    # brilho da laca: faixa larga e suave na parte de baixo, refletindo a luz de cima
    luz = Image.new("L", (k(W), k(W)), 0)
    ImageDraw.Draw(luz).ellipse([k(60), k(330), k(390), k(470)], fill=34)
    luz = luz.filter(ImageFilter.GaussianBlur(k(22)))
    branco = Image.new("RGBA", (k(W), k(W)), (255, 255, 255, 0))
    branco.putalpha(luz)
    img.alpha_composite(branco)
    d = ImageDraw.Draw(img)
    d.ellipse([k(17), k(17), k(W - 17), k(W - 17)], outline=(201, 164, 84, 230), width=k(2))
    d.ellipse([k(23), k(23), k(W - 23), k(W - 23)], outline=(201, 164, 84, 120), width=k(1))
    return img


def papel():
    """Folha creme com fibras leves e sombra no corpo; some atrás do rolo."""
    w, h = k(W), k(PY2 + 12)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sombra = Image.new("L", (w, h), 0)
    ImageDraw.Draw(sombra).rectangle([k(PX1 + 4), 0, k(PX2 + 6), k(PY2 + 4)], fill=150)
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(5)))
    sp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sp.putalpha(sombra)
    img.alpha_composite(sp)
    folha = Image.new("RGBA", (k(PX2 - PX1), k(PY2)), (241, 234, 216, 255))
    fib = ruido(folha.width, folha.height, 3, 0, 26, 0.4)
    escuro = Image.new("RGBA", folha.size, (120, 100, 70, 0))
    escuro.putalpha(fib)
    folha.alpha_composite(escuro)
    # a folha curva para dentro do rolo: escurece embaixo e nas bordas
    g = Image.new("L", folha.size, 0)
    gd = ImageDraw.Draw(g)
    for i in range(k(34)):
        gd.line([(0, folha.height - 1 - i), (folha.width, folha.height - 1 - i)], fill=int(70 * (1 - i / k(34)) ** 1.6))
    for i in range(k(10)):
        v = int(40 * (1 - i / k(10)) ** 1.5)
        gd.line([(i, 0), (i, folha.height)], fill=v)
        gd.line([(folha.width - 1 - i, 0), (folha.width - 1 - i, folha.height)], fill=v)
    sh = Image.new("RGBA", folha.size, (70, 50, 30, 0))
    sh.putalpha(g)
    folha.alpha_composite(sh)
    img.alpha_composite(folha, (k(PX1), 0))
    return img


def cromo(d, box, vertical=False, r=0):
    """Metal cromado: degradê com uma linha clara."""
    x1, y1, x2, y2 = [k(v) for v in box]
    n = (x2 - x1) if vertical else (y2 - y1)
    for i in range(n):
        f = i / max(1, n - 1)
        v = int(95 + 150 * math.exp(-((f - 0.3) / 0.16) ** 2) - 50 * f)
        v = max(40, min(250, v))
        c = (v, v, min(255, v + 6), 255)
        if vertical:
            d.line([(x1 + i, y1), (x1 + i, y2)], fill=c)
        else:
            d.line([(x1, y1 + i), (x2, y1 + i)], fill=c)


def maquina():
    """Barra do papel com os roletes, rolo de borracha e os botões das pontas."""
    img = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # barra do papel, perto do topo
    sombra = Image.new("L", img.size, 0)
    ImageDraw.Draw(sombra).rectangle([k(66), k(68), k(384), k(78)], fill=140)
    for x in (150, 300):
        ImageDraw.Draw(sombra).rounded_rectangle([k(x - 8), k(60), k(x + 10), k(84)], radius=k(5), fill=150)
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(3)))
    s = Image.new("RGBA", img.size, (0, 0, 0, 0))
    s.putalpha(sombra)
    img.alpha_composite(s)
    cromo(d, (64, 62, 386, 72))
    for x in (150, 300):
        d.rounded_rectangle([k(x - 9), k(56), k(x + 9), k(78)], radius=k(5), fill=(32, 30, 30, 255))
        d.rounded_rectangle([k(x - 6), k(58), k(x - 2), k(76)], radius=k(2), fill=(70, 66, 64, 255))
    # rolo de borracha
    y1, y2 = ROLO_Y1, ROLO_Y2
    sombra = Image.new("L", img.size, 0)
    ImageDraw.Draw(sombra).rounded_rectangle([k(46), k(y1 + 4), k(404), k(y2 + 8)], radius=k(12), fill=170)
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(5)))
    s = Image.new("RGBA", img.size, (0, 0, 0, 0))
    s.putalpha(sombra)
    img.alpha_composite(s)
    n = k(y2 - y1)
    for i in range(n):
        f = i / (n - 1)
        v = int(14 + 52 * math.exp(-((f - 0.28) / 0.13) ** 2) + 10 * math.exp(-((f - 0.8) / 0.08) ** 2))
        d.line([(k(60), k(y1) + i), (k(390), k(y1) + i)], fill=(v, v, v + 2, 255))
    # pontas do rolo e botões cromados com estrias
    for x1, x2 in ((40, 62), (388, 410)):
        cromo(d, (x1, y1 + 2, x2, y2 - 2), r=4)
        for x in range(x1 + 3, x2 - 1, 4):
            d.line([(k(x), k(y1 + 4)), (k(x), k(y2 - 4))], fill=(60, 60, 64, 160), width=k(1))
    for x1, x2 in ((60, 66), (384, 390)):
        cromo(d, (x1, y1 - 3, x2, y2 + 3), vertical=True)
    return img


def guia():
    """Guia cromada dos tipos, com a janela onde aparece a fita."""
    img = Image.new("RGBA", (k(80), k(30)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    sombra = Image.new("L", img.size, 0)
    ImageDraw.Draw(sombra).rounded_rectangle([k(4), k(6), k(76), k(28)], radius=k(6), fill=150)
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(2)))
    s = Image.new("RGBA", img.size, (0, 0, 0, 0))
    s.putalpha(sombra)
    img.alpha_composite(s)
    corpo_ = Image.new("RGBA", img.size, (0, 0, 0, 0))
    cromo(ImageDraw.Draw(corpo_), (0, 0, 80, 30))
    m = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(m)
    md.rounded_rectangle([k(2), k(3), k(78), k(26)], radius=k(6), fill=255)
    md.rectangle([k(14), k(7), k(66), k(22)], fill=0)
    corpo_.putalpha(m)
    img.alpha_composite(corpo_)
    # marca de alinhamento em cima da janela
    d.polygon([(k(37), k(3)), (k(43), k(3)), (k(40), k(7))], fill=(40, 40, 44, 255))
    return img


def fita(metade):
    """Metade da fita: 'tinta' (branca, vira a cor da tinta) ou 'vermelha'."""
    img = Image.new("RGBA", (k(FITA_W), k(FITA_H)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    hh = FITA_H / 2
    if metade == "tinta":
        d.rectangle([0, 0, k(FITA_W), k(hh)], fill=(255, 255, 255, 255))
    else:
        d.rectangle([0, k(hh), k(FITA_W), k(FITA_H)], fill=VERMELHO + (255,))
        for x in range(0, FITA_W, 3):
            d.line([(k(x), k(hh)), (k(x), k(FITA_H))], fill=(140, 20, 26, 110), width=k(1))
    return img


def haste():
    """Haste de tipo cromada com o tipo escuro na ponta."""
    img = Image.new("RGBA", (k(HASTE_W), k(HASTE_H)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cromo(d, (2, 12, HASTE_W - 2, HASTE_H), vertical=True)
    d.rounded_rectangle([0, 0, k(HASTE_W), k(14)], radius=k(2), fill=(46, 44, 44, 255))
    d.rectangle([k(2), k(2), k(4), k(12)], fill=(110, 108, 106, 255))
    return img


def frente():
    """Sombreado da frente da máquina (a laca vem do PartDraw): borda, filete e teclas."""
    h = W - FRENTE_Y
    img = Image.new("RGBA", (k(W), k(h)), (0, 0, 0, 0))
    a = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(a)
    for i in range(50, 0, -1):
        r = 250 * i / 50
        d.ellipse([k(C - r), k(-80 - r * 0.2), k(C + r), k(h + r)], fill=int(150 * (i / 50) ** 2.4))
    img.putalpha(a)
    d = ImageDraw.Draw(img)
    # aresta de cima: brilho fino e sombra
    d.rectangle([0, 0, k(W), k(2)], fill=(255, 255, 255, 46))
    d.rectangle([0, k(2), k(W), k(4)], fill=(0, 0, 0, 90))
    # filete dourado
    for x1, x2 in ((60, 206), (244, 390)):
        d.line([(k(x1), k(12)), (k(x2), k(12))], fill=(201, 164, 84, 220), width=k(2))
    # fenda por onde sobe a haste
    d.rounded_rectangle([k(214), k(3), k(236), k(9)], radius=k(2), fill=(0, 0, 0, 200))
    # teclas redondas: aro cromado e tampa escura côncava
    for cx, cy, r in ((148, 358, 46), (302, 358, 32)):
        cy -= FRENTE_Y
        sm = Image.new("L", img.size, 0)
        ImageDraw.Draw(sm).ellipse([k(cx - r - 1), k(cy - r + 4), k(cx + r + 3), k(cy + r + 8)], fill=190)
        sm = sm.filter(ImageFilter.GaussianBlur(k(4)))
        s = Image.new("RGBA", img.size, (0, 0, 0, 0))
        s.putalpha(sm)
        img.alpha_composite(s)
        aro = Image.new("RGBA", img.size, (0, 0, 0, 0))
        cromo(ImageDraw.Draw(aro), (cx - r, cy - r, cx + r, cy + r))
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).ellipse([k(cx - r), k(cy - r), k(cx + r), k(cy + r)], fill=255)
        aro.putalpha(m)
        img.alpha_composite(aro)
        ri = r - 4
        for i in range(k(ri), 4, -1):
            f = i / k(ri)
            v = int(16 + 20 * f ** 3)
            d.ellipse([k(cx) - i, k(cy) - i + int(k(1) * (1 - f)), k(cx) + i, k(cy) + i], fill=(v, v, v + 2, 255))
    return img


# ---------- XML ----------

def hora(tint):
    return f'''      <DigitalClock x="0" y="0" width="450" height="450">
        <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="{HX}" y="{HY}" width="{4 * GW + DPW}" height="{GH}" tintColor="{tint}">
          <BitmapFont family="tipo" size="{GH}"/>
        </TimeText>
      </DigitalClock>'''


def data(fonte):
    return f'''      <PartText x="125" y="{DY}" width="200" height="{DH}">
        <Text align="CENTER">
          <BitmapFont family="{fonte}" size="{DH}">
            <Template>%s.%s<Parameter expression="[DAY]"/><Parameter expression="[MONTH]"/></Template>
          </BitmapFont>
        </Text>
      </PartText>'''


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    t = "([SECOND_MILLISECOND] % 15)"
    batida = f"sin(clamp(({t} - 4) / 0.4, 0, 1) * 3.14159)"
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Tecla: digital clássico, máquina de escrever.
     Gerado por tools/tecla.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
{fonte_xml("tipo", "t", "0123456789:", GW, GH, DPW)}
{fonte_xml("data", "d", "0123456789.", DW, DH, DPTW)}
{fonte_xml("data_amb", "a", "0123456789.", DW, DH, DPTW)}
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Máquina, folha e hora datilografada -->
    <Group name="maquina" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Rectangle x="0" y="0" width="450" height="450">
          <Fill color="[CONFIGURATION.accent.1]"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="corpo"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="{PY2 + 12}">
        <Image resource="papel"/>
      </PartImage>
{data("data")}
{hora("[CONFIGURATION.accent.0]")}
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="rolo"/>
      </PartImage>
      <!-- fita: sobe um pouco quando a haste bate -->
      <PartImage x="{FITA_X}" y="{FITA_Y}" width="{FITA_W}" height="{FITA_H}" tintColor="[CONFIGURATION.accent.0]">
        <Transform target="y" value="{FITA_Y} - 4 * {batida}"/>
        <Image resource="fita_tinta"/>
      </PartImage>
      <PartImage x="{FITA_X}" y="{FITA_Y}" width="{FITA_W}" height="{FITA_H}">
        <Transform target="y" value="{FITA_Y} - 4 * {batida}"/>
        <Image resource="fita_vermelha"/>
      </PartImage>
      <PartImage x="185" y="{FITA_Y - 6}" width="80" height="30">
        <Image resource="guia"/>
      </PartImage>
      <!-- haste de tipo: a cada 15 s sobe, bate na fita e volta (0,4 s) -->
      <PartImage x="{HASTE_X}" y="{HASTE_Y0}" width="{HASTE_W}" height="{HASTE_H}">
        <Transform target="y" value="{HASTE_Y0} - {HASTE_SOBE} * {batida}"/>
        <Image resource="haste"/>
      </PartImage>
      <!-- frente da máquina, na frente da haste -->
      <PartDraw x="0" y="{FRENTE_Y}" width="450" height="{W - FRENTE_Y}">
        <Rectangle x="0" y="0" width="450" height="{W - FRENTE_Y}">
          <Fill color="[CONFIGURATION.accent.1]"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="0" y="{FRENTE_Y}" width="450" height="{W - FRENTE_Y}">
        <Image resource="frente"/>
      </PartImage>
    </Group>
    <!-- Always On: só a hora e a data em cinza, nada se mexe -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{data("data_amb")}
{hora(CINZA)}
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
  </Scene>
</WatchFace>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_destaque">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
    linhas.append(f'  <string name="espaco_0">{("Esquerda", "Left", "Izquierda")[i]}</string>')
    linhas.append(f'  <string name="espaco_1">{("Atalho de app", "App shortcut", "Acceso directo")[i]}</string>')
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
        "name": "Tecla",
        "style": "Digital clássico, máquina de escrever",
        "description": ("Uma máquina de escrever antiga, de corpo laqueado com filete dourado. A hora está "
                        "datilografada numa folha creme que sai do rolo de borracha, com tipos de máquina de "
                        "tinta um pouco irregular, e a data vem acima, batida na metade vermelha da fita. A cada "
                        "15 segundos uma haste de tipo sobe, bate na fita e volta. Na frente da máquina, duas "
                        "teclas redondas: um widget e o atalho de app. As 5 opções trocam a tinta e a laca: "
                        "Preto clássico, Verde inglês, Vinho, Azul-marinho e Violeta. No Always On só a hora "
                        "e a data ficam em cinza, no fundo preto."),
        "categories": ["Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(corpo(), "corpo")
    save(papel(), "papel")
    save(maquina(), "rolo")
    save(guia(), "guia")
    save(fita("tinta"), "fita_tinta")
    save(fita("vermelha"), "fita_vermelha")
    save(haste(), "haste")
    save(frente(), "frente")
    for i, ch in enumerate("0123456789:"):
        res = "dp" if ch == ":" else ch
        save(tipo(ch, DPW if ch == ":" else GW, GH, 88, 100 + i), f"t_{res}")
    for i, ch in enumerate("0123456789."):
        res = "pt" if ch == "." else ch
        w = DPTW if ch == "." else DW
        save(tipo(ch, w, DH, 36, 200 + i, VERMELHO), f"d_{res}")
        save(tipo(ch, w, DH, 36, 200 + i, CINZA_DATA, 0.95), f"a_{res}")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml()
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
