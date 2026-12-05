"""Shrink scene backgrounds: PNG -> WebP (about 1/7 the size, no visible difference).

Run from the project root with a Python that has Pillow:
    python3 scripts/optimize-scenes.py

For every PNG in frontend/public/sprites/aincrad/scenes/ it
  1. writes a .webp next to it (quality 82),
  2. moves the original PNG to 刀剑神域/素材库/_originals/scenes/ (kept, not deleted),
  3. rewrites references "scenes/<name>.png" -> "scenes/<name>.webp" in the backend and frontend code.
Small sprites (characters, monsters, items) stay PNG: they are tiny and pixel-exact.
"""
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SCENES = ROOT / 'frontend/public/sprites/aincrad/scenes'
BACKUP = ROOT / '刀剑神域/素材库/_originals/scenes'
CODE = [ROOT / 'backend/app', ROOT / 'frontend/src']

pngs = sorted(SCENES.glob('*.png'))
if not pngs:
    print('nothing to do: no PNG scenes')
    sys.exit(0)

BACKUP.mkdir(parents=True, exist_ok=True)
before = after = 0
for p in pngs:
    out = p.with_suffix('.webp')
    Image.open(p).convert('RGB').save(out, 'WEBP', quality=82, method=6)
    size_in, size_out = p.stat().st_size, out.stat().st_size
    before += size_in
    after += size_out
    shutil.move(str(p), BACKUP / p.name)
    print(f'{p.name}: {size_in // 1024} KB -> {out.name} {size_out // 1024} KB')

pattern = re.compile(r'(/sprites/aincrad/scenes/[^"\'\s`]*?)\.png')
for base in CODE:
    for f in list(base.rglob('*.py')) + list(base.rglob('*.vue')) + list(base.rglob('*.js')) + list(base.rglob('*.json')):
        s = f.read_text(encoding='utf-8')
        s2 = pattern.sub(r'\1.webp', s)
        if s2 != s:
            f.write_text(s2, encoding='utf-8')
            print('updated refs in', f.relative_to(ROOT))

print(f'{len(pngs)} scenes: {before / 1048576:.1f} MB -> {after / 1048576:.2f} MB; originals in {BACKUP.relative_to(ROOT)}')
