#!/usr/bin/env python3
"""Rest stage, south group, step 1: SPI flash U6, CCLK and the flash / CCLK pull-ups as fixed lanes
(requirements.md D-6L-10a..e). Needs shapely (pvenv).

Plan (all positions in board mm, origin offset removed):
* Ball side. The config balls drop on dog-bones to L3. The only legal dog-bone sites: the +2V5A feed on L6 at x 38.1
  rules out every site on x 38.4. So IO2 -> (39.2, 31.2), IO3 -> (39.2, 32.0), CCLK -> (40.0, 31.2),
  CS -> (40.0, 32.0), IO0 -> (39.2, 33.6), IO1 -> straight south of T7 to (38.8, 34.65).
  They leave south on L3, west to east: CCLK 36.8 (it crosses the x 37.6 via column at y 30.8: under the corridor,
  L6 holds the +2V5A feed and the pads of the DNP bottom cap C148, so no CCLK via fits there) | IO3 38.35 |
  IO1 38.85 | IO0 39.2 | IO2 39.6 | CS 40.4.
  That order is also the order they peel off west, so nothing crosses.
* Field corner (L3, 0.10 / 0.10 inside the field). Three bands between the cap via rows:
    upper  y 35.4      FLASH_CLK, which starts at R26 (west of the corridor), so it can take the top
    middle y 36.95-37.75  IO3, IO1, IO0 at 0.4 mm pitch, so they leave the field at the 0.2 / 0.2 house rule
    lower  y 39.45 / 40.25 (outside the field)  IO2, CS; they drop out of the field at x 35.24 / 35.64
* U6 side. Each lane runs straight to its own via under U6's body. A lane only passes vias of lanes that end
  further east, at >= 0.6 mm (0.7 mm next to the clock), so the lanes never cross. A short L1 stub goes from each
  via to its pin. No via is in a pad, and the stubs stay inside the body outline.
* R26 (CCLK 33 R, source termination) sits 5 mm from ball N9, so it is at the driver (CLAUDE.md "Series
  termination"). R32 (IO3 pull-up) sits on L1 over its own L3 lane, with one tap via, and shares the +3V3 via
  (37.6, 37.6). R25 (CCLK pull-up) and R29 (IO0 pull-up) stand as a vertical pair at x 39.25 / 40.3, just below
  U5's courtyard (y 36.05): CCLK runs 2 mm east on L1 from R26.1, IO0 comes down from ball T8 on L1 (x 39.6).
  Their +3V3 pads share one via just outside the field (38.95, 39.0). Kept free for step 2: the L1 spot right below ball T9 (40.0-40.4, 34.2-34.9),
  INITN's only exit (both its dog-bone sites hold PROGRAMN / CFG_2), and the JTAG L1 lines at x 41.2-42.0.
* R30 / R31 (IO1 / IO2 10k) swap places west of U6. Their L6 stubs from the U6 vias then reach them without
  crossing (IO1 north, IO2 south of CS's via).
* C60 (+2V5A decap): its 4 mm L1 GND trace to (37.6, 34.4) is replaced by a GND via next to its pad. The trace
  walled off the corridor, and a via at the pad is the shorter return loop anyway.
usage: <pvenv> scripts/south_flash6.py in.kicad_pcb out.kicad_pcb
"""
import os
import sys

import pcbnew
from shapely.geometry import LineString, Point, box as sbox

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanesolve as LS                                    # noqa: E402

src, dst = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
mm = pcbnew.FromMM
T = lambda v: pcbnew.ToMM(v) - 100
P = lambda x, y: pcbnew.VECTOR2I(mm(x + 100), mm(y + 100))
NC = {n.GetNetname(): c for c, n in b.GetNetInfo().NetsByNetcode().items()}
F = LS.FIELD
FBOX = sbox(F[0], F[1], F[2], F[3])

# ---------------------------------------------------------------- 1. removals
def near(a, b_, e=0.02):
    return abs(a[0] - b_[0]) < e and abs(a[1] - b_[1]) < e


