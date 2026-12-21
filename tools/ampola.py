"""Gera a face Ampola: digital clássico, a hora em quatro válvulas de algarismos.

Inspirada nos relógios antigos de válvula de catodo frio: quatro ampolas de vidro em pé
numa base de nogueira escura, cada uma com os dez algarismos de arame empilhados lá
dentro. Só o algarismo da hora acende, com um miolo claro e um brilho quente em volta,
atrás de uma telinha de metal. Entre as horas e os minutos, duas lâmpadas pequenas
piscam a cada segundo. A cada 20 segundos os outros algarismos dão um brilho rápido,
como a válvula "limpando" os catodos. O reflexo do vidro anda um pouco quando a pessoa
inclina o braço. Em cima, a data numa plaquinha de latão; embaixo, um widget e o atalho
de app. No Always On sobra o contorno fino das ampolas e a hora em traço apagado.

O script desenha as imagens (Pillow + numpy), escreve o watchface.xml e monta o módulo
(build.gradle.kts, manifesto, strings em pt/en/es, face.json). Depois dele, rode
tools/complicacoes.py para os espaços de widget.

Uso:  python3 tools/ampola.py
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ID = "ampola"
DIR = ROOT / "faces" / ID
RES = DIR / "src/main/res"
S = 3            # desenha em 3x e reduz (bordas suaves)
W = 450
C = W / 2

CORES = [  # (chave, pt, en, es, miolo do arame, brilho)
    ("cor_ambar", "Âmbar", "Amber", "Ámbar", "#ffffe2b0", "#ffff7a1c"),
    ("cor_brasa", "Brasa", "Ember", "Brasa", "#ffffc8b4", "#ffff3a1e"),
    ("cor_argonio", "Argônio", "Argon", "Argón", "#ffe8e0ff", "#ff9a68ff"),
    ("cor_gelo", "Gelo", "Ice", "Hielo", "#ffe6f8ff", "#ff36b4ff"),
    ("cor_verde", "Verde", "Green", "Verde", "#ffe2ffd6", "#ff3ee070"),
]
NOME = ("Ampola", "Ampoule", "Ampolla")
COR_CONFIG = ("Cor do brilho", "Glow color", "Color del brillo")

FONTE = "/usr/share/fonts/opentype/inter/Inter-ExtraLight.otf"
FONTE_FINA = "/usr/share/fonts/opentype/inter/Inter-Thin.otf"

PASSO, CH = 68, 110            # largura de cada algarismo (= distância entre ampolas) e altura
TUBOS = [110, 178, 272, 340]   # centro x das quatro ampolas
TW = 58                        # largura da ampola
T_TOPO, T_BASE = 112, 262      # vidro: do alto do domo até a base
Y_HORA = 140                   # topo do quadro dos algarismos
SOQ = (262, 286)               # soquete de baquelite
PLINTO = (286, 298)            # barra de latão
PLACA = (150, 70, 150, 34)     # plaquinha da data: x, y, largura, altura
DP_Y = (178, 214)              # as duas lampadinhas dos dois-pontos
SLOT_E = (128, 304, 84, 84)    # widget (círculo)
SLOT_A = (254, 318, 56, 56)    # atalho de app
CICLO, ACENDE, ATRASO = 20, 0.9, 6   # brilho dos catodos a cada 20 s (no segundo 34 da prévia)


def k(v):
    return int(round(v * S))


def save(img, name, reduz=True):
    p = RES / "drawable-nodpi" / f"{name}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    if reduz:
        img = img.resize((img.width // S, img.height // S), Image.LANCZOS)
    img.save(p)


def branco(alfa):
    """Imagem branca com a máscara dada como alfa (para tintColor)."""
    img = Image.new("RGBA", alfa.size, (255, 255, 255, 0))
    img.putalpha(alfa)
    return img


def perfil(d, cx, topo, base, w, **kw):
    """Silhueta da ampola: domo redondo em cima e corpo reto até a base."""
    r = w / 2
    d.rounded_rectangle((k(cx - r), k(topo), k(cx + r), k(base + r)), radius=k(r), **kw)


# ---------------------------------------------------------------- algarismos

def mascara_digito(ch, fonte, tam=113, aperto=0.74):
    """Máscara (3x) do algarismo de arame, centrado no quadro PASSO x CH."""
    f = ImageFont.truetype(fonte, k(tam))
    larga = Image.new("L", (k(PASSO) * 2, k(CH)), 0)
    ImageDraw.Draw(larga).text((larga.width / 2, k(CH / 2)), ch, font=f, fill=255, anchor="mm")
    m = larga.resize((int(larga.width * aperto), larga.height), Image.LANCZOS)
    out = Image.new("L", (k(PASSO), k(CH)), 0)
    out.paste(m, ((out.width - m.width) // 2, 0))
    return out


def digito_miolo(ch):
    return branco(mascara_digito(ch, FONTE))


def digito_brilho(ch):
    m = mascara_digito(ch, FONTE).resize((PASSO, CH), Image.LANCZOS)
    a = np.asarray(m, dtype=np.float32) / 255
    perto = np.asarray(m.filter(ImageFilter.GaussianBlur(3)), dtype=np.float32) / 255
    longe = np.asarray(m.filter(ImageFilter.GaussianBlur(9)), dtype=np.float32) / 255
    v = np.clip(a * 0.9 + perto * 2.2 + longe * 2.6, 0, 1)
    return branco(Image.fromarray((v * 255).astype(np.uint8)))


def digito_fino(ch):
    m = mascara_digito(ch, FONTE_FINA)
    return branco(m.point(lambda v: min(255, v * 2)))


def lampadas(brilho):
    """As duas lampadinhas dos dois-pontos (quadro 30 x 60, centro em DP_Y)."""
    w, h = 30, 60
    m = Image.new("L", (k(w), k(h)), 0)
    d = ImageDraw.Draw(m)
    y0 = (DP_Y[0] + DP_Y[1]) / 2 - h / 2
    for y in DP_Y:
        cy = y - y0
        r = 3.2 if not brilho else 4.2
        d.ellipse((k(w / 2 - r), k(cy - r), k(w / 2 + r), k(cy + r)), fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    if brilho:
        a = np.asarray(m, dtype=np.float32) / 255
        b = np.asarray(m.filter(ImageFilter.GaussianBlur(4)), dtype=np.float32) / 255
        m = Image.fromarray((np.clip(a + b * 2.4, 0, 1) * 255).astype(np.uint8))
    return branco(m)


# ---------------------------------------------------------------- cenário

def madeira():
    """Nogueira escura, latão, soquetes, o vidro por dentro e os catodos apagados."""
    rnd = np.random.default_rng(7)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    ondula = 6 * np.sin(xx / 61 + 1.3) + 3 * np.sin(xx / 23 + yy / 140)
    ruido = np.asarray(Image.fromarray((rnd.random((W // 30, W // 10)) * 255).astype(np.uint8))
                       .resize((W, W), Image.BICUBIC), dtype=np.float32) / 255
    veio = 0.5 + 0.5 * np.sin((yy + ondula + ruido * 4) / 4.2)
    veio2 = 0.5 + 0.5 * np.sin((yy * 0.37 + ondula * 2 + ruido * 8) / 6.0)
    t = 0.55 + 0.25 * veio ** 3 + 0.2 * veio2
    base = np.array([58, 33, 20], dtype=np.float32)
    rgb = base[None, None, :] * t[..., None]
    r = np.hypot(xx - C, yy - C)
    vinheta = np.clip(1.05 - (r / 225) ** 2.4 * 0.65, 0.3, 1)
    rgb *= vinheta[..., None]
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")
    img = img.resize((k(W), k(W)), Image.BICUBIC)
    d = ImageDraw.Draw(img, "RGBA")

    # barra de latão com brilho em faixa
    x0, x1 = 66, 384
    y0, y1 = PLINTO
    lat = Image.new("RGBA", (k(x1 - x0), k(y1 - y0)))
    ld = ImageDraw.Draw(lat)
    for i in range(lat.height):
        f = i / lat.height
        v = 0.55 + 0.45 * math.exp(-((f - 0.3) / 0.22) ** 2) - 0.25 * f
        ld.line((0, i, lat.width, i), fill=(int(196 * v), int(150 * v), int(78 * v), 255))
    lm = Image.new("L", lat.size, 0)
    ImageDraw.Draw(lm).rounded_rectangle((0, 0, lat.width - 1, lat.height - 1), radius=k(4), fill=255)
    img.paste(lat, (k(x0), k(y0)), lm)
    d.line((k(x0 + 4), k(y1) + 2, k(x1 - 4), k(y1) + 2), fill=(0, 0, 0, 120), width=k(2))

    for cx in TUBOS:
        # sombra no latão
        d.ellipse((k(cx - 33), k(PLINTO[0] - 3), k(cx + 33), k(PLINTO[0] + 7)), fill=(0, 0, 0, 90))
        # soquete de baquelite com anel de metal
        s0, s1 = SOQ
        d.rounded_rectangle((k(cx - 30), k(s0), k(cx + 30), k(s1)), radius=k(5), fill=(22, 16, 13, 255))
        d.rounded_rectangle((k(cx - 30), k(s0), k(cx + 30), k(s0 + 6)), radius=k(3), fill=(120, 104, 86, 255))
        d.line((k(cx - 27), k(s0 + 1), k(cx + 27), k(s0 + 1)), fill=(200, 186, 160, 160), width=k(1))
        d.line((k(cx - 27), k(s1 - 4), k(cx + 27), k(s1 - 4)), fill=(60, 46, 36, 255), width=k(1))

    # vidro por dentro: escuro e enfumaçado, mais claro nas bordas
    vidro = Image.new("RGBA", img.size, (0, 0, 0, 0))
    for cx in TUBOS:
        cam = Image.new("L", img.size, 0)
        perfil(ImageDraw.Draw(cam), cx, T_TOPO, T_BASE, TW, fill=255)
        cam = cam.crop((0, 0, img.width, k(T_BASE)))
        cam2 = Image.new("L", img.size, 0)
        cam2.paste(cam, (0, 0))
        miolo = cam2.filter(ImageFilter.GaussianBlur(k(6)))
        borda = ImageChops.subtract(cam2, miolo)
        corpo = Image.new("RGBA", img.size, (14, 11, 10, 255))
        corpo.putalpha(cam2.point(lambda v: v * 225 // 255))
        vidro = Image.alpha_composite(vidro, corpo)
        aro = Image.new("RGBA", img.size, (150, 140, 130, 255))
        aro.putalpha(borda.point(lambda v: min(255, v * 2) * 110 // 255))
        vidro = Image.alpha_composite(vidro, aro)
    img = Image.alpha_composite(img, vidro)
    d = ImageDraw.Draw(img, "RGBA")

    # suportes do pacote de catodos e os dez algarismos apagados, empilhados
    for cx in TUBOS:
        for dx in (-22, 22):
            d.line((k(cx + dx), k(Y_HORA + 6), k(cx + dx), k(T_BASE)), fill=(70, 58, 50, 200), width=k(1.2))
        d.line((k(cx - 22), k(T_BASE - 10), k(cx + 22), k(T_BASE - 10)), fill=(70, 58, 50, 200), width=k(1.2))
        d.rectangle((k(cx - 24), k(T_BASE - 4), k(cx + 24), k(T_BASE)), fill=(40, 34, 30, 255))
    fant = fantasmas_mascara()
    cobre = Image.new("RGBA", fant.size, (92, 64, 48, 255))
    cobre.putalpha(fant.point(lambda v: v * 150 // 255))
    img = Image.alpha_composite(img, cobre.resize(img.size, Image.LANCZOS) if cobre.size != img.size else cobre)
    return img.resize((W, W), Image.LANCZOS)


def fantasmas_mascara():
    """Os dez algarismos de arame empilhados em cada ampola (máscara 3x da tela toda)."""
    m = Image.new("L", (k(W), k(W)), 0)
    pilha = Image.new("L", (k(PASSO), k(CH)), 0)
    for ch in "0123456789":
        pilha = ImageChops.lighter(pilha, mascara_digito(ch, FONTE_FINA))
    for cx in TUBOS:
        m.paste(pilha, (k(cx - PASSO / 2), k(Y_HORA)), pilha)
    return m


def fantasmas():
    """Mesma pilha, em branco, para o brilho rápido dos catodos (tintColor)."""
    m = fantasmas_mascara().filter(ImageFilter.GaussianBlur(2))
    return branco(m.point(lambda v: min(255, v * 2))).resize((W, W), Image.LANCZOS)


def aura():
    """Brilho quente que o algarismo joga no vidro e no latão (tintColor accent.1)."""
    m = Image.new("L", (W, W), 0)
    d = ImageDraw.Draw(m)
    for cx in TUBOS:
        d.ellipse((cx - 26, Y_HORA + 10, cx + 26, Y_HORA + CH - 10), fill=150)
        d.ellipse((cx - 30, PLINTO[0] - 2, cx + 30, PLINTO[0] + 8), fill=70)
    return branco(m.filter(ImageFilter.GaussianBlur(14)))


def malha():
    """Telinha de metal na frente dos algarismos e o aro do vidro por fora."""
    img = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    for cx in TUBOS:
        cam = Image.new("L", img.size, 0)
        perfil(ImageDraw.Draw(cam), cx, T_TOPO + 4, T_BASE - 6, TW - 8, fill=255)
        cam = Image.fromarray(np.where(np.arange(img.height)[:, None] < k(T_BASE - 6),
                                       np.asarray(cam), 0).astype(np.uint8))
        tela = Image.new("L", img.size, 0)
        td = ImageDraw.Draw(tela)
        lado = 5.2
        for j in range(-2, 40):
            for i in range(-1, 8):
                hx = cx - TW / 2 + i * lado * 1.732 + (j % 2) * lado * 0.866
                hy = T_TOPO + j * lado * 1.5
                pts = [(k(hx + lado * math.cos(math.radians(30 + 60 * a))),
                        k(hy + lado * math.sin(math.radians(30 + 60 * a)))) for a in range(7)]
                td.line(pts, fill=255, width=2)
        tela = ImageChops.multiply(tela, cam)
        cor = Image.new("RGBA", img.size, (150, 150, 150, 255))
        cor.putalpha(tela.point(lambda v: v * 46 // 255))
        img = Image.alpha_composite(img, cor)
        d = ImageDraw.Draw(img, "RGBA")
        # aro do vidro, ponta de vidro no alto e anel de base
        perfil(d, cx, T_TOPO, T_BASE, TW, outline=(190, 186, 180, 70), width=k(1.4))
        d.rectangle((k(cx - TW / 2 - 2), k(T_BASE), k(cx + TW / 2 + 2), k(T_BASE + 30)), fill=(0, 0, 0, 0))
        d.polygon([(k(cx - 4), k(T_TOPO + 1)), (k(cx + 4), k(T_TOPO + 1)), (k(cx + 1.5), k(T_TOPO - 8)),
                   (k(cx - 1.5), k(T_TOPO - 8))], fill=(170, 164, 156, 150))
    return img.resize((W, W), Image.LANCZOS)


def reflexo():
    """Reflexos do vidro (andam um pouco com o Gyro)."""
    img = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    for cx in TUBOS:
        m = Image.new("L", img.size, 0)
        d = ImageDraw.Draw(m)
        d.rounded_rectangle((k(cx - 22), k(T_TOPO + 22), k(cx - 16), k(T_BASE - 16)), radius=k(3), fill=120)
        d.rounded_rectangle((k(cx + 17), k(T_TOPO + 40), k(cx + 20), k(T_BASE - 40)), radius=k(2), fill=60)
        d.arc((k(cx - 22), k(T_TOPO + 5), k(cx + 22), k(T_TOPO + 49)), 200, 260, fill=150, width=k(3))
        m = m.filter(ImageFilter.GaussianBlur(k(1.2)))
        bri = Image.new("RGBA", img.size, (255, 250, 240, 255))
        bri.putalpha(m)
        img = Image.alpha_composite(img, bri)
    return img.resize((W, W), Image.LANCZOS)


def placa():
    """Plaquinha de latão escovado para a data, com dois parafusos."""
    _, _, w, h = PLACA
    img = Image.new("RGBA", (k(w), k(h)), (0, 0, 0, 0))
    arr = np.zeros((k(h), k(w), 4), dtype=np.uint8)
    rnd = np.random.default_rng(3)
    esc = rnd.random((1, k(w))).astype(np.float32) * 0.12
    f = np.linspace(0, 1, k(h), dtype=np.float32)[:, None]
    v = 0.78 + 0.22 * np.exp(-((f - 0.3) / 0.3) ** 2) - esc
    arr[..., 0] = np.clip(205 * v, 0, 255)
    arr[..., 1] = np.clip(160 * v, 0, 255)
    arr[..., 2] = np.clip(88 * v, 0, 255)
    arr[..., 3] = 255
    corpo = Image.fromarray(arr)
    m = Image.new("L", corpo.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, corpo.width - 1, corpo.height - 1), radius=k(6), fill=255)
    img.paste(corpo, (0, 0), m)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle((k(2), k(2), img.width - k(2), img.height - k(2)), radius=k(5),
                        outline=(110, 78, 36, 200), width=k(1))
    for x in (9, w - 9):
        d.ellipse((k(x - 3), k(h / 2 - 3), k(x + 3), k(h / 2 + 3)), fill=(120, 90, 46, 255))
        d.line((k(x - 2), k(h / 2 - 2), k(x + 2), k(h / 2 + 2)), fill=(70, 50, 24, 255), width=k(1))
    return img.resize((w, h), Image.LANCZOS)


def nichos():
    """Recortes escuros com aro de latão onde ficam o widget e o atalho de app."""
    img = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    for x, y, w, h in (SLOT_E, SLOT_A):
        d.ellipse((k(x - 3), k(y - 3), k(x + w + 3), k(y + h + 3)), fill=(150, 112, 56, 255))
        d.ellipse((k(x - 1), k(y - 1), k(x + w + 1), k(y + h + 1)), fill=(18, 12, 9, 245))
        d.arc((k(x + 1), k(y + 1), k(x + w - 1), k(y + h - 1)), 200, 340, fill=(0, 0, 0, 160), width=k(3))
    return img.resize((W, W), Image.LANCZOS)


def contorno():
    """Always On: contorno fino das ampolas, bem apagado."""
    img = Image.new("RGBA", (k(W), k(W)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for cx in TUBOS:
        perfil(d, cx, T_TOPO, T_BASE, TW, outline=(58, 58, 58, 255), width=k(1.3))
        d.rectangle((k(cx - TW / 2 - 2), k(T_BASE + 0.6), k(cx + TW / 2 + 2), k(T_BASE + 40)), fill=(0, 0, 0, 0))
        d.line((k(cx - TW / 2), k(T_BASE), k(cx + TW / 2), k(T_BASE)), fill=(58, 58, 58, 255), width=k(1.3))
    return img.resize((W, W), Image.LANCZOS)


# ---------------------------------------------------------------- XML

def onda():
    """0 parado; sobe a 1 e volta (seno) nos primeiros ACENDE segundos de cada CICLO."""
    t = f"(([SECOND_MILLISECOND] + {ATRASO}) % {CICLO})"
    return f"(clamp(({ACENDE} - {t}) * 1000, 0, 1) * sin(clamp({t} / {ACENDE}, 0, 1) * 3.14159))"


def xml():
    opcoes = "\n".join(f'      <ColorOption id="{i}" displayName="{c[0]}" colors="{c[4]} {c[5]}"/>'
                       for i, c in enumerate(CORES))

    def fonte(nome, prefixo):
        chars = "\n".join(f'      <Character name="{i}" resource="{prefixo}_{i}" width="{PASSO}" height="{CH}"/>'
                          for i in range(10))
        return f'    <BitmapFont name="{nome}">\n{chars}\n    </BitmapFont>'

    def hora(fam, cor, extra="", amb=None):
        partes = []
        for fmt, x in (("hh", TUBOS[0] - PASSO // 2), ("mm", TUBOS[2] - PASSO // 2)):
            hf = ' hourFormat="SYNC_TO_DEVICE"' if fmt == "hh" else ""
            tint = f' tintColor="{cor}"' if cor else ""
            var = f'\n        <Variant mode="AMBIENT" target="alpha" value="{amb}"/>' if amb is not None else ""
            partes.append(f'''    <DigitalClock x="0" y="0" width="450" height="450">
      <TimeText format="{fmt}"{hf} align="START" x="{x}" y="{Y_HORA}" width="{2 * PASSO}" height="{CH}"{tint}{extra}>{var}
        <BitmapFont family="{fam}" size="{CH}"/>
      </TimeText>
    </DigitalClock>''')
        return "\n".join(partes)

    dp_y = (DP_Y[0] + DP_Y[1]) // 2 - 30
    pisca = "70 + 185 * clamp((0.55 - ([SECOND_MILLISECOND] % 1)) * 30, 0, 1)"
    px, py, pw, ph = PLACA
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Ampola: digital clássico, a hora em quatro válvulas de algarismos.
     Gerado por tools/ampola.py. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opcoes}
    </ColorConfiguration>
  </UserConfigurations>
  <BitmapFonts>
{fonte("miolo", "m")}
{fonte("brilho", "b")}
{fonte("fina", "f")}
  </BitmapFonts>
  <Scene backgroundColor="#ff000000">
    <!-- Base de nogueira, latão, soquetes, vidro por dentro e os catodos apagados -->
    <Group name="fundo" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="madeira"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="nichos"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.1]" alpha="120">
        <Image resource="aura"/>
      </PartImage>
      <!-- A cada 20 s os outros catodos dão um brilho rápido (0,9 s) -->
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.1]" alpha="0">
        <Transform target="alpha" value="150 * {onda()}"/>
        <Image resource="fantasmas"/>
      </PartImage>
    </Group>
    <!-- O algarismo aceso: brilho na cor escolhida e o miolo claro do arame -->
    <Group name="aceso" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{hora("brilho", "[CONFIGURATION.accent.1]")}
{hora("miolo", "[CONFIGURATION.accent.0]")}
      <PartImage x="210" y="{dp_y}" width="30" height="60" tintColor="[CONFIGURATION.accent.1]">
        <Transform target="alpha" value="{pisca}"/>
        <Image resource="dp_brilho"/>
      </PartImage>
      <PartImage x="210" y="{dp_y}" width="30" height="60" tintColor="[CONFIGURATION.accent.0]">
        <Transform target="alpha" value="{pisca}"/>
        <Image resource="dp_miolo"/>
      </PartImage>
    </Group>
    <!-- Vidro por fora: telinha de metal, aro, e o reflexo que anda com o Gyro -->
    <Group name="vidro" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="malha"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450" alpha="200">
        <Transform target="x" value="clamp([ACCELEROMETER_ANGLE_X], -30, 30) * 0.15"/>
        <Image resource="reflexo"/>
      </PartImage>
      <PartImage x="{px}" y="{py}" width="{pw}" height="{ph}">
        <Image resource="placa"/>
      </PartImage>
      <PartText x="{px + 14}" y="{py + 2}" width="{pw - 28}" height="{ph - 4}">
        <Text align="CENTER" ellipsis="TRUE">
          <Font family="SYNC_TO_DEVICE" size="21" weight="BOLD" color="#ff3a2410">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Always On: contorno das ampolas, a hora em traço fino e a data -->
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="contorno"/>
      </PartImage>
{hora("fina", "[CONFIGURATION.accent.1]", extra=' alpha="215"')}
      <PartImage x="210" y="{dp_y}" width="30" height="60" tintColor="[CONFIGURATION.accent.1]" alpha="150">
        <Image resource="dp_miolo"/>
      </PartImage>
      <PartText x="{px}" y="{py + 2}" width="{pw}" height="{ph - 4}">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="21" weight="BOLD" color="#ff8a8a8a">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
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
        "name": "Ampola",
        "style": "Digital clássico, válvulas de algarismos",
        "description": ("A hora em quatro ampolas de vidro, como nos relógios antigos de válvula: elas ficam "
                        "em pé numa base de nogueira escura, sobre uma barra de latão, e cada uma guarda os dez "
                        "algarismos de arame empilhados. Só o da hora acende, com um miolo claro e um brilho "
                        "quente atrás de uma telinha de metal. Entre as horas e os minutos, duas lampadinhas "
                        "piscam a cada segundo, e a cada 20 segundos os outros algarismos dão um brilho rápido, "
                        "como a válvula limpando os catodos. O reflexo do vidro anda um pouco quando você "
                        "inclina o braço. Em cima, a data numa plaquinha de latão; embaixo, um widget e o "
                        "atalho de app. São 5 cores de brilho: Âmbar, Brasa, Argônio, Gelo e Verde. No Always "
                        "On ficam o contorno fino das ampolas, a hora em traço apagado e a data."),
        "categories": ["Clássicas"],
    }
    (DIR / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")


def main():
    modulo()
    save(madeira(), "madeira", reduz=False)
    save(nichos(), "nichos", reduz=False)
    save(aura(), "aura", reduz=False)
    save(fantasmas(), "fantasmas", reduz=False)
    save(malha(), "malha", reduz=False)
    save(reflexo(), "reflexo", reduz=False)
    save(placa(), "placa", reduz=False)
    save(contorno(), "contorno", reduz=False)
    save(lampadas(True), "dp_brilho", reduz=False)
    save(lampadas(False), "dp_miolo", reduz=False)
    for i in range(10):
        save(digito_miolo(str(i)), f"m_{i}")
        save(digito_brilho(str(i)), f"b_{i}", reduz=False)
        save(digito_fino(str(i)), f"f_{i}")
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
