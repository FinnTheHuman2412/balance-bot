"""Render the L1 / L4 copper of a board region to a PNG (review images, debugging the routing stages).

usage: pvenv/bin/python scripts/render_region.py board.kicad_pcb out.png x0 y0 x1 y1 [px_per_mm] [hl=NET1,NET2,...]

Board-relative mm (origin 100, 100). L1 red, L4 blue (drawn under L1, semi-transparent), pads grey (SMD) or gold
(through-hole), vias white rings. Nets named in hl= are drawn bright green (L1) / cyan (L4). Labels: reference
designators at each footprint. Zones are not drawn (the routing stages work on tracks; pours come last).
"""
import sys

import pcbnew
from PIL import Image, ImageDraw

OX = OY = 100.0
argv = [a for a in sys.argv[1:] if not a.startswith('hl=')]
hl = set()
for a in sys.argv[1:]:
    if a.startswith('hl='):
        hl = set(a[3:].split(','))
path, out = argv[0], argv[1]
x0, y0, x1, y1 = map(float, argv[2:6])
K = float(argv[6]) if len(argv) > 6 else 40.0
b = pcbnew.LoadBoard(path)
W, H = int((x1 - x0) * K), int((y1 - y0) * K)
img = Image.new('RGB', (W, H), (20, 20, 20))
l4 = Image.new('RGBA', (W, H), (0, 0, 0, 0))
l1 = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d4, d1 = ImageDraw.Draw(l4), ImageDraw.Draw(l1)


def P(v):
    return ((v.x / 1e6 - OX - x0) * K, (v.y / 1e6 - OY - y0) * K)


for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        continue
    a, c = P(t.GetStart()), P(t.GetEnd())
    w = max(1, int(t.GetWidth() / 1e6 * K))
    h = t.GetNetname() in hl
    if t.GetLayer() == pcbnew.F_Cu:
        col = (60, 255, 60, 255) if h else (220, 50, 50, 200)
        d1.line([a, c], fill=col, width=w)
        for p in (a, c):
            d1.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=col)
    elif t.GetLayer() == pcbnew.B_Cu:
        col = (0, 255, 255, 230) if h else (60, 110, 255, 150)
        d4.line([a, c], fill=col, width=w)
        for p in (a, c):
            d4.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=col)
img.paste(l4, (0, 0), l4)
img.paste(l1, (0, 0), l1)
d = ImageDraw.Draw(img)
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox()
        a, c = P(pcbnew.VECTOR2I(bb.GetLeft(), bb.GetTop())), P(pcbnew.VECTOR2I(bb.GetRight(), bb.GetBottom()))
        th = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
        col = (200, 170, 40) if th else ((120, 120, 120) if not f.IsFlipped() else (70, 70, 120))
        if p.GetNetname() in hl:
            col = (60, 200, 60)
        if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
            d.ellipse([a, c], outline=col, width=2)
        else:
            d.rectangle([a, c], outline=col, width=1)
    q = P(f.GetPosition())
    if -10 < q[0] < W + 10 and -10 < q[1] < H + 10:
        d.text((q[0] - 8, q[1] - 5), f.GetReference(), fill=(255, 255, 0))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        q = P(t.GetPosition()); r = t.GetWidth(pcbnew.F_Cu) / 2e6 * K
        d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], outline=(255, 255, 255) if t.GetNetname() not in hl else (0, 255, 0), width=1)
# 1 mm grid ticks along the edges
for xm in range(int(x0), int(x1) + 1):
    X = (xm - x0) * K
    d.line([(X, 0), (X, 6 if xm % 5 else 14)], fill=(255, 255, 255))
    if xm % 5 == 0:
        d.text((X + 2, 14), str(xm), fill=(255, 255, 255))
for ym in range(int(y0), int(y1) + 1):
    Y = (ym - y0) * K
    d.line([(0, Y), (6 if ym % 5 else 14, Y)], fill=(255, 255, 255))
    if ym % 5 == 0:
        d.text((16, Y - 5), str(ym), fill=(255, 255, 255))
img.save(out)
print('wrote', out, W, 'x', H)
