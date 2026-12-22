#!/usr/bin/env python3
"""6-layer step 4b: a GND via next to every clock via outside the BGA field (pcb/CLAUDE.md, JLCPCB 6-layer boards).

Why: on 6 layers an L1 clock returns in L2 and an L6 clock in L5. Where the clock changes layer through a via, its
return current has to change plane too, and the nearest L2-L5 connection is a GND via. Without one close by, the
return detours to the next GND via, and that detour is a loop antenna (the same effect as crossing a plane split).
Target: centre-to-centre <= ~1.2 mm (the guide says "within ~1 mm" of copper).

Search: rings 0.8 .. 1.6 mm round each clock via, 24 angles per ring, nearest first. A 0.6 / 0.3 via must clear
  - copper on every layer (a through via cuts them all): 0.3 mm to Clock-class copper, 0.2 mm to anything else;
    GND copper and zones don't count (zones flow round the new via; GND is its own net);
  - other holes by 0.5 mm edge to edge (house rule), the board edge by 0.5 mm;
  - the BGA field and the router reserves (CLK_LANE, TOP_DROP, ESC_BAND, FIFO strip / corridor, crystal gap).
Vias are locked, like the clocks they serve. A clock via that is already within 1.2 mm of a GND via or GND PTH pad is
skipped. The script prints every clock via it couldn't serve; those are recorded in requirements.md.
usage: <python with pcbnew + shapely, e.g. the pvenv> scripts/clk_gnd_vias.py ecp5-cam.kicad_pcb [--fifo]

--fifo (FIFO stage, D-6L-6b): serve the FIFO bus instead of the clocks (FIFO_* data / control and FT_TCK_OFF: the
  FT2232H's 245 sync FIFO clocks them at 60 MHz). Only vias that join L6 to L1 or L3 are served: an L1 <-> L3 via keeps
  its return in L2 and needs no GND via. The FIFO strip / corridor reserves are released (the FIFO is routed).
The L4 +2V5 island trunk (power_l4.PATHS) is a no-go area in both modes: a GND via there is a hole in a 1.8 mm neck.
"""
import math
import sys

import pcbnew
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

b = pcbnew.LoadBoard(sys.argv[1])
FIFO_MODE = '--fifo' in sys.argv[2:]
T = pcbnew.ToMM
mm = pcbnew.FromMM
OX = OY = 100.0
W, H = 80.0, 60.0
VR, DR = 0.3, 0.15                      # 0.6 / 0.3 via
NEAR = 1.2
FIELD = box(29.4, 18.4, 50.6, 38.6)
RESERVES = [box(39.6, 16.36, 54.0, 17.0), box(39.0, 17.0, 47.0, 18.4), box(39.0, 38.6, 45.0, 41.5),
            box(28.2, 39.8, 54.0, 41.25), box(51.8, 28.6, 54.1, 45.0), box(52.4, 50.7, 53.5, 54.95)]
# Deferred: the SDRAM corridor between U10 and the field. Step 5 redoes the bank 6/7 fan-out there and the SDRAM stage
# may move the SDRAM_CLK chain (R51 / TP17 / R56); GND vias for SDRAM_CLK and CCLK are placed with that route.
SDRAM_CORRIDOR = box(18.5, 17.0, 29.4, 39.0)
RESERVES.append(SDRAM_CORRIDOR)
if FIFO_MODE:
    RESERVES = [r for r in RESERVES if r.bounds not in {(28.2, 39.8, 54.0, 41.25), (51.8, 28.6, 54.1, 45.0)}]
ISL = [(39.2, 41.8, 0.9), (40.2, 40.4, 0.9), (52.5, 40.4, 0.9), (52.5, 34.6, 0.9), (54.3, 33.2, 0.9)]   # power_l4.PATHS
RESERVES.append(unary_union([LineString([a[:2], c[:2]]).buffer(min(a[2], c[2])) for a, c in zip(ISL, ISL[1:])]))
BLOCK = unary_union([FIELD] + RESERVES)


def rel(p): return (T(p.x) - OX, T(p.y) - OY)


def polyset(sps):
    out = []
    for k in range(sps.OutlineCount()):
        o = sps.Outline(k)
        out.append(Polygon([rel(o.CPoint(i)) for i in range(o.PointCount())]))
    return unary_union(out)


obs, holes = [], []                      # (geometry, clearance)
for t in b.GetTracks():
    clk = t.GetNetClassName() == 'Clock'
    if t.Type() == pcbnew.PCB_VIA_T:
        c = Point(rel(t.GetPosition()))
        holes.append(c.buffer(T(t.GetDrill()) / 2))
        if t.GetNetname() != 'GND':
            obs.append((c.buffer(T(t.GetWidth(pcbnew.F_Cu)) / 2), 0.3 if clk else 0.2))
    elif t.GetNetname() != 'GND':
        g = LineString([rel(t.GetStart()), rel(t.GetEnd())]) if t.GetStart() != t.GetEnd() else Point(rel(t.GetStart()))
        obs.append((g.buffer(T(t.GetWidth()) / 2), 0.3 if clk else 0.2))
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetDrillSizeX() > 0:
            holes.append(Point(rel(p.GetPosition())).buffer(T(p.GetDrillSizeX()) / 2))
        if p.GetNetname() == 'GND':
            continue
        lay = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        sps = pcbnew.SHAPE_POLY_SET()
        p.TransformShapeToPolygon(sps, lay, 0, mm(0.005), pcbnew.ERROR_INSIDE)
        clk = p.GetNetClassName() == 'Clock'
        obs.append((polyset(sps), 0.3 if clk else 0.2))
