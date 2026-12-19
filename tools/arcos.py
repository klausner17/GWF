#!/usr/bin/env python3
"""Gera a face Arcos: minimalista, dois arcos finos concêntricos e a hora digital no centro.

O arco de fora enche com os minutos (uma volta por hora) e o de dentro com as horas
(uma volta a cada 12 h). Doze pontinhos marcam as horas por dentro dos arcos. No
centro, a hora digital em traço leve: as horas em branco e os minutos na cor escolhida,
a mesma do arco dos minutos. Em cima, a data; embaixo, 1 widget (face minimalista).

O script desenha o fundo (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para o espaço de widget.

Uso:  python3 tools/arcos.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ID = "arcos"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, minutos, horas, arcos do Always On, minutos do Always On)
    ("cor_coral", "Coral", "Coral", "Coral", "#ffff7a5c", "#ffb85a45", "#ff7a3c2e", "#ffd07a62"),
    ("cor_menta", "Menta", "Mint", "Menta", "#ff5fe0b0", "#ff3f9c7a", "#ff2c6b54", "#ff6cc09c"),
    ("cor_azul", "Azul", "Blue", "Azul", "#ff74a9ff", "#ff4f76b8", "#ff36517e", "#ff7c9fd6"),
    ("cor_lavanda", "Lavanda", "Lavender", "Lavanda", "#ffb9a2ff", "#ff8170b8", "#ff584c7e", "#ffaa9ad6"),
    ("cor_areia", "Areia", "Sand", "Arena", "#ffeac690", "#ffa68c64", "#ff736146", "#ffc9ad84"),
]
NOME = ("Arcos", "Arcs", "Arcos")
COR_CONFIG = ("Cor", "Color", "Color")

# Arcos (diâmetros) e espessura
D_MIN, D_HORA, ESP = 388, 362, 8
D_MARCAS = 334
TRILHO = "#ff25272c"
HORA_COR = "#fff2f2f2"
DATA_COR = "#ff8c9098"

# Espaço do widget (o mesmo de SLOTS["arcos"] em complicacoes.py)
SLOT = (175, 284, 100, 76)


def fundo():
    """Grafite quase preto com um leve clarão no centro (atrás da hora)."""
    y, x = np.mgrid[0:W, 0:W].astype(np.float32)
    r = np.hypot(x - C, y - C) / C
    t = np.clip(1 - r, 0, 1) ** 1.6
    base = np.array([13, 14, 16], np.float32)
    centro = np.array([27, 28, 33], np.float32)
    img = base + (centro - base) * t[..., None]
    rng = np.random.default_rng(7)
    img += rng.normal(0, 0.8, img.shape[:2])[..., None]   # grão fino: evita faixas no degradê
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").save(RES / "drawable-nodpi/fundo.png")


def arco(d, cor, esp, fim, transform=None):
    tr = f'\n          <Transform target="endAngle" value="{transform}"/>' if transform else ""
    return f'''        <Arc centerX="{C}" centerY="{C}" width="{d}" height="{d}" startAngle="0" endAngle="{fim}">{tr}
          <Stroke color="{cor}" thickness="{esp}" cap="ROUND"/>
        </Arc>'''


MINUTOS = "[MINUTE] * 6"
HORAS = "[HOUR_0_11_MINUTE] * 30"


def marcas():
    out = []
    for i in range(12):
        a = math.radians(i * 30)
        s = 6 if i == 0 else 4
        x = C + D_MARCAS / 2 * math.sin(a) - s / 2
        y = C - D_MARCAS / 2 * math.cos(a) - s / 2
        cor = "#ff6a6e76" if i == 0 else "#ff3c3f46"
        out.append(f'        <Ellipse x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}"><Fill color="{cor}"/></Ellipse>')
    return "\n".join(out)


def hora(cor_h, cor_m, cor_p, peso, ambient):
    """Horas à direita da metade, dois pontos no meio e minutos à esquerda."""
    vis = ('<Variant mode="AMBIENT" target="alpha" value="255"/>', ' alpha="0"') if ambient else \
          ('<Variant mode="AMBIENT" target="alpha" value="0"/>', '')
    v, a = vis
    y, h, tam = 168, 104, 84
    return f'''    <DigitalClock x="0" y="0" width="{W}" height="{W}"{a}>
      {v}
      <TimeText format="hh" hourFormat="SYNC_TO_DEVICE" align="END" x="0" y="{y}" width="212" height="{h}">
        <Font family="SYNC_TO_DEVICE" size="{tam}" weight="{peso}" color="{cor_h}"/>
      </TimeText>
      <TimeText format="mm" hourFormat="SYNC_TO_DEVICE" align="START" x="238" y="{y}" width="212" height="{h}">
        <Font family="SYNC_TO_DEVICE" size="{tam}" weight="{peso}" color="{cor_m}"/>
      </TimeText>
    </DigitalClock>
    <PartDraw x="0" y="0" width="{W}" height="{W}"{a}>
      {v}
      <Ellipse x="221.5" y="200.5" width="7" height="7"><Fill color="{cor_p}"/></Ellipse>
      <Ellipse x="221.5" y="230.5" width="7" height="7"><Fill color="{cor_p}"/></Ellipse>
    </PartDraw>'''


def xml():
    opcoes = "\n".join(
        f'      <ColorOption id="{i}" displayName="{k}" colors="{m} {h} {a} {t}"/>'
        for i, (k, _, _, _, m, h, a, t) in enumerate(CORES))
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Arcos: minimalista. Gerado por tools/arcos.py (não edite à mão, exceto entre os marcadores de complicações). -->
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
      <PartDraw x="0" y="0" width="{W}" height="{W}">
{arco(D_MIN, TRILHO, ESP, 360)}
{arco(D_HORA, TRILHO, ESP, 360)}
{arco(D_MIN, "[CONFIGURATION.accent.0]", ESP, 0, MINUTOS)}
{arco(D_HORA, "[CONFIGURATION.accent.1]", ESP, 0, HORAS)}
{marcas()}
      </PartDraw>
      <PartText x="0" y="128" width="{W}" height="34">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="MEDIUM" color="{DATA_COR}">
            <Template>%s  %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: só os dois arcos em traço fino e apagado, a hora e a data. Nada se mexe. -->
    <Group name="ambiente" x="0" y="0" width="{W}" height="{W}" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartDraw x="0" y="0" width="{W}" height="{W}">
{arco(D_MIN, "[CONFIGURATION.accent.2]", 2, 0, MINUTOS)}
{arco(D_HORA, "[CONFIGURATION.accent.2]", 2, 0, HORAS)}
      </PartDraw>
      <PartText x="0" y="128" width="{W}" height="34">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="MEDIUM" color="#ff5c5f66">
            <Template>%s  %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
{hora(HORA_COR, "[CONFIGURATION.accent.0]", "#ff5a5e66", "LIGHT", False)}
{hora("#ffa8a8a8", "[CONFIGURATION.accent.3]", "#ff4a4d54", "THIN", True)}
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
  </Scene>
</WatchFace>
'''


GRADLE = '''plugins {
    alias(libs.plugins.android.application)
}

android {
    enableKotlin = false
    namespace = "io.github.gwf.%(id)s"
    compileSdk = 33

    defaultConfig {
        applicationId = "io.github.gwf.%(id)s"
        minSdk = 33
        targetSdk = 33
        versionCode = 1
        versionName = "0.1.0"
    }

    // Chave de debug fixa (no repositório), para que cada build novo instale por cima do anterior.
    signingConfigs {
        getByName("debug") {
            storeFile = rootProject.file("keystore/debug.keystore")
            storePassword = "android"
            keyAlias = "androiddebugkey"
            keyPassword = "android"
        }
    }

    buildTypes {
        debug {
            isMinifyEnabled = true
        }
        release {
            isMinifyEnabled = true
            // Mantém os recursos: a face é só XML + imagens.
            isShrinkResources = false
            // Troque pela sua chave antes de publicar na Play Store.
            signingConfig = signingConfigs.getByName("debug")
        }
    }
}
'''

MANIFEST = '''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

  <uses-feature android:name="android.hardware.type.watch" />

  <!-- Watch Face Format: a face não tem código, só recursos. -->
  <application
      android:label="@string/watch_face_name"
      android:hasCode="false">
    <meta-data
        android:name="com.google.android.wearable.standalone"
        android:value="true" />
    <property
        android:name="com.google.wear.watchface.format.version"
        android:value="1" />
  </application>
</manifest>
'''

INFO = '''<?xml version="1.0" encoding="utf-8"?>
<WatchFaceInfo>
  <Preview value="@drawable/preview" />
  <Editable value="true" />
</WatchFaceInfo>
'''


def strings(i):
    linhas = [f'  <string name="watch_face_name">{NOME[i]}</string>',
              f'  <string name="cor_destaque">{COR_CONFIG[i]}</string>']
    linhas += [f'  <string name="{c[0]}">{c[1 + i]}</string>' for c in CORES]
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
        "name": "Arcos",
        "style": "Digital minimalista, dois arcos",
        "description": "Fundo grafite e dois arcos finos em volta: o de fora enche com os minutos e o de dentro com as horas, "
                       "com doze pontinhos marcando as horas. No centro, a hora em traço leve, com os minutos na mesma cor do "
                       "arco. Data em cima e 1 widget embaixo. São 5 cores (coral, menta, azul, lavanda e areia), e no Always "
                       "On ficam só a hora e os arcos em traço fino.",
        "categories": ["Minimalistas"],
    }, ensure_ascii=False) + "\n")
    print("ok", ID)


if __name__ == "__main__":
    main()
