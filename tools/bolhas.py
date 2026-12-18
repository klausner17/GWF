#!/usr/bin/env python3
"""Gera a face Bolhas: bolhas orgânicas que se espremem umas contra as outras.

Cada bolha é um círculo deformado por ruído. Onde duas bolhas disputam o mesmo
espaço, a fronteira vira a "linha de potência" entre elas (como espuma de sabão),
então as maiores empurram as menores e o contato fica achatado.

Uso:  python3 tools/bolhas.py   (gera PNGs e o arquivo de layout usado pelo XML)
"""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
FACE = "bolhas"
S = 4
W = 450
C = W / 2
OUT = ROOT / "faces" / FACE / "src/main/res/drawable-nodpi"

# id, centro, raio (importância), cor clara, cor escura, deformação
BUBBLES = [
    ("hora",       (212, 190), 142, (150, 120, 255), (86, 52, 214), 1),
    ("passos",     (300, 332), 96,  (196, 246, 92),  (112, 178, 24), 2),
    ("batimentos", (118, 316), 88,  (255, 124, 150), (214, 46, 88), 3),
    ("data",       (352, 160), 74,  (110, 226, 246), (20, 150, 196), 4),
    ("bateria",    (104, 128), 66,  (255, 212, 98),  (222, 146, 18), 5),
]
GAP = 5          # espaço entre bolhas (px)
EDGE = 14        # distância mínima da borda da tela


def radius_field(b, X, Y):
    _, (cx, cy), R, _, _, seed = b
    th = np.arctan2(Y - cy, X - cx)
    rng = np.random.default_rng(seed)
    p = rng.uniform(0, 2 * np.pi, 3)
    wob = 0.045 * np.sin(2 * th + p[0]) + 0.035 * np.sin(3 * th + p[1]) + 0.02 * np.sin(5 * th + p[2])
    return R * (1 + wob)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    n = W * S
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32) / S + 0.5 / S
    power = []
    for b in BUBBLES:
        cx, cy = b[1]
        r = radius_field(b, xs, ys)
        power.append(((xs - cx) ** 2 + (ys - cy) ** 2) - r ** 2)
    power = np.stack(power)
    owner = power.argmin(0)
    inside_screen = ((xs - C) ** 2 + (ys - C) ** 2) < (C - EDGE) ** 2
    layout = {}
    for i, b in enumerate(BUBBLES):
        name, (cx, cy), R, light, dark, _ = b
        m = (owner == i) & (power[i] < 0) & inside_screen
        mask = Image.fromarray((m * 255).astype(np.uint8))
        # espaço entre bolhas e cantos arredondados (aparência de líquido)
        mask = mask.filter(ImageFilter.MinFilter(GAP * S | 1))
        mask = mask.filter(ImageFilter.GaussianBlur(7 * S)).point(lambda v: 255 if v > 128 else int(v * 2 * (v > 100)))
        mask = mask.filter(ImageFilter.GaussianBlur(0.8 * S))
        bbox = mask.getbbox()
        pad = 6 * S
        x0, y0 = max(0, bbox[0] - pad), max(0, bbox[1] - pad)
        x1, y1 = min(n, bbox[2] + pad), min(n, bbox[3] + pad)
        # preenchimento: gradiente radial deslocado (luz vindo de cima à esquerda)
        lx, ly = (cx - R * 0.35) * S, (cy - R * 0.4) * S
        d = np.sqrt((xs * S - lx) ** 2 + (ys * S - ly) ** 2) / (R * 1.7 * S)
        d = np.clip(d, 0, 1)[..., None]
        rgb = (np.array(light) * (1 - d) + np.array(dark) * d).astype(np.uint8)
        img = Image.fromarray(rgb, "RGB").convert("RGBA")
        img.putalpha(mask)
        # brilho especular
        hl = Image.new("L", img.size, 0)
        hd = ImageDraw.Draw(hl)
        hd.ellipse([(cx - R * 0.62) * S, (cy - R * 0.78) * S, (cx - R * 0.05) * S, (cy - R * 0.42) * S], fill=120)
        hl = hl.filter(ImageFilter.GaussianBlur(R * 0.12 * S))
        hl = Image.fromarray(np.minimum(np.array(hl), np.array(mask)))
        white = Image.new("RGBA", img.size, (255, 255, 255, 255))
        white.putalpha(hl)
        img.alpha_composite(white)
        # borda interna um pouco mais escura (volume)
        rim = Image.fromarray(np.clip(np.array(mask, dtype=np.int16) - np.array(mask.filter(ImageFilter.GaussianBlur(4 * S)), dtype=np.int16) * 1, 0, 255).astype(np.uint8))
        shade = Image.new("RGBA", img.size, tuple(int(c * 0.6) for c in dark) + (255,))
        shade.putalpha(rim.point(lambda v: min(255, v * 3)))
        img.alpha_composite(shade)
        crop = img.crop((x0, y0, x1, y1))
        w, h = (x1 - x0) // S, (y1 - y0) // S
        crop.resize((w, h), Image.LANCZOS).save(OUT / f"b_{name}.png")
        # versão Always On: só o contorno
        edge = Image.fromarray(np.clip(np.array(mask, dtype=np.int16) - np.array(mask.filter(ImageFilter.MinFilter(2 * S + 1)), dtype=np.int16), 0, 255).astype(np.uint8))
        amb = Image.new("RGBA", img.size, (170, 170, 190, 255))
        amb.putalpha(edge)
        amb.crop((x0, y0, x1, y1)).resize((w, h), Image.LANCZOS).save(OUT / f"b_{name}_ambient.png")
        # centro de massa da bolha (para posicionar o texto)
        my, mx = np.nonzero(np.array(mask.resize((W, W))) > 128)
        layout[name] = {"x": x0 // S, "y": y0 // S, "w": w, "h": h, "cx": round(float(mx.mean()), 1),
                        "cy": round(float(my.mean()), 1), "r": R}
        print("ok", name, layout[name])
    (ROOT / "faces" / FACE / "layout.json").write_text(json.dumps(layout, indent=2) + "\n")
    # composição para conferir
    comp = Image.new("RGBA", (W, W), (10, 12, 22, 255))
    for name in layout:
        L = layout[name]
        comp.alpha_composite(Image.open(OUT / f"b_{name}.png"), (L["x"], L["y"]))
    comp.save("/tmp/bolhas.png")




