"""Generate the PWA icons in frontend/public/icons (needs Pillow).

The pixel sword comes from frontend/src/sprites.js; dump it first with:
  node -e "import('./frontend/src/sprites.js').then(m => console.log(JSON.stringify(m.spriteGrid('one_handed', 'SSR', 4))))" > grid.json
  python scripts/make-icons.py grid.json
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "frontend" / "public" / "icons"
INK = (34, 29, 51)
PAPER = (239, 231, 215)
GOLD = (200, 150, 62)


def rgb(c: str) -> tuple:
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return tuple(int(c[i : i + 2], 16) for i in (0, 2, 4))


def draw(grid: list, size: int, maskable: bool = False) -> Image.Image:
    S = size * 4
    img = Image.new("RGB", (S, S), INK)
    d = ImageDraw.Draw(img)
    # soft purple showcase and a gold ring
    inset = S * (0.16 if maskable else 0.08)
    d.ellipse([inset, inset, S - inset, S - inset], fill=(75, 60, 149))
    d.ellipse([inset, inset, S - inset, S - inset], outline=GOLD, width=int(S * 0.025))
    span = S * (0.5 if maskable else 0.62)
    px = span / 16
    ox = oy = (S - span) / 2
    for y, row in enumerate(grid):
        for x, c in enumerate(row):
            if c:
                d.rectangle([ox + x * px, oy + y * px, ox + (x + 1) * px - 1, oy + (y + 1) * px - 1], fill=rgb(c))
    return img.resize((size, size), Image.NEAREST if size >= 128 else Image.LANCZOS)


if __name__ == "__main__":
    grid = json.loads(Path(sys.argv[1]).read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    draw(grid, 192).save(OUT / "icon-192.png")
    draw(grid, 512).save(OUT / "icon-512.png")
    draw(grid, 512, maskable=True).save(OUT / "icon-maskable-512.png")
    draw(grid, 180).save(OUT / "apple-touch-icon.png")
    print("icons written to", OUT)
