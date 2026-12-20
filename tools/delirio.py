#!/usr/bin/env python3
"""Gera a face Delírio: psicodélica de rave, prima mais louca do Tazo.

- Fundo: espiral hipnótica de arco-íris. Ao inclinar o braço ela gira e, como num
  cartão lenticular, passa por listras e vira outra espiral (cores invertidas, giro
  ao contrário).
- Mandala de olhos em volta, na cor escolhida, que gira para o outro lado.
- A cada 30 s vem o "drop": por 4 s a espiral dá duas voltas e a mandala pulsa no ritmo
  dos batimentos. Fora do drop nada se mexe sozinho (bateria).
- No centro, um portal escuro com a hora em três camadas (efeito de cor separada, que
  abre ao inclinar), a data e os widgets.

Gera as imagens, o watchface.xml e os strings.xml (pt, en, es).
Uso:  python3 tools/delirio.py && python3 tools/complicacoes.py
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
FACE = "delirio"
RES = ROOT / "faces" / FACE / "src/main/res"
OUT = RES / "drawable-nodpi"
W = 450
C = W / 2
S = 2                  # supersampling
PORTAL = 152           # raio do portal escuro do centro
DROP, DROP_LEN = 30, 4  # um drop a cada 30 s, de 4 s

ACCENTS = [
    # id, pt, en, es, cor principal, cor da separação
    ("cor_acido", "Ácido", "Acid", "Ácido", "#ffb8ff1f", "#ffff2bd6"),
    ("cor_uv", "Luz negra", "Black light", "Luz negra", "#ffb65cff", "#ff00e5ff"),
    ("cor_laser", "Laser", "Laser", "Láser", "#ff1ff2ff", "#ffff3b5c"),
    ("cor_chiclete", "Chiclete", "Bubblegum", "Chicle", "#ffff4fd8", "#ffffe414"),
    ("cor_fogo", "Fogo", "Fire", "Fuego", "#ffff8a1f", "#ff6f5cff"),
]
TXT = {
    "watch_face_name": ("Delírio", "Delirium", "Delirio"),
    "cor_destaque": ("Cor", "Color", "Color"),
}


def hsv(h, s, v):
    """HSV -> RGB vetorizado (arrays 0..1)."""
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.stack([r, g, b], -1)


def spiral(twist, hue0, arms=6):
    n = W * S
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    x, y = (x + 0.5) / S - C, (y + 0.5) / S - C
    r = np.hypot(x, y) + 1e-3
    a = np.arctan2(y, x)
    # faixas em espiral logarítmica + ondulação: cada faixa é uma cor do arco-íris
    u = arms * a / (2 * np.pi) + twist * np.log(r / 40) * 4.5 + 0.35 * np.sin(a * 12 + r / 9)
    band = u - np.floor(u)
    h = (np.floor(u) / 7 + hue0 + r / 900) % 1.0
    edge = np.clip(np.minimum(band, 1 - band) * 14, 0, 1)        # linha escura entre faixas
    v = (0.55 + 0.45 * edge) * np.clip((r - 60) / 140, 0.25, 1)
    rgb = hsv(h, np.full_like(h, 0.95), v)
    img = Image.fromarray((rgb * 255).astype(np.uint8), "RGB").resize((W, W), Image.LANCZOS)
    return img.convert("RGBA")


def stripes(img):
    """A imagem em listras verticais finas (transição lenticular)."""
    m = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(m)
    for x in range(0, W, 6):
        d.rectangle([x, 0, x + 2, W], fill=255)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (0, 0), m)
    return out


def eye(d, cx, cy, ang, L, H):
    """Olho em forma de amêndoa, apontado para o centro."""
    ca, sa = math.cos(ang), math.sin(ang)

    def p(u, v):  # u ao longo do raio, v de lado
        return ((cx + u * ca - v * sa) * S, (cy + u * sa + v * ca) * S)
    top = [p(-L + 2 * L * i / 20, H * math.sin(math.pi * i / 20)) for i in range(21)]
    bot = [p(L - 2 * L * i / 20, -H * math.sin(math.pi * i / 20)) for i in range(21)]
    d.polygon(top + bot, fill=(255, 255, 255, 255), outline=(10, 6, 16, 255), width=3 * S)
    R = H * 0.78
    d.ellipse([(cx - R) * S, (cy - R) * S, (cx + R) * S, (cy + R) * S], fill=(150, 150, 150, 255), outline=(10, 6, 16, 255), width=2 * S)
    r = R * 0.45
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=(12, 8, 18, 255))
    g = r * 0.4
    d.ellipse([(cx - r * 0.6 - g) * S, (cy - r * 0.6 - g) * S, (cx - r * 0.6 + g) * S, (cy - r * 0.6 + g) * S], fill=(255, 255, 255, 255))


def mandala():
    """Anel de pétalas com olhos, em branco/cinza (colorido por tintColor)."""
    n = W * S
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    K = (10, 6, 16, 255)
    petals = 12
    for i in range(petals):
        a = 2 * math.pi * i / petals
        # pétala em forma de chama: larga perto do portal, ponta fina para fora
        for (r0, r1, wmax, fill, lw) in ((146, 232, 0.17, (235, 235, 235, 255), 4), (156, 214, 0.085, (165, 165, 165, 255), 2)):
            left, right = [], []
            for j in range(41):
                t = j / 40
                w = wmax * math.sin(math.pi * t ** 0.65) * (1 - 0.25 * t)
                rr = r0 + (r1 - r0) * t
                left.append(((C + rr * math.cos(a - w)) * S, (C + rr * math.sin(a - w)) * S))
                right.append(((C + rr * math.cos(a + w)) * S, (C + rr * math.sin(a + w)) * S))
            d.polygon(left + right[::-1], fill=fill, outline=K, width=lw * S)
        eye(d, C + 178 * math.cos(a), C + 178 * math.sin(a), a + math.pi / 2, 16, 9)
        # bolinhas entre as pétalas
        b = a + math.pi / petals
        for rr, s in ((176, 6), (196, 4.5), (212, 3)):
            x, y = C + rr * math.cos(b), C + rr * math.sin(b)
            d.ellipse([(x - s) * S, (y - s) * S, (x + s) * S, (y + s) * S], fill=(255, 255, 255, 255), outline=K, width=2 * S)
    return img.resize((W, W), Image.LANCZOS)


def portal():
    """Disco escuro do centro com borda suave e um anel fino de brilho."""
    n = W * S
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.hypot((x + 0.5) / S - C, (y + 0.5) / S - C)
    a = np.clip((PORTAL + 10 - r) / 22, 0, 1)
    base = np.zeros((n, n, 4), np.uint8)
    base[..., 0], base[..., 1], base[..., 2] = 8, 4, 16
    base[..., 3] = (a * 255).astype(np.uint8)
    img = Image.fromarray(base, "RGBA")
    d = ImageDraw.Draw(img)
    R = PORTAL - 8
    d.ellipse([(C - R) * S, (C - R) * S, (C + R) * S, (C + R) * S], outline=(255, 255, 255, 70), width=2 * S)
    return img.resize((W, W), Image.LANCZOS)


def ambient(mand):
    """Always On: só o contorno das pétalas, bem apagado."""
    a = mand.split()[3].point(lambda v: 255 if v > 128 else 0)
    edge = a.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 60 else 0)
    img = Image.new("RGBA", (W, W), (70, 64, 86, 255))
    img.putalpha(edge.point(lambda v: v * 0.7))
    return img


def save(img, name):
    img.save(OUT / f"{name}.png")
    print("ok", name)


def strings():
    for i, pasta in enumerate(["values", "values-en", "values-es"]):
        p = RES / pasta / "strings.xml"
        p.parent.mkdir(parents=True, exist_ok=True)
        linhas = [f'  <string name="{k}">{v[i]}</string>' for k, v in TXT.items()]
        linhas += [f'  <string name="{a[0]}">{a[1 + i]}</string>' for a in ACCENTS]
        p.write_text('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n' + "\n".join(linhas) + "\n</resources>\n")


def write_xml():
    tx = "clamp([ACCELEROMETER_ANGLE_X], -40, 40)"
    ty = "clamp([ACCELEROMETER_ANGLE_Y], -40, 40)"
    # drop: t vai de 0 a 1 nos primeiros DROP_LEN s de cada ciclo; e = suavizado
    # começa no segundo 2 e no 32 de cada minuto (na prévia, às 10:08:32, o drop começa)
    ph = f"(([SECOND_MILLISECOND] + {DROP - 2}) % {DROP})"
    t = f"clamp({ph} / {DROP_LEN}, 0, 1)"
    e = f"({t} * {t} * (3 - 2 * {t}))"
    on = f"(clamp({ph} * 4, 0, 1) * clamp(({DROP_LEN} - {ph}) * 2, 0, 1))"
    hr = "clamp(round([HEART_RATE]), 60, 180)"
    beat = f"pow(abs(sin(3.14159 * [SECOND_MILLISECOND] * {hr} / 60)), 6)"
    pulse = f"(1 + 0.07 * {beat} * {on})"
    a_fade = f"255 * clamp((abs({tx}) - 8) / 8, 0, 1)"
    b_fade = f"255 * clamp((abs({tx}) - 16) / 8, 0, 1)"
    opts = "\n".join(f'      <ColorOption id="{i}" displayName="{a[0]}" colors="{a[4]} {a[5]}"/>' for i, a in enumerate(ACCENTS))

    def esp(res, spin, gyro):
        return f'''      <PartImage x="0" y="0" width="450" height="450">
        <Transform target="angle" value="{spin} * 720 * {e}"/>
        <Gyro {gyro}/>
        <Image resource="{res}"/>
      </PartImage>'''
    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Delírio: psicodélica de rave. Espiral que gira e troca ao inclinar (lenticular),
     mandala de olhos, drop a cada {DROP} s no ritmo do coração e hora com cores separadas.
     Gerado por tools/delirio.py (não edite à mão, fora dos widgets). -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <UserConfigurations>
    <ColorConfiguration id="accent" displayName="cor_destaque" defaultValue="0">
{opts}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
    <Group name="viagem" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <!-- Espiral A; ao inclinar, listras da B e depois a B inteira -->
{esp("espiral_a", 1, f'angle="{tx} * 2.2" x="{tx} * -0.1"')}
{esp("espiral_b_listras", 1, f'angle="{tx} * 2.2" alpha="{a_fade}"')}
{esp("espiral_b", -1, f'angle="{tx} * -2.2" x="{tx} * 0.1" alpha="{b_fade}"')}
      <!-- Mandala de olhos: gira ao contrário e pulsa com o coração no drop -->
      <PartImage x="0" y="0" width="450" height="450" tintColor="[CONFIGURATION.accent.0]">
        <Transform target="angle" value="-90 * {e}"/>
        <Transform target="scaleX" value="{pulse}"/>
        <Transform target="scaleY" value="{pulse}"/>
        <Gyro angle="{tx} * -0.8" x="{tx} * 0.15" y="{ty} * 0.15"/>
        <Image resource="mandala"/>
      </PartImage>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="portal"/>
      </PartImage>
      <PartText x="0" y="118" width="450" height="32">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="BOLD" color="[CONFIGURATION.accent.0]">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <Group name="ambiente" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Image resource="delirio_ambient"/>
      </PartImage>
      <PartText x="0" y="118" width="450" height="32">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="22" weight="MEDIUM" color="#ff7a7488">
            <Template>%s %s<Parameter expression="[DAY_OF_WEEK_S]"/><Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
    </Group>
    <!-- Hora: duas cópias coloridas que se afastam ao inclinar, e a branca por cima -->
    <Group name="hora_1" x="0" y="0" width="450" height="450">
      <Gyro x="-3 - abs({tx}) * 0.15" y="{ty} * -0.05"/>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <DigitalClock x="0" y="0" width="450" height="450">
        <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="152" width="450" height="104">
          <Font family="SYNC_TO_DEVICE" size="84" weight="BLACK" color="[CONFIGURATION.accent.1]"/>
        </TimeText>
      </DigitalClock>
    </Group>
    <Group name="hora_0" x="0" y="0" width="450" height="450">
      <Gyro x="3 + abs({tx}) * 0.15" y="{ty} * 0.05"/>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <DigitalClock x="0" y="0" width="450" height="450">
        <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="152" width="450" height="104">
          <Font family="SYNC_TO_DEVICE" size="84" weight="BLACK" color="[CONFIGURATION.accent.0]"/>
        </TimeText>
      </DigitalClock>
    </Group>
    <DigitalClock x="0" y="0" width="450" height="450">
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="152" width="450" height="104">
        <Variant mode="AMBIENT" target="alpha" value="0"/>
        <Font family="SYNC_TO_DEVICE" size="84" weight="BLACK" color="#fffdf8ff"/>
      </TimeText>
      <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="152" width="450" height="104" alpha="0">
        <Variant mode="AMBIENT" target="alpha" value="255"/>
        <Font family="SYNC_TO_DEVICE" size="84" weight="THIN" color="#ffc8c0d8"/>
      </TimeText>
    </DigitalClock>
    <!-- complicacoes:inicio -->
    <!-- complicacoes:fim -->
  </Scene>
</WatchFace>
'''
    p = RES / "raw/watchface.xml"
    if p.exists():  # mantém os widgets já gerados
        import re
        old = re.search(r" *<!-- complicacoes:inicio.*?<!-- complicacoes:fim -->", p.read_text(), re.S)
        if old:
            xml = re.sub(r" *<!-- complicacoes:inicio -->\n *<!-- complicacoes:fim -->", lambda m: old.group(0), xml)
    p.write_text(xml)
    print("ok watchface.xml")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    a = spiral(1.0, 0.0)
    b = spiral(-1.0, 0.5, arms=7)
    save(a, "espiral_a")
    save(b, "espiral_b")
    save(stripes(b), "espiral_b_listras")
    m = mandala()
    save(m, "mandala")
    save(portal(), "portal")
    save(ambient(m), "delirio_ambient")
    strings()
    write_xml()


if __name__ == "__main__":
    main()
