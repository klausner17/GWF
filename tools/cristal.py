"""Gera a face Cristal: digital clássico, relógio de cristal líquido dos anos 80.

Uma caixa de resina escura com um visor de cristal líquido no meio, como os relógios
digitais de pulso de antigamente. Os algarismos são de 7 segmentos, um pouco inclinados, e
os segmentos apagados aparecem bem de leve atrás ("88:88"), como num LCD de verdade. Em
cima do visor ficam o dia da semana e o dia do mês; ao lado da hora, os segundos em
algarismos menores. Os dois-pontos piscam uma vez por segundo. Duas listras finas enfeitam
a caixa acima do visor, e embaixo dele ficam um widget e o atalho de app.
No Always On o visor apaga e só a hora e a data ficam em segmentos cinza, sem segundos.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/cristal.py
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "cristal"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 4            # desenha em 4x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, visor, tinta, listra)
    ("cor_verde", "Verde clássico", "Classic green", "Verde clásico", "#ffaebc9c", "#ff151b12", "#ffd9503f"),
    ("cor_prata", "Prata", "Silver", "Plata", "#ffc6c9c4", "#ff141618", "#ff4b8ad6"),
    ("cor_ambar", "Âmbar", "Amber", "Ámbar", "#ffdcb062", "#ff21150a", "#ff35b0a0"),
    ("cor_azul", "Luz azul", "Blue light", "Luz azul", "#ff74bddd", "#ff061b27", "#ffeab446"),
    ("cor_negativo", "Negativo", "Negative", "Negativo", "#ff111412", "#ffbff2a6", "#ffbff2a6"),
]
NOME = ("Cristal", "Crystal", "Cristal")
COR_CONFIG = ("Cor do visor", "Display color", "Color de la pantalla")

# Visor (janela de cristal líquido)
VX, VY, VW, VH = 64, 138, 322, 152
# Algarismos grandes (hora) e pequenos (segundos e dia)
GW, GH = 48, 80
SW, SH = 25, 42
DPW = 18
X_H = 90                 # horas: 2 algarismos
X_DP = X_H + 2 * GW      # dois-pontos
X_M = X_DP + DPW         # minutos
X_S = X_M + 2 * GW + 10  # segundos
Y_H = 196
Y_S = Y_H + GH - SH
Y_TOPO = 150             # linha de cima: dia da semana e dia do mês
INCL = math.tan(math.radians(6))

SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd",
       "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def k(v):
    return int(round(v * S))


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def segmentos(w, h, segs):
    """Polígonos (em 1x) dos segmentos de um algarismo w × h, já inclinados."""
    t = h * 0.115                 # espessura
    g = max(0.9, h * 0.014)       # folga entre segmentos
    mx = w * 0.15
    x1, x2 = mx, w - mx - 2
    y1, y3 = h * 0.06, h * 0.94
    y2 = (y1 + y3) / 2

    def horiz(y):
        a, b = x1 + g, x2 - g
        return [(a, y), (a + t / 2, y - t / 2), (b - t / 2, y - t / 2), (b, y), (b - t / 2, y + t / 2), (a + t / 2, y + t / 2)]

    def vert(x, ya, yb):
        a, b = ya + g, yb - g
        return [(x, a), (x + t / 2, a + t / 2), (x + t / 2, b - t / 2), (x, b), (x - t / 2, b - t / 2), (x - t / 2, a + t / 2)]

    p = {"a": horiz(y1), "g": horiz(y2), "d": horiz(y3),
         "f": vert(x1, y1, y2), "e": vert(x1, y2, y3), "b": vert(x2, y1, y2), "c": vert(x2, y2, y3)}
    return [[(x + (h / 2 - y) * INCL, y) for x, y in p[s]] for s in segs]


def mascara(w, h, polis):
    m = Image.new("L", (k(w), k(h)), 0)
    d = ImageDraw.Draw(m)
    for pol in polis:
        d.polygon([(k(x), k(y)) for x, y in pol], fill=255)
    return m


def branco(m, alfa=1.0):
    img = Image.new("RGBA", m.size, (255, 255, 255, 0))
    img.putalpha(m.point(lambda v: int(v * alfa)) if alfa < 1 else m)
    return img


def dois_pontos(w, h):
    q = h * 0.11
    cx = w / 2
    pol = []
    for cy in (h * 0.32, h * 0.68):
        sq = [(cx - q / 2, cy - q / 2), (cx + q / 2, cy - q / 2), (cx + q / 2, cy + q / 2), (cx - q / 2, cy + q / 2)]
        pol.append([(x + (h / 2 - y) * INCL, y) for x, y in sq])
    return pol


def rrect(d, box, r, **kw):
    d.rounded_rectangle([k(v) for v in box], radius=k(r), **kw)


def fundo():
    """Caixa de resina escura com moldura do visor, listras ficam em outra camada."""
    img = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    # resina: degradê radial suave
    for i in range(60, 0, -1):
        r = 225 * i / 60
        v = int(18 + 16 * (1 - i / 60) ** 0.8)
        d.ellipse([k(C - r), k(C - r), k(C + r), k(C + r)], fill=(v, v + 1, v + 3, 255))
    # aro externo levemente mais claro
    d.ellipse([k(8), k(8), k(W - 8), k(W - 8)], outline=(58, 60, 64, 255), width=k(3))
    d.ellipse([k(14), k(14), k(W - 14), k(W - 14)], outline=(10, 10, 12, 255), width=k(2))
    # botões nas laterais (decoração, podem ser cortados pela borda)
    for ang in (-62, 62, 118, 242):
        a = math.radians(ang)
        cx, cy = C + 204 * math.sin(a), C - 204 * math.cos(a)
        rr = 9
        d.ellipse([k(cx - rr), k(cy - rr), k(cx + rr), k(cy + rr)], fill=(70, 72, 76, 255), outline=(24, 24, 26, 255), width=k(2))
        d.ellipse([k(cx - 4), k(cy - 4), k(cx + 4), k(cy + 4)], fill=(108, 110, 114, 255))
    # moldura de metal escovado em volta do visor
    m = 14
    rrect(d, (VX - m - 3, VY - m - 3, VX + VW + m + 3, VY + VH + m + 3), 30, fill=(8, 8, 9, 255))
    rrect(d, (VX - m, VY - m, VX + VW + m, VY + VH + m), 27, fill=(96, 99, 104, 255))
    metal = Image.new("L", (k(W), k(W)), 0)
    md = ImageDraw.Draw(metal)
    for y in range(k(VY - m), k(VY + VH + m)):
        f = (y - k(VY - m)) / k(VH + 2 * m)
        md.line([(0, y), (k(W), y)], fill=int(150 - 80 * f))
    molde = Image.new("L", (k(W), k(W)), 0)
    rrect(ImageDraw.Draw(molde), (VX - m + 2, VY - m + 2, VX + VW + m - 2, VY + VH + m - 2), 25, fill=255)
    cor = Image.new("RGBA", (k(W), k(W)), (150, 153, 158, 255))
    cor.putalpha(Image.composite(metal, Image.new("L", metal.size, 0), molde))
    img.alpha_composite(cor)
    # fresta escura em volta do vidro
    rrect(d, (VX - 4, VY - 4, VX + VW + 4, VY + VH + 4), 16, fill=(6, 6, 7, 255))
    return img


def listras():
    """Duas listras finas acima do visor (cor pelo tintColor)."""
    img = Image.new("RGBA", (k(W), k(60)), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)
    for y, x1, x2 in ((18, 118, 332), (28, 142, 308)):
        d.rounded_rectangle([k(x1), k(y), k(x2), k(y + 4)], radius=k(2), fill=(255, 255, 255, 255))
    return img


def visor():
    """Forma do visor em branco (vira a cor da opção pelo tintColor)."""
    img = Image.new("RGBA", (k(VW), k(VH)), (255, 255, 255, 0))
    rrect(ImageDraw.Draw(img), (0, 0, VW, VH), 13, fill=(255, 255, 255, 255))
    return img


def vidro():
    """Camada sem tinta por cima do visor: sombra interna em cima e um reflexo leve."""
    w, h = k(VW), k(VH)
    forma = Image.new("L", (w, h), 0)
    rrect(ImageDraw.Draw(forma), (0, 0, VW, VH), 13, fill=255)
    # sombra interna: borda escura que desfoca para dentro, mais forte em cima
    borda = Image.new("L", (w, h), 0)
    bd = ImageDraw.Draw(borda)
    rrect(bd, (0, 0, VW, VH), 13, fill=255)
    rrect(bd, (5, 9, VW - 5, VH - 3), 10, fill=0)
    borda = borda.filter(ImageFilter.GaussianBlur(k(4)))
    sombra = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sombra.putalpha(Image.composite(borda.point(lambda v: int(v * 0.55)), Image.new("L", (w, h), 0), forma))
    # reflexo diagonal bem fraco no canto de cima à direita
    ref = Image.new("L", (w, h), 0)
    rd = ImageDraw.Draw(ref)
    rd.polygon([(k(VW * 0.58), 0), (k(VW * 0.80), 0), (k(VW * 0.62), k(VH)), (k(VW * 0.40), k(VH))], fill=26)
    rd.polygon([(k(VW * 0.84), 0), (k(VW * 0.88), 0), (k(VW * 0.70), k(VH)), (k(VW * 0.66), k(VH))], fill=18)
    ref = ref.filter(ImageFilter.GaussianBlur(k(3)))
    brilho = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    brilho.putalpha(Image.composite(ref, Image.new("L", (w, h), 0), forma))
    sombra.alpha_composite(brilho)
    return sombra


def fantasma():
    """Segmentos apagados (todos os "8") do visor, bem fracos; cor pelo tintColor."""
    img = Image.new("RGBA", (k(VW), k(VH)), (255, 255, 255, 0))

    def poe(x, y, w, h, polis):
        g = branco(mascara(w, h, polis), 0.085)
        img.alpha_composite(g, (k(x - VX), k(y - VY)))

    for x in (X_H, X_H + GW, X_M, X_M + GW):
        poe(x, Y_H, GW, GH, segmentos(GW, GH, SEG["8"]))
    for x in (X_S, X_S + SW):
        poe(x, Y_S, SW, SH, segmentos(SW, SH, SEG["8"]))
    poe(X_DP, Y_H, DPW, GH, dois_pontos(DPW, GH))
    return img


def fonte_xml(nome, pref, w, h):
    chars = "\n".join(
        f'      <Character name="{c}" resource="{pref}_{c}" width="{w}" height="{h}"/>' for c in "0123456789")
    return f'    <BitmapFont name="{nome}">\n{chars}\n    </BitmapFont>'


DH = 32                # altura da linha de cima


def hora(tint, segundos):
    s = f'''
      <DigitalClock x="0" y="0" width="450" height="450">
        <TimeText format="ss" align="START" x="{X_S}" y="{Y_S}" width="{2 * SW}" height="{SH}" tintColor="{tint}">
          <BitmapFont family="peq" size="{SH}"/>
        </TimeText>
      </DigitalClock>''' if segundos else ""
    return f'''      <DigitalClock x="0" y="0" width="450" height="450">
        <TimeText format="h" hourFormat="SYNC_TO_DEVICE" align="END" x="{X_H}" y="{Y_H}" width="{2 * GW}" height="{GH}" tintColor="{tint}">
          <BitmapFont family="seg" size="{GH}"/>
        </TimeText>
      </DigitalClock>
      <DigitalClock x="0" y="0" width="450" height="450">
        <TimeText format="mm" align="START" x="{X_M}" y="{Y_H}" width="{2 * GW}" height="{GH}" tintColor="{tint}">
          <BitmapFont family="seg" size="{GH}"/>
        </TimeText>
      </DigitalClock>{s}'''


def topo(cor):
    return f'''      <PartText x="{X_H}" y="{Y_TOPO}" width="150" height="{DH}">
        <Text align="START">
          <Font family="SYNC_TO_DEVICE" size="24" weight="BOLD" color="{cor}">
            <Template>%s<Parameter expression="[DAY_OF_WEEK_S]"/></Template>
          </Font>
        </Text>
      </PartText>
      <PartText x="{X_S + 2 * SW - 130}" y="{Y_TOPO}" width="130" height="{DH}">
        <Text align="END">
          <Font family="SYNC_TO_DEVICE" size="24" weight="BOLD" color="{cor}">
            <Template>%s<Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>'''


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]} {c[6]}"/>'
                       for i, c in enumerate(CORES))
    pisca = "255 * (1 - ([SECOND] % 2))"
    cinza = "#ff8a8f86"
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Cristal: digital clássico, relógio de cristal líquido dos anos 80.
     Gerado por tools/cristal.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
{fonte_xml("seg", "g", GW, GH)}
{fonte_xml("peq", "p", SW, SH)}
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Caixa, visor e hora acesa -->
    <Group name="relogio" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="fundo"/>
      </PartImage>
      <PartImage x="0" y="80" width="450" height="60" tintColor="[CONFIGURATION.accent.2]">
        <Image resource="listras"/>
      </PartImage>
      <PartImage x="{VX}" y="{VY}" width="{VW}" height="{VH}" tintColor="[CONFIGURATION.accent.0]">
        <Image resource="visor"/>
      </PartImage>
      <PartImage x="{VX}" y="{VY}" width="{VW}" height="{VH}" tintColor="[CONFIGURATION.accent.1]">
        <Image resource="fantasma"/>
      </PartImage>
{topo("[CONFIGURATION.accent.1]")}
{hora("[CONFIGURATION.accent.1]", True)}
      <PartImage x="{X_DP}" y="{Y_H}" width="{DPW}" height="{GH}" tintColor="[CONFIGURATION.accent.1]">
        <Transform target="alpha" value="{pisca}"/>
        <Image resource="g_dp"/>
      </PartImage>
      <PartImage x="{VX}" y="{VY}" width="{VW}" height="{VH}">
        <Image resource="vidro"/>
      </PartImage>
    </Group>
    <!-- Always On: sem caixa nem visor, hora e data em segmentos cinza, sem segundos -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{topo(cinza)}
{hora(cinza, False)}
      <PartImage x="{X_DP}" y="{Y_H}" width="{DPW}" height="{GH}" tintColor="{cinza}">
        <Image resource="g_dp"/>
      </PartImage>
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
        "name": "Cristal",
        "style": "Digital clássico, cristal líquido",
        "description": ("Um relógio digital de pulso dos anos 80: caixa de resina escura e um visor de cristal "
                        "líquido no meio, com moldura de metal. Os algarismos são de 7 segmentos, um pouco "
                        "inclinados, e os segmentos apagados aparecem bem de leve atrás, como num LCD de "
                        "verdade. Em cima ficam o dia da semana e o dia do mês, ao lado da hora os segundos "
                        "menores, e os dois-pontos piscam a cada segundo. Embaixo do visor há um widget e o "
                        "atalho de app. São 5 cores de visor: Verde clássico, Prata, Âmbar, Luz azul e "
                        "Negativo. No Always On o visor apaga e só a hora e a data ficam em segmentos cinza."),
        "categories": ["Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(fundo(), "fundo")
    save(listras(), "listras")
    save(visor(), "visor")
    save(vidro(), "vidro")
    save(fantasma(), "fantasma")
    for ch, segs in SEG.items():
        save(branco(mascara(GW, GH, segmentos(GW, GH, segs))), f"g_{ch}")
        save(branco(mascara(SW, SH, segmentos(SW, SH, segs))), f"p_{ch}")
    save(branco(mascara(DPW, GH, dois_pontos(DPW, GH))), "g_dp")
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
