"""JTAG fixed lanes, part 1 (west half): FPGA balls -> one L3 bundle -> U7's interior (pre-export, 2026-12-24).

Why this shape (details in requirements.md, "JTAG fixed lanes"):
- TCK / TDI / TMS leave their balls as L1 fingers into the band south of the field. That band is a closed cell:
  FLASH fingers (L3) and PROGRAMN / DONE (L6) wall it west, the FIFO fingers (L1 / L6) wall it east, and two
  lines closed it to the south: TDO's own L3 loop and INITN's L3 leg to TP8.
- U7 (FT2232H, LQFP-64) has no exposed pad, so the copper under its body is free on L1 / L3. L3 under the top pin
  row has one 4-lane gap between U7's supply vias (GND 45.25 / +3V3 47.75). The four JTAG lines use it to reach
  the interior, which opens west under the left pin row toward J2 / U13.
- Order across the gap, west -> east: TCK, TDI, TMS, TDO. It follows from where each line comes from: the three
  fingers drop to L3 staggered (TMS highest), TDO keeps its in-field L3 route and its existing diagonal.

Run on the committed board: python3 scripts/jtag6.py ecp5-cam.kicad_pcb out.kicad_pcb
"""
import sys

import pcbnew

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lanekit import Kit  # noqa: E402

src, dst = sys.argv[1], sys.argv[2]
T = lambda v: round(pcbnew.ToMM(v) - 100, 3)

# --- 1. bulk lifts with pcbnew (by net + region; each item printed) -----------------------------------------
b = pcbnew.LoadBoard(src)
TDO_CENTRE = [((45.55, 38.55), (45.3, 38.8)), ((45.3, 38.8), (40.3, 38.8)), ((40.3, 38.8), (39.95, 39.15)),
              ((39.95, 39.15), (39.95, 39.65)), ((39.95, 39.65), (40.55, 40.25)), ((40.55, 40.25), (42.7, 40.25)),
              ((42.7, 40.25), (44.65, 42.2)), ((44.65, 42.2), (44.65, 44.15)), ((44.65, 44.15), (44.7, 44.2)),
              # the old east leg (L3 / L6 / L3) to R99: it ran through the gap the bundle now uses
              ((44.7, 44.2), (44.75, 44.2)), ((44.75, 44.2), (45.5, 44.2)), ((45.5, 44.2), (46.1, 43.6)),
              ((46.1, 43.6), (47.4, 42.3)), ((47.4, 42.3), (51.5, 42.3)), ((51.5, 42.3), (54.3, 42.3)),
              ((54.3, 42.3), (55.65, 40.95)), ((55.65, 40.95), (57.7, 40.95))]
TDO_VIAS = [(46.1, 43.6), (51.5, 42.3)]


def same(seg, a, c, e=0.02):
    p, q = seg
    m = lambda u, v: abs(u[0] - v[0]) < e and abs(u[1] - v[1]) < e
    return (m(p, a) and m(q, c)) or (m(p, c) and m(q, a))


rm = []
for t in b.GetTracks():
    n = t.GetNetname()
    isv = t.Type() == pcbnew.PCB_VIA_T
    if isv:
        x, y = T(t.GetX()), T(t.GetY())
    else:
        a, c = (T(t.GetStartX()), T(t.GetStartY())), (T(t.GetEndX()), T(t.GetEndY()))
    if n == 'JTAG_TDO' and isv and any(abs(x - u) < 0.02 and abs(y - v) < 0.02 for u, v in TDO_VIAS):
        rm.append(t)
    if n == 'JTAG_TDO' and not isv:
        if any(same(s, a, c) for s in TDO_CENTRE):
            rm.append(t)                     # the loop round the TCK / TDI / TMS finger ends
        if t.GetLayer() == pcbnew.B_Cu and min(a[0], c[0]) >= 40.79 and max(a[0], c[0]) <= 41.21 \
                and min(a[1], c[1]) >= 31.19:
            rm.append(t)                     # unused L6 finger (41.2, 31.6 - 39.15): a dangling stub
    if n == 'INITN':                         # the TP8 leg: everything east of the ball finger / R23
        if isv and x > 41:
            rm.append(t)
        elif not isv and min(a[0], c[0]) > 40.95:
            rm.append(t)
        elif isv and abs(x - 40.6) < 0.02 and abs(y - 39.4) < 0.02:
            rm.append(t)
        elif not isv and t.GetLayer() == pcbnew.In2_Cu:
            rm.append(t)
    if n in ('JTAG_TCK', 'JTAG_TDI', 'JTAG_TMS') and not isv and t.GetLayer() == pcbnew.F_Cu \
            and min(a[1], c[1]) >= 33.55 and max(a[1], c[1]) <= 39.16 and 41.1 < a[0] < 42.1 and a[0] == c[0]:
        rm.append(t)                         # finger tails (replaced by shorter fingers ending at their vias)
for t in rm:
    if t.Type() == pcbnew.PCB_VIA_T:
        print('  lift via', t.GetNetname(), T(t.GetX()), T(t.GetY()))
    else:
        print('  lift', t.GetNetname(), t.GetLayerName(), (T(t.GetStartX()), T(t.GetStartY())),
              (T(t.GetEndX()), T(t.GetEndY())))
    b.Remove(t)
tmp = dst + '.tmp.kicad_pcb'
b.Save(tmp)

# --- 2. fixed copper ---------------------------------------------------------------------------------------
K = Kit(tmp)
# fingers down to staggered field vias (TMS highest, so its lane is the outer one of the turn)
for net, x, y0, yv in (('JTAG_TMS', 42.0, 34.0, 35.4), ('JTAG_TDI', 41.6, 33.6, 36.2), ('JTAG_TCK', 41.2, 34.0, 37.0)):
    K.run('L1', net, [(x, y0), (x, yv)], w=0.1)
    K.via(net, x, yv, field=True)
# L3 bundle: east under the FIFO fingers, south west of FIFO_D4's via, jog into the gap, down into U7
GAP = {'JTAG_TCK': 45.85, 'JTAG_TDI': 46.25, 'JTAG_TMS': 46.65, 'JTAG_TDO': 47.05}
COL = {'JTAG_TCK': 44.35, 'JTAG_TDI': 44.75, 'JTAG_TMS': 45.15, 'JTAG_TDO': 45.55}
END_Y = 44.6
TURN = {'JTAG_TDO': 39.8, 'JTAG_TMS': 40.2, 'JTAG_TDI': 40.6, 'JTAG_TCK': 41.0}   # nested L-bends, 0.4 apart
for net, (vx, vy) in (('JTAG_TMS', (42.0, 35.4)), ('JTAG_TDI', (41.6, 36.2)), ('JTAG_TCK', (41.2, 37.0))):
    c, g, ty = COL[net], GAP[net], TURN[net]
    K.run('L3', net, [(vx, vy), (c, vy), (c, ty), (g, ty), (g, END_Y)], w=0.2)
c, g, ty = COL['JTAG_TDO'], GAP['JTAG_TDO'], TURN['JTAG_TDO']   # TDO keeps its in-field route + diagonal
K.run('L3', 'JTAG_TDO', [(45.55, 38.55), (c, ty), (g, ty), (g, END_Y)], w=0.2)
K.save(dst)