REMOVE_SEG = {  # net: [(start, end)] (either direction)
    'CCLK': [((40.4, 31.6), (40.0, 32.0)), ((40.0, 32.0), (40.4, 32.4))],
    'FLASH_IO2': [((38.8, 30.8), (38.4, 31.2))],
    'GND': [((37.8, 38.32), (38.1, 38.0)), ((38.1, 38.0), (38.1, 35.3)), ((38.1, 35.3), (37.6, 34.4))],
}
REMOVE_VIA = [('CCLK', (40.0, 32.0)), ('GND', (26.6, 40.3))]
gone = []
for t in list(b.GetTracks()):
    n = t.GetNetname()
    if n == 'FLASH_CS_N':             # the old 4-layer route ran north into the SDRAM L1 band; redrawn below
        gone.append(t)
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        if any(n == rn and near((T(t.GetX()), T(t.GetY())), p) for rn, p in REMOVE_VIA):
            gone.append(t)
        continue
    s, e = (T(t.GetStartX()), T(t.GetStartY())), (T(t.GetEndX()), T(t.GetEndY()))
    for a, c in REMOVE_SEG.get(n, []):
        if (near(s, a) and near(e, c)) or (near(s, c) and near(e, a)):
            gone.append(t)
for t in gone:
    b.Remove(t)
assert len(gone) == 13, f'expected 13 removals, got {len(gone)}'

# ---------------------------------------------------------------- 2. parts
def place(ref, x, y, rot):
    fp = b.FindFootprintByReference(ref)
    if fp.IsFlipped():
        fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(P(x, y))


r30, r31 = b.FindFootprintByReference('R30'), b.FindFootprintByReference('R31')
p30, o30 = r30.GetPosition(), r30.GetOrientationDegrees()
p31, o31 = r31.GetPosition(), r31.GetOrientationDegrees()
r30.SetPosition(p31); r30.SetOrientationDegrees(o31)
r31.SetPosition(p30); r31.SetOrientationDegrees(o30)
place('R26', 36.7, 36.6, 180)     # pad 1 CCLK east (37.21), pad 2 FLASH_CLK west (36.19)
place('R25', 39.25, 37.1, 90)     # vertical pair with R29 below the BGA courtyard (U5 courtyard ends at y 36.05)
place('R32', 36.3, 37.8, 180)     # pad 1 +3V3 east (36.81), pad 2 FLASH_IO3 west (35.79)
place('R29', 40.3, 37.1, 90)


def pad(ref, num):
    p = next(p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == str(num))
    return (T(p.GetX()), T(p.GetY()))


R29 = {n: pad('R29', n) for n in (1, 2)}
top, bot = sorted(R29.values(), key=lambda q: q[1])
assert b.FindFootprintByReference('R29').Pads()[0].GetNetname() in ('+3V3', 'FLASH_IO0')
if R29[2] != top:                 # we want the FLASH_IO0 pad (2) on top, next to the ball
    place('R29', 40.3, 37.1, 270)
    R29 = {n: pad('R29', n) for n in (1, 2)}
if pad('R25', 2)[1] > pad('R25', 1)[1]:   # CCLK pad (2) on top as well
    place('R25', 39.25, 37.1, 270)

# ---------------------------------------------------------------- 3. vias
FV, OV = (0.45, 0.2), (0.6, 0.3)  # field via / house via
VIAS = [
    # ball dog-bones and field-corner vias (field)
    ('CCLK', 40.0, 31.2, FV), ('FLASH_CS_N', 40.0, 32.0, FV), ('FLASH_IO2', 39.2, 31.2, FV),
    ('FLASH_IO3', 39.2, 32.0, FV), ('FLASH_IO0', 39.2, 33.6, FV), ('FLASH_IO1', 38.8, 34.65, FV),
    ('CCLK', 36.8, 35.6, FV), ('FLASH_CLK', 35.55, 36.55, FV), ('FLASH_IO3', 34.9, 36.95, FV),
    ('GND', 38.45, 37.6, FV),
    # U6 side (house)
    ('FLASH_CLK', 27.14, 36.27, OV), ('FLASH_IO3', 25.86, 37.0, OV), ('FLASH_IO0', 28.41, 38.35, OV),
    ('FLASH_IO1', 25.86, 37.85, OV), ('FLASH_IO2', 27.14, 39.45, OV), ('FLASH_CS_N', 24.59, 40.25, OV),
    ('+3V3', 24.59, 36.2, OV), ('GND', 29.25, 41.6, OV), ('+3V3', 38.95, 39.0, OV),
    # pull-up ends (house)
    ('FLASH_IO1', 21.85, 39.85, OV), ('FLASH_IO2', 20.4, 41.75, OV),
]
CLOCKS = {n.GetNetname() for n in b.GetNetInfo().NetsByNetcode().values() if n.GetNetClassName() == 'Clock'}
QUIET = {n.GetNetname() for n in b.GetNetInfo().NetsByNetcode().values()
         if n.GetNetname() == 'GND' or (n.GetNetClassName() == 'Power' and not n.GetNetname().startswith('SW_'))}
