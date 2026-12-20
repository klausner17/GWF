"""Gera a face Ponto: digital minimalista, painel de pontos que acende.

A tela é um painel escuro de pontinhos apagados, numa grade de 10 px, que some devagar
perto da borda redonda. A hora acende alguns desses pontos: cada algarismo tem 5 × 7
pontos e cai exatamente em cima da grade, como um letreiro de pontos. Os dois-pontos
respiram uma vez por segundo. Em cima fica a data e embaixo um widget.
No Always On a grade apaga e a hora fica só com anéis finos em cinza.

O script desenha as imagens (Pillow), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/ponto.py
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ID = "ponto"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 4            # desenha em 4x e reduz (bordas suaves)
W = 450
C = W / 2
P = 10           # passo da grade: centros dos pontos em 10 * i + 5

CORES = [  # (chave, pt, en, es, aceso, grade)
    ("cor_ambar", "Âmbar", "Amber", "Ámbar", "#ffffb23a", "#ff4a3414"),
    ("cor_verde", "Verde", "Green", "Verde", "#ff62f08e", "#ff163f27"),
    ("cor_ciano", "Ciano", "Cyan", "Cian", "#ff56d6ff", "#ff123a48"),
    ("cor_vermelho", "Vermelho", "Red", "Rojo", "#ffff6a55", "#ff471a15"),
    ("cor_branco", "Branco", "White", "Blanco", "#fff0f0f0", "#ff353535"),
]
NOME = ("Ponto", "Dot", "Punto")
COR_CONFIG = ("Cor dos pontos", "Dot color", "Color de los puntos")

# Algarismos de 5 × 7 pontos (desenho nosso, traço de letreiro).
DIGITOS = {
    "0": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
}
COLS, ROWS = 6, 7               # 5 colunas acesas + 1 de espaço
GW, GH = COLS * P, ROWS * P     # 60 × 70 px por algarismo
X_HORA = 100                    # coluna 0 da hora (múltiplo de 10: cai na grade)
Y_HORA = 180                    # linha 0 da hora
X_DP = X_HORA + 2 * GW          # dois-pontos na coluna 12, centro da tela (x = 225)
X_MIN = X_DP + 2 * P            # minutos começam na coluna 14
Y_DATA = 138
R_ACESO = 4.0                   # raio do ponto aceso
R_GRADE = 1.6                   # raio do pontinho apagado


def k(v):
    return int(round(v * S))


def save(img, name):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    img.resize((img.width // S, img.height // S), Image.LANCZOS).save(p)


def pontos(w, h, celulas, estilo):
    """Imagem w × h (1x) com um ponto em cada célula (coluna, linha) acesa."""
    m = Image.new("L", (k(w), k(h)), 0)
    d = ImageDraw.Draw(m)
    for c, r in celulas:
        cx, cy = k(c * P + P / 2), k(r * P + P / 2)
        if estilo == "aceso":
            rr = k(R_ACESO)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=255)
        else:  # anel fino para o Always On
            rr, t = k(3.4), k(1.1)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=255, width=t)
    if estilo == "aceso":
        # Brilho suave em volta de cada ponto, como um LED.
        halo = m.filter(ImageFilter.GaussianBlur(k(1.6))).point(lambda v: int(v * 0.55))
        m = ImageChops.lighter(m, halo)
        cor = (255, 255, 255)
    else:
        cor = (156, 156, 160)
    img = Image.new("RGBA", m.size, cor + (0,))
    img.putalpha(m)
    return img


def celulas(ch):
    return [(c, r) for r, linha in enumerate(DIGITOS[ch]) for c, v in enumerate(linha) if v == "1"]


DP_CEL = [(0, 2), (0, 4)]


def grade():
    """Pontinhos apagados em toda a tela, sumindo perto da borda (cor pelo tintColor)."""
    m = Image.new("L", (k(W), k(W)), 0)
    d = ImageDraw.Draw(m)
    rr = k(R_GRADE)
    for i in range(W // P):
        for j in range(W // P):
            x, y = i * P + P / 2, j * P + P / 2
            dist = math.hypot(x - C, y - C)
            a = 1.0 - min(max((dist - 150) / 52, 0), 1)
            if a <= 0:
                continue
            cx, cy = k(x), k(y)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=int(255 * a))
    img = Image.new("RGBA", m.size, (255, 255, 255, 0))
    img.putalpha(m)
    return img


def fonte_xml(nome, pref):
    chars = "\n".join(
        f'      <Character name="{c}" resource="{pref}_{c}" width="{GW}" height="{GH}"/>' for c in "0123456789")
    return f'    <BitmapFont name="{nome}">\n{chars}\n    </BitmapFont>'


def hora(fonte, tint):
    t = f' tintColor="{tint}"' if tint else ""
    return f'''      <DigitalClock x="0" y="0" width="450" height="450">
        <TimeText format="hh" hourFormat="SYNC_TO_DEVICE" align="START" x="{X_HORA}" y="{Y_HORA}" width="{2 * GW}" height="{GH}"{t}>
          <BitmapFont family="{fonte}" size="{GH}"/>
        </TimeText>
      </DigitalClock>
      <DigitalClock x="0" y="0" width="450" height="450">
        <TimeText format="mm" align="START" x="{X_MIN}" y="{Y_HORA}" width="{2 * GW}" height="{GH}"{t}>
          <BitmapFont family="{fonte}" size="{GH}"/>
        </TimeText>
      </DigitalClock>'''


def data(cor):
    return f'''      <PartText x="0" y="{Y_DATA}" width="450" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="21" weight="BOLD" color="{cor}">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>'''


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))
    # Dois-pontos respiram: acesos no segundo par, quase apagados no ímpar, com rampa curta.
    resp = "90 + 165 * clamp(abs(([SECOND_MILLISECOND] % 2) - 1) * 4 - 1.5, 0, 1)"
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Ponto: digital minimalista, painel de pontos que acende.
     Gerado por tools/ponto.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
{fonte_xml("aceso", "a")}
{fonte_xml("anel", "n")}
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Painel: pontinhos apagados na cor escura da opção, e a hora acesa por cima -->
    <Group name="painel" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.1]">
        <Image resource="grade"/>
      </PartImage>
{data("[CONFIGURATION.accent.0]")}
{hora("aceso", "[CONFIGURATION.accent.0]")}
      <PartImage x="{X_DP}" y="{Y_HORA}" width="{P}" height="{GH}" tintColor="[CONFIGURATION.accent.0]">
        <Transform target="alpha" value="{resp}"/>
        <Image resource="a_dp"/>
      </PartImage>
    </Group>
    <!-- Always On: sem grade, a hora em anéis finos cinza e a data -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{data("#ff7a7a7e")}
{hora("anel", "")}
      <PartImage x="{X_DP}" y="{Y_HORA}" width="{P}" height="{GH}">
        <Image resource="n_dp"/>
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
    linhas.append(f'  <string name="espaco_0">{("Embaixo", "Bottom", "Abajo")[i]}</string>')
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
        "name": "Ponto",
        "style": "Digital minimalista, painel de pontos",
        "description": ("Um painel escuro de pontinhos apagados, como um letreiro de LED desligado. A hora "
                        "acende alguns desses pontos: cada algarismo tem 5 por 7 pontos e cai certinho em cima "
                        "da grade. Os dois-pontos respiram uma vez por segundo. Em cima fica a data e embaixo "
                        "um widget. São 5 cores de pontos: Âmbar, Verde, Ciano, Vermelho e Branco. No Always "
                        "On a grade apaga e a hora fica só com anéis finos em cinza."),
        "categories": ["Minimalistas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(grade(), "grade")
    for ch in DIGITOS:
        save(pontos(GW, GH, celulas(ch), "aceso"), f"a_{ch}")
        save(pontos(GW, GH, celulas(ch), "anel"), f"n_{ch}")
    save(pontos(P, GH, DP_CEL, "aceso"), "a_dp")
    save(pontos(P, GH, DP_CEL, "anel"), "n_dp")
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
