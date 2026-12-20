#!/usr/bin/env python3
"""Gera a face Sorte: relógio digital divertido com um biscoito da sorte.

No alto, um biscoito da sorte dourado partido em duas metades, com a pontinha do papel da
sorte saindo do meio. Embaixo dele, a hora em algarismos com serifa cor de creme sobre um
fundo de laca (na cor escolhida), com um filete fino perto da borda. Logo abaixo da hora,
o papelzinho da sorte comprido traz a data. A cada 20 segundos o biscoito se abre um
pouco, o papel sobe e três estrelinhas piscam em volta (1,6 s), e tudo volta a ficar parado.
Embaixo, um widget e o atalho de app.
No Always On, fundo preto, contorno fino do biscoito, a hora em traço fino e a data.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/sorte.py
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "sorte"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cor de destaque, laca do fundo)
    ("cor_laca", "Laca vermelha", "Red lacquer", "Laca roja", "#ffee6a52", "#ff4a1216"),
    ("cor_jade", "Jade", "Jade", "Jade", "#ff62d3a0", "#ff0d3326"),
    ("cor_noite", "Noite", "Night", "Noche", "#ff78aef2", "#ff101d3c"),
    ("cor_ameixa", "Ameixa", "Plum", "Ciruela", "#ffd88ae0", "#ff301238"),
    ("cor_tinta", "Tinta e ouro", "Ink and gold", "Tinta y oro", "#ffe2b45e", "#ff1c1a18"),
]
NOME = ("Sorte", "Fortune", "Fortuna")
COR_CONFIG = ("Cor da laca", "Lacquer color", "Color de la laca")

FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"   # licença livre
PASSO, CH, DOIS = 48, 76, 24     # largura do algarismo, altura, largura dos dois pontos
Y_HORA = 170
BW, BH = 200, 112                # caixa de cada metade do biscoito
BX, BY = C - BW / 2, 52          # canto da caixa do biscoito
FENDA = 5                        # metade da abertura entre as metades (parado)
PAPEL = (122, 262, 206, 36)      # papel da data: x, y, largura, altura
Y_DATA = 265
PONTA = (16, 54)                 # pontinha do papel que sai do biscoito
ESTRELAS = [(112, 104, 20), (336, 84, 24), (298, 46, 14)]   # (x, y, tamanho)
CICLO, ABRE = 20, 1.6            # segundos


def k(v):
    return int(round(v * S))


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


# ---------------------------------------------------------------- fundo

def fundo():
    """Vinheta, brilho quente atrás do biscoito e pontinhos dourados (sem tintColor;
    vai por cima da cor da laca)."""
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    # brilho suave atrás do biscoito
    luz = Image.new("L", (W, W), 0)
    ImageDraw.Draw(luz).ellipse((C - 120, 20, C + 120, 190), fill=46)
    luz = luz.filter(ImageFilter.GaussianBlur(34))
    im.paste((255, 226, 170, 255), mask=luz)
    # pontinhos esparsos, como pó de ouro na laca
    rnd = random.Random(11)
    d = ImageDraw.Draw(im)
    for _ in range(70):
        a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(60, 215)
        x, y = C + r * math.cos(a), C + r * math.sin(a)
        if 100 < x < 350 and 150 < y < 300:
            continue
        s = rnd.choice((0.8, 1.0, 1.3))
        d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 220, 150, rnd.randint(30, 70)))
    # vinheta: escurece a borda
    vin = Image.new("L", (W, W), 0)
    dv = ImageDraw.Draw(vin)
    for i in range(90):
        r = 225 - i
        dv.ellipse((C - r, C - r, C + r, C + r), outline=int(150 * (1 - i / 90) ** 2.2), width=2)
    vin = vin.filter(ImageFilter.GaussianBlur(6))
    preto = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    preto.putalpha(vin)
    im.alpha_composite(preto)
    big = im.resize((k(W), k(W)), Image.BICUBIC)
    return big


def filete(larg=2.2, cor=(255, 255, 255, 255)):
    """Dois filetes finos perto da borda, como na tampa de uma caixa laqueada (tintColor)."""
    im, d = tela()
    for r, w in ((208, larg), (201, larg * 0.5)):
        d.ellipse((k(C - r), k(C - r), k(C + r), k(C + r)), outline=cor, width=k(w))
    return im


# ---------------------------------------------------------------- biscoito

CX, CY = BW / 2, 56   # centro do biscoito na caixa de cada metade


def forma_biscoito():
    """Máscara do biscoito inteiro (na caixa BW x BH, em 3x): o alto arredondado e,
    embaixo, as duas pontas dobradas com o vinco no meio."""
    m = Image.new("L", (k(BW), k(BH)), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((k(CX - 92), k(CY - 42), k(CX + 92), k(CY + 40)), fill=255)
    # o vinco embaixo, no meio
    d.polygon([(k(CX - 24), k(CY + 46)), (k(CX), k(CY + 4)), (k(CX + 24), k(CY + 46))], fill=0)
    return m.filter(ImageFilter.GaussianBlur(k(0.6))).point(lambda v: 255 if v > 110 else 0)


def fenda(lado):
    """Polígono que pega a metade esquerda ou direita, com a rachadura em zigue-zague."""
    zig = [(CX + 1, -2), (CX - 5, 18), (CX + 4, 34), (CX - 4, 52), (CX + 3, 66), (CX - 1, BH + 2)]
    if lado == "e":
        pts = [(-2, -2)] + zig + [(-2, BH + 2)]
    else:
        pts = [(BW + 2, -2)] + zig + [(BW + 2, BH + 2)]
    return [(k(x), k(y)) for x, y in pts]


def metade(lado, contorno=False):
    forma = forma_biscoito()
    corte = Image.new("L", forma.size, 0)
    ImageDraw.Draw(corte).polygon(fenda(lado), fill=255)
    m = Image.composite(forma, Image.new("L", forma.size, 0), corte)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if contorno:
        borda = m.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 128 else 0)
        miolo = m.filter(ImageFilter.MinFilter(3)).point(lambda v: 255 if v > 128 else 0)
        borda.paste(0, mask=miolo)
        im.paste((150, 132, 104, 255), mask=borda)
        return im
    # massa dourada: mais clara em cima, tostada embaixo e na borda
    grad = Image.new("RGBA", m.size)
    dg = ImageDraw.Draw(grad)
    for y in range(m.height):
        t = y / m.height
        dg.line((0, y, m.width, y), fill=(int(252 - 44 * t), int(212 - 70 * t), int(122 - 64 * t), 255))
    im.paste(grad, mask=m)
    d = ImageDraw.Draw(im)
    # tostado na borda
    miolo = m.filter(ImageFilter.MinFilter(k(3) | 1))
    aro = Image.composite(Image.new("L", m.size, 0), m, miolo)
    tost = Image.new("RGBA", m.size, (150, 84, 30, 255))
    im.paste(tost, mask=aro.point(lambda v: v * 150 // 255))
    # sombra embaixo das pontas dobradas e perto do vinco
    oco = Image.new("L", m.size, 0)
    do = ImageDraw.Draw(oco)
    do.ellipse((k(CX - 30), k(CY + 4), k(CX + 30), k(CY + 50)), fill=210)
    do.ellipse((k(CX - 98), k(CY + 14), k(CX - 30), k(CY + 50)), fill=120)
    do.ellipse((k(CX + 30), k(CY + 14), k(CX + 98), k(CY + 50)), fill=120)
    oco = oco.filter(ImageFilter.GaussianBlur(k(7)))
    oco = Image.composite(oco, Image.new("L", m.size, 0), m)
    im.paste((120, 62, 20, 255), mask=oco.point(lambda v: v * 170 // 255))
    corte_d = Image.new("RGBA", m.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(corte_d)
    # as bordas dobradas: curvas claras que saem do vinco e descem para as pontas
    def curva(p0, p1, p2, n=24):
        return [(k((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]),
                 k((1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
                for t in (i / n for i in range(n + 1))]
    for sx in (-1, 1):
        pts = ((CX + sx * 2, CY + 4), (CX + sx * 22, CY + 30), (CX + sx * 84, CY + 14))
        sombra_c = curva(*[(x, y + 3) for x, y in pts])
        dd.line(sombra_c, fill=(140, 74, 22, 200), width=k(3.4), joint="curve")
        dd.line(curva(*pts), fill=(255, 234, 176, 235), width=k(2.6), joint="curve")
    # brilho no alto
    dd.arc((k(CX - 80), k(CY - 38), k(CX + 80), k(CY + 20)), 222, 262, fill=(255, 244, 214, 170), width=k(3.4))
    # furinhos da massa
    rnd = random.Random(5 if lado == "e" else 8)
    for _ in range(26):
        x, y = rnd.uniform(CX - 80, CX + 80), rnd.uniform(CY - 34, CY + 20)
        dd.ellipse((k(x - 0.9), k(y - 0.9), k(x + 0.9), k(y + 0.9)), fill=(170, 104, 44, 120))
    corte_d.putalpha(Image.composite(corte_d.getchannel("A"), Image.new("L", m.size, 0), m))
    im.alpha_composite(corte_d)
    # borda da rachadura: um filete claro de massa partida
    rach = Image.new("L", m.size, 0)
    ImageDraw.Draw(rach).line(fenda(lado)[1:-1], fill=255, width=k(2.2))
    rach = Image.composite(rach, Image.new("L", m.size, 0), m)
    im.paste((252, 222, 160, 255), mask=rach)
    # sombra suave embaixo (dá volume sobre a laca)
    sombra = Image.new("L", m.size, 0)
    sombra.paste(m, (k(2), k(5)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(4))).point(lambda v: v * 150 // 255)
    fundo_s = Image.new("RGBA", m.size, (0, 0, 0, 0))
    fundo_s.paste((0, 0, 0, 255), mask=sombra)
    fundo_s.alpha_composite(im)
    return fundo_s


def ponta():
    """A pontinha do papel da sorte, saindo entre as metades."""
    w, h = PONTA
    im, d = tela(w, h)
    d.polygon([(k(3), k(2)), (k(w - 2), k(4)), (k(w - 3), k(h)), (k(2), k(h))], fill=(250, 244, 230, 255))
    d.line((k(5), k(12), k(w - 5), k(13)), fill=(196, 60, 52, 200), width=k(1.4))
    d.line((k(5), k(18), k(w - 7), k(19)), fill=(196, 60, 52, 150), width=k(1.2))
    return im


def papel():
    """O papel comprido da data, com sombra e as pontas cortadas meio tortas."""
    x, y, w, h = PAPEL
    pad = 8
    im, d = tela(w + 2 * pad, h + 2 * pad)
    pts = [(pad + 2, pad + 1), (pad + w - 1, pad), (pad + w - 3, pad + h), (pad, pad + h - 1)]
    sombra = Image.new("L", im.size, 0)
    ImageDraw.Draw(sombra).polygon([(k(px + 1.5), k(py + 3.5)) for px, py in pts], fill=170)
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(3)))
    im.paste((0, 0, 0, 255), mask=sombra)
    d = ImageDraw.Draw(im)
    d.polygon([(k(px), k(py)) for px, py in pts], fill=(250, 244, 230, 255))
    # leve sombreado de papel dobrado
    d.line((k(pad + 4), k(pad + h - 3), k(pad + w - 5), k(pad + h - 4)), fill=(224, 214, 192, 255), width=k(2))
    # estrelinhas vermelhas nas pontas
    for sx in (pad + 16, pad + w - 16):
        estrela(d, sx, pad + h / 2, 7, (196, 60, 52, 255))
    return im


def estrela(d, x, y, r, cor):
    pts = []
    for i in range(8):
        a = math.radians(i * 45 - 90)
        rr = r if i % 2 == 0 else r * 0.32
        pts.append((k(x + rr * math.cos(a)), k(y + rr * math.sin(a))))
    d.polygon(pts, fill=cor)


def brilhinho(t):
    im, d = tela(t, t)
    estrela(d, t / 2, t / 2, t / 2, (255, 255, 255, 255))
    return im


# ---------------------------------------------------------------- algarismos

def mascara_digito(ch, w):
    m = Image.new("L", (k(w), k(CH)), 0)
    dm = ImageDraw.Draw(m)
    if ch == ":":
        for y in (CH * 0.38, CH * 0.68):
            dm.ellipse((k(w / 2 - 5), k(y - 5), k(w / 2 + 5), k(y + 5)), fill=255)
    else:
        dm.text((k(w / 2), k(CH / 2 + 2)), ch, font=ImageFont.truetype(FONTE, k(66)), fill=255, anchor="mm")
    return m


def digito(ch, fino=False):
    w = DOIS if ch == ":" else PASSO
    m = mascara_digito(ch, w)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if fino:
        borda = m.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 128 else 0)
        miolo = m.filter(ImageFilter.MinFilter(3)).point(lambda v: 255 if v > 128 else 0)
        borda.paste(0, mask=miolo)
        im.paste((214, 204, 186, 255), mask=borda)
        return im
    sombra = Image.new("L", m.size, 0)
    sombra.paste(m, (k(1.5), k(3)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(1.4)))
    im.paste((0, 0, 0, 255), mask=sombra.point(lambda v: v * 210 // 255))
    grad = Image.new("RGBA", m.size)
    dg = ImageDraw.Draw(grad)
    for y in range(m.height):
        t = y / m.height
        dg.line((0, y, m.width, y), fill=(int(255 - 8 * t), int(248 - 20 * t), int(232 - 40 * t), 255))
    corpo = Image.new("RGBA", m.size, (0, 0, 0, 0))
    corpo.paste(grad, mask=m)
    im.alpha_composite(corpo)
    return im


# ---------------------------------------------------------------- XML e módulo

def env():
    """0 parado; sobe e desce (seno) nos primeiros ABRE segundos de cada CICLO."""
    t = f"([SECOND_MILLISECOND] % {CICLO})"
    return f"(clamp(({ABRE} - {t}) * 1000, 0, 1) * sin(clamp({t} / {ABRE}, 0, 1) * 3.14159))"


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    e = env()
    chars = "\n".join(f'      <Character name="{c}" resource="d_{n}" width="{DOIS if c == ":" else PASSO}" height="{CH}"/>'
                      for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")])
    chars_a = chars.replace('resource="d_', 'resource="f_')
    px = (CX - 1) / BW
    pw, ph = PONTA
    ponta_x, ponta_y = C - pw / 2 + 2, BY - 14
    estrelas = "\n".join(f'''      <PartImage x="{x - t / 2:.0f}" y="{y - t / 2:.0f}" width="{t}" height="{t}" tintColor="[CONFIGURATION.accent.0]" alpha="0">
        <Transform target="alpha" value="255 * clamp({e} * 1.6, 0, 1)"/>
        <Image resource="brilhinho_{t}"/>
      </PartImage>''' for x, y, t in ESTRELAS)
    px_, py_, pw_, ph_ = PAPEL
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Sorte: digital divertido, biscoito da sorte que se abre um pouco a cada 20 s.
     Gerado por tools/sorte.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
    <BitmapFont name="sorte">
{chars}
    </BitmapFont>
    <BitmapFont name="fina">
{chars_a}
    </BitmapFont>
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Laca na cor escolhida, brilho, filetes, biscoito e papel da data -->
    <Group name="mesa" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Rectangle x="0" y="0" width="450" height="450">
          <Fill color="[CONFIGURATION.accent.1]"/>
        </Rectangle>
      </PartDraw>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="fundo"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]" alpha="150">
        <Image resource="filete"/>
      </PartImage>
      <!-- A cada 20 s (1,6 s): o papel sobe, as metades se abrem e as estrelinhas piscam -->
      <PartImage x="{ponta_x:.0f}" y="{ponta_y:.0f}" width="{pw}" height="{ph}" angle="8">
        <Transform target="y" value="{ponta_y:.0f} - 10 * {e}"/>
        <Image resource="ponta"/>
      </PartImage>
      <PartImage x="{BX - FENDA:.0f}" y="{BY}" width="{BW}" height="{BH}" pivotX="{px:.3f}" pivotY="0.92">
        <Transform target="angle" value="-9 * {e}"/>
        <Image resource="biscoito_e"/>
      </PartImage>
      <PartImage x="{BX + FENDA:.0f}" y="{BY}" width="{BW}" height="{BH}" pivotX="{px:.3f}" pivotY="0.92">
        <Transform target="angle" value="9 * {e}"/>
        <Image resource="biscoito_d"/>
      </PartImage>
{estrelas}
      <PartImage x="{px_ - 8}" y="{py_ - 8}" width="{pw_ + 16}" height="{ph_ + 16}">
        <Image resource="papel"/>
      </PartImage>
      <PartText x="{px_ + 30}" y="{Y_DATA}" width="{pw_ - 60}" height="30">
        <Text align="CENTER" ellipsis="TRUE">
          <Font family="SYNC_TO_DEVICE" size="21" weight="BOLD" color="#ff6a1c1c">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: contorno do biscoito e a data apagada -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="{BX - FENDA:.0f}" y="{BY}" width="{BW}" height="{BH}">
        <Image resource="contorno_e"/>
      </PartImage>
      <PartImage x="{BX + FENDA:.0f}" y="{BY}" width="{BW}" height="{BH}">
        <Image resource="contorno_d"/>
      </PartImage>
      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="21" weight="MEDIUM" color="#ff9a9286">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
    <DigitalClock x="0" y="0" width="450" height="450">
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{Y_HORA}" width="450" height="{CH}">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <BitmapFont family="sorte" size="{CH}"/>
      </TimeText>
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{Y_HORA}" width="450" height="{CH}" alpha="0">
        <Variant mode="AMBIENT" target="alpha" value="255"/>
        <BitmapFont family="fina" size="{CH}"/>
      </TimeText>
    </DigitalClock>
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
        "name": "Sorte",
        "style": "Digital divertido, biscoito da sorte",
        "description": ("Um biscoito da sorte no pulso: no alto, o biscoito dourado partido em duas metades, "
                        "com a pontinha do papel da sorte saindo do meio. Embaixo, a hora em algarismos com "
                        "serifa cor de creme sobre um fundo de laca com pó de ouro e dois filetes finos perto "
                        "da borda, e o papelzinho da sorte comprido com a data. A cada 20 segundos o biscoito "
                        "se abre um pouquinho, o papel sobe e três estrelinhas piscam em volta, por pouco mais "
                        "de um segundo. Embaixo ficam um widget e o atalho de app. São 5 cores de laca: Laca "
                        "vermelha, Jade, Noite, Ameixa e Tinta e ouro. No Always On ficam só o contorno fino "
                        "do biscoito, a hora em traço fino e a data."),
        "categories": ["Divertidas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(fundo(), "fundo")
    save(filete(), "filete")
    for lado in ("e", "d"):
        save(metade(lado), f"biscoito_{lado}")
        save(metade(lado, contorno=True), f"contorno_{lado}")
    save(ponta(), "ponta")
    save(papel(), "papel")
    for _, _, t in ESTRELAS:
        save(brilhinho(t), f"brilhinho_{t}")
    for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")]:
        save(digito(c), f"d_{n}")
        save(digito(c, fino=True), f"f_{n}")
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