LAY = {k: LS.Layer(b, l, CLOCKS, QUIET) for k, l in (('L1', pcbnew.F_Cu), ('L3', pcbnew.In2_Cu), ('L6', pcbnew.B_Cu))}
holes = [(T(t.GetX()), T(t.GetY()), pcbnew.ToMM(t.GetDrillValue())) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
errs = []
for net, x, y, (d, h) in VIAS:
    g = Point(x, y)
    fld = g.buffer(d / 2).intersects(FBOX)
    for k, L in LAY.items():
        w_ = []
        if not L.ok(g, d, net, fld, w_):
            errs.append(f'via {net} ({x},{y}) clearance on {k}: {w_}')
    for hx, hy, hd in holes:
        if 1e-6 < ((hx - x) ** 2 + (hy - y) ** 2) ** 0.5 < (hd + h) / 2 + 0.5:
            errs.append(f'via {net} ({x},{y}) hole-to-hole to ({hx:.2f},{hy:.2f})')
    for L in LAY.values():
        L.add(g.buffer(d / 2, 24), net)
    holes.append((x, y, h))
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(h)); v.SetNetCode(NC[net])
    b.Add(v)

# ---------------------------------------------------------------- 4. tracks
out = []


def run(layer, net, pts, w=None):
    """fixed polyline; w=None: 0.10 in the field / 0.20 outside (lanesolve), else a fixed width (power stubs)"""
    L = LAY[layer]
    if w is None:
        try:
            LS.place(L, net, pts[0], [('pt', x, y) for x, y in pts[1:]], out)
        except RuntimeError as e:
            errs.append(f'{layer} {e}')
        return
    for a, c in zip(pts, pts[1:]):
        seg = LineString([a, c])
        fld = seg.buffer(w / 2).intersects(FBOX)
        w_ = []
        if not L.ok(seg, w, net, fld, w_):
            errs.append(f'{layer} {net} power stub {a}-{c} blocked: {w_}')
        L.add(seg.buffer(w / 2, 12), net)
        out.append((net, a, c, w, L.layer))


def lane(net, start, steps):
    try:
        LS.place(LAY['L3'], net, start, steps, out)
    except RuntimeError as e:
        errs.append(f'L3 {e}')


# L1 dog-bones and pad stubs at the balls
run('L1', 'FLASH_IO2', [(38.8, 30.8), (39.2, 31.2)])
run('L1', 'CCLK', [(40.4, 31.6), (40.0, 31.2)])
run('L1', 'FLASH_CS_N', [(39.6, 31.6), (40.0, 32.0)])
run('L1', 'FLASH_IO0', [(39.6, 34.0), (39.2, 33.6)])
run('L1', 'FLASH_IO0', [(39.6, 34.0), (39.6, 35.2), (40.3, 35.9), R29[2]])
run('L1', 'FLASH_IO1', [(38.8, 34.0), (38.8, 34.65)])

# L3 lanes. Middle band steps down going west: bottom line (IO0) first, then IO1, IO3.
lane('FLASH_IO0', (39.2, 33.6), [('pt', 39.2, 38.0), ('jog', 37.75, 37.3, 35.9), ('jog', 38.35, 29.35, 28.7),
                                 ('pt', 28.41, 38.35)])
lane('FLASH_IO1', (38.8, 34.65), [('pt', 38.85, 34.7), ('pt', 38.85, 37.2), ('jog', 37.35, 37.3, 35.9),
                                  ('jog', 37.85, 28.1, 26.3), ('pt', 25.86, 37.85)])
