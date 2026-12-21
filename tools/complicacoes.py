#!/usr/bin/env python3
"""Espaços de widget (complicações) das faces.

Cada face lista seus espaços em SLOTS. O script troca, no watchface.xml, o trecho
entre <!-- complicacoes:inicio --> e <!-- complicacoes:fim --> pelo XML gerado,
e acrescenta os nomes dos espaços em strings.xml.

Uso:  python3 tools/complicacoes.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TIPOS = "SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE SMALL_IMAGE EMPTY"
FRACAO = ("((clamp([COMPLICATION.RANGED_VALUE_VALUE], [COMPLICATION.RANGED_VALUE_MIN], [COMPLICATION.RANGED_VALUE_MAX])"
          " - [COMPLICATION.RANGED_VALUE_MIN]) / clamp([COMPLICATION.RANGED_VALUE_MAX] - [COMPLICATION.RANGED_VALUE_MIN], 1, 1000000000))")

# Estilo de cada face: cor do texto, cor do ícone/rótulo, cor do arco e do trilho, tamanho do texto, peso.
SLOTS = {
    "pulso": dict(texto="[CONFIGURATION.accent.0]", icone="#ff8a9099", arco="[CONFIGURATION.accent.0]", trilho="#ff23262b",
                  tam=28, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=116, y=292, w=106, h=84, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Direita", x=228, y=292, w=106, h=84, forma="caixa", padrao=("WATCH_BATTERY", "RANGED_VALUE")),
    ]),
    "pista": dict(texto="#ffffffff", icone="#ff9a9aa6", arco="[CONFIGURATION.accent.0]", trilho="#ff26262c",
                  tam=22, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=104, y=256, w=100, h=100, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Direita", x=246, y=256, w=100, h=100, forma="circulo", padrao=("WATCH_BATTERY", "RANGED_VALUE")),
    ]),
    "orbita": dict(texto="#ffe6e6e6", icone="#ff8c8c8c", arco="[CONFIGURATION.accent.0]", trilho="#ff262626",
                   tam=20, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Nove horas", x=52, y=192, w=96, h=66, forma="caixa", padrao=("WATCH_BATTERY", "RANGED_VALUE")),
        dict(id=1, nome="Seis horas", x=177, y=288, w=96, h=66, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
    ]),
    "vidro": dict(texto="#ffffffff", icone="#ccffffff", arco="#ffffffff", trilho="#40ffffff",
                  tam=20, peso="SEMI_BOLD", ambient=True, linha=True, slots=[
        dict(id=0, nome="Esquerda", x=98, y=362, w=120, h=48, forma="pilula", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Direita", x=232, y=362, w=120, h=48, forma="pilula", padrao=("WATCH_BATTERY", "SHORT_TEXT")),
    ]),
    "breu": dict(texto="[CONFIGURATION.accent.1]", icone="#ff4a4a4a", arco="[CONFIGURATION.accent.2]", trilho="#ff141414",
                 tam=24, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=116, y=296, w=106, h=84, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Direita", x=228, y=296, w=106, h=84, forma="caixa", padrao=("WATCH_BATTERY", "RANGED_VALUE")),
    ]),
    "bloco": dict(texto="#ff000000", icone="#ff000000", arco="#ff000000", trilho="#ffffffff",
                  tam=26, peso="BLACK", ambient=True, slots=[
        dict(id=0, nome="Azul", x=68, y=298, w=162, h=58, forma="faixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Verde", x=258, y=298, w=118, h=58, forma="faixa", padrao=("WATCH_BATTERY", "RANGED_VALUE")),
    ]),
    # Faces de esportes (tools/esportes.py): um espaço redondo para atalho do app favorito.
    "corrida": dict(texto="#ffffffff", icone="#ffd8e0d8", tam=20, peso="BOLD", slots=[
        dict(id=0, nome="Atalho de app", x=199, y=312, w=52, h=52, forma="app")]),
    "caminhada": dict(texto="#fff6f2e6", icone="#ffc9d6c4", tam=20, peso="BOLD", slots=[
        dict(id=0, nome="Atalho de app", x=201, y=392, w=48, h=48, forma="app")]),
    "ciclismo": dict(texto="#ffffffff", icone="#ff9a9ea8", arco="#ffffffff", trilho="#ff2c2f36",
                     tam=22, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=90, y=258, w=100, h=80, forma="caixa", padrao=("WATCH_BATTERY", "RANGED_VALUE")),
        dict(id=1, nome="Direita", x=260, y=258, w=100, h=80, forma="caixa", padrao=("SUNRISE_SUNSET", "SHORT_TEXT")),
        dict(id=2, nome="Atalho de app", x=199, y=272, w=52, h=52, forma="app")]),
    "mtb": dict(texto="#ffffffff", icone="#ffffe6d6", tam=20, peso="BOLD", slots=[
        dict(id=0, nome="Atalho de app", x=201, y=20, w=48, h=48, forma="app")]),
    "futebol": dict(texto="#ffffffff", icone="#ffffffff", tam=20, peso="BOLD", vazio="#99ffffff", slots=[
        dict(id=0, nome="Atalho de app", x=203, y=392, w=44, h=44, forma="app")]),
    "musculacao": dict(texto="#ffffffff", icone="#ffc8c8c8", arco="[CONFIGURATION.accent.0]", trilho="#ff2c2e34",
                       tam=19, peso="BOLD", ambient=True, linha=True, slots=[
        # anel em volta da borda: widget grande de progresso (vem primeiro, os outros ficam por cima)
        dict(id=2, nome="Anel", x=0, y=0, w=450, h=450, forma="anel", padrao=("WATCH_BATTERY", "RANGED_VALUE")),
        dict(id=0, nome="Atalho de app", x=201, y=22, w=48, h=48, forma="app"),
        # entre as anilhas, acima da barra: para o widget do app de música
        dict(id=1, nome="Música", x=140, y=222, w=170, h=46, forma="pilula", padrao=("EMPTY", "EMPTY"), dica=True)]),
    # Escalada (tools/escalada.py): widget às 9 e atalho de app às 6.
    "escalada": dict(texto="#fff4eee2", icone="#ff9aa0a8", arco="[CONFIGURATION.accent.0]", trilho="#ff30343b",
                     tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=74, y=190, w=96, h=70, forma="caixa", padrao=("WATCH_BATTERY", "RANGED_VALUE")),
        dict(id=1, nome="Atalho de app", x=199, y=296, w=52, h=52, forma="app")]),
    # Embarque (tools/embarque.py): dois painéis embaixo das placas e o atalho de app no pé.
    "embarque": dict(texto="#fff3ead6", icone="#ff8f9097", arco="[CONFIGURATION.accent.0]", trilho="#ff2c2d31",
                     tam=22, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=104, y=282, w=112, h=74, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Direita", x=234, y=282, w=112, h=74, forma="caixa", padrao=("WATCH_BATTERY", "RANGED_VALUE")),
        dict(id=2, nome="Atalho de app", x=201, y=366, w=48, h=48, forma="app")]),
    # Arcos (tools/arcos.py): minimalista, 1 widget embaixo da hora.
    "arcos": dict(texto="#ffe8e8ea", icone="#ff8c9098", arco="[CONFIGURATION.accent.0]", trilho="#ff25272c",
                  tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=175, y=284, w=100, h=76, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Prosa (tools/prosa.py): minimalista, papel claro, 1 widget embaixo do período.
    "prosa": dict(texto="#ff1f1c19", icone="#ff6b6358", arco="[CONFIGURATION.accent.0]", trilho="#ffd8cfbf",
                  tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=175, y=334, w=100, h=72, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Seixo (tools/seixo.py): minimalista analógico, areia clara, 1 widget às 6 horas.
    "seixo": dict(texto="#ff2a2724", icone="#ff6f6656", arco="[CONFIGURATION.accent.0]", trilho="#ffc6b99f",
                  tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=175, y=290, w=100, h=76, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Forma (tools/forma.py): minimalista analógico de formas geométricas, 1 widget redondo às 6 horas.
    "forma": dict(texto="#ffeee6d6", icone="#ff8c877e", arco="[CONFIGURATION.accent.0]", trilho="#ff34343a",
                  tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=180, y=280, w=90, h=90, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Fio (tools/fio.py): minimalista analógico de linha de costura, 1 widget redondo às 6 horas.
    "fio": dict(texto="#fff2e9d6", icone="#ff9c968a", arco="[CONFIGURATION.accent.0]", trilho="#40ffffff",
                tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=180, y=268, w=90, h=90, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Régua (tools/regua.py): minimalista digital, régua de minutos, 1 widget embaixo.
    "regua": dict(texto="[CONFIGURATION.accent.0]", icone="#ffa3a3aa", arco="[CONFIGURATION.accent.2]", trilho="#40ffffff",
                  tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=175, y=318, w=100, h=76, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Tinta (tools/tinta.py): minimalista analógico de pincelada, 1 widget redondo às 6 horas; texto na cor da tinta.
    "tinta": dict(texto="[CONFIGURATION.accent.1]", icone="[CONFIGURATION.accent.1]", arco="[CONFIGURATION.accent.2]",
                  trilho="#33808080", vazio="[CONFIGURATION.accent.1]", tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=180, y=284, w=90, h=90, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Mármore (tools/marmore.py): minimalista analógico de pedra, 1 widget redondo às 6 horas; texto na cor de texto.
    "marmore": dict(texto="[CONFIGURATION.accent.3]", icone="[CONFIGURATION.accent.3]", arco="[CONFIGURATION.accent.2]",
                    trilho="#33808080", vazio="[CONFIGURATION.accent.3]", tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=180, y=284, w=90, h=90, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Sombra (tools/sombra.py): minimalista digital de sombra longa, 1 widget embaixo; texto na cor da hora.
    "sombra": dict(texto="[CONFIGURATION.accent.1]", icone="[CONFIGURATION.accent.1]", arco="[CONFIGURATION.accent.1]",
                   trilho="#33000000", tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=175, y=300, w=100, h=76, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Binário (tools/binario.py): minimalista digital de hora em bits, 1 widget embaixo; texto na cor da hora.
    "binario": dict(texto="[CONFIGURATION.accent.3]", icone="[CONFIGURATION.accent.0]", arco="[CONFIGURATION.accent.0]",
                    trilho="[CONFIGURATION.accent.2]", tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=175, y=316, w=100, h=74, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Acervo (tools/acervo.py): 1 widget em pílula no pé do miolo escuro.
    "acervo": dict(texto="[CONFIGURATION.accent.1]", icone="[CONFIGURATION.accent.0]", arco="[CONFIGURATION.accent.0]",
                   trilho="#ff2a2a30", tam=20, peso="MEDIUM", ambient=True, linha=True, slots=[
        dict(id=0, nome="Embaixo", x=173, y=258, w=104, h=44, forma="pilula", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Guindaste (tools/guindaste.py): widget e atalho de app no tapume embaixo da laje.
    "guindaste": dict(texto="#fff1ece2", icone="[CONFIGURATION.accent.0]", arco="[CONFIGURATION.accent.0]",
                      trilho="#ff3a3a42", tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=128, y=341, w=100, h=56, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=256, y=343, w=52, h=52, forma="app")]),
    # Salto (tools/salto.py): minimalista de hora saltante, 1 widget embaixo.
    "salto": dict(texto="#fff1ece2", icone="#ffa3a3aa", arco="[CONFIGURATION.accent.0]", trilho="#40ffffff",
                  tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=175, y=286, w=100, h=76, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Couro (tools/couro.py): clássico analógico, widget às 9 e atalho de app às 6.
    "couro": dict(texto="#fff3e8d2", icone="#ffcbb894", arco="[CONFIGURATION.accent.1]", trilho="#66000000",
                  tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=78, y=190, w=96, h=70, forma="caixa", padrao=("WATCH_BATTERY", "RANGED_VALUE")),
        dict(id=1, nome="Atalho de app", x=199, y=292, w=52, h=52, forma="app")]),
    # Leque (tools/leque.py): clássico digital art déco, 2 quadros embaixo da hora e atalho de app.
    "leque": dict(texto="#ffece4d0", icone="#ffa89c84", arco="[CONFIGURATION.accent.0]", trilho="#ff2c2a26",
                  tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=106, y=292, w=108, h=70, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Direita", x=236, y=292, w=108, h=70, forma="caixa", padrao=("WATCH_BATTERY", "RANGED_VALUE")),
        dict(id=2, nome="Atalho de app", x=201, y=372, w=48, h=48, forma="app")]),
    # Delírio (tools/delirio.py): psicodélica, widget e atalho de app no portal, embaixo da hora.
    "delirio": dict(texto="#fffdf8ff", icone="[CONFIGURATION.accent.0]", arco="[CONFIGURATION.accent.0]", trilho="#ff2a2236",
                    tam=22, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=137, y=266, w=100, h=70, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=261, y=275, w=52, h=52, forma="app")]),
    # Tacada (tools/tacada.py): golfe analógico, widget às 3 e atalho de app às 6.
    "tacada": dict(texto="#fff3edde", icone="#ffb4c8b0", arco="[CONFIGURATION.accent.0]", trilho="#66000000",
                   tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Direita", x=276, y=190, w=96, h=70, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=199, y=292, w=52, h=52, forma="app")]),
    # Aquário (tools/aquario.py): widget e atalho de app em duas pedras na areia.
    "aquario": dict(texto="#fff2f6f8", icone="#ffa8b8c4", arco="[CONFIGURATION.accent.1]", trilho="#ff24282e",
                    tam=22, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=134, y=318, w=110, h=74, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=260, y=328, w=56, h=56, forma="app")]),
    # Gnômon (tools/gnomon.py): relógio de sol, widget embaixo à esquerda e atalho de app à direita.
    "gnomon": dict(texto="#ffeadec4", icone="#ff9c968a", arco="[CONFIGURATION.accent.0]", trilho="#ff3a3e43",
                   tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=120, y=266, w=98, h=72, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=258, y=274, w=56, h=56, forma="app")]),
    # Fatia (tools/fatia.py): pizza, widget e atalho de app no prato, embaixo da hora.
    "fatia": dict(texto="#fff3e6c8", icone="#ff9a9488", arco="[CONFIGURATION.accent.1]", trilho="#ff34373d",
                  tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=142, y=244, w=98, h=66, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=256, y=251, w=52, h=52, forma="app")]),
    # Colmeia (tools/colmeia.py): widget e atalho de app em dois alvéolos dentro da placa.
    "colmeia": dict(texto="#fff6ead2", icone="#ffb0a28a", arco="[CONFIGURATION.accent.0]", trilho="#ff2e251b",
                    tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=134, y=248, w=104, h=72, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=254, y=256, w=56, h=56, forma="app")]),
    # Lume (tools/lume.py): minimalista, um widget embaixo da hora.
    "lume": dict(texto="[CONFIGURATION.accent.1]", icone="#ff7a7a82", arco="[CONFIGURATION.accent.0]", trilho="#ff222226",
                 tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=175, y=300, w=100, h=74, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Ponto (tools/ponto.py): minimalista, painel de pontos, um widget embaixo da hora.
    "ponto": dict(texto="#ffe6e6e6", icone="#ff9a9aa0", arco="[CONFIGURATION.accent.0]", trilho="#ff2a2a2e",
                  tam=22, peso="MEDIUM", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=175, y=284, w=100, h=76, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Recorte (tools/recorte.py): minimalista, um widget embaixo da hora, em creme sobre o papel.
    "recorte": dict(texto="#fff1e8d6", icone="#ffcdc2ae", arco="#fff1e8d6", trilho="#40000000",
                    tam=22, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Embaixo", x=175, y=292, w=100, h=74, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT"))]),
    # Varal (tools/varal.py): widget à esquerda e atalho de app à direita, abaixo do centro.
    "varal": dict(texto="#fff4ecdc", icone="#ffaeb8c8", arco="[CONFIGURATION.accent.0]", trilho="#ff2a3a52",
                  tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=116, y=262, w=100, h=72, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=260, y=270, w=56, h=56, forma="app")]),
    # Regata (tools/regata.py): vela, widget à esquerda e atalho de app à direita, abaixo do centro.
    "regata": dict(texto="#fff4efe2", icone="#ff9fb8cc", arco="[CONFIGURATION.accent.0]", trilho="#ff0c2036",
                   tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=132, y=254, w=96, h=66, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=254, y=264, w=56, h=56, forma="app")]),
    # Sorte (tools/sorte.py): biscoito da sorte, widget à esquerda e atalho de app à direita, embaixo.
    "sorte": dict(texto="#fff6eedc", icone="#ffc8b49a", arco="[CONFIGURATION.accent.0]", trilho="#40000000",
                  tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=128, y=310, w=100, h=68, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=252, y=316, w=56, h=56, forma="app")]),
    # Luar (tools/luar.py): fase da lua, widget no mostrador rebaixado das 9 h e atalho de app no das 3 h.
    "luar": dict(texto="#ffeee6d4", icone="#ffa8a296", arco="[CONFIGURATION.accent.0]", trilho="#40ffffff",
                 tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=63, y=175, w=100, h=100, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=309, y=197, w=56, h=56, forma="app")]),
    # Mergulho (tools/mergulho.py): relógio de mergulho, widget às 9 h e atalho de app às 3 h.
    "mergulho": dict(texto="#ffeef1de", icone="#ff9fb0bf", arco="[CONFIGURATION.accent.0]", trilho="#40ffffff",
                     tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=104, y=192, w=92, h=66, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=270, y=197, w=56, h=56, forma="app")]),
    # Cristal (tools/cristal.py): LCD retrô, widget e atalho de app na caixa, embaixo do visor.
    "cristal": dict(texto="#ffe8eae4", icone="#ff9a9e98", arco="[CONFIGURATION.accent.2]", trilho="#ff34363a",
                    tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=118, y=318, w=104, h=64, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=268, y=322, w=56, h=56, forma="app")]),
    # Buril (tools/buril.py): guilhochê, widget no mostradorzinho rebaixado das 9 h e atalho de app no disco das 6 h.
    "buril": dict(texto="[CONFIGURATION.accent.1]", icone="[CONFIGURATION.accent.1]", arco="[CONFIGURATION.accent.2]",
                  trilho="#33808080", vazio="[CONFIGURATION.accent.1]", tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=91, y=183, w=84, h=84, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=197, y=291, w=56, h=56, forma="app")]),
    # Esmalte (tools/esmalte.py): relógio de bolso, widget no círculo pintado das 9 h e atalho de app no das 3 h.
    "esmalte": dict(texto="[CONFIGURATION.accent.1]", icone="[CONFIGURATION.accent.1]", arco="[CONFIGURATION.accent.2]",
                    trilho="#33808080", vazio="[CONFIGURATION.accent.1]", tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=85, y=181, w=88, h=88, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=293, y=197, w=56, h=56, forma="app")]),
    # Tecla (tools/tecla.py): máquina de escrever, widget e atalho de app nas duas teclas redondas da frente.
    "tecla": dict(texto="#fff1eadb", icone="#ffa8a49a", arco="#ffc9a454", trilho="#ff3a3a3e",
                  tam=20, peso="BOLD", ambient=True, vazio="#88f1eadb", slots=[
        dict(id=0, nome="Esquerda", x=106, y=316, w=84, h=84, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=276, y=332, w=52, h=52, forma="app")]),
    # Alvo (tools/alvo.py): tiro com arco, widget e atalho de app embaixo da data.
    "alvo": dict(texto="#fff6f2e6", icone="#ff9aa4aa", arco="[CONFIGURATION.accent.0]", trilho="#ff2c3236",
                 tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=118, y=322, w=100, h=68, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=262, y=328, w=56, h=56, forma="app")]),
    # Balão (tools/balao.py): balão de ar quente, widget e atalho de app nos morros, embaixo.
    "balao": dict(texto="#fff6eedc", icone="#ffb4aca0", arco="[CONFIGURATION.accent.0]", trilho="#40ffffff",
                  tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=120, y=326, w=100, h=68, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=258, y=332, w=56, h=56, forma="app")]),
    # Chiclete (tools/chiclete.py): máquina de chicletes, widget à esquerda e atalho de app à direita do globo.
    "chiclete": dict(texto="#fff6eedc", icone="#ffb4aca0", arco="[CONFIGURATION.accent.0]", trilho="#40ffffff",
                     tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=38, y=194, w=84, h=84, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=342, y=208, w=56, h=56, forma="app")]),
    # Vitrola (tools/vitrola.py): disco de vinil, widget às 9 h e atalho de app às 3 h, dos lados do selo.
    "vitrola": dict(texto="#fff3ebdc", icone="#ffa9a49a", arco="[CONFIGURATION.accent.0]", trilho="#40ffffff",
                    tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=70, y=183, w=84, h=84, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=306, y=197, w=56, h=56, forma="app")]),
    # Fliperama (tools/fliperama.py): mesa de pinball, widget à esquerda e atalho de app à direita dos bumpers.
    "fliperama": dict(texto="#fff6eedc", icone="#ffb4aca0", arco="[CONFIGURATION.accent.0]", trilho="#40ffffff",
                      tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=52, y=198, w=84, h=84, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=327, y=208, w=64, h=64, forma="app")]),
    # Vagalume (tools/vagalume.py): noite de vaga-lumes, widget e atalho de app em potes de vidro.
    "vagalume": dict(texto="#fff0ecd6", icone="[CONFIGURATION.accent.1]", arco="[CONFIGURATION.accent.1]", trilho="#40ffffff",
                     tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=78, y=183, w=84, h=84, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=316, y=197, w=56, h=56, forma="app")]),
    # Cogumelo (tools/cogumelo.py): anel de cogumelos, widget e atalho de app em pedras chatas.
    "cogumelo": dict(texto="#fff4ecd8", icone="#ffc8c0aa", arco="[CONFIGURATION.accent.0]", trilho="#40ffffff",
                     tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=78, y=183, w=84, h=84, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=316, y=197, w=56, h=56, forma="app")]),
    # Bolo (tools/bolo.py): bolo de aniversário, widget e atalho de app em discos de chocolate.
    "bolo": dict(texto="#fffaf3e4", icone="#ffc9b8a6", arco="[CONFIGURATION.accent.1]", trilho="#40ffffff",
                 tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=78, y=183, w=84, h=84, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=302, y=197, w=56, h=56, forma="app")]),
    # Lousa (tools/lousa.py): lousa de café, widget e atalho de app em contornos de giz, embaixo.
    "lousa": dict(texto="[CONFIGURATION.accent.0]", icone="#ffc8c8c0", arco="[CONFIGURATION.accent.2]", trilho="#40ffffff",
                  tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=124, y=304, w=100, h=72, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=258, y=312, w=56, h=56, forma="app")]),
    # Ampola (tools/ampola.py): válvulas de algarismos, widget e atalho de app em nichos com aro de latão.
    "ampola": dict(texto="#fff3e3c8", icone="#ffb09a80", arco="[CONFIGURATION.accent.1]", trilho="#40ffffff",
                   tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=128, y=304, w=84, h=84, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=254, y=318, w=56, h=56, forma="app")]),
    # Pêndulo (tools/pendulo.py): relógio de parede, widget e atalho de app em furos com aro, dos lados da janela.
    "pendulo": dict(texto="#fff3ead6", icone="#ffb8a990", arco="[CONFIGURATION.accent.1]", trilho="#40ffffff",
                    tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=70, y=290, w=84, h=84, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=310, y=304, w=56, h=56, forma="app")]),
    # Ringue (tools/ringue.py): ringue de boxe visto de cima, widget e atalho de app no canto de baixo da lona.
    "ringue": dict(texto="#fff6f0e2", icone="#ffb0aca4", arco="[CONFIGURATION.accent.0]", trilho="#40ffffff",
                   tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=118, y=272, w=100, h=70, forma="caixa", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=262, y=279, w=56, h=56, forma="app")]),
    # Boliche (tools/boliche.py): pista de boliche, widget e atalho de app ao lado da pista.
    "boliche": dict(texto="#fff4eee2", icone="#ffb4b0bc", arco="[CONFIGURATION.accent.1]", trilho="#40ffffff",
                    tam=20, peso="BOLD", ambient=True, slots=[
        dict(id=0, nome="Esquerda", x=38, y=196, w=84, h=84, forma="circulo", padrao=("STEP_COUNT", "SHORT_TEXT")),
        dict(id=1, nome="Atalho de app", x=342, y=210, w=56, h=56, forma="app")]),
}


# Nomes dos espaços em inglês e espanhol (só para faces que têm values-en/ e values-es/).
NOMES = {"Esquerda": ("Left", "Izquierda"), "Direita": ("Right", "Derecha"),
         "Atalho de app": ("App shortcut", "Acceso directo"), "Música": ("Music", "Música"),
         "Anel": ("Ring", "Anillo"), "Embaixo": ("Bottom", "Abajo")}


def texto(x, y, w, h, tam, peso, cor, expr, align="CENTER"):
    return f'''        <PartText x="{x}" y="{y}" width="{w}" height="{h}">
          <Text align="{align}" ellipsis="TRUE">
            <Font family="SYNC_TO_DEVICE" size="{tam}" weight="{peso}" color="{cor}">
              <Template>%s<Parameter expression="{expr}"/></Template>
            </Font>
          </Text>
        </PartText>'''


def icone(x, y, s, cor, fonte="[COMPLICATION.MONOCHROMATIC_IMAGE]"):
    return f'''        <PartImage x="{x}" y="{y}" width="{s}" height="{s}" tintColor="{cor}">
          <Image resource="{fonte}"/>
        </PartImage>'''


def slot_app(st, s):
    """Espaço redondo para atalho de app: o ícone do app ocupa o círculo todo.
    Vazio, mostra um anel tracejado com "+" para a pessoa achar o lugar."""
    w = s["w"]
    I = st["icone"]
    mono = round(w * 0.62)
    anel = "\n".join(
        f'          <Arc centerX="{w / 2}" centerY="{w / 2}" width="{w - 4}" height="{w - 4}" startAngle="{a}" endAngle="{a + 18}">\n'
        f'            <Stroke color="{st.get("vazio", "#66ffffff")}" thickness="2" cap="ROUND"/>\n          </Arc>'
        for a in range(0, 360, 30))
    mais = round(w * 0.32)
    m0 = (w - mais) / 2
    vazio = f'''        <PartDraw x="0" y="0" width="{w}" height="{w}">
{anel}
          <Line startX="{m0}" startY="{w / 2}" endX="{m0 + mais}" endY="{w / 2}">
            <Stroke color="{st.get("vazio", "#66ffffff")}" thickness="2" cap="ROUND"/>
          </Line>
          <Line startX="{w / 2}" startY="{m0}" endX="{w / 2}" endY="{m0 + mais}">
            <Stroke color="{st.get("vazio", "#66ffffff")}" thickness="2" cap="ROUND"/>
          </Line>
        </PartDraw>'''
    tipos = {
        "SMALL_IMAGE": [f'''        <PartImage x="0" y="0" width="{w}" height="{w}">
          <Image resource="[COMPLICATION.SMALL_IMAGE]"/>
        </PartImage>'''],
        "MONOCHROMATIC_IMAGE": [icone((w - mono) // 2, (w - mono) // 2, mono, st["texto"])],
        "SHORT_TEXT": [texto(0, 0, w, w, round(w * 0.3), st["peso"], st["texto"], "[COMPLICATION.TEXT]")],
        "EMPTY": [vazio],
    }
    comps = "\n".join(f'      <Complication type="{t}">\n' + "\n".join(p) + "\n      </Complication>" for t, p in tipos.items())
    return f'''    <ComplicationSlot x="{s["x"]}" y="{s["y"]}" width="{w}" height="{w}" slotId="{s["id"]}" displayName="espaco_{s["id"]}" supportedTypes="SMALL_IMAGE MONOCHROMATIC_IMAGE SHORT_TEXT EMPTY">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <BoundingOval x="0" y="0" width="{w}" height="{w}" outlinePadding="2"/>
      <DefaultProviderPolicy defaultSystemProvider="APP_SHORTCUT" defaultSystemProviderType="SMALL_IMAGE"/>
{comps}
    </ComplicationSlot>'''


def slot_anel(st, s):
    """Widget grande em volta da borda: um anel que enche com o valor (bateria, passos, meta...)."""
    w = s["w"]
    d = w - 26
    prov, tipo = s["padrao"]
    trilho = f'''          <Arc centerX="{w / 2}" centerY="{w / 2}" width="{d}" height="{d}" startAngle="0" endAngle="360">
            <Stroke color="{st["trilho"]}" thickness="6" cap="ROUND"/>
          </Arc>'''
    return f'''    <ComplicationSlot x="{s["x"]}" y="{s["y"]}" width="{w}" height="{w}" slotId="{s["id"]}" displayName="espaco_{s["id"]}" supportedTypes="RANGED_VALUE EMPTY">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <BoundingOval x="0" y="0" width="{w}" height="{w}" outlinePadding="2"/>
      <DefaultProviderPolicy defaultSystemProvider="{prov}" defaultSystemProviderType="{tipo}"/>
      <Complication type="RANGED_VALUE">
        <PartDraw x="0" y="0" width="{w}" height="{w}">
{trilho}
          <Arc centerX="{w / 2}" centerY="{w / 2}" width="{d}" height="{d}" startAngle="0" endAngle="0">
            <Transform target="endAngle" value="{FRACAO} * 360"/>
            <Stroke color="{st["arco"]}" thickness="6" cap="ROUND"/>
          </Arc>
        </PartDraw>
      </Complication>
      <Complication type="EMPTY">
        <PartDraw x="0" y="0" width="{w}" height="{w}">
{trilho}
        </PartDraw>
      </Complication>
    </ComplicationSlot>'''


def slot(st, s):
    if s["forma"] == "app":
        return slot_app(st, s)
    if s["forma"] == "anel":
        return slot_anel(st, s)
    w, h = s["w"], s["h"]
    T, I, A, TR, tam, peso = st["texto"], st["icone"], st["arco"], st["trilho"], st["tam"], st["peso"]
    forma = s["forma"]
    if forma == "circulo":
        bound = f'<BoundingOval x="0" y="0" width="{w}" height="{h}" outlinePadding="2"/>'
    elif forma in ("pilula", "faixa"):
        bound = f'<BoundingRoundBox x="0" y="0" width="{w}" height="{h}" cornerRadius="{min(w, h) // 2}" outlinePadding="2"/>'
    else:
        bound = f'<BoundingBox x="0" y="0" width="{w}" height="{h}" outlinePadding="2"/>'
    linha = st.get("linha") or forma == "faixa"

    # SHORT_TEXT: ícone + texto (em linha nas formas baixas, empilhado nas outras)
    if linha:
        ic = round(h * 0.42)
        short = [icone(round(w * 0.1), (h - ic) // 2, ic, I),
                 texto(round(w * 0.1) + ic + 4, 0, w - round(w * 0.1) - ic - 8, h, tam, peso, T, "[COMPLICATION.TEXT]", "START")]
    else:
        ic = round(min(w, h) * 0.26)
        short = [icone((w - ic) // 2, round(h * 0.12), ic, I),
                 texto(0, round(h * 0.12) + ic, w, round(h * 0.88) - ic, tam, peso, T, "[COMPLICATION.TEXT]")]

    # RANGED_VALUE: arco (círculo) ou barra (outras formas) + texto
    if forma == "circulo":
        d = min(w, h) - 16
        ranged = [f'''        <PartDraw x="0" y="0" width="{w}" height="{h}">
          <Arc centerX="{w / 2}" centerY="{h / 2}" width="{d}" height="{d}" startAngle="-135" endAngle="135">
            <Stroke color="{TR}" thickness="7" cap="ROUND"/>
          </Arc>
          <Arc centerX="{w / 2}" centerY="{h / 2}" width="{d}" height="{d}" startAngle="-135" endAngle="-135">
            <Transform target="endAngle" value="-135 + {FRACAO} * 270"/>
            <Stroke color="{A}" thickness="7" cap="ROUND"/>
          </Arc>
        </PartDraw>''', icone((w - 20) // 2, round(h * 0.2), 20, I),
                  texto(0, round(h * 0.38), w, round(h * 0.34), tam, peso, T, "[COMPLICATION.TEXT]")]
    else:
        bw, by = round(w * 0.8), h - 14
        bx = (w - bw) // 2
        ranged = [texto(0, 0, w, h - 16, tam, peso, T, "[COMPLICATION.TEXT]"),
                  f'''        <PartDraw x="{bx}" y="{by}" width="{bw}" height="8">
          <RoundRectangle x="0" y="0" width="{bw}" height="8" cornerRadiusX="4" cornerRadiusY="4">
            <Fill color="{TR}"/>
          </RoundRectangle>
          <RoundRectangle x="0" y="0" width="{bw}" height="8" cornerRadiusX="4" cornerRadiusY="4">
            <Transform target="width" value="clamp({FRACAO} * {bw}, 8, {bw})"/>
            <Fill color="{A}"/>
          </RoundRectangle>
        </PartDraw>''']
    big = round(min(w, h) * 0.5)
    tipos = {
        "SHORT_TEXT": short,
        "RANGED_VALUE": ranged,
        "MONOCHROMATIC_IMAGE": [icone((w - big) // 2, (h - big) // 2, big, T)],
        "SMALL_IMAGE": [f'''        <PartImage x="{(w - big) // 2}" y="{(h - big) // 2}" width="{big}" height="{big}">
          <Image resource="[COMPLICATION.SMALL_IMAGE]"/>
        </PartImage>'''],
    }
    if s.get("dica"):
        # vazio: contorno tracejado com "+", para a pessoa achar o espaço em Personalizar
        r = h // 2
        tracos = "\n".join(f'''          <Line startX="{x0}" startY="{y}" endX="{x0 + 8}" endY="{y}">
            <Stroke color="#55ffffff" thickness="2" cap="ROUND"/>
          </Line>''' for y in (1, h - 1) for x0 in range(r, w - r - 6, 14))
        tipos["EMPTY"] = [f'''        <PartDraw x="0" y="0" width="{w}" height="{h}">
          <Arc centerX="{r}" centerY="{r}" width="{h - 2}" height="{h - 2}" startAngle="200" endAngle="340">
            <Stroke color="#55ffffff" thickness="2" cap="ROUND"/>
          </Arc>
          <Arc centerX="{w - r}" centerY="{r}" width="{h - 2}" height="{h - 2}" startAngle="20" endAngle="160">
            <Stroke color="#55ffffff" thickness="2" cap="ROUND"/>
          </Arc>
{tracos}
          <Line startX="{w / 2 - 8}" startY="{r}" endX="{w / 2 + 8}" endY="{r}">
            <Stroke color="#77ffffff" thickness="2" cap="ROUND"/>
          </Line>
          <Line startX="{w / 2}" startY="{r - 8}" endX="{w / 2}" endY="{r + 8}">
            <Stroke color="#77ffffff" thickness="2" cap="ROUND"/>
          </Line>
        </PartDraw>''']
    comps = "\n".join(f'      <Complication type="{t}">\n' + "\n".join(p) + "\n      </Complication>" for t, p in tipos.items())
    prov, tipo = s["padrao"]
    amb = '\n      <Variant mode="AMBIENT" target="alpha" value="0"/>' if st.get("ambient") else ""
    return f'''    <ComplicationSlot x="{s["x"]}" y="{s["y"]}" width="{w}" height="{h}" slotId="{s["id"]}" displayName="espaco_{s["id"]}" supportedTypes="{TIPOS}">{amb}
      {bound}
      <DefaultProviderPolicy defaultSystemProvider="{prov}" defaultSystemProviderType="{tipo}"/>
{comps}
    </ComplicationSlot>'''


def main():
    for face, st in SLOTS.items():
        p = ROOT / "faces" / face / "src/main/res/raw/watchface.xml"
        xml = p.read_text()
        bloco = "\n".join(slot(st, s) for s in st["slots"])
        novo, n = re.subn(r"( *)<!-- complicacoes:inicio[^>]*-->.*?<!-- complicacoes:fim -->",
                          lambda m: f"{m.group(1)}<!-- complicacoes:inicio (gerado por tools/complicacoes.py) -->\n{bloco}\n{m.group(1)}<!-- complicacoes:fim -->",
                          xml, flags=re.S)
        assert n == 1, f"{face}: marcadores não encontrados"
        p.write_text(novo)
        sp = ROOT / "faces" / face / "src/main/res/values/strings.xml"
        strings = re.sub(r'  <string name="espaco_\d+">[^<]*</string>\n', "", sp.read_text())
        extra = "".join(f'  <string name="espaco_{s["id"]}">{s["nome"]}</string>\n' for s in st["slots"])
        sp.write_text(strings.replace("</resources>", extra + "</resources>"))
        # Faces traduzidas (values-en, values-es): nomes dos espaços também
        for i, pasta in enumerate(["values-en", "values-es"]):
            tp = ROOT / "faces" / face / "src/main/res" / pasta / "strings.xml"
            if tp.exists():
                t = re.sub(r'  <string name="espaco_\d+">[^<]*</string>\n', "", tp.read_text())
                extra = "".join(f'  <string name="espaco_{s["id"]}">{NOMES[s["nome"]][i]}</string>\n' for s in st["slots"])
                tp.write_text(t.replace("</resources>", extra + "</resources>"))
        ip = ROOT / "faces" / face / "src/main/res/xml/watch_face_info.xml"
        info = ip.read_text()
        if "Editable" not in info:
            ip.write_text(info.replace('  <Preview value="@drawable/preview" />\n', '  <Preview value="@drawable/preview" />\n  <Editable value="true" />\n'))
        print("ok", face, len(st["slots"]), "espaços")


if __name__ == "__main__":
    main()
