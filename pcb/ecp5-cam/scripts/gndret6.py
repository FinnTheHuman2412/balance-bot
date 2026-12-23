"""Add GND return vias next to signal vias that change between L1/L3 and L6 (6-layer rule, pcb/CLAUDE.md).

usage: pvenv/bin/python scripts/gndret6.py src.kicad_pcb dst.kicad_pcb NET1,NET2,...

Why: an L1/L3 signal returns on L2, an L6 signal on L5. Where the signal changes layer the return current has to hop
L2 -> L5, and without a GND via close by it detours to the nearest one: a loop antenna and crosstalk into the
neighbours. For every via of the listed nets that has copper on L6 and on L1 or L3, this script checks for a GND via
within 1.2 mm ("~1 mm"); if there is none, it places one at the first free spot on rings 0.75 ... 1.4 mm round it (a field
0.45 / 0.2 via inside BGA_FIELD / FT_DECAP, a house 0.6 / 0.3 via elsewhere). Prints any via it can't serve.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew  # noqa: E402
from lanekit import Kit  # noqa: E402

src, dst, nets = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
b = pcbnew.LoadBoard(src)
T = lambda v: pcbnew.ToMM(v) - 100  # noqa: E731
LAY = {pcbnew.F_Cu: 'L1', pcbnew.In2_Cu: 'L3', pcbnew.B_Cu: 'L6'}
need = []
gnd = [(T(v.GetX()), T(v.GetY())) for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == 'GND']
for v in b.GetTracks():
    if v.Type() != pcbnew.PCB_VIA_T or v.GetNetname() not in nets:
        continue
    x, y = T(v.GetX()), T(v.GetY())
    ls = set()
    for t in b.GetTracks():
        if t.GetNetname() == v.GetNetname() and t.Type() != pcbnew.PCB_VIA_T:
            for p in (t.GetStart(), t.GetEnd()):
                if math.hypot(T(p.x) - x, T(p.y) - y) < 0.02:
                    ls.add(LAY.get(t.GetLayer(), '?'))
    for f in b.GetFootprints():          # a via on a pad counts as that pad's layer
        for p in f.Pads():
            if p.GetNetname() == v.GetNetname() and p.HitTest(v.GetPosition()):
                ls.add('L6' if f.IsFlipped() else 'L1')
    if 'L6' in ls and ls & {'L1', 'L3'}:
        d = min(math.hypot(x - a, y - c) for a, c in gnd)
        if d > 1.2:
            need.append((v.GetNetname(), x, y))
PADS = []
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetShape(pcbnew.F_Cu) == pcbnew.PAD_SHAPE_CIRCLE:   # BGA balls: a box corner would reject good spots
            c, r = p.GetPosition(), p.GetSizeX() / 2e6
            PADS.append((T(c.x), T(c.y), T(c.x), T(c.y), r))
        else:
            bb = p.GetBoundingBox()
            PADS.append((T(bb.GetX()), T(bb.GetY()), T(bb.GetRight()), T(bb.GetBottom()), 0))


def web_ok(x, y, r):
    """via ring >= 0.1 mm from every pad (any net): JLC's 0.1 mm mask dam must fit, or solder wicks into the via"""
    for x0, y0, x1, y1, pr in PADS:
        dx, dy = max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)
        if math.hypot(dx, dy) - pr < r + 0.1:
            return False
    return True


K = Kit(src)
K.rebuild()
miss = []
for net, x, y in need:
    if min(math.hypot(x - a, y - c) for a, c in gnd) <= 1.2:   # served by a GND via added for an earlier one
        continue
    field = 29.4 <= x <= 50.6 and 18.4 <= y <= 38.6 or 36.9 <= x <= 55.2 and 43.4 <= y <= 57.6
    done = False
    for r in (0.75, 0.9, 1.0, 1.2, 1.4):
        for k in range(24):
            a = 2 * math.pi * k / 24
            gx, gy = round(x + r * math.cos(a), 2), round(y + r * math.sin(a), 2)
            edge = 0.5 + (0.225 if field else 0.3)  # 0.5 mm copper-to-edge house rule, board 80 x 60
            if edge <= gx <= 80 - edge and edge <= gy <= 60 - edge and web_ok(gx, gy, edge - 0.5) \
                    and K.via_ok('GND', gx, gy, field, []):
                K.via('GND', gx, gy, field=field)
                gnd.append((gx, gy))
                print(f'{net} ({x:.2f}, {y:.2f}): GND via ({gx}, {gy})')
                done = True
                break
        if done:
            break
    if not done:
        miss.append((net, x, y))
for m in miss:
    print('NO SPOT', m)
K.save(dst)
