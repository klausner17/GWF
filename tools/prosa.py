#!/usr/bin/env python3
"""Gera a face Prosa: minimalista, a hora escrita por extenso num papel claro.

"dez" em cima, "e oito" embaixo na cor escolhida e, menor, "da manhã". Os textos vêm
de strings.xml (pt, en, es), então a face fala o idioma do relógio. O XML escolhe a
palavra certa com <Condition>: uma para cada hora (1 a 12), uma para cada minuto
(0 a 59) e uma para cada período do dia.

No Always On, o fundo fica preto e só a hora e os minutos ficam acesos, em traço leve.

O script desenha o fundo (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/prosa.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ID = "prosa"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
W = 450
C = W / 2

# (chave, pt, en, es, cor no papel, cor no Always On)
CORES = [
    ("cor_tinta", "Tinta", "Ink", "Tinta", "#ff27497a", "#ff8ea9d4"),
    ("cor_terracota", "Terracota", "Terracotta", "Terracota", "#ffa3452a", "#ffd69a82"),
    ("cor_musgo", "Musgo", "Moss", "Musgo", "#ff46642f", "#ffa3c08a"),
    ("cor_vinho", "Vinho", "Wine", "Vino", "#ff7a2742", "#ffcf93a6"),
    ("cor_grafite", "Grafite", "Graphite", "Grafito", "#ff45454a", "#ffb4b4ba"),
]
NOME = ("Prosa", "Prose", "Prosa")
COR_CONFIG = ("Cor", "Color", "Color")

PAPEL = (241, 235, 223)
TINTA = "#ff1f1c19"       # palavra da hora
APOIO = "#ff6b6358"       # período e data
AMB_HORA = "#ffcfcac1"

# ---------------------------------------------------------------- números por extenso

PT = "zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove".split()
PT_D = {20: "vinte", 30: "trinta", 40: "quarenta", 50: "cinquenta"}
EN = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
EN_D = {20: "twenty", 30: "thirty", 40: "forty", 50: "fifty"}
ES = ("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete "
      "dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete "
      "veintiocho veintinueve").split()
ES_D = {30: "treinta", 40: "cuarenta", 50: "cincuenta"}


def pt(n):
    if n < 20:
        return PT[n]
    d, u = divmod(n, 10)
    return PT_D[d * 10] + (f" e {PT[u]}" if u else "")


def en(n):
    if n < 20:
        return EN[n]
    d, u = divmod(n, 10)
    return EN_D[d * 10] + (f"-{EN[u]}" if u else "")


def es(n):
    if n < 30:
        return ES[n]
    d, u = divmod(n, 10)
    return ES_D[d * 10] + (f" y {ES[u]}" if u else "")


HORAS = {  # hora 1 a 12, no feminino em português
    "pt": ["uma", "duas"] + [pt(n) for n in range(3, 13)],
    "en": [en(n) for n in range(1, 13)],
    "es": ["una"] + [es(n) for n in range(2, 13)],
}


def minuto(lang, m):
    if lang == "pt":
        return "em ponto" if m == 0 else "e meia" if m == 30 else f"e {pt(m)}"
    if lang == "en":
        return "o\\'clock" if m == 0 else f"oh {en(m)}" if m < 10 else en(m)   # apóstrofo escapado (Android)
    return "en punto" if m == 0 else "y cuarto" if m == 15 else "y media" if m == 30 else f"y {es(m)}"


PERIODOS = [  # (chave, expressão, pt, en, es)
    ("periodo_madrugada", "[HOUR_0_23] < 6", "da madrugada", "at night", "de la madrugada"),
    ("periodo_manha", "[HOUR_0_23] < 12", "da manhã", "in the morning", "de la mañana"),
    ("periodo_tarde", "[HOUR_0_23] < 18", "da tarde", "in the afternoon", "de la tarde"),
    ("periodo_noite", "[HOUR_0_23] < 24", "da noite", "in the evening", "de la noche"),
]

LANGS = ["pt", "en", "es"]

# ---------------------------------------------------------------- desenho


def fundo():
    """Papel claro com grão bem fino e um leve escurecer na borda, como uma folha impressa."""
    y, x = np.mgrid[0:W, 0:W].astype(np.float32)
    r = np.hypot(x - C, y - C) / C
    sombra = np.clip(r - 0.75, 0, 1) * 30
    rng = np.random.default_rng(11)
    grao = rng.normal(0, 2.2, (W, W)).astype(np.float32)
    fibra = rng.normal(0, 1.0, (W // 3, W)).astype(np.float32).repeat(3, axis=0)[:W] * 0.8  # fibras horizontais leves
    base = np.array(PAPEL, np.float32)
    img = base[None, None, :] - sombra[..., None] + (grao + fibra)[..., None]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").save(RES / "drawable-nodpi/fundo.png")


# Posições do texto
Y_DATA, Y_FIO = 108, 150
Y_HORA, H_HORA = 160, 84
Y_MIN, H_MIN = 242, 50
Y_PER, H_PER = 292, 32


def texto(y, h, tam, peso, cor, chave, x=40, w=W - 80):
    return f'''            <PartText x="{x}" y="{y}" width="{w}" height="{h}">
              <Text align="CENTER" ellipsis="TRUE">
                <Font family="SYNC_TO_DEVICE" size="{tam}" weight="{peso}" color="{cor}"><![CDATA[{chave}]]></Font>
              </Text>
            </PartText>'''


def condicao(casos, corpo, recuo="      "):
    """casos = [(nome, expressão, chave)]. Uma Condition: o primeiro caso verdadeiro aparece."""
    ex = "\n".join(f'{recuo}    <Expression name="{n}"><![CDATA[{e}]]></Expression>' for n, e, _ in casos)
    cmp = "\n".join(f'{recuo}  <Compare expression="{n}">\n{corpo(k)}\n{recuo}  </Compare>' for n, _, k in casos)
    return f'''{recuo}<Condition>
{recuo}  <Expressions>
{ex}
{recuo}  </Expressions>
{cmp}
{recuo}</Condition>'''


def palavras(amb):
    hc = AMB_HORA if amb else TINTA
    mc = "[CONFIGURATION.accent.1]" if amb else "[CONFIGURATION.accent.0]"
    horas = [(f"h{n}", f"[HOUR_1_12] == {n}", f"hora_{n:02d}") for n in range(1, 13)]
    mins = [(f"m{m}", f"[MINUTE] == {m}", f"minuto_{m:02d}") for m in range(60)]
    partes = [
        condicao(horas, lambda k: texto(Y_HORA, H_HORA, 64, "LIGHT" if amb else "MEDIUM", hc, k)),
        condicao(mins, lambda k: texto(Y_MIN, H_MIN, 34, "LIGHT" if amb else "NORMAL", mc, k, 20, W - 40)),
    ]
    if not amb:
        per = [(k, e, k) for k, e, *_ in PERIODOS]
        partes.append(condicao(per, lambda k: texto(Y_PER, H_PER, 22, "NORMAL", APOIO, k)))
    return "\n".join(partes)


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{k}" colors="{p} {a}"/>'
                       for i, (k, _, _, _, p, a) in enumerate(CORES))
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Prosa: minimalista, a hora por extenso. Gerado por tools/prosa.py (não edite à mão, exceto entre os marcadores de complicações). -->
<WatchFace width="{W}" height="{W}">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <Group name="ativo" x="0" y="0" width="{W}" height="{W}">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="{W}" height="{W}">
        <Image resource="fundo"/>
      </PartImage>
      <PartText x="0" y="{Y_DATA}" width="{W}" height="30">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="20" weight="MEDIUM" color="{APOIO}">
            <Template>%s  %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
      <PartDraw x="0" y="0" width="{W}" height="{W}">
        <Line startX="{C - 18}" startY="{Y_FIO}" endX="{C + 18}" endY="{Y_FIO}">
          <Stroke color="[CONFIGURATION.accent.0]" thickness="3" cap="ROUND"/>
        </Line>
      </PartDraw>
{palavras(False)}
    </Group>
    <!-- Always On: fundo preto, só a hora e os minutos em traço leve. Nada se mexe. -->
    <Group name="ambiente" x="0" y="0" width="{W}" height="{W}" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{palavras(True)}
    </Group>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
  </Scene>
</WatchFace>
'''


GRADLE = (ROOT / "faces/arcos/build.gradle.kts").read_text().replace("io.github.gwf.arcos", "io.github.gwf.%(id)s")

MANIFEST = (ROOT / "faces/arcos/src/main/AndroidManifest.xml").read_text()

INFO = '''<?xml version="1.0" encoding="utf-8"?>
<WatchFaceInfo>
  <Preview value="@drawable/preview" />
  <Editable value="true" />
</WatchFaceInfo>
'''


def strings(i):
    lang = LANGS[i]
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_destaque">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
    linhas += [f'  <string name="hora_{n:02d}">{HORAS[lang][n - 1]}</string>' for n in range(1, 13)]
    linhas += [f'  <string name="minuto_{m:02d}">{minuto(lang, m)}</string>' for m in range(60)]
    linhas += [f'  <string name="{p[0]}">{p[2 + i]}</string>' for p in PERIODOS]
    return '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n' + "\n".join(linhas) + "\n</resources>\n"


def main():
    for p in ["drawable-nodpi", "raw", "xml", "values", "values-en", "values-es"]:
        (RES / p).mkdir(parents=True, exist_ok=True)
    fundo()
    (RES / "raw/watchface.xml").write_text(xml())
    (DIR / "build.gradle.kts").write_text(GRADLE % {"id": ID})
    (DIR / "src/main/AndroidManifest.xml").write_text(MANIFEST)
    (RES / "xml/watch_face_info.xml").write_text(INFO)
    for i, pasta in enumerate(["values", "values-en", "values-es"]):
        (RES / pasta / "strings.xml").write_text(strings(i))
    (DIR / "face.json").write_text(json.dumps({
        "name": "Prosa",
        "style": "Digital minimalista, hora por extenso",
        "description": "A hora escrita com palavras numa folha de papel claro: \"dez\" em cima, \"e oito\" embaixo na cor "
                       "escolhida e, menor, \"da manhã\". Fala o idioma do relógio (português, inglês ou espanhol). Data "
                       "discreta em cima, um fio de tinta e 1 widget embaixo. São 5 cores de tinta (azul, terracota, musgo, "
                       "vinho e grafite), e no Always On o papel some: fica só a hora por extenso, clara sobre o preto.",
        "categories": ["Minimalistas"],
    }, ensure_ascii=False) + "\n")
    print("ok", ID)


if __name__ == "__main__":
    main()
