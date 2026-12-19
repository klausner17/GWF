#!/usr/bin/env python3
"""Copia as faces (XML + imagens) para approval/faces/ e gera approval/faces.json.

Uso:  python3 tools/build_approval.py
"""
import json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "approval" / "faces"
shutil.rmtree(OUT, ignore_errors=True)
faces = []
for d in sorted((ROOT / "faces").iterdir()):
    meta = d / "face.json"
    if not meta.exists():
        continue
    dest = OUT / d.name
    dest.mkdir(parents=True)
    res = d / "src/main/res"
    shutil.copy(res / "raw/watchface.xml", dest / "watchface.xml")
    shutil.copy(res / "values/strings.xml", dest / "strings.xml")  # textos que o XML usa pelo nome
    for png in (res / "drawable-nodpi").glob("*.png"):
        shutil.copy(png, dest / png.name)
    entry = {"id": d.name, **json.loads(meta.read_text())}
    # nomes das opções de cor, vindos de strings.xml
    strings = dict(re.findall(r'<string name="([^"]+)">([^<]*)</string>', (res / "values/strings.xml").read_text()))
    names = {k: v for k, v in strings.items() if k.startswith("cor_")}
    if names:
        entry["colorNames"] = names
    slots = {k: v for k, v in strings.items() if k.startswith("espaco_")}
    if slots:
        entry["slotNames"] = slots
    faces.append(entry)
(ROOT / "approval/faces.json").write_text(json.dumps(faces, ensure_ascii=False, indent=2) + "\n")
print(len(faces), "faces ->", OUT.relative_to(ROOT))
