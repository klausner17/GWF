#!/usr/bin/env python3
"""Gera as faces de esportes: Corrida, Caminhada, Ciclismo, MTB, Futebol, Natação e Tênis.

Para cada face o script desenha as imagens (Pillow + numpy), escreve o watchface.xml e
monta o módulo inteiro (build.gradle.kts, manifesto, strings, face.json). As partes que
mudam de cor são brancas/cinza e recebem a cor escolhida pelo tintColor.

Uso:  python3 tools/esportes.py            (todas)
      python3 tools/esportes.py natacao    (só uma)
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path("/usr/share/fonts/opentype/inter")
S = 2            # desenha em 2x e reduz (bordas suaves)
W = 450
C = W / 2
FACES = {}

# Textos em inglês e espanhol (values-en/, values-es/). Português fica em values/.
TR = {
    "Corrida": ("Running", "Carrera"), "Caminhada": ("Walking", "Caminata"), "Ciclismo": ("Cycling", "Ciclismo"),
    "MTB": ("MTB", "MTB"), "Futebol": ("Football", "Fútbol"), "Natação": ("Swimming", "Natación"),
    "Tênis": ("Tennis", "Tenis"), "Musculação": ("Strength", "Musculación"),
    "Cor": ("Color", "Color"), "Cor da hora": ("Time color", "Color de la hora"),
    "Cores do time": ("Team colors", "Colores del equipo"), "Cor da touca": ("Cap color", "Color del gorro"),
    "Piso da quadra": ("Court surface", "Superficie"), "Cor das anilhas": ("Plate colors", "Color de los discos"),
    "Laranja": ("Orange", "Naranja"), "Limão": ("Lime", "Lima"), "Ciano": ("Cyan", "Cian"), "Rosa": ("Pink", "Rosa"),
    "Branco": ("White", "Blanco"), "Branca": ("White", "Blanco"), "Areia": ("Sand", "Arena"), "Folha": ("Leaf", "Hoja"),
    "Céu": ("Sky", "Cielo"), "Pêssego": ("Peach", "Durazno"), "Amarela": ("Yellow", "Amarillo"), "Verde": ("Green", "Verde"),
    "Âmbar": ("Amber", "Ámbar"), "Menta": ("Mint", "Menta"), "Vermelho": ("Red", "Rojo"), "Azul": ("Blue", "Azul"),
    "Lavanda": ("Lavender", "Lavanda"), "Dourado": ("Gold", "Dorado"),
    "Verde e amarelo": ("Green and yellow", "Verde y amarillo"), "Vermelho e preto": ("Red and black", "Rojo y negro"),
    "Azul e branco": ("Blue and white", "Azul y blanco"), "Tricolor": ("Tricolor", "Tricolor"),
    "Laranja e roxo": ("Orange and purple", "Naranja y morado"),
    "Saibro": ("Clay", "Arcilla"), "Grama": ("Grass", "Césped"), "Dura azul": ("Blue hard court", "Dura azul"),
    "Dura verde": ("Green hard court", "Dura verde"), "Roxa": ("Purple", "Morada"),
    "Olímpicas": ("Olympic", "Olímpicos"), "Pretas": ("Black", "Negros"), "Neon": ("Neon", "Neón"),
    "Bronze": ("Bronze", "Bronce"), "Gelo": ("Ice", "Hielo"),
}


# ---------------------------------------------------------------- utilidades

def k(v):
    return int(round(v * S))


def canvas(w=W, h=W, color=(0, 0, 0, 0)):
    return Image.new("RGBA", (k(w), k(h)), color)


def polar(r, a, cx=C, cy=C):
    """Ponto a r pixels do centro, no ângulo a (graus, 0 = 12 horas, sentido horário)."""
    t = math.radians(a)
    return cx + r * math.sin(t), cy - r * math.cos(t)


def blur(img, r):
    """Desfoque largo feito em 1/4 do tamanho (mais rápido)."""
    small = img.resize((max(1, img.width // 4), max(1, img.height // 4)), Image.BILINEAR)
    return small.filter(ImageFilter.GaussianBlur(r / 4)).resize(img.size, Image.BILINEAR)


def noise(seed, cells, size=None, octaves=1):
    """Ruído suave entre 0 e 1 (várias oitavas somadas)."""
    size = size or (k(W), k(W))
    rng = np.random.default_rng(seed)
    out = np.zeros((size[1], size[0]), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = max(2, cells * 2 ** o)
        a = (rng.random((n, n)) * 255).astype(np.uint8)
        out += amp * np.asarray(Image.fromarray(a, "L").resize(size, Image.BICUBIC), np.float32) / 255
        tot += amp
        amp *= 0.5
    return out / tot


def grid(w=W, h=W):
    yy, xx = np.mgrid[0:k(h), 0:k(w)].astype(np.float32) / S
    return xx, yy


def rgb(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def mix(a, b, t):
    t = np.asarray(t, np.float32)[..., None]
    return np.array(a, np.float32) * (1 - t) + np.array(b, np.float32) * t


class Face:
    def __init__(self, fid):
        self.id = fid
        self.dir = ROOT / "faces" / fid
        self.res = self.dir / "src/main/res"
        (self.res / "drawable-nodpi").mkdir(parents=True, exist_ok=True)
        for old in (self.res / "drawable-nodpi").glob("*.png"):
            if old.name != "preview.png":
                old.unlink()

    def save(self, img, name, size=None):
        img = img.resize(size or (max(1, img.width // S), max(1, img.height // S)), Image.LANCZOS)
        img.save(self.res / "drawable-nodpi" / f"{name}.png")
        return img.size

    def digits(self, font, size, height, name="n", shadow=0, pad=4, colon_w=None):
        """Fonte bitmap com os números da hora (brancos; a cor vem do tintColor).
        Todos os dígitos têm a mesma largura, para a hora não pular."""
        f = ImageFont.truetype(str(FONTS / font), k(size))
        wide = max(f.getbbox(c)[2] - f.getbbox(c)[0] for c in "0123456789") / S
        out = {}
        for ch in "0123456789:":
            w = int(wide + pad * 2) if ch != ":" else (colon_w or int(size * 0.36))
            m = Image.new("L", (k(w), k(height)), 0)
            ImageDraw.Draw(m).text((k(w / 2), k(height / 2)), ch, font=f, fill=255, anchor="mm")
            img = canvas(w, height)
            if shadow:
                sh = Image.new("RGBA", m.size, (0, 0, 0, 0))
                sh.putalpha(blur(m, k(shadow)).point(lambda v: int(v * 0.7)))
                img.alpha_composite(sh, (0, k(shadow * 0.6)))
            core = Image.new("RGBA", m.size, (255, 255, 255, 255))
            core.putalpha(m)
            img.alpha_composite(core)
            res = f"{name}_" + ("dp" if ch == ":" else ch)
            self.save(img, res)
            out[ch] = (res, w, height)
        chars = "\n".join(f'      <Character name="{c}" resource="{r}" width="{w}" height="{h}"/>'
                          for c, (r, w, h) in out.items())
        return f'    <BitmapFont name="{name}">\n{chars}\n    </BitmapFont>'

    def write(self, name, style, desc, xml, strings, extra_meta=None):
        meta = {"name": name, "style": style, "description": desc, **(extra_meta or {}),
                "categories": ["Esportivas"]}
        import json
        (self.dir / "face.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n")
        (self.res / "raw").mkdir(exist_ok=True)
        (self.res / "raw/watchface.xml").write_text(xml)
        (self.res / "values").mkdir(exist_ok=True)
        for i, pasta in enumerate(["values", "values-en", "values-es"]):
            lista = [("watch_face_name", name)] + strings
            s = "".join(f'  <string name="{a}">{b if i == 0 else TR[b][i - 1]}</string>\n' for a, b in lista)
            (self.res / pasta).mkdir(exist_ok=True)
            (self.res / pasta / "strings.xml").write_text(f'<?xml version="1.0" encoding="utf-8"?>\n<resources>\n{s}</resources>\n')
        (self.res / "xml").mkdir(exist_ok=True)
        (self.res / "xml/watch_face_info.xml").write_text(
            '<?xml version="1.0" encoding="utf-8"?>\n<WatchFaceInfo>\n  <Preview value="@drawable/preview" />\n'
            '  <Editable value="true" />\n</WatchFaceInfo>\n')
        base = ROOT / "faces/breu"
        (self.dir / "build.gradle.kts").write_text((base / "build.gradle.kts").read_text().replace("breu", self.id))
        (self.dir / "src/main/AndroidManifest.xml").write_text((base / "src/main/AndroidManifest.xml").read_text())
        print("ok", self.id)


def face(fid):
    def reg(fn):
        FACES[fid] = fn
        return fn
    return reg


# ---------------------------------------------------------------- pedaços de XML

def img(res, x, y, w, h, tint=None, extra=""):
    t = f' tintColor="{tint}"' if tint else ""
    return f'''      <PartImage x="{x}" y="{y}" width="{w}" height="{h}"{t}>{extra}
        <Image resource="{res}"/>
      </PartImage>'''


def text(x, y, w, h, size, weight, color, template, *params, align="CENTER", extra=""):
    ps = "".join(f'<Parameter expression="{p}"/>' for p in params)
    return f'''      <PartText x="{x}" y="{y}" width="{w}" height="{h}">{extra}
        <Text align="{align}">
          <Font family="SYNC_TO_DEVICE" size="{size}" weight="{weight}" color="{color}">
            <Template>{template}{ps}</Template>
          </Font>
        </Text>
      </PartText>'''


def colors(cid, label, options):
    opts = "\n".join(f'      <ColorOption id="{i}" displayName="{n}" colors="{c}"/>' for i, (n, _, c) in enumerate(options))
    return f'''  <UserConfigurations>
    <ColorConfiguration id="{cid}" displayName="{label}" defaultValue="0">
{opts}
    </ColorConfiguration>
  </UserConfigurations>
''', [(label, "Cor")] + [(n, t) for n, t, _ in options]


def watchface(title, body, fonts="", config=""):
    bf = f"  <BitmapFonts>\n{fonts}\n  </BitmapFonts>\n" if fonts else ""
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- {title}. Gerado por tools/esportes.py (não edite à mão). -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
{config}{bf}  <Scene backgroundColor="#ff000000">
{body}
  </Scene>
</WatchFace>
'''


def clock(x, y, w, h, family, size, tint, amb_y=None, amb_size=None, fmt="hh:mm", amb_color="#ff9a9a9a"):
    """Hora com a fonte bitmap; no Always On troca por uma hora fina em cinza."""
    return f'''    <DigitalClock x="0" y="0" width="450" height="450">
      <TimeText format="{fmt}" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="{x}" y="{y}" width="{w}" height="{h}" tintColor="{tint}">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <BitmapFont family="{family}" size="{size}"/>
      </TimeText>
      <TimeText format="{fmt}" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{amb_y if amb_y is not None else y}" width="450" height="{h}" alpha="0">
        <Variant mode="AMBIENT" target="alpha" value="255"/>
        <Font family="SYNC_TO_DEVICE" size="{amb_size or int(size * 0.8)}" weight="THIN" color="{amb_color}"/>
      </TimeText>
    </DigitalClock>'''


def group(name, *parts, ambient_hide=True):
    v = '\n      <Variant mode="AMBIENT" target="alpha" value="0"/>' if ambient_hide else ""
    return f'    <Group name="{name}" x="0" y="0" width="450" height="450">{v}\n' + "\n".join(parts) + "\n    </Group>"


def date(y, color, size=22, weight="SEMI_BOLD", w=450, x=0):
    return text(x, y, w, 30, size, weight, color, "%s %s", "[DAY_OF_WEEK_S]", "[DAY]")


SLOT_MARK = "    <!-- complicacoes:inicio (gerado por tools/complicacoes.py) -->\n    <!-- complicacoes:fim -->"
HR = "round([HEART_RATE])"
STEP_FRAC = "(clamp([STEP_PERCENT], 0, 100) / 100)"


# ---------------------------------------------------------------- ícones

def icon_heart(s=24):
    m = canvas(s, s)
    d = ImageDraw.Draw(m)
    pts = []
    for i in range(80):
        t = 2 * math.pi * i / 80
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((k(s / 2 + x * s / 36), k(s / 2 + 1 + y * s / 36)))
    d.polygon(pts, fill=(255, 255, 255, 255))
    return m


def icon_foot(s=24, angle=0):
    m = canvas(s, s)
    d = ImageDraw.Draw(m)
    d.ellipse([k(s * .3), k(s * .28), k(s * .68), k(s * .78)], fill=(255, 255, 255, 255))
    d.ellipse([k(s * .36), k(s * .74), k(s * .62), k(s * .98)], fill=(255, 255, 255, 255))
    for i, (x, y, r) in enumerate([(.36, .17, .07), (.47, .1, .065), (.57, .1, .06), (.65, .15, .055), (.7, .23, .05)]):
        d.ellipse([k(s * (x - r)), k(s * (y - r)), k(s * (x + r)), k(s * (y + r))], fill=(255, 255, 255, 255))
    return m.rotate(-angle, Image.BICUBIC) if angle else m


def icon_battery(s=24):
    m = canvas(s, s)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([k(s * .1), k(s * .28), k(s * .82), k(s * .72)], radius=k(3), outline=(255, 255, 255, 255), width=k(2))
    d.rectangle([k(s * .84), k(s * .4), k(s * .92), k(s * .6)], fill=(255, 255, 255, 255))
    d.rectangle([k(s * .2), k(s * .38), k(s * .6), k(s * .62)], fill=(255, 255, 255, 255))
    return m


def icons(f, s=24):
    f.save(icon_heart(s), "ic_coracao")
    f.save(icon_foot(s, 20), "ic_passos")
    f.save(icon_battery(s), "ic_bateria")


def stat(icon, x, y, color, tpl, expr, size=22, w=110, ic=22, weight="BOLD"):
    """Ícone + número em linha (o ícone fica à esquerda do texto)."""
    return "\n".join([img(icon, x, y + (30 - ic) // 2, ic, ic, color),
                      text(x + ic + 6, y, w - ic - 6, 30, size, weight, color, tpl, expr, align="START")])


# ================================================================ CORRIDA

@face("corrida")
def corrida():
    f = Face("corrida")
    xx, yy = grid()
    r = np.hypot(xx - C, yy - C)
    # gramado escuro no meio, pista de tartan vermelha em volta
    n = noise(11, 90, octaves=2)
    grass = mix((14, 30, 22), (24, 48, 32), np.clip(1 - r / 170, 0, 1) * 0.8 + n[..., None][..., 0] * 0.2)
    tart = mix((150, 52, 38), (182, 70, 50), noise(12, 220)) * (0.92 + 0.08 * noise(13, 40)[..., None])
    track = (r > 168)[..., None]
    base = np.where(track, tart, grass)
    bg = rgb(base)
    d = ImageDraw.Draw(bg)
    for lr in [168, 180.8, 193.6, 206.4, 219.2]:
        d.ellipse([k(C - lr), k(C - lr), k(C + lr), k(C + lr)], outline=(240, 236, 230, 220), width=k(1.6))
    # linha de chegada (12 horas) e números das raias
    d.rectangle([k(C - 2), k(C - 222), k(C + 2), k(C - 168)], fill=(250, 250, 250, 255))
    ft = ImageFont.truetype(str(FONTS / "InterDisplay-Bold.otf"), k(9))
    for i, lr in enumerate([174.4, 187.2, 200, 212.8]):
        x, y = polar(lr, 6)
        d.text((k(x), k(y)), str(i + 1), font=ft, fill=(255, 255, 255, 200), anchor="mm")
    sombra = canvas()
    ImageDraw.Draw(sombra).ellipse([k(C - 168), k(C - 168), k(C + 168), k(C + 168)], outline=(0, 0, 0, 120), width=k(6))
    bg.alpha_composite(blur(sombra, k(8)))
    f.save(bg, "pista_fundo")

    # corredor: um ponto brilhante com rastro, numa "mão de segundos" que gira a pista
    lr = 200
    hw = 150
    hand = canvas(hw, lr + 14)
    for i in range(28, -1, -1):
        a = -i * 1.1
        x, y = polar(lr, a, hw / 2, lr + 14)
        rr = 9 * (1 - i / 34)
        al = int(255 * (1 - i / 29) ** 1.6)
        layer = canvas(hw, lr + 14)
        ImageDraw.Draw(layer).ellipse([k(x - rr), k(y - rr), k(x + rr), k(y + rr)], fill=(255, 255, 255, al))
        hand.alpha_composite(layer)
    glow = blur(hand, k(6))
    glow.alpha_composite(hand)
    hsize = f.save(glow, "corredor")
    icons(f)

    font = f.digits("InterDisplay-BlackItalic.otf", 86, 100, shadow=3)
    cfg, strings = colors("accent", "cor_destaque", [
        ("cor_laranja", "Laranja", "#ffff8a1f"), ("cor_limao", "Limão", "#ffc6f03a"),
        ("cor_ciano", "Ciano", "#ff3fd8ff"), ("cor_rosa", "Rosa", "#ffff5a9e"), ("cor_branco", "Branco", "#ffffffff")])
    A = "[CONFIGURATION.accent.0]"
    body = "\n".join([
        group("pista",
              img("pista_fundo", 0, 0, 450, 450),
              '''      <PartDraw x="0" y="0" width="450" height="450">
        <Arc centerX="225" centerY="225" width="312" height="312" startAngle="0" endAngle="360">
          <Stroke color="#33ffffff" thickness="6" cap="ROUND"/>
        </Arc>
        <Arc centerX="225" centerY="225" width="312" height="312" startAngle="0" endAngle="0">
          <Transform target="endAngle" value="clamp([STEP_PERCENT], 0, 100) * 3.6"/>
          <Stroke color="''' + A + '''" thickness="6" cap="ROUND"/>
        </Arc>
      </PartDraw>''',
              date(108, "#ffd8e0d8", 22),
              stat("ic_coracao", 104, 270, "#ffff5a5a", "%s", HR, w=86),
              stat("ic_passos", 190, 270, A, "%s", "[STEP_COUNT]", w=104),
              stat("ic_bateria", 300, 270, "#ffd8e0d8", "%s%%", "[BATTERY_PERCENT]", size=18, w=70, ic=20)),
        f'''    <AnalogClock x="0" y="0" width="450" height="450">
      <SecondHand resource="corredor" x="{225 - hsize[0] // 2}" y="{225 - hsize[1]}" width="{hsize[0]}" height="{hsize[1]}" pivotX="0.5" pivotY="1" tintColor="{A}">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <Sweep frequency="15"/>
      </SecondHand>
    </AnalogClock>''',
        clock(0, 152, 450, 100, "n", 100, "#ffffffff", amb_size=90),
        SLOT_MARK,
    ])
    xml = watchface("Corrida: pista de atletismo, um corredor dá uma volta por minuto e o anel mostra a meta de passos",
                    body, font, cfg)
    f.write("Corrida", "Digital, pista de atletismo",
            "Uma pista de atletismo em volta da tela: um corredor de luz dá uma volta por minuto pelas raias, como os "
            "segundos. Por dentro, o anel enche conforme você chega na meta de passos. Hora grande em itálico, "
            "batimentos, passos e bateria, e um espaço para o atalho do seu app favorito. Tem 5 cores para o corredor e o anel.", xml, strings)


# ================================================================ CAMINHADA

FOOT_PATH = [(96, 338 + (7 if i % 2 else -7) - 0.0016 * (96 + i * 26 - 225) ** 2) for i in range(10)]
FOOT_PATH = [(96 + i * 26, round(y)) for i, (_, y) in enumerate(FOOT_PATH)]


@face("caminhada")
def caminhada():
    f = Face("caminhada")
    xx, yy = grid()
    h = noise(21, 3, octaves=3)
    base = mix((16, 34, 26), (30, 52, 38), np.clip(h * 1.3 - 0.2, 0, 1))
    # curvas de nível: linhas onde a "altitude" cruza um múltiplo
    lv = h * 26
    fr = np.abs(lv - np.round(lv))
    gx, gy = np.gradient(lv)
    width = np.hypot(gx, gy) * S * 0.9 + 0.02
    line = np.clip(1 - fr / width, 0, 1)
    major = (np.round(lv) % 5 == 0)
    base = base + line[..., None] * np.where(major[..., None], 60, 32) * np.array([0.8, 1.0, 0.75])
    bg = rgb(base)
    # trilha tracejada
    d = ImageDraw.Draw(bg)
    pts = [(50, 300)] + [(x, y + (-9 if i % 2 else 9)) for i, (x, y) in enumerate(FOOT_PATH)] + [(372, 318)]
    path = []
    for i in range(len(pts) - 1):
        for t in np.linspace(0, 1, 30, endpoint=False):
            path.append((pts[i][0] * (1 - t) + pts[i + 1][0] * t, pts[i][1] * (1 - t) + pts[i + 1][1] * t))
    for i in range(0, len(path) - 4, 8):
        d.line([(k(x), k(y)) for x, y in path[i:i + 4]], fill=(200, 180, 140, 90), width=k(2.5))
    vig = canvas()
    ImageDraw.Draw(vig).ellipse([k(-30), k(-30), k(480), k(480)], outline=(0, 0, 0, 200), width=k(70))
    bg.alpha_composite(blur(vig, k(40)))
    f.save(bg, "mapa")

    # pegadas ao longo da trilha: cada uma acende a cada 10% da meta
    feet = []
    for i, (x, y) in enumerate(FOOT_PATH):
        f.save(icon_foot(30, 12 if i % 2 else -12), f"pe_{i}")
        alpha = f"60 + clamp(([STEP_PERCENT] - {i * 10}) * 19.5, 0, 195)"
        feet.append(img(f"pe_{i}", x - 15, y - 15, 30, 30, "[CONFIGURATION.accent.0]",
                        f'\n        <Transform target="alpha" value="{alpha}"/>'))
    flag = canvas(30, 40)
    d = ImageDraw.Draw(flag)
    d.rectangle([k(6), k(4), k(9), k(38)], fill=(235, 225, 200, 255))
    d.polygon([(k(9), k(4)), (k(27), k(10)), (k(9), k(18))], fill=(255, 255, 255, 255))
    f.save(flag, "bandeira")
    icons(f)

    font = f.digits("InterDisplay-SemiBold.otf", 96, 106)
    cfg, strings = colors("accent", "cor_destaque", [
        ("cor_areia", "Areia", "#fff0c27a"), ("cor_folha", "Folha", "#ff9be07a"),
        ("cor_ceu", "Céu", "#ff8fd0ff"), ("cor_pessego", "Pêssego", "#ffffa27a"), ("cor_branco", "Branco", "#fff4f4ee")])
    A = "[CONFIGURATION.accent.0]"
    body = "\n".join([
        group("trilha",
              img("mapa", 0, 0, 450, 450),
              date(78, "#ffc9d6c4", 22),
              text(0, 224, 450, 46, 40, "BOLD", A, "%s", "[STEP_COUNT]"),
              text(0, 266, 450, 26, 17, "MEDIUM", "#ffb9c9b4", "/ %s", "[STEP_GOAL]"),
              *feet,
              img("bandeira", 356, 290, 30, 40, A),
              stat("ic_coracao", 132, 401, "#ffe7a9a0", "%s", HR, size=18, w=66, ic=18),
              stat("ic_bateria", 256, 401, "#ffc9d6c4", "%s%%", "[BATTERY_PERCENT]", size=18, w=66, ic=18)),
        clock(0, 112, 450, 106, "n", 106, "#fff6f2e6", amb_size=90),
        SLOT_MARK,
    ])
    xml = watchface("Caminhada: mapa topográfico e uma trilha de pegadas que acende até a meta de passos", body, font, cfg)
    f.write("Caminhada", "Digital, trilha no mapa",
            "Um mapa topográfico com curvas de nível e uma trilha de 10 pegadas: a cada 10% da sua meta de passos "
            "uma pegada acende, até chegar na bandeira. Passos em destaque, hora grande, batimentos, bateria e um "
            "espaço para o atalho do seu app favorito. "
            "Tem 5 cores para as pegadas.", xml, strings)


# ================================================================ CICLISMO

@face("ciclismo")
def ciclismo():
    f = Face("ciclismo")
    xx, yy = grid()
    r = np.hypot(xx - C, yy - C)
    ang = np.arctan2(xx - C, -(yy - C))
    # asfalto escuro com faixas de velocidade sutis
    n = noise(31, 260)
    base = mix((18, 20, 24), (30, 33, 38), np.clip(1 - r / 230, 0, 1) * 0.7 + n * 0.3)
    streak = (np.sin(ang * 40 + noise(32, 8) * 6) > 0.97) * np.clip((r - 120) / 80, 0, 1) * 10
    bg = rgb(base + streak[..., None])
    d = ImageDraw.Draw(bg)
    # zonas de batimento: arco em 5 cores no alto
    zones = [(60, 100, (80, 150, 255)), (100, 125, (70, 210, 120)), (125, 145, (250, 210, 60)),
             (145, 165, (255, 140, 40)), (165, 190, (255, 60, 60))]
    for lo, hi, col in zones:
        a0 = -110 + (lo - 60) / 130 * 220
        a1 = -110 + (hi - 60) / 130 * 220
        d.arc([k(C - 168), k(C - 168), k(C + 168), k(C + 168)], a0 - 90 + 1, a1 - 90 - 1, fill=col + (255,), width=k(9))
    f.save(bg, "asfalto")

    # coroa (engrenagem) que gira uma vez por minuto
    ring = canvas()
    d = ImageDraw.Draw(ring)
    teeth = 48
    pts = []
    for i in range(teeth * 4):
        a = i * 360 / (teeth * 4)
        rr = [219, 223, 223, 219][i % 4] if False else (223 if i % 4 in (1, 2) else 211)
        pts.append(tuple(k(v) for v in polar(rr, a)))
    d.polygon(pts, fill=(190, 194, 200, 255))
    d.ellipse([k(C - 196), k(C - 196), k(C + 196), k(C + 196)], fill=(0, 0, 0, 0))
    hole = canvas()
    ImageDraw.Draw(hole).ellipse([k(C - 197), k(C - 197), k(C + 197), k(C + 197)], fill=(255, 255, 255, 255))
    ring.putalpha(Image.fromarray(np.minimum(np.asarray(ring.getchannel("A")), 255 - np.asarray(hole.getchannel("A")))))
    sh = np.clip(0.75 + 0.35 * np.cos(ang - 0.8) , 0.5, 1.1)
    arr = np.asarray(ring).astype(np.float32)
    arr[..., :3] *= sh[..., None]
    ring = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(ring)
    for i in range(5):
        x, y = polar(204, i * 72)
        d.ellipse([k(x - 4), k(y - 4), k(x + 4), k(y + 4)], fill=(60, 62, 66, 255), outline=(220, 222, 226, 255), width=k(1))
    f.save(ring, "coroa")
    mk = canvas(22, 22)
    ImageDraw.Draw(mk).ellipse([k(2), k(2), k(20), k(20)], fill=(255, 255, 255, 255), outline=(20, 20, 24, 255), width=k(3.5))
    f.save(mk, "marcador")
    icons(f)

    font = f.digits("InterDisplay-ExtraBoldItalic.otf", 100, 110, shadow=3)
    cfg, strings = colors("accent", "cor_destaque", [
        ("cor_branco", "Branco", "#ffffffff #ffffffff"), ("cor_dourado", "Dourado", "#ffffe08a #ffffcf6a"),
        ("cor_vermelho", "Vermelho", "#ffff7466 #ffff6a5a"), ("cor_azul", "Azul", "#ff8cc4ff #ff7ab0ff"),
        ("cor_verde", "Verde", "#ff9af0aa #ff80dc96")])
    A = "[CONFIGURATION.accent.0]"
    frac = "clamp((round([HEART_RATE]) - 60) / 130, 0, 1)"
    th = f"(-110 + {frac} * 220) * 3.14159 / 180"
    body = "\n".join([
        group("estrada",
              img("asfalto", 0, 0, 450, 450),
              img("marcador", 214, 46, 22, 22, None,
                  f'\n        <Transform target="x" value="214 + 168 * sin({th})"/>'
                  f'\n        <Transform target="y" value="46 + 168 - 168 * cos({th})"/>'),
              stat("ic_coracao", 176, 84, "#ffff6a6a", "%s bpm", HR, size=22, w=120),
              date(356, "#ffb8bcc4", 20)),
        f'''    <AnalogClock x="0" y="0" width="450" height="450">
      <SecondHand resource="coroa" x="0" y="0" width="450" height="450" pivotX="0.5" pivotY="0.5" tintColor="[CONFIGURATION.accent.1]">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <Sweep frequency="15"/>
      </SecondHand>
    </AnalogClock>''',
        clock(0, 128, 450, 110, "n", 110, A, amb_size=94),
        SLOT_MARK,
    ])
    xml = watchface("Ciclismo: coroa de bicicleta que gira com os segundos e marcador nas zonas de batimento", body, font, cfg)
    f.write("Ciclismo", "Digital, coroa e zonas de batimento",
            "A borda é uma coroa de bicicleta que gira uma volta por minuto, como se você estivesse pedalando. No alto, "
            "um marcador corre pelas 5 zonas de batimento (azul até vermelho) conforme o coração acelera. Hora grande "
            "em itálico, 2 widgets que você escolhe (como bateria e pôr do sol) e, no meio, o atalho do seu app favorito. "
            "Tem 5 cores para a hora e a coroa, incluindo dourado.", xml, strings)


# ================================================================ MTB

def ridge(seed, w, base_y, amp, cells):
    n = noise(seed, cells, (k(w), 4))[0]
    return base_y - amp * (n - 0.5) * 2


@face("mtb")
def mtb():
    f = Face("mtb")
    xx, yy = grid()
    t = np.clip(yy / 330, 0, 1)
    sky = np.where((t < 0.55)[..., None], mix((34, 22, 70), (150, 60, 110), t / 0.55),
                   mix((150, 60, 110), (255, 150, 70), (t - 0.55) / 0.45))
    sun = np.exp(-((xx - 300) ** 2 + (yy - 250) ** 2) / (2 * 26 ** 2))
    halo = np.exp(-((xx - 300) ** 2 + (yy - 250) ** 2) / (2 * 90 ** 2))
    sky = sky + (255 - sky) * np.clip(sun * 1.6, 0, 1)[..., None] * 0.95 + halo[..., None] * np.array([60, 30, 0])
    rng = np.random.default_rng(41)
    bg = rgb(sky)
    d = ImageDraw.Draw(bg)
    for _ in range(60):
        x, y = rng.uniform(0, 450), rng.uniform(0, 150)
        rr = rng.uniform(0.6, 1.4)
        d.ellipse([k(x - rr), k(y - rr), k(x + rr), k(y + rr)], fill=(255, 240, 255, int(rng.uniform(80, 200))))
    f.save(bg, "ceu")

    LW = 500
    def layer(seed, base_y, amp, cells, color, trees=0, trail=False, rocks=False):
        im = canvas(LW, W)
        dd = ImageDraw.Draw(im)
        top = ridge(seed, LW, base_y, amp, cells)
        xs = np.arange(len(top)) / S
        poly = [(k(x), k(y)) for x, y in zip(xs[::4], top[::4])] + [(k(LW), k(W)), (0, k(W))]
        dd.polygon(poly, fill=color)
        r2 = np.random.default_rng(seed)
        for _ in range(trees):
            x = r2.uniform(0, LW)
            y = top[min(int(x * S), len(top) - 1)] + r2.uniform(2, 10)
            hgt = r2.uniform(18, 38)
            for j in range(3):
                ww = hgt * (0.42 - j * 0.1)
                yy0 = y - hgt * (0.25 + j * 0.28)
                dd.polygon([(k(x - ww), k(yy0 + hgt * 0.38)), (k(x + ww), k(yy0 + hgt * 0.38)), (k(x), k(yy0 - hgt * 0.1))], fill=color)
            dd.rectangle([k(x - 1.5), k(y - 6), k(x + 1.5), k(y + 4)], fill=color)
        if trail:
            pts = []
            for i in range(60):
                tt = i / 59
                x = 40 + tt * 420
                y = 452 - tt * 90 + 22 * math.sin(tt * 9)
                pts.append((k(x), k(y)))
            dd.line(pts, fill=(150, 98, 64, 255), width=k(9), joint="curve")
            dd.line(pts, fill=(185, 125, 80, 255), width=k(3), joint="curve")
        if rocks:
            for _ in range(10):
                x, y = r2.uniform(20, LW - 20), r2.uniform(395, 445)
                rr = r2.uniform(3, 8)
                dd.ellipse([k(x - rr * 1.4), k(y - rr), k(x + rr * 1.4), k(y + rr * 0.5)], fill=(52, 38, 44, 255))
        return im
    f.save(layer(42, 262, 36, 5, (98, 56, 104, 255)), "serra_longe")
    f.save(layer(43, 300, 26, 4, (58, 34, 66, 255), trees=26), "serra_meio")
    f.save(layer(44, 352, 20, 3, (30, 20, 30, 255), trees=10, trail=True, rocks=True), "serra_perto")
    icons(f)

    font = f.digits("InterDisplay-BlackItalic.otf", 92, 104, shadow=5)
    cfg, strings = colors("accent", "cor_hora", [
        ("cor_branco", "Branco", "#ffffffff"), ("cor_ambar", "Âmbar", "#ffffc977"), ("cor_rosa", "Rosa", "#ffffa6c8"),
        ("cor_lavanda", "Lavanda", "#ffd2c2ff"), ("cor_menta", "Menta", "#ffa8f5d0")])
    strings[0] = ("cor_hora", "Cor da hora")
    gx = "clamp([ACCELEROMETER_ANGLE_X], -40, 40) / 40"
    def par(name, fct):
        return img(name, -25, 0, LW, 450, None, f'\n        <Gyro x="{fct} * {gx}"/>')
    body = "\n".join([
        group("montanha",
              img("ceu", 0, 0, 450, 450),
              par("serra_longe", -6), par("serra_meio", -13), par("serra_perto", -22),
              date(180, "#ffffe6d6", 22),
              stat("ic_coracao", 118, 384, "#ffff7a6a", "%s", HR, size=20, w=74, ic=20),
              stat("ic_passos", 192, 384, "#ffffd0a0", "%s", "[STEP_COUNT]", size=20, w=92, ic=20),
              stat("ic_bateria", 286, 384, "#ffe8d8d0", "%s%%", "[BATTERY_PERCENT]", size=17, w=64, ic=18)),
        clock(0, 74, 450, 104, "n", 104, "[CONFIGURATION.accent.0]", amb_size=88, amb_y=150),
        SLOT_MARK,
    ])
    xml = watchface("MTB: serras ao pôr do sol em camadas que se mexem quando você inclina o braço", body, font, cfg)
    f.write("MTB", "Digital, serra ao pôr do sol",
            "Mountain bike: serras em camadas ao pôr do sol, com pinheiros, pedras e uma trilha de terra que desce o "
            "morro. Quando você inclina o braço as camadas se mexem em velocidades diferentes, dando profundidade. "
            "Hora grande no céu (5 cores), batimentos, passos, bateria e, no alto, o atalho do seu app favorito. "
            "Na prévia, passe o mouse ou o dedo pelo relógio.", xml, strings, {"tilt": True})


# ================================================================ FUTEBOL

@face("futebol")
def futebol():
    f = Face("futebol")
    xx, yy = grid()
    stripe = (np.floor((xx + 9) / 50) % 2)[..., None]
    n = noise(51, 300)[..., None]
    base = np.where(stripe > 0, np.array([44, 122, 52]), np.array([38, 108, 46])) * (0.9 + 0.12 * n)
    base = base * (1 - 0.35 * np.clip((np.hypot(xx - C, yy - C) - 150) / 80, 0, 1))[..., None]
    bg = rgb(base)
    d = ImageDraw.Draw(bg)
    L = (245, 248, 240, 230)
    lw = k(2.4)
    d.line([(0, k(C)), (k(W), k(C))], fill=L, width=lw)
    d.ellipse([k(C - 72), k(C - 72), k(C + 72), k(C + 72)], outline=L, width=lw)
    d.ellipse([k(C - 4), k(C - 4), k(C + 4), k(C + 4)], fill=L)
    d.line([(k(28), 0), (k(28), k(W))], fill=L, width=lw)
    d.line([(k(422), 0), (k(422), k(W))], fill=L, width=lw)
    for top in (True, False):
        y0, y1, y2 = (0, 72, 26) if top else (W, W - 72, W - 26)
        d.rectangle([k(C - 120), k(min(y0, y1)), k(C + 120), k(max(y0, y1))], outline=L, width=lw)
        d.rectangle([k(C - 56), k(min(y0, y2)), k(C + 56), k(max(y0, y2))], outline=L, width=lw)
        cy = 50 if top else W - 50
        arc = [k(C - 55), k(cy - 55), k(C + 55), k(cy + 55)]
        if top:
            d.arc(arc, 38, 142, fill=L, width=lw)
        else:
            d.arc(arc, 218, 322, fill=L, width=lw)
    f.save(bg, "gramado")

    # placar: duas caixas escuras com a faixa da cor do time em cima
    pl = canvas(118, 112)
    ImageDraw.Draw(pl).rounded_rectangle([k(2), k(4), k(116), k(110)], radius=k(14), fill=(255, 255, 255, 255))
    sh = blur(pl, k(8)).getchannel("A").point(lambda v: int(v * 0.6))
    shadow = Image.new("RGBA", pl.size, (0, 0, 0, 0))
    shadow.putalpha(sh)
    f.save(shadow, "placar_sombra")
    box = canvas(110, 100)
    ImageDraw.Draw(box).rounded_rectangle([0, 0, k(110), k(100)], radius=k(12), fill=(16, 22, 20, 235))
    f.save(box, "placar")
    band = canvas(110, 10)
    ImageDraw.Draw(band).rounded_rectangle([0, 0, k(110), k(20)], radius=k(12), fill=(255, 255, 255, 255))
    f.save(band.crop((0, 0, k(110), k(10))), "faixa")

    # bola que gira em volta do círculo central com os segundos
    R = 150
    hand = canvas(40, R + 20)
    bl = canvas(40, R + 20)
    db = ImageDraw.Draw(bl)
    bx, by, br = 20, 20, 11
    db.ellipse([k(bx - br + 3), k(by - br + 4), k(bx + br + 3), k(by + br + 4)], fill=(0, 0, 0, 110))
    hand.alpha_composite(blur(bl, k(3)))
    ball = canvas(40, R + 20)
    dd = ImageDraw.Draw(ball)
    dd.ellipse([k(bx - br), k(by - br), k(bx + br), k(by + br)], fill=(250, 250, 250, 255), outline=(40, 40, 40, 255), width=k(1))
    pent = [tuple(k(v) for v in polar(4.5, i * 72, bx, by)) for i in range(5)]
    dd.polygon(pent, fill=(30, 30, 30, 255))
    for i in range(5):
        x0, y0 = polar(4.5, i * 72, bx, by)
        x1, y1 = polar(br - 0.5, i * 72, bx, by)
        dd.line([(k(x0), k(y0)), (k(x1), k(y1))], fill=(30, 30, 30, 255), width=k(1.2))
        x2, y2 = polar(br - 1, i * 72 + 36, bx, by)
        dd.ellipse([k(x2 - 2.6), k(y2 - 2.6), k(x2 + 2.6), k(y2 + 2.6)], fill=(30, 30, 30, 255))
    hand.alpha_composite(ball)
    f.save(hand, "bola")
    icons(f)

    font = f.digits("InterDisplay-Black.otf", 74, 84)
    cfg, strings = colors("time", "cor_time", [
        ("cor_verde_amarelo", "Verde e amarelo", "#ffffd21a #ff1fa34b"),
        ("cor_vermelho_preto", "Vermelho e preto", "#ffe5262b #ff2b2b2b"),
        ("cor_azul_branco", "Azul e branco", "#ff2f6fe0 #fff2f2f2"),
        ("cor_tricolor", "Tricolor", "#ffd3202a #ff1f4fb0"),
        ("cor_laranja_roxo", "Laranja e roxo", "#ffff8a1f #ff7a3fd0")])
    strings[0] = ("cor_time", "Cores do time")
    body = "\n".join([
        group("campo",
              img("gramado", 0, 0, 450, 450),
              img("placar_sombra", 104, 175, 118, 112), img("placar_sombra", 228, 175, 118, 112),
              img("placar", 108, 176, 110, 100), img("placar", 232, 176, 110, 100),
              img("faixa", 108, 176, 110, 10, "[CONFIGURATION.time.0]"),
              img("faixa", 232, 176, 110, 10, "[CONFIGURATION.time.1]"),
              '''      <PartDraw x="219" y="208" width="12" height="44">
        <Ellipse x="0" y="4" width="12" height="12"><Fill color="#ffffffff"/></Ellipse>
        <Ellipse x="0" y="28" width="12" height="12"><Fill color="#ffffffff"/></Ellipse>
      </PartDraw>''',
              date(136, "#ffffffff", 20),
              stat("ic_coracao", 132, 300, "#ffffffff", "%s", HR, size=20, w=76, ic=20),
              stat("ic_passos", 222, 300, "#ffffffff", "%s", "[STEP_COUNT]", size=20, w=100, ic=20)),
        f'''    <AnalogClock x="0" y="0" width="450" height="450">
      <SecondHand resource="bola" x="205" y="{225 - R - 20}" width="40" height="{R + 20}" pivotX="0.5" pivotY="1">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <Sweep frequency="15"/>
      </SecondHand>
    </AnalogClock>''',
        f'''    <DigitalClock x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <TimeText format="hh" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="108" y="188" width="110" height="84">
        <BitmapFont family="n" size="84"/>
      </TimeText>
      <TimeText format="mm" align="CENTER" x="232" y="188" width="110" height="84">
        <BitmapFont family="n" size="84"/>
      </TimeText>
    </DigitalClock>
    <DigitalClock x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="180" width="450" height="90">
        <Font family="SYNC_TO_DEVICE" size="80" weight="THIN" color="#ff9aa89a"/>
      </TimeText>
    </DigitalClock>''',
        SLOT_MARK,
    ])
    xml = watchface("Futebol: campo visto de cima, hora num placar e a bola girando com os segundos", body, font, cfg)
    f.write("Futebol", "Digital, placar no gramado",
            "O campo visto de cima, com o gramado listrado e as linhas brancas. A hora aparece num placar, horas de um "
            "lado e minutos do outro, com as cores do seu time em cima (5 combinações). A bola dá uma volta no círculo "
            "central a cada minuto. Batimentos, passos e, na grande área, o atalho do seu app favorito.",
            xml, strings)


# ================================================================ NATAÇÃO

ROPES = [92, 180, 270, 358]


@face("natacao")
def natacao():
    f = Face("natacao")
    xx, yy = grid()
    depth = mix((20, 120, 190), (40, 175, 215), np.clip(1 - np.abs(yy - C) / 260, 0, 1))
    bg = rgb(depth)
    d = ImageDraw.Draw(bg)
    # faixas pretas no fundo da piscina (no meio de cada raia), com o T no fim
    for cy in [46, 136, 225, 314, 404]:
        d.rectangle([k(56), k(cy - 5), k(394), k(cy + 5)], fill=(20, 60, 110, 200))
        for x in (56, 394):
            d.rectangle([k(x - 3), k(cy - 16), k(x + 3), k(cy + 16)], fill=(20, 60, 110, 200))
    bg = bg.filter(ImageFilter.GaussianBlur(k(1.2)))

    def caustics(seed, strength):
        n1 = noise(seed, 7, octaves=2)
        n2 = noise(seed + 1, 9, octaves=2)
        c = np.clip(1 - np.abs(np.sin(n1 * 26)) * 3, 0, 1) * np.clip(1 - np.abs(np.sin(n2 * 22)) * 3, 0, 1) ** 0.5
        a = (np.clip(c, 0, 1) * strength).astype(np.uint8)
        im = Image.new("RGBA", (k(W + 40), k(W + 40)), (235, 255, 255, 0))
        im.putalpha(Image.fromarray(a).resize(im.size, Image.BILINEAR))
        return im
    cs = caustics(61, 90)
    bg.alpha_composite(cs.crop((k(20), k(20), k(W + 20), k(W + 20))))
    f.save(bg, "piscina")
    f.save(caustics(71, 120), "brilho_agua")

    # cordas de raia: boias alternando cores (vermelho perto das bordas)
    rope = canvas()
    dr = ImageDraw.Draw(rope)
    for y in ROPES:
        dr.line([(0, k(y + 3)), (k(W), k(y + 3))], fill=(0, 30, 60, 90), width=k(8))
        for i, x in enumerate(np.arange(-4, W + 8, 13)):
            edge = x < 70 or x > 380
            col = (230, 50, 50) if edge else [(250, 250, 250), (40, 110, 230), (250, 210, 40)][(i // 2) % 3]
            dr.ellipse([k(x - 6.5), k(y - 5), k(x + 6.5), k(y + 5)], fill=col + (255,))
            dr.ellipse([k(x - 4), k(y - 3.5), k(x + 1), k(y - 0.5)], fill=(255, 255, 255, 140))
    f.save(rope, "cordas")

    # nadador visto de cima (touca, braçada e espuma); dois sentidos
    sw = canvas(80, 44)
    ds = ImageDraw.Draw(sw)
    for i in range(7):
        x = 6 + i * 6
        rr = 4 + i * 0.6
        ds.ellipse([k(x - rr), k(22 - rr), k(x + rr), k(22 + rr)], fill=(255, 255, 255, int(40 + i * 14)))
    ds.ellipse([k(34), k(13), k(64), k(31)], fill=(220, 240, 250, 255))
    ds.line([(k(48), k(15)), (k(70), k(4))], fill=(230, 200, 175, 255), width=k(5))
    ds.line([(k(44), k(29)), (k(30), k(40))], fill=(230, 200, 175, 255), width=k(5))
    ds.ellipse([k(58), k(13), k(76), k(31)], fill=(255, 255, 255, 255))
    ds.ellipse([k(66), k(17), k(72), k(22)], fill=(30, 30, 30, 255))
    spl = blur(sw, k(2))
    spl.alpha_composite(sw)
    f.save(spl, "nadador_ida")
    f.save(spl.transpose(Image.FLIP_LEFT_RIGHT).transpose(Image.FLIP_TOP_BOTTOM), "nadador_volta")
    icons(f)

    font = f.digits("InterDisplay-Bold.otf", 80, 86, shadow=4)
    cfg, strings = colors("accent", "cor_touca", [
        ("cor_branco", "Branca", "#ffffffff"), ("cor_amarelo", "Amarela", "#ffffe14a"),
        ("cor_laranja", "Laranja", "#ffff8a3a"), ("cor_rosa", "Rosa", "#ffff7ab8"), ("cor_verde", "Verde", "#ff7af0a0")])
    strings[0] = ("cor_touca", "Cor da touca")
    s = "[SECOND_MILLISECOND]"
    x = f"38 + (30 - abs(30 - {s})) * 11.2"
    gx = "clamp([ACCELEROMETER_ANGLE_X], -40, 40) / 2"
    gy = "clamp([ACCELEROMETER_ANGLE_Y], -40, 40) / 2"
    body = "\n".join([
        group("piscina",
              img("piscina", 0, 0, 450, 450),
              img("brilho_agua", -20, -20, 490, 490, None,
                  f'\n        <Gyro x="{gx}" y="{gy}"/>\n        <Transform target="alpha" value="110 + 60 * sin({s} * 0.2)"/>'),
              img("nadador_ida", 38, 292, 80, 44, "[CONFIGURATION.accent.0]",
                  f'\n        <Transform target="x" value="{x}"/>\n        <Transform target="alpha" value="clamp((30 - {s}) * 1000, 0, 255)"/>'),
              img("nadador_volta", 38, 292, 80, 44, "[CONFIGURATION.accent.0]",
                  f'\n        <Transform target="x" value="{x}"/>\n        <Transform target="alpha" value="clamp(({s} - 30) * 1000, 0, 255)"/>'),
              img("cordas", 0, 0, 450, 450),
              date(104, "#ffffffff", 22, "BOLD", w=210, x=88),
              stat("ic_coracao", 250, 104, "#ffffffff", "%s", HR, size=22, w=90),
              stat("ic_passos", 140, 374, "#ffffffff", "%s", "[STEP_COUNT]", size=19, w=96, ic=19),
              stat("ic_bateria", 240, 374, "#ffffffff", "%s%%", "[BATTERY_PERCENT]", size=19, w=80, ic=20)),
        clock(0, 182, 450, 86, "n", 86, "#ffffffff", amb_size=80),
        SLOT_MARK,
    ])
    xml = watchface("Natação: piscina vista de cima, raias, reflexos na água e um nadador que vai e volta", body, font, cfg)
    f.write("Natação", "Digital, piscina vista de cima",
            "Uma piscina vista de cima com cordas de raia coloridas, faixas pretas no fundo e reflexos de luz na água "
            "que mudam quando você inclina o braço. Um nadador atravessa a raia em 30 segundos e volta nos outros 30. "
            "Hora no meio da raia central, data, batimentos, passos, bateria e o atalho do seu app favorito na raia de "
            "cima. Tem 5 cores de touca.",
            xml, strings, {"tilt": True})


# ================================================================ TÊNIS

@face("tenis")
def tenis():
    f = Face("tenis")
    xx, yy = grid()
    grain = noise(81, 320) * 0.6 + noise(82, 60) * 0.4
    inner = (np.abs(xx - C) < 140)
    g = 175 + 40 * grain
    surf = canvas()
    surf.putalpha(Image.fromarray((inner * 255).astype(np.uint8)))
    arr = np.asarray(surf).copy()
    arr[..., :3] = g[..., None].astype(np.uint8)
    f.save(Image.fromarray(arr, "RGBA"), "quadra")
    out = Image.fromarray(np.dstack([np.repeat(g[..., None] * 0.92, 3, 2), (~inner) * 255]).astype(np.uint8), "RGBA")
    f.save(out, "entorno")

    lines = canvas()
    d = ImageDraw.Draw(lines)
    L = (250, 250, 250, 245)
    lw = k(3)
    for x in (85, 120, 330, 365):
        d.line([(k(x), 0), (k(x), k(W))], fill=L, width=lw)
    for y in (62, 388):
        d.line([(k(120), k(y)), (k(330), k(y))], fill=L, width=lw)
    d.line([(k(C), k(62)), (k(C), k(388))], fill=L, width=lw)
    # rede com sombra e postes
    net = canvas()
    dn = ImageDraw.Draw(net)
    dn.rectangle([k(66), k(C + 2), k(384), k(C + 14)], fill=(0, 0, 0, 90))
    lines.alpha_composite(blur(net, k(5)))
    d.rectangle([k(70), k(C - 4), k(380), k(C + 4)], fill=(30, 34, 34, 200))
    for x in range(72, 380, 5):
        d.line([(k(x), k(C - 4)), (k(x), k(C + 4))], fill=(200, 200, 200, 90), width=1)
    d.rectangle([k(70), k(C - 5), k(380), k(C - 2.5)], fill=(255, 255, 255, 255))
    for x in (70, 380):
        d.ellipse([k(x - 6), k(C - 6), k(x + 6), k(C + 6)], fill=(70, 74, 74, 255), outline=(20, 20, 20, 255), width=k(1))
    f.save(lines, "linhas")

    ball = canvas(30, 30)
    db = ImageDraw.Draw(ball)
    db.ellipse([k(4), k(4), k(26), k(26)], fill=(212, 238, 60, 255))
    db.arc([k(-6), k(6), k(14), k(26)], -60, 60, fill=(255, 255, 255, 230), width=k(1.6))
    db.arc([k(16), k(4), k(36), k(24)], 120, 240, fill=(255, 255, 255, 230), width=k(1.6))
    db.ellipse([k(8), k(7), k(14), k(12)], fill=(255, 255, 255, 120))
    bshadow = canvas(30, 30)
    ImageDraw.Draw(bshadow).ellipse([k(6), k(8), k(26), k(24)], fill=(0, 0, 0, 120))
    f.save(blur(bshadow, k(3)), "bola_sombra")
    f.save(ball, "bola")
    panel = canvas(250, 92)
    ImageDraw.Draw(panel).rounded_rectangle([0, 0, k(250), k(92)], radius=k(22), fill=(14, 26, 22, 220))
    f.save(panel, "painel")
    icons(f)

    font = f.digits("InterDisplay-ExtraBold.otf", 84, 92, shadow=4)
    cfg, strings = colors("superficie", "cor_superficie", [
        ("cor_saibro", "Saibro", "#ffe07a46 #ffc8643a"), ("cor_grama", "Grama", "#ff74c457 #ff5aa84a"),
        ("cor_dura_azul", "Dura azul", "#ff4b8ee0 #ff4fa070"), ("cor_dura_verde", "Dura verde", "#ff4fae78 #ff3f6fa0"),
        ("cor_roxa", "Roxa", "#ff8a67d8 #ff4f9cd8")])
    strings[0] = ("cor_superficie", "Piso da quadra")
    s = "[SECOND_MILLISECOND]"
    p = f"abs(({s} % 4) - 2) / 2"     # 1 → 0 → 1 a cada 4 s: a bola cruza a quadra e volta
    hop = f"abs(sin({s} * 3.14159 / 2))"   # pulinho no ar entre os quiques
    bx = f"142 + {p} * 152"
    by = f"58 + (1 - {p}) * 300"
    body = "\n".join([
        group("quadra",
              img("entorno", 0, 0, 450, 450, "[CONFIGURATION.superficie.1]"),
              img("quadra", 0, 0, 450, 450, "[CONFIGURATION.superficie.0]"),
              img("linhas", 0, 0, 450, 450),
              img("bola_sombra", 0, 0, 30, 30, None,
                  f'\n        <Transform target="x" value="{bx}"/>\n        <Transform target="y" value="{by} + 4"/>'),
              img("bola", 0, 0, 30, 30, None,
                  f'\n        <Transform target="x" value="{bx}"/>\n        <Transform target="y" value="{by} - 14 * {hop}"/>'),
              img("painel", 100, 128, 250, 92),
              date(92, "#ffffffff", 20, "BOLD"),
              text(0, 236, 450, 26, 16, "BOLD", "#ffffffff", "SET %s", "clamp(floor([HOUR_0_23] / 6) + 1, 1, 4)"),
              stat("ic_coracao", 132, 296, "#ffffffff", "%s", HR, size=20, w=76, ic=20),
              stat("ic_passos", 222, 296, "#ffffffff", "%s", "[STEP_COUNT]", size=20, w=100, ic=20)),
        clock(100, 130, 250, 88, "n", 88, "#ffffffff", amb_size=80),
        SLOT_MARK,
    ])
    xml = watchface("Tênis: quadra vista de cima com a bola cruzando a rede e piso que muda de cor", body, font, cfg)
    f.write("Tênis", "Digital, quadra vista de cima",
            "Uma quadra de tênis vista de cima, com a rede no meio e a bola cruzando de um lado para o outro a cada "
            "2 segundos. A hora fica num placar escuro, com o set do dia (um a cada 6 horas), batimentos, passos e o "
            "atalho do seu app favorito. "
            "Dá para trocar o piso: saibro, grama, dura azul, dura verde ou roxa.", xml, strings)


# ================================================================ MUSCULAÇÃO

PLATES = [(118, 22, 100), (142, 20, 100), (164, 16, 80), (182, 12, 60)]   # (distância do centro, largura, altura)


@face("musculacao")
def musculacao():
    f = Face("musculacao")
    xx, yy = grid()
    rng = np.random.default_rng(91)
    # piso de borracha de academia: grafite com pontinhos coloridos e luz vindo de cima
    light = np.exp(-((xx - C) ** 2 / (2 * 200 ** 2) + (yy - 40) ** 2 / (2 * 190 ** 2)))
    base = mix((16, 17, 20), (44, 46, 52), light) * (0.9 + 0.1 * noise(92, 300))[..., None]
    bg = rgb(base)
    d = ImageDraw.Draw(bg)
    for _ in range(900):
        x, y = rng.uniform(0, W), rng.uniform(0, W)
        col = [(70, 72, 78), (60, 90, 130), (90, 90, 96), (120, 70, 60)][rng.integers(4)]
        rr = rng.uniform(0.5, 1.3)
        d.ellipse([k(x - rr), k(y - rr), k(x + rr), k(y + rr)], fill=col + (255,))
    # 60 marcas de segundos (descanso de 1 minuto)
    for i in range(60):
        r0 = 206 if i % 5 else 200
        x0, y0 = polar(r0, i * 6)
        x1, y1 = polar(216, i * 6)
        d.line([(k(x0), k(y0)), (k(x1), k(y1))], fill=(90, 92, 100, 255) if i % 5 else (150, 152, 160, 255),
               width=k(2 if i % 5 else 3))
    f.save(bg, "piso")

    # barra cromada, luvas e presilhas (fixas); anilhas brancas que recebem a cor
    bar = canvas(W, 120)
    db = ImageDraw.Draw(bar)
    cy = 60

    def chrome(x0, x1, h, dark=0):
        for j in range(int(h * S)):
            t = j / (h * S)
            v = int(120 + 120 * math.sin(math.pi * t) ** 0.6) - dark
            db.line([(k(x0), k(cy - h / 2) + j), (k(x1), k(cy - h / 2) + j)], fill=(v, v, v + 6, 255))
    chrome(26, 424, 8)
    for side in (-1, 1):
        a, b = sorted([C + side * 108, C + side * 200])
        chrome(a, b, 16, 10)
        a, b = sorted([C + side * 102, C + side * 110])
        chrome(a, b, 26)
        x = C + side * 192
        a, b = sorted([x, x + side * 8])
        chrome(a, b, 30, 20)
    f.save(bar, "barra")
    for i, (_, w, h) in enumerate(PLATES):
        pl = canvas(w, h)
        dp = ImageDraw.Draw(pl)
        for j in range(int(w * S)):
            t = j / (w * S)
            v = int(170 + 85 * math.sin(math.pi * t) ** 0.8)
            dp.line([(j, k(3)), (j, k(h - 3))], fill=(v, v, v, 255))
        dp.rounded_rectangle([0, 0, k(w) - 1, k(h) - 1], radius=k(4), outline=(120, 120, 120, 255), width=k(1.5))
        dp.rectangle([k(1.5), k(h / 2 - 9), k(w - 1.5), k(h / 2 + 9)], fill=(140, 140, 140, 255))
        f.save(pl, f"anilha_{i}")
    sh = canvas(W, 60)
    ImageDraw.Draw(sh).ellipse([k(40), k(20), k(410), k(40)], fill=(0, 0, 0, 160))
    f.save(blur(sh, k(10)), "sombra")
    icons(f)

    font = f.digits("InterDisplay-Black.otf", 92, 104, shadow=4)
    cfg, strings = colors("anilhas", "cor_anilhas", [
        ("cor_olimpicas", "Olímpicas", "#ffe5393b #ff2f6fe0 #ffffcf33 #ff35b55a"),
        ("cor_pretas", "Pretas", "#ff4a4c52 #ff3e4046 #ff4a4c52 #ff3e4046"),
        ("cor_neon", "Neon", "#ffff3fa0 #ff3fe0ff #ffc6ff3a #ffff8a1f"),
        ("cor_bronze", "Bronze", "#ffc98a52 #ffb47a46 #ffd9a070 #ffa86c3c"),
        ("cor_gelo", "Gelo", "#ffd6ecff #ffa9d4ff #ffeaf6ff #ff8cc4ff")])
    strings[0] = ("cor_anilhas", "Cor das anilhas")
    s = "[SECOND_MILLISECOND]"
    lift = f"-22 * pow(sin(3.14159 * {s} / 4), 2)"       # uma repetição a cada 4 segundos
    plates = []
    for i, (dx, w, h) in reversed(list(enumerate(PLATES))):
        for side in (-1, 1):
            x = C + side * dx - (w if side < 0 else 0)
            plates.append(img(f"anilha_{i}", round(x), round(300 - h / 2), w, h, f"[CONFIGURATION.anilhas.{i}]"))
    anel = """      <PartDraw x="0" y="0" width="450" height="450">
        <Arc centerX="225" centerY="225" width="420" height="420" startAngle="0" endAngle="0">
          <Transform target="endAngle" value="[SECOND_MILLISECOND] * 6"/>
          <Stroke color="[CONFIGURATION.anilhas.0]" thickness="5" cap="ROUND"/>
        </Arc>
      </PartDraw>"""
    barra = ('    <Group name="barra" x="0" y="0" width="450" height="450">\n'
             '      <Variant mode="AMBIENT" target="alpha" value="0"/>\n'
             f'      <Transform target="y" value="{lift}"/>\n'
             + img("barra", 0, 240, 450, 120) + "\n" + "\n".join(plates) + "\n    </Group>")
    body = "\n".join([
        group("academia",
              img("piso", 0, 0, 450, 450), anel,
              img("sombra", 0, 330, 450, 60),
              date(80, "#ffc8c8cc", 22),
              stat("ic_coracao", 132, 372, "#ffff6a6a", "%s", HR, size=21, w=80, ic=21),
              stat("ic_passos", 222, 372, "#ffd8d8dc", "%s", "[STEP_COUNT]", size=21, w=100, ic=21)),
        barra,
        clock(0, 110, 450, 104, "n", 104, "#ffffffff", amb_size=90),
        SLOT_MARK,
    ])
    xml = watchface("Musculação: barra com anilhas que sobe a cada 4 segundos e anel de descanso de 1 minuto", body, font, cfg)
    f.write("Musculação", "Digital, barra e anilhas",
            "Uma barra olímpica carregada de anilhas sobre o piso de borracha da academia. A barra sobe e desce numa "
            "repetição a cada 4 segundos, e o anel da borda conta 1 minuto de descanso. Hora grande, batimentos, passos "
            "e, no alto, o atalho do seu app favorito (ótimo para o app de treino). 5 cores de anilhas: olímpicas, "
            "pretas, neon, bronze e gelo.", xml, strings)


if __name__ == "__main__":
    for fid in (sys.argv[1:] or FACES):
        FACES[fid]()