# Pads of GND still need the mask web: a new via may not touch any pad (viapad_check: ring >= 0.1 from every SMD pad)
gpads = []
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() == 'GND':
            sps = pcbnew.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(sps, pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu, 0, mm(0.005), pcbnew.ERROR_INSIDE)
            gpads.append(polyset(sps))
tree = STRtree([g for g, _ in obs]); clr = [c for _, c in obs]
htree = STRtree(holes)
gtree = STRtree(gpads)
gnd_pts = [Point(rel(t.GetPosition())) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == 'GND']
gnd_pts += [Point(rel(p.GetPosition())) for f in b.GetFootprints() for p in f.Pads()
            if p.GetNetname() == 'GND' and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]


def ok(x, y):
    if not (0.5 + VR <= x <= W - 0.5 - VR and 0.5 + VR <= y <= H - 0.5 - VR):
        return False
    c = Point(x, y)
    if BLOCK.intersects(c.buffer(VR)):
        return False
    ring = c.buffer(VR)
    for i in tree.query(ring.buffer(0.3)):
        if ring.distance(tree.geometries[i]) < clr[i] - 1e-6:
            return False
    hole = c.buffer(DR)
    for i in htree.query(hole.buffer(0.5)):
        if hole.distance(htree.geometries[i]) < 0.5 - 1e-6:
            return False
    for i in gtree.query(ring.buffer(0.1)):
        if ring.distance(gtree.geometries[i]) < 0.1 - 1e-6:
            return False
    return True


gnd = b.GetNetsByName()['GND'].GetNetCode()
placed, missed = 0, []
def is_fifo(n): return (n.startswith('FIFO_') and n != 'FIFO_CLK') or n == 'FT_TCK_OFF'


def joins_l6(v):
    p = v.GetPosition()
    ls = {t.GetLayer() for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetNetCode() == v.GetNetCode()
          and p in (t.GetStart(), t.GetEnd())}
    return pcbnew.B_Cu in ls and len(ls) > 1


if FIFO_MODE:
    targets = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and is_fifo(t.GetNetname()) and joins_l6(t)]
else:
    targets = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetClassName() == 'Clock']
for v in targets:
    x, y = rel(v.GetPosition())
    if SDRAM_CORRIDOR.contains(Point(x, y)):
        missed.append((v.GetNetname(), round(x, 2), round(y, 2), 'in the SDRAM corridor: deferred to the SDRAM stage'))
        continue
    if FIELD.contains(Point(x, y)):
        missed.append((v.GetNetname(), round(x, 2), round(y, 2), 'in BGA field: GND ball vias carry the return'))
        continue
    if min(Point(x, y).distance(g) for g in gnd_pts) <= (2.0 if FIFO_MODE else NEAR):
        continue
    spot = None
    for r10 in range(8, 21 if FIFO_MODE else 17):   # FIFO: fall back to 2.0 mm (still shorter than the 2-4 mm detour)
        r = r10 / 10
        for k in range(24):
            a = 2 * math.pi * k / 24
            cx, cy = round(x + r * math.cos(a), 2), round(y + r * math.sin(a), 2)
            if ok(cx, cy):
                spot = (cx, cy, r); break
        if spot:
            break
    if not spot:
        missed.append((v.GetNetname(), round(x, 2), round(y, 2), 'no legal spot within %.1f mm' % (2.0 if FIFO_MODE else 1.6)))
        continue
    nv = pcbnew.PCB_VIA(b)
    nv.SetPosition(pcbnew.VECTOR2I(mm(OX + spot[0]), mm(OY + spot[1]))); nv.SetWidth(mm(2 * VR)); nv.SetDrill(mm(2 * DR))
    nv.SetNetCode(gnd); nv.SetLocked(True)
    b.Add(nv)
    c = Point(spot[0], spot[1])
    obs.append((c.buffer(VR), 0.2)); holes.append(c.buffer(DR)); gnd_pts.append(c)
    tree = STRtree([g for g, _ in obs]); clr = [cc for _, cc in obs]; htree = STRtree(holes)
    placed += 1
    print(f'{v.GetNetname():14s} via ({x:.2f}, {y:.2f}) -> GND via ({spot[0]:.2f}, {spot[1]:.2f}), {spot[2]:.1f} mm')
print('placed', placed)
for m in missed:
    print('NOT SERVED', m)
b.Save(sys.argv[1])