lane('FLASH_IO3', (39.2, 32.0), [('pt', 38.35, 32.0), ('pt', 38.35, 36.95), ('pt', 34.9, 36.95),
                                 ('jog', 37.0, 28.0, 27.6), ('pt', 25.86, 37.0)])
lane('FLASH_IO2', (39.2, 31.2), [('pt', 39.6, 31.6), ('pt', 39.6, 38.2), ('pt', 35.24, 38.2), ('pt', 35.24, 39.45),
                                 ('pt', 27.14, 39.45)])
lane('FLASH_CS_N', (40.0, 32.0), [('pt', 40.4, 32.4), ('pt', 40.4, 38.4), ('pt', 35.64, 38.4), ('pt', 35.64, 40.25),
                                  ('pt', 24.59, 40.25)])
lane('CCLK', (40.0, 31.2), [('pt', 39.6, 30.8), ('pt', 36.8, 30.8), ('pt', 36.8, 35.6)])
lane('FLASH_CLK', (35.55, 36.55), [('pt', 35.55, 35.4), ('pt', 29.4, 35.4), ('pt', 28.53, 36.27), ('pt', 27.14, 36.27)])

# L1 at the resistors (field corner)
r25, r26, r32 = {n: pad('R25', n) for n in (1, 2)}, {n: pad('R26', n) for n in (1, 2)}, {n: pad('R32', n) for n in (1, 2)}
run('L1', 'CCLK', [(36.8, 35.6), (37.21, 36.01), r26[1]])
run('L1', 'CCLK', [r26[1], pad('R25', 2)])
run('L1', 'FLASH_CLK', [r26[2], (35.55, 36.55)])
run('L1', 'FLASH_IO3', [(34.9, 36.95), (35.6, 37.65), r32[2]])
run('L1', '+3V3', [r32[1], (37.25, 37.75), (37.6, 37.6)], w=0.3)
run('L1', 'GND', [pad('C60', 2), (38.45, 37.6)], w=0.3)
run('L1', '+3V3', [pad('R29', 1), pad('R25', 1)], w=0.3)
run('L1', '+3V3', [pad('R25', 1), (38.95, 37.91), (38.95, 39.0)], w=0.3)

# L1 at U6: via -> pin stubs (inside the body outline), supplies, CS -> R28, pull-up ends
u6 = {n: pad('U6', n) for n in range(1, 9)}
run('L1', 'FLASH_IO0', [(28.41, 38.35), u6[5]])
run('L1', 'FLASH_CLK', [(27.14, 36.27), u6[6]])
run('L1', 'FLASH_IO3', [(25.86, 37.0), u6[7]])
run('L1', 'FLASH_IO1', [(25.86, 37.85), u6[2]])
run('L1', 'FLASH_IO2', [(27.14, 39.45), u6[3]])
run('L1', 'FLASH_CS_N', [(24.59, 40.25), u6[1]])
run('L1', 'FLASH_CS_N', [u6[1], (24.27, 41.91), pad('R28', 2)])
run('L1', '+3V3', [u6[8], (24.59, 36.2)], w=0.5)     # Power class 0.5 outside the field
run('L1', 'GND', [u6[4], (29.25, 41.6)], w=0.5)
r30, r31 = pad('R30', 2), pad('R31', 2)
run('L1', 'FLASH_IO1', [(21.85, 39.85), (21.35, 40.35), r30])
run('L1', 'FLASH_IO2', [(20.4, 41.75), (20.1, 42.05), r31])

# L6 pull-up stubs (DC; the IO1 / IO2 signal path itself is L3 -> L1)
run('L6', 'FLASH_IO1', [(25.86, 37.85), (24.96, 38.75), (22.75, 38.75), (21.85, 39.65), (21.85, 39.85)])
run('L6', 'FLASH_IO2', [(27.14, 39.45), (25.69, 40.9), (21.25, 40.9), (20.4, 41.75)])

LS.write(b, out, NC)
print(f'vias {len(VIAS)}, segments {len(out)}, removed {len(gone)}; R29 pads {R29}')
if errs:
    print('BLOCKED:'); [print('  ', e) for e in errs]
b.Save(dst)
