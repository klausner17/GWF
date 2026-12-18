#!/usr/bin/env python3
"""Valida o watchface.xml de cada face contra o XSD oficial do Watch Face Format (versão 1).

Uso:  pip install xmlschema && python3 tools/validate.py
Baixa o XSD do repositório google/watchface na primeira vez (fica em .cache/wff-xsd/).
"""
import os, re, sys, urllib.request
from pathlib import Path
import xmlschema

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache/wff-xsd/1"
BASE = "https://raw.githubusercontent.com/google/watchface/main/third_party/wff/specification/documents/1/"


def fetch():
    seen, queue = set(), ["watchface.xsd"]
    while queue:
        p = queue.pop()
        if p in seen:
            continue
        seen.add(p)
        text = urllib.request.urlopen(BASE + p).read().decode()
        out = CACHE / p
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
        for loc in re.findall(r'schemaLocation="([^"]+)"', text):
            queue.append(os.path.normpath(os.path.join(os.path.dirname(p), loc)))


if not (CACHE / "watchface.xsd").exists():
    fetch()
schema = xmlschema.XMLSchema11(str(CACHE / "watchface.xsd"))
failed = 0
for xml in sorted(ROOT.glob("faces/*/src/main/res/raw/watchface.xml")):
    errors = list(schema.iter_errors(str(xml)))
    face = xml.parts[-6]
    print(("OK  " if not errors else "ERRO"), face)
    for e in errors:
        print("   ", e.reason, "em", e.path)
    failed += bool(errors)
sys.exit(1 if failed else 0)