# ---------------------------------------------------------------- XML
TEXT = {
    # id: lista de (dy, altura, tamanho, peso, cor, template, [expressões])
    "passos":     [(-14, 40, 32, "BLACK", "#ff1d3a00", "%s", ["[STEP_COUNT]"]),
                   (16, 22, 15, "BOLD", "#cc1d3a00", "passos", [])],
    "batimentos": [(-14, 40, 32, "BLACK", "#ff4a0016", "%s", ["round([HEART_RATE])"]),
                   (16, 22, 15, "BOLD", "#cc4a0016", "bpm", [])],
    "data":       [(-20, 26, 17, "BOLD", "#cc002a3a", "%s", ["[DAY_OF_WEEK_S]"]),
                   (8, 40, 34, "BLACK", "#ff002a3a", "%s", ["[DAY]"])],
    "bateria":    [(-12, 34, 28, "BLACK", "#ff4a2c00", "%s", ["[BATTERY_PERCENT]"]),
                   (14, 20, 13, "BOLD", "#cc4a2c00", "bateria", [])],
}
TILT_X = "(clamp([ACCELEROMETER_ANGLE_X], -45, 45) / 45)"
TILT_Y = "(clamp([ACCELEROMETER_ANGLE_Y], -45, 45) / 45)"


def write_xml():
    layout = json.loads((ROOT / "faces" / FACE / "layout.json").read_text())
    groups, ambient = [], []
    for k, (name, _, R, *_rest) in enumerate(BUBBLES):
        L = layout[name]
        px, py = L["cx"] - L["x"], L["cy"] - L["y"]
        dx, dy = round((L["cx"] - C) / C, 3), round((L["cy"] - C) / C, 3)
        # Deslocamento ao inclinar: as leves (menores) andam mais; as que estão do lado
        # para onde tudo escorrega andam menos, porque já estão apertadas contra a borda.
        wgt = round(math.sqrt(90 / R), 3)
        gx = f"{wgt} * (13 * {TILT_X} - 9 * {dx} * abs({TILT_X}))"
        gy = f"{wgt} * (13 * {TILT_Y} - 9 * {dy} * abs({TILT_Y}))"
        ph = round(k * 1.3, 2)
        sx = f"1 - 0.15 * {TILT_X} * {dx} + 0.07 * {TILT_Y} * {dy} + 0.012 * sin([SECOND_MILLISECOND] * 0.42 + {ph})"
        sy = f"1 - 0.15 * {TILT_Y} * {dy} + 0.07 * {TILT_X} * {dx} + 0.012 * sin([SECOND_MILLISECOND] * 0.42 + {ph + 1.6})"
        inner = [f'''      <PartImage x="0" y="0" width="{L["w"]}" height="{L["h"]}">
        <Image resource="b_{name}"/>
      </PartImage>''']
        if name == "hora":
            inner.append(f'''      <DigitalClock x="0" y="0" width="{L["w"]}" height="{L["h"]}">
        <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{round(py - 48)}" width="{L["w"]}" height="96">
          <Font family="SYNC_TO_DEVICE" size="80" weight="BOLD" color="#ffffffff"/>
        </TimeText>
      </DigitalClock>''')
        for (ty, th, size, weight, color, tpl, exprs) in TEXT.get(name, []):
            body = (f"<Template>{tpl}" + "".join(f'<Parameter expression="{e}"/>' for e in exprs) + "</Template>") if exprs else tpl
            inner.append(f'''      <PartText x="0" y="{round(py + ty - th / 2)}" width="{L["w"]}" height="{th}">
        <Text align="CENTER">
          <Font family="SYNC_TO_DEVICE" size="{size}" weight="{weight}" color="{color}">{body}</Font>
        </Text>
      </PartText>''')
        groups.append(f'''    <!-- {name}: raio {R} -->
    <Group name="{name}" x="{L["x"]}" y="{L["y"]}" width="{L["w"]}" height="{L["h"]}" pivotX="{round(px / L["w"], 4)}" pivotY="{round(py / L["h"], 4)}">
      <Gyro x="{gx}" y="{gy}"/>
      <Transform target="scaleX" value="{sx}"/>
      <Transform target="scaleY" value="{sy}"/>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
{chr(10).join(inner)}
    </Group>''')
        ambient.append(f'''      <PartImage x="{L["x"]}" y="{L["y"]}" width="{L["w"]}" height="{L["h"]}">
        <Image resource="b_{name}_ambient"/>
      </PartImage>''')
    H = layout["hora"]
    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<!-- Bolhas: hora, passos, batimentos, data e bateria são bolhas que disputam espaço.
     Gerado por tools/bolhas.py: edite lá, não aqui. -->
<WatchFace width="450" height="450">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="10:08:32"/>
  <Scene backgroundColor="#ff0a0c16">
{chr(10).join(groups)}
    <!-- Always On: só os contornos e a hora fina -->
    <Group name="ambient" x="0" y="0" width="450" height="450" alpha="0">
      <Variant mode="AMBIENT" target="alpha" value="255"/>
{chr(10).join(ambient)}
      <DigitalClock x="{H["x"]}" y="{H["y"]}" width="{H["w"]}" height="{H["h"]}">
        <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="{round(H["cy"] - H["y"] - 48)}" width="{H["w"]}" height="96">
          <Font family="SYNC_TO_DEVICE" size="80" weight="THIN" color="#ffd8d8e6"/>
        </TimeText>
      </DigitalClock>
    </Group>
  </Scene>
</WatchFace>
'''
    out = ROOT / "faces" / FACE / "src/main/res/raw/watchface.xml"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(xml)
    print("ok", out.relative_to(ROOT))


if __name__ == "__main__":
    import sys
    if "--xml" not in sys.argv:
        main()
    write_xml()
