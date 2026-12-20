#!/usr/bin/env python3
"""Gera a face Fatia: relógio digital divertido com uma pizza que vai sendo comida.

Uma pizza de 12 fatias numa tábua de madeira escura, com um prato de pedra no meio
onde ficam a data, a hora e os widgets. A cada 5 minutos some uma fatia (sobram
farelos na tábua); na hora cheia chega uma pizza inteira. A cada 12 segundos sobe
um pouco de vapor da fatia da vez (4 s de vapor, 8 s de pausa). A cor da cobertura
muda nas opções (o sabor). No Always On, fundo preto, a hora em traço fino, a data
e um arco fino que mostra quanto da pizza ainda sobra.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/fatia.py
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "fatia"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, cobertura, texto)
    ("cor_calabresa", "Calabresa", "Pepperoni", "Pepperoni", "#ffc23a28", "#ffffb08a"),
    ("cor_pimentao", "Pimentão", "Green pepper", "Pimiento", "#ff3f8f3a", "#ffaee28e"),
    ("cor_azeitona", "Azeitona", "Olive", "Aceituna", "#ff4a3448", "#ffd8bfe6"),
    ("cor_cogumelo", "Cogumelo", "Mushroom", "Champiñón", "#ff9a7350", "#ffecd0a6"),
    ("cor_cebola", "Cebola roxa", "Red onion", "Cebolla morada", "#ff9a3c8e", "#fff2aee8"),
]
NOME = ("Fatia", "Slice", "Porción")
COR_CONFIG = ("Sabor", "Flavor", "Sabor")

FONTE = "/usr/share/fonts/opentype/inter/Inter-Black.otf"   # licença livre (OFL)
PASSO, CH, DOIS = 42, 72, 18     # largura do algarismo, altura, largura dos dois pontos
Y_DATA = 124
Y_HORA = 160
R_PRATO = 132
R_QUEIJO = 194                   # fim do queijo, começo da borda
R_BORDA = 213                    # fim da borda da pizza
R_VAPOR = 165                    # onde nasce o vapor (meio da fatia)
VAPOR_CICLO, VAPOR_DUR = 12, 4

random.seed(17)


def k(v):
    return int(round(v * S))


def tela(w=W, h=W, cor=(0, 0, 0, 0)):
    im = Image.new("RGBA", (k(w), k(h)), cor)
    return im, ImageDraw.Draw(im)


def reduz(img):
    return img.resize((img.width // S, img.height // S), Image.LANCZOS)


def save(img, name, ja_reduzida=False):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    (img if ja_reduzida else reduz(img)).save(p)


def polar(a_graus, r):
    a = math.radians(a_graus)
    return C + r * math.sin(a), C - r * math.cos(a)


# ---------------------------------------------------------------- tábua e prato

def tabua():
    """Tábua de madeira escura em tábuas verticais, com veios e vinheta (1x, opaca)."""
    im = Image.new("RGB", (W, W), (40, 25, 16))
    d = ImageDraw.Draw(im)
    larg = 75
    for i, x0 in enumerate(range(-20, W, larg)):
        tom = [(44, 28, 18), (38, 24, 15), (47, 30, 19), (41, 26, 16)][i % 4]
        d.rectangle((x0, 0, x0 + larg, W), fill=tom)
        for _ in range(34):
            x = x0 + random.uniform(4, larg - 4)
            amp = random.uniform(1, 4)
            fase = random.uniform(0, 6)
            cor = tuple(max(0, c + random.choice((-8, -5, 5, 7))) for c in tom)
            pts = [(x + amp * math.sin(y / random.uniform(30, 60) + fase), y) for y in range(0, W + 6, 6)]
            d.line(pts, fill=cor, width=1)
        d.line((x0, 0, x0, W), fill=(22, 13, 8), width=2)
    # vinheta
    v = Image.new("L", (W, W), 0)
    ImageDraw.Draw(v).ellipse((-60, -60, W + 60, W + 60), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(60))
    escuro = Image.new("RGB", (W, W), (10, 6, 4))
    return Image.composite(im, escuro, v)


def prato():
    """Prato de pedra escura no centro, com sombra na pizza."""
    tam = 2 * R_PRATO + 40
    im, d = tela(tam, tam)
    c = tam / 2
    sombra = Image.new("L", im.size, 0)
    ImageDraw.Draw(sombra).ellipse((k(c - R_PRATO + 3), k(c - R_PRATO + 7), k(c + R_PRATO + 3), k(c + R_PRATO + 7)), fill=170)
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(6)))
    im.paste((0, 0, 0, 255), mask=sombra)
    d.ellipse((k(c - R_PRATO), k(c - R_PRATO), k(c + R_PRATO), k(c + R_PRATO)), fill=(52, 55, 60, 255))
    r2 = R_PRATO - 8
    d.ellipse((k(c - r2), k(c - r2), k(c + r2), k(c + r2)), fill=(30, 32, 36, 255))
    r3 = R_PRATO - 14
    d.ellipse((k(c - r3), k(c - r3), k(c + r3), k(c + r3)), fill=(25, 27, 31, 255))
    # brilho fino na borda de cima
    d.arc((k(c - R_PRATO + 2), k(c - R_PRATO + 2), k(c + R_PRATO - 2), k(c + R_PRATO - 2)),
          200, 320, fill=(92, 96, 104, 255), width=k(1.5))
    return im


# ---------------------------------------------------------------- pizza

def pizza():
    im, d = tela()
    # sombra na tábua
    sombra = Image.new("L", im.size, 0)
    ImageDraw.Draw(sombra).ellipse((k(C - R_BORDA + 2), k(C - R_BORDA + 6), k(C + R_BORDA + 2), k(C + R_BORDA + 6)), fill=200)
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(5)))
    im.paste((0, 0, 0, 255), mask=sombra)
    # borda (massa)
    d.ellipse((k(C - R_BORDA), k(C - R_BORDA), k(C + R_BORDA), k(C + R_BORDA)), fill=(196, 132, 62, 255))
    d.ellipse((k(C - R_BORDA + 4), k(C - R_BORDA + 3), k(C + R_BORDA - 4), k(C + R_BORDA - 5)), fill=(222, 162, 84, 255))
    for _ in range(90):  # pontinhos tostados
        a = random.uniform(0, 360)
        x, y = polar(a, random.uniform(R_QUEIJO + 4, R_BORDA - 3))
        r = random.uniform(1.2, 3.2)
        d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), fill=(130, 74, 30, random.randint(120, 220)))
    # molho na beirada do queijo
    rm = R_QUEIJO + 2
    d.ellipse((k(C - rm), k(C - rm), k(C + rm), k(C + rm)), fill=(176, 52, 30, 255))
    # queijo
    rq = R_QUEIJO - 2
    d.ellipse((k(C - rq), k(C - rq), k(C + rq), k(C + rq)), fill=(246, 206, 112, 255))
    for _ in range(150):  # queijo derretido mais claro
        a = random.uniform(0, 360)
        x, y = polar(a, random.uniform(110, rq - 8))
        rx, ry = random.uniform(6, 16), random.uniform(4, 11)
        d.ellipse((k(x - rx), k(y - ry), k(x + rx), k(y + ry)), fill=(253, 226, 146, 255))
    for _ in range(60):  # pontos dourados
        a = random.uniform(0, 360)
        x, y = polar(a, random.uniform(110, rq - 6))
        r = random.uniform(2, 5)
        d.ellipse((k(x - r), k(y - r), k(x + r), k(y + r)), fill=(214, 150, 60, random.randint(110, 190)))
    # cortes das 12 fatias
    for i in range(12):
        x0, y0 = polar(i * 30, 100)
        x1, y1 = polar(i * 30, R_BORDA - 1)
        d.line((k(x0), k(y0), k(x1), k(y1)), fill=(150, 98, 40, 230), width=k(2.2))
        d.line((k(x0 + 1), k(y0 + 1), k(x1 + 1), k(y1 + 1)), fill=(255, 238, 180, 120), width=k(1))
    return im


def coberturas():
    """Rodelas da cobertura: uma imagem branca (pintada pelo tintColor) e uma de luz e sombra."""
    cor, dc = tela()
    luz, dl = tela()
    for i in range(12):
        for a_rel, r in ((7.5, 152), (19, 176), (22, 135), (11, 178)):
            a = i * 30 + a_rel + random.uniform(-2, 2)
            x, y = polar(a, r + random.uniform(-3, 3))
            raio = random.uniform(9.5, 12)
            dc.ellipse((k(x - raio), k(y - raio), k(x + raio), k(y + raio)), fill=(255, 255, 255, 255))
            # sombra embaixo e à direita, dentro da rodela
            dl.arc((k(x - raio + 1), k(y - raio + 1), k(x + raio - 1), k(y + raio - 1)), 0, 150,
                   fill=(0, 0, 0, 90), width=k(2.6))
            for _ in range(4):
                px, py = x + random.uniform(-raio * 0.55, raio * 0.55), y + random.uniform(-raio * 0.55, raio * 0.55)
                s = random.uniform(0.8, 1.6)
                dl.ellipse((k(px - s), k(py - s), k(px + s), k(py + s)), fill=(0, 0, 0, 60))
            hx, hy = x - raio * 0.4, y - raio * 0.45
            dl.ellipse((k(hx - 2.6), k(hy - 1.6), k(hx + 2.6), k(hy + 1.6)), fill=(255, 255, 255, 120))
    return cor, luz


def setor(i, r0=118, r1=226):
    """Máscara (3x) do setor da fatia i, de 30*i a 30*(i+1) graus a partir das 12 horas."""
    m = Image.new("L", (k(W), k(W)), 0)
    dm = ImageDraw.Draw(m)
    # PIL conta o ângulo a partir das 3 horas, no sentido horário
    dm.pieslice((k(C - r1), k(C - r1), k(C + r1), k(C + r1)), i * 30 - 90 - 0.4, i * 30 - 60 + 0.4, fill=255)
    dm.ellipse((k(C - r0), k(C - r0), k(C + r0), k(C + r0)), fill=0)
    return m


def comida(i, fundo):
    """O que fica no lugar da fatia i depois de comida: a tábua, farelos e uma mancha de gordura."""
    base = fundo.convert("RGBA").resize((k(W), k(W)), Image.BICUBIC)
    d = ImageDraw.Draw(base)
    rng = random.Random(100 + i)
    # mancha de gordura
    a = i * 30 + 15
    x, y = polar(a, 168)
    mancha = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(mancha).ellipse((k(x - 26), k(y - 18), k(x + 26), k(y + 18)), fill=(150, 96, 40, 40))
    mancha = mancha.filter(ImageFilter.GaussianBlur(k(6)))
    base.alpha_composite(mancha)
    for _ in range(9):  # farelos
        aa = i * 30 + rng.uniform(4, 26)
        fx, fy = polar(aa, rng.uniform(140, 205))
        r = rng.uniform(1.2, 2.6)
        d.ellipse((k(fx - r), k(fy - r), k(fx + r), k(fy + r)), fill=(206, 146, 70, 255))
    m = setor(i)
    out = Image.new("RGBA", base.size, (0, 0, 0, 0))
    out.paste(base, mask=m)
    out = reduz(out)
    caixa = out.getbbox()
    return out.crop(caixa), caixa


def vapor():
    im, d = tela(16, 40)
    pts = [(7 + 4 * math.sin(t / 5), 38 - t) for t in range(0, 37)]
    # sombra morna embaixo, para o vapor aparecer em cima do queijo claro
    d.line([(k(x + 1.5), k(y + 1)) for x, y in pts], fill=(120, 70, 20, 150), width=k(4.5), joint="curve")
    im = im.filter(ImageFilter.GaussianBlur(k(1.2)))
    d = ImageDraw.Draw(im)
    d.line([(k(x), k(y)) for x, y in pts], fill=(255, 255, 255, 255), width=k(3.2), joint="curve")
    return im.filter(ImageFilter.GaussianBlur(k(0.6)))


# ---------------------------------------------------------------- algarismos

def digito(ch, fino=False):
    w = DOIS if ch == ":" else PASSO
    fonte = ImageFont.truetype(FONTE, k(66))
    m = Image.new("L", (k(w), k(CH)), 0)
    ImageDraw.Draw(m).text((k(w / 2), k(CH / 2)), ch, font=fonte, fill=255, anchor="mm")
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if fino:
        borda = m.filter(ImageFilter.MaxFilter(5)).point(lambda v: 255 if v > 128 else 0)
        miolo = m.filter(ImageFilter.MinFilter(5)).point(lambda v: 255 if v > 128 else 0)
        borda.paste(0, mask=miolo)
        im.paste((190, 176, 146, 255), mask=borda)
        return im
    # cantos arredondados (como queijo derretido): borra e corta de novo
    m = m.filter(ImageFilter.GaussianBlur(k(1.2))).point(lambda v: 255 if v > 110 else 0)
    sombra = Image.new("L", m.size, 0)
    sombra.paste(m, (k(1.5), k(3)))
    sombra = sombra.filter(ImageFilter.GaussianBlur(k(1.2)))
    im.paste((8, 6, 4, 255), mask=sombra.point(lambda v: v * 200 // 255))
    grad = Image.new("RGBA", m.size)
    dg = ImageDraw.Draw(grad)
    for y in range(m.height):
        t = y / m.height
        dg.line((0, y, m.width, y), fill=(255, int(248 - 40 * t), int(222 - 92 * t), 255))
    corpo = Image.new("RGBA", m.size, (0, 0, 0, 0))
    corpo.paste(grad, mask=m)
    im.alpha_composite(corpo)
    return im


# ---------------------------------------------------------------- XML e módulo

def xml(caixas):
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    fontes = []
    for nome, pref in (("queijo", "d"), ("fina", "f")):
        chars = "\n".join(f'      <Character name="{n}" resource="{pref}_{n}" width="{PASSO}" height="{CH}"/>'
                          for n in range(10))
        chars += f'\n      <Character name=":" resource="{pref}_dp" width="{DOIS}" height="{CH}"/>'
        fontes.append(f'    <BitmapFont name="{nome}">\n{chars}\n    </BitmapFont>')
    comidas = []
    for i, (x0, y0, x1, y1) in enumerate(caixas):
        comidas.append(f'''      <PartImage x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" alpha="0">
        <Transform target="alpha" value="255 * clamp(([MINUTE] - {5 * i + 4.5}) * 1000, 0, 1)"/>
        <Image resource="comida_{i}"/>
      </PartImage>''')
    # vapor: sobe da fatia da vez (a próxima a ser comida)
    ang = f"((floor([MINUTE] / 5) * 30 + 15) * {math.pi / 180:.6f})"
    vapores = []
    for j, (dx, atraso, sobe) in enumerate(((-13, 0.0, 30), (0, 0.5, 38), (13, 1.0, 30))):
        t = f"(([SECOND_MILLISECOND] + {VAPOR_CICLO} - {atraso}) % {VAPOR_CICLO})"
        p = f"clamp({t} / {VAPOR_DUR - 1}, 0, 1)"
        vapores.append(f'''      <PartImage x="0" y="0" width="16" height="40" alpha="0">
        <Transform target="x" value="{C - 8 + dx} + {R_VAPOR} * sin({ang})"/>
        <Transform target="y" value="{C - 36} - {R_VAPOR} * cos({ang}) - {sobe} * {p}"/>
        <Transform target="alpha" value="235 * sin({p} * 3.14159) * clamp(({VAPOR_DUR - 1} - {t}) * 1000, 0, 1)"/>
        <Image resource="vapor"/>
      </PartImage>''')
    fp = 2 * R_PRATO + 40
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Fatia: digital divertido, uma pizza que vai sendo comida (uma fatia a cada 5 minutos).
     Gerado por tools/fatia.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
{chr(10).join(fontes)}
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Tábua, pizza, cobertura (na cor do sabor), fatias comidas, vapor e o prato -->
    <Group name="mesa" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="tabua"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="pizza"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="cobertura"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="cobertura_luz"/>
      </PartImage>
      <!-- Uma fatia some a cada 5 minutos; na hora cheia a pizza volta inteira -->
{chr(10).join(comidas)}
      <!-- Vapor: 4 s subindo da fatia da vez, 8 s de pausa -->
{chr(10).join(vapores)}
      <PartImage x="{int(C - fp / 2)}" y="{int(C - fp / 2)}" width="{fp}" height="{fp}">
        <Image resource="prato"/>
      </PartImage>
      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="BOLD" color="[CONFIGURATION.accent.1]">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: data apagada e um arco fino com o quanto sobra da pizza -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartDraw x="0" y="0" width="450" height="450">
        <Arc centerX="225" centerY="225" width="400" height="400" startAngle="0" endAngle="360">
          <Transform target="startAngle" value="floor([MINUTE] / 5) * 30"/>
          <Stroke color="#ff6e5a3e" thickness="3" cap="ROUND"/>
        </Arc>
      </PartDraw>
      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="MEDIUM" color="#ff8c8474">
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
        <BitmapFont family="queijo" size="{CH}"/>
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
        "name": "Fatia",
        "style": "Digital divertido, pizza",
        "description": ("Uma pizza de 12 fatias numa tábua de madeira, com um prato escuro no meio onde ficam a "
                        "data, a hora em algarismos cor de queijo e os widgets. A cada 5 minutos alguém come uma "
                        "fatia (sobram farelos na tábua) e, na hora cheia, chega uma pizza inteira: dá para ver "
                        "de relance quanto da hora já passou. A cada 12 segundos sobe um vapor da fatia da vez. "
                        "São 5 sabores, que mudam a cor da cobertura: Calabresa, Pimentão, Azeitona, Cogumelo e "
                        "Cebola roxa. No Always On ficam só a hora em traço fino, a data e um arco fino com o "
                        "que sobra da pizza."),
        "categories": ["Divertidas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    fundo = tabua()
    save(fundo, "tabua", ja_reduzida=True)
    save(pizza(), "pizza")
    cor, luz = coberturas()
    save(cor, "cobertura")
    save(luz, "cobertura_luz")
    caixas = []
    for i in range(12):
        img, caixa = comida(i, fundo)
        save(img, f"comida_{i}", ja_reduzida=True)
        caixas.append(caixa)
    save(vapor(), "vapor")
    save(prato(), "prato")
    for c, n in [(str(i), str(i)) for i in range(10)] + [(":", "dp")]:
        save(digito(c), f"d_{n}")
        save(digito(c, fino=True), f"f_{n}")
    xp = RES / "raw/watchface.xml"
    xp.parent.mkdir(parents=True, exist_ok=True)
    antigo = xp.read_text() if xp.exists() else ""
    novo = xml(caixas)
    if "<!-- complicacoes:inicio" in antigo:
        ini = antigo.index("    <!-- complicacoes:inicio")
        fim = antigo.index("<!-- complicacoes:fim -->") + len("<!-- complicacoes:fim -->")
        novo = novo.replace("    <!-- complicacoes:inicio -->\n    <!-- complicacoes:fim -->", antigo[ini:fim])
    xp.write_text(novo)
    print("ok", ID)


if __name__ == "__main__":
    main()
