"""USB lane: placement changes approved 2026-12-08 + the USB 2.0 HS pair, drawn before the power stage.

usage: pvenv/bin/python scripts/usb.py board.kicad_pcb     (in place; run after fix_c13_c149.py, before pdn.py)
       pvenv/bin/python scripts/usb.py board.kicad_pcb probe REF x0 x1 y0 y1   (map of free spots for REF, no save)

Why the pair is drawn first: it is the one net on the board whose geometry is fixed by physics (90 ohm, matched,
no stubs), so everything else routes round it. The power scripts see it as locked copper.

Placement (all approved 2026-12-08):
  U9 (USBLC6-2SC6) -> (57.1, 48.25), rot 0. It is a flow-through ESD part: D+ enters pad 6 and leaves pad 1 along
     its top row, D- pad 4 -> pad 3 along the bottom row, so it has to sit ON the westward run from J1 to U7, with
     D+ (U7 pin 8, upper) on the top row. Its GND and VBUS_F pins drop to the planes through two 0.45 mm vias in
     the body, between the rows, so neither pin needs a track across the pair.
  R1 / R2 (CC1 / CC2 5.1k) -> straight above their J1 CC pins, off the pair.
  C92 (PHY 4.7 uF) -> under C93 on U7's VPHY pin; R12 / C13 (shield bleed / bypass) -> beside J1's left shield tab.
  R100 (0R DNP, PWRSAV-RESET strap) -> beside R44 on FT_RESET_N, out of U7's USB pins.
  FB4 (+3V3_PLL ferrite) -> next to C94 / C95, so +3V3_PLL is ~6 mm instead of a 61 mm loop.
  C91 (OSCI load cap) -> beside Y1.3: a load cap is part of the crystal's tank; every mm and via adds stray C.
  TP10 / TP11 (XCLK / PCLK test points) -> next to R60 / R61: a stub < 2 mm instead of 30-35 mm on a 24 MHz clock.

Pair geometry (L1 over the solid L2 GND, JLC 7628 prepreg 0.2104 mm, Dk 4.4, 1 oz, mask):
  0.30 mm tracks, 0.20 mm gap -> 90.5 ohm differential (2-D field solve, requirements.md). The 0.50 mm pitch is
  the USB-C contact pitch, so the pair leaves J1 at its final spacing. Necked to 0.20 mm only in U7's 0.5 mm pin
  field (last ~0.8 mm), where 0.30 would sit 0.19 mm from pins 6 / 9.
  J1's rows interleave D-/D+/D-/D+ (B7 A6 A7 B6), so joining A and B rows needs one crossing. The through path uses
  A7 (D-) + B6 (D+), coupled, no vias. B7 joins D- on top; A6 joins D+ through two 0.45 mm vias and 1.6 mm of L4
  (the crossing). Exception E-USB-1 (requirements.md).
  D+ is ~2.4 mm longer (it goes round to U9's far row); a U on D- west of U9 makes it up to < 0.1 mm.
"""
import math
import sys

import pcbnew
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

OX, OY = 100.0, 100.0
b = pcbnew.LoadBoard(sys.argv[1])
L1, L4 = pcbnew.F_Cu, pcbnew.B_Cu
mm = pcbnew.FromMM
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
def tomm(v): return v / 1e6
def fp(ref): return b.FindFootprintByReference(ref)
def net(n): return b.GetNetsByName()[n].GetNetCode()
def padxy(ref, num):
    for p in fp(ref).Pads():
        if p.GetNumber() == num:
            q = p.GetPosition(); return tomm(q.x) - OX, tomm(q.y) - OY
    raise KeyError(ref + '.' + num)

FIXED = {'U9': (57.1, 48.25, 0), 'R1': (60.5, 46.2, 90), 'R2': (60.6, 49.0, 90), 'FB4': (58.1, 45.4, 180)}
SEARCH = {'C91': (49.0, 56.9, (0, 180, 90, 270)), 'C13': (48.0, 57.7, (90, 270, 0, 180)),
          'R12': (47.6, 56.5, (90, 270, 0, 180)), 'C92': (44.0, 56.8, (0, 180, 90, 270)),
          'R100': (63.7, 39.4, (0, 180, 90, 270))}
# TP10 / TP11: no 1.5 mm pad fits on top between J3's courtyard (the camera module overhangs it), the 0R row and the
# BGA field, so they go on the bottom, under the series resistor they probe, fed by one via: a test point is bare
# copper (nothing to assemble), and ~2 mm of stub + ~0.5 pF replaces a 30-35 mm stub on a 24 MHz clock.
TPS = {'TP10': ('R60', '2'), 'TP11': ('R61', '2')}
# The power stage's via spots round R60 / R61 (C56.1 +1V1, C59's +2V5A exit, C56.2 GND): a test pad on the bottom
# would cover them, and a decoupling cap's via matters more than where a probe lands.
POWER_VIAS = unary_union([Point(44.86, 17.0).buffer(0.5), Point(48.18, 17.5).buffer(0.5),
                          # C59's +2V5A (VCCAUX) drop: via (41.3, 17.2) and its L4 leg to the BGA. A pad 0.23 mm off it
                          # passes DRC but reads as blocked on the power router's grid, which then runs +2V5A 2 mm
                          # further west on L1, straight across the top-row clock escapes.
                          LineString([(41.3, 17.2), (41.9, 17.9), (41.9, 19.0)]).buffer(0.85),
                          # pdn.py moves C59 to (43.2, 17.2) and C56 to (46.5, 17.5) after this script: their pads
                          box(42.44, 16.89, 43.96, 17.51).buffer(0.2), box(45.44, 17.19, 47.56, 17.81).buffer(0.2)])


# ------------------------------------------------------------ 1. free the parts
def strip(f):
    """Remove the copper that belongs to this part: tracks with an end on one of its pads, then the vias at their far
    ends (its dog-bones), as pdn.py does for its moves. Neighbours' copper on the same net stays."""
    boxes = []
    for p in f.Pads():
        bb = p.GetBoundingBox()
        boxes.append((p.GetNetCode(), bb.GetLeft() - 10000, bb.GetTop() - 10000, bb.GetRight() + 10000, bb.GetBottom() + 10000))
    far = []
    for t in list(b.GetTracks()):
        if t.Type() == pcbnew.PCB_VIA_T:
            continue
        for a_, c_ in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
            if any(n == t.GetNetCode() and x0 <= a_.x <= x1 and y0 <= a_.y <= y1 for n, x0, y0, x1, y1 in boxes):
                far.append((t.GetNetCode(), c_.x, c_.y)); b.Delete(t); break
    for t in list(b.GetTracks()):
        if t.Type() == pcbnew.PCB_VIA_T:
            q = t.GetPosition()
            if any(n == t.GetNetCode() and abs(q.x - fx) < 1000 and abs(q.y - fy) < 1000 for n, fx, fy in far):
                b.Delete(t)

for ref in list(FIXED) + list(SEARCH) + list(TPS):
    strip(fp(ref))
for t in list(b.GetTracks()):
    if t.GetNetname() in ('USB_DP', 'USB_DN'):
        b.Delete(t)
for ref, (x, y, rot) in FIXED.items():
    f = fp(ref); f.SetPosition(P(x, y)); f.SetOrientationDegrees(rot)


# ------------------------------------------------------------ 2. the pair
DP, DN = net('USB_DP'), net('USB_DN')
LOCKED = []
def T(layer, pts, w, n):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(x0, y0)); t.SetEnd(P(x1, y1)); t.SetWidth(mm(w))
        t.SetLayer(layer); t.SetNetCode(n); t.SetLocked(True); b.Add(t); LOCKED.append(t)
def V(x, y, n, d=0.45, dr=0.2):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(dr)); v.SetNetCode(n)
    v.SetLocked(True); b.Add(v); LOCKED.append(v)

W, NECK = 0.30, 0.20
u8, u7 = padxy('U7', '8'), padxy('U7', '7')          # D+ (51.18, 48.25), D- (51.18, 48.75)
p1, p3, p4, p6 = (padxy('U9', n) for n in '1346')     # D+ 1 / 6 top row, D- 3 / 4 bottom row
jA6, jA7, jB6, jB7 = (padxy('J1', n) for n in ('A6', 'A7', 'B6', 'B7'))
TOP = jA7[1] - 0.725                                  # J1 pad tops (pad 1.45 tall)
NX = 52.75                                            # end of the neck: U7 pad ends at 51.955, + 0.8

# D+ : U7.8 -> west run -> up to U9's top row -> pads 1, 6 -> east side of U9 -> down to B6
dp_w = [u8, (NX, u8[1])]
dp = [(NX, u8[1]), (54.3, u8[1]), (54.3 + (u8[1] - p1[1]), p1[1]), p1, p6,
      (jB6[0] - 0.45, p6[1]), (jB6[0], p6[1] + 0.45), jB6]
# D- : U7.7 -> west run -> U (length tuning) -> U9's bottom row -> pads 3, 4 -> A7
LEG_IN, LEG_OUT = 54.6, 55.45                         # the U's legs: 0.85 apart (0.55 gap, ~2x width)
def dn_path(ub):
    return [(NX, u7[1]), (54.2, u7[1]), (LEG_IN, u7[1] + 0.4), (LEG_IN, ub - 0.2), (LEG_IN + 0.2, ub),
            (LEG_OUT - 0.2, ub), (LEG_OUT, ub - 0.2), (LEG_OUT, p3[1]), p3, p4,
            (jA7[0] - 0.35, p4[1]), (jA7[0], p4[1] + 0.35), jA7]
def plen(pts): return sum(math.dist(a, c) for a, c in zip(pts, pts[1:]))
target = plen(dp)
lo, hi = p3[1] + 0.5, TOP - 0.2 - W / 2               # U bottom: clear of J1's A1 GND pad top by 0.2
for _ in range(60):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if plen(dn_path(mid)) < target else (lo, mid)
UB = round((lo + hi) / 2, 4)
dn = dn_path(UB)
T(L1, dp_w, NECK, DP); T(L1, dp, W, DP)
T(L1, [u7, (NX, u7[1])], NECK, DN); T(L1, dn, W, DN)

# The other row: B7 joins D- on top, over A6; A6 joins D+ under it on L4 (two vias, the one crossing).
B7X = jB7[0] - 0.05                                   # 0.05 west inside the pad: 0.175 each side of the A6 via
JY = 50.4
T(L1, [jB7, (B7X, TOP - 0.1), (B7X, JY), (jA7[0], JY)], 0.2, DN)
va = (jA6[0] - 0.05, TOP - 0.335)                     # ring 0.11 above A6's pad (>= 0.1 mask dam)
vb = (jB6[0] + 0.6, 50.55)                            # east of the D+ line, clear of A8 / CC2
T(L1, [jA6, va], 0.2, DP); V(*va, DP)
T(L4, [va, vb], 0.2, DP); V(*vb, DP)
T(L1, [vb, (jB6[0], vb[1])], 0.2, DP)

# U9's GND (2) and VBUS_F (5) pins: vias in the body between the rows, offset so the drills are >= 0.5 apart.
p2, p5 = padxy('U9', '2'), padxy('U9', '5')
g9, v9 = (56.92, 47.93), (57.28, 48.57)
T(L1, [(p2[0] + 0.5, p2[1] - 0.15), g9], 0.25, net('GND')); V(*g9, net('GND'))
T(L1, [(p5[0] - 0.5, p5[1] + 0.15), v9], 0.25, net('VBUS_F')); V(*v9, net('VBUS_F'))
# VBUS_F's L4 pour stops east of the +5V corridor, so the body via gets a link on L4: parallel to CC1's L4 run
# (0.45 mm off it), then into the pour's block north of CC1's upper via.
T(L4, [v9, (58.75, v9[1]), (59.65, v9[1] - 0.9), (60.0, 47.0)], 0.25, net('VBUS_F'))

# +3V3_PLL, C94.1 -> C95.1: one 0.4 mm lane between C96 and C95. It is the spot where C95.2 / C96.2 would put
# their shared GND via, so those two get their own 0.45 mm FT_DECAP vias (E-PDN-5): C95.2 east of its pad, C96.2
# north of its pad. FB4.2 -> C94.1 is left to pdn2.py.
c94, c95 = padxy('C94', '1'), padxy('C95', '1')
T(L1, [c94, (c94[0] - 0.47, 46.47), (c95[0] + 0.28, 46.47), (c95[0], 46.75), c95], 0.4, net('+3V3_PLL'))
g95, g96 = padxy('C95', '2'), padxy('C96', '2')
T(L1, [g95, (g95[0] + 0.62, g95[1])], 0.25, net('GND')); V(g95[0] + 0.62, g95[1], net('GND'))
T(L1, [g96, (g96[0], g96[1] - 0.8)], 0.25, net('GND')); V(g96[0], g96[1] - 0.8, net('GND'))

# CC1 / CC2 and the two Rd GND ends. A5 (CC1) is boxed in by the pair, U9 and J1's courtyard, so CC1 drops to L4
# through two vias and runs under the pair to R1, east of the D+ line. CC is a DC detection line (no USB-PD here):
# the vias cost it nothing, and L2 GND sits between it and the pair.
r1cc, r1g = padxy('R1', '1'), padxy('R1', '2')
jA5, jB5 = padxy('J1', 'A5'), padxy('J1', 'B5')
c1a, c1b = (jA5[0] - 0.1, 50.3), (r1cc[0], r1cc[1] + 0.74)
T(L1, [jA5, (jA5[0], TOP - 0.3), c1a], 0.2, net('CC1')); V(*c1a, net('CC1'))
T(L4, [c1a, (c1a[0] + 0.5, c1a[1] - 0.5), (c1b[0] - 0.3, c1b[1] + 0.3), c1b], 0.2, net('CC1')); V(*c1b, net('CC1'))
T(L1, [c1b, r1cc], 0.2, net('CC1'))
gv1 = (r1g[0], r1g[1] - 0.8)
T(L1, [r1g, gv1], 0.25, net('GND')); V(*gv1, net('GND'), 0.6, 0.3)
r2cc, r2g = padxy('R2', '1'), padxy('R2', '2')
T(L1, [jB5, (jB5[0], TOP - 0.15), (jB5[0] + 0.1, TOP - 0.25), (jB5[0] + 0.1, r2cc[1])], 0.2, net('CC2'))
gv2 = (r2g[0] + 0.55, r2g[1] - 0.74)
T(L1, [r2g, gv2], 0.25, net('GND')); V(*gv2, net('GND'))

# Rule area for the fan-out (exception E-USB-1): 0.45 / 0.2 vias and 0.15 mm clearance, as in the BGA field.
for z in list(b.Zones()):
    if z.GetIsRuleArea() and z.GetZoneName() == 'USB_FAN':
        b.Delete(z)
FAN = (56.4, 47.2, 61.5, 51.3)
z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName('USB_FAN')
z.SetLayerSet(pcbnew.LSET.AllCuMask())                # vias span all layers, so the area must too
z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowTracks(False)
z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
o = z.Outline(); o.NewOutline()
for x, y in ((FAN[0], FAN[1]), (FAN[2], FAN[1]), (FAN[2], FAN[3]), (FAN[0], FAN[3])):
    o.Append(mm(OX + x), mm(OY + y))
b.Add(z)


# ------------------------------------------------------------ 3. searched spots for the rest
def courtyard(f):
    f.BuildCourtyardCaches()
    c = f.GetCourtyard(pcbnew.F_Cu)
    if c.IsEmpty():
        bb = f.GetBoundingBox(False)
    else:
        bb = c.BBox()
    return box(tomm(bb.GetLeft()) - OX, tomm(bb.GetTop()) - OY, tomm(bb.GetRight()) - OX, tomm(bb.GetBottom()) - OY)

RESERVE = unary_union([box(28.2, 39.8, 54.0, 41.25), box(51.8, 28.6, 54.1, 45.0), box(52.4, 50.7, 53.5, 54.95),
                       box(29.4, 18.4, 50.6, 38.6)])     # FIFO strip, FIFO corridor, crystal gap, BGA field
ec = b.GetBoardEdgesBoundingBox()
EDGE = box(tomm(ec.GetLeft()) - OX + 0.5, tomm(ec.GetTop()) - OY + 0.5, tomm(ec.GetRight()) - OX - 0.5, tomm(ec.GetBottom()) - OY - 0.5)

def copper_obstacles(skip):
    """(net, geometry) of everything on F.Cu plus all vias, except the part being placed."""
    obs = []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            q = t.GetPosition()
            obs.append((t.GetNetCode(), Point(tomm(q.x) - OX, tomm(q.y) - OY).buffer(tomm(t.GetWidth(L1)) / 2)))
        elif t.GetLayer() == L1:
            s, e = t.GetStart(), t.GetEnd()
            obs.append((t.GetNetCode(), LineString([(tomm(s.x) - OX, tomm(s.y) - OY), (tomm(e.x) - OX, tomm(e.y) - OY)]).buffer(tomm(t.GetWidth()) / 2)))
    for f in b.GetFootprints():
        if f.GetReference() == skip:
            continue
        for p in f.Pads():
            if p.IsOnLayer(L1):
                bb = p.GetBoundingBox()
                obs.append((p.GetNetCode(), box(tomm(bb.GetLeft()) - OX, tomm(bb.GetTop()) - OY, tomm(bb.GetRight()) - OX, tomm(bb.GetBottom()) - OY)))
    return obs

def ok_here(f, obs, others):
    cy = courtyard(f)
    if not EDGE.contains(cy) or cy.intersects(RESERVE):
        return False
    if any(cy.intersects(o) and cy.intersection(o).area > 1e-4 for o in others):
        return False
    for p in f.Pads():
        bb = p.GetBoundingBox()
        g = box(tomm(bb.GetLeft()) - OX, tomm(bb.GetTop()) - OY, tomm(bb.GetRight()) - OX, tomm(bb.GetBottom()) - OY)
        for n, o in obs:
            if n != p.GetNetCode() and g.distance(o) < 0.2:
                return False
    return True

if len(sys.argv) > 2 and sys.argv[2] == 'probe':           # probe REF x0 x1 y0 y1: map of free spots
    pr, X0, X1, Y0, Y1 = sys.argv[3], *(int(float(v) * 10) for v in sys.argv[4:8])
    f = fp(pr); obs = copper_obstacles(pr); others = [courtyard(g) for g in b.GetFootprints() if g.GetReference() != pr]
    for yy in [y / 10 for y in range(Y0, Y1, 5)]:
        row = ''
        for xx in [x / 10 for x in range(X0, X1, 5)]:
            hit = ' '
            for rot in (0, 90):
                f.SetPosition(P(xx, yy)); f.SetOrientationDegrees(rot)
                if ok_here(f, obs, others): hit = '#' if rot == 0 else '|'; break
            row += hit
        print(f'{yy:5.1f} {row}')
    print(f'x from {X0 / 10} step 0.5'); sys.exit(0)
placed = {}
for ref, (tx, ty, rots) in SEARCH.items():
    f = fp(ref)
    obs = copper_obstacles(ref)
    others = [courtyard(g) for g in b.GetFootprints() if g.GetReference() != ref]
    best = None
    for r in range(0, 61):                                     # rings of 0.05 mm, out to 3 mm
        for k in range(max(1, 8 * r)):
            a = 2 * math.pi * k / max(1, 8 * r)
            x, y = round(tx + 0.05 * r * math.cos(a), 3), round(ty + 0.05 * r * math.sin(a), 3)
            for rot in rots:
                f.SetPosition(P(x, y)); f.SetOrientationDegrees(rot)
                if ok_here(f, obs, others):
                    best = (x, y, rot); break
            if best:
                break
        if best:
            break
    if best is None:
        print(f'{ref}: NO free spot within 3 mm of ({tx}, {ty})'); sys.exit(1)
    f.SetPosition(P(best[0], best[1])); f.SetOrientationDegrees(best[2]); placed[ref] = best

def b_obstacles(skip):
    obs = []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            q = t.GetPosition()
            obs.append((t.GetNetCode(), Point(tomm(q.x) - OX, tomm(q.y) - OY).buffer(tomm(t.GetWidth(L4)) / 2)))
        elif t.GetLayer() == L4:
            s_, e = t.GetStart(), t.GetEnd()
            obs.append((t.GetNetCode(), LineString([(tomm(s_.x) - OX, tomm(s_.y) - OY), (tomm(e.x) - OX, tomm(e.y) - OY)]).buffer(tomm(t.GetWidth()) / 2)))
    for g in b.GetFootprints():
        if g.GetReference() == skip:
            continue
        for p in g.Pads():
            if p.IsOnLayer(L4):
                bb = p.GetBoundingBox()
                obs.append((p.GetNetCode(), box(tomm(bb.GetLeft()) - OX, tomm(bb.GetTop()) - OY, tomm(bb.GetRight()) - OX, tomm(bb.GetBottom()) - OY)))
    return obs

def b_courtyard(g):
    g.BuildCourtyardCaches(); c = g.GetCourtyard(pcbnew.B_Cu)
    if c.IsEmpty():
        return None
    bb = c.BBox()
    return box(tomm(bb.GetLeft()) - OX, tomm(bb.GetTop()) - OY, tomm(bb.GetRight()) - OX, tomm(bb.GetBottom()) - OY)

for tp, (rref, rpad) in TPS.items():
    f = fp(tp)
    if not f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM) if hasattr(pcbnew, 'FLIP_DIRECTION_TOP_BOTTOM') else f.Flip(f.GetPosition(), False)
    n = f.Pads()[0].GetNetCode()
    px, py = padxy(rref, rpad)
    top = copper_obstacles(tp)
    others_b = [c for c in (b_courtyard(g) for g in b.GetFootprints() if g.GetReference() != tp) if c is not None]
    bot = b_obstacles(tp)
    smd = []
    for g in b.GetFootprints():
        for p in g.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and g.GetReference() != tp:
                bb = p.GetBoundingBox()
                smd.append(box(tomm(bb.GetLeft()) - OX, tomm(bb.GetTop()) - OY, tomm(bb.GetRight()) - OX, tomm(bb.GetBottom()) - OY))
    best = None
    for r in range(4, 40):                           # via: 0.2 .. 2 mm from the pad centre, clear on L1 (0.6 / 0.3)
        for k in range(8 * r):
            a = 2 * math.pi * k / (8 * r)
            vx, vy = px + 0.05 * r * math.cos(a), py + 0.05 * r * math.sin(a)
            vd = Point(vx, vy).buffer(0.3)
            if vd.intersects(RESERVE) or not EDGE.contains(vd):
                continue
            if any(nn != n and vd.distance(o) < 0.2 for nn, o in top + bot):
                continue
            if any(vd.distance(o) < 0.1 for o in smd):          # mask dam to every SMD pad, own net included
                continue
            for rr in range(0, 50):                  # TP pad on B.Cu: up to 2.5 mm from the via
                for kk in range(max(1, 8 * rr)):
                    aa = 2 * math.pi * kk / max(1, 8 * rr)
                    tx, ty = vx + 0.05 * rr * math.cos(aa), vy + 0.05 * rr * math.sin(aa)
                    f.SetPosition(P(tx, ty))
                    pad = Point(tx, ty).buffer(0.75)
                    if pad.intersects(POWER_VIAS) or vd.intersects(POWER_VIAS):
                        continue
                    if pad.distance(vd) < 0.1:               # keep the via out of the probe pad (viapad rule)
                        continue
                    cy = b_courtyard(f) or pad.buffer(0.25)
                    if cy.intersects(RESERVE) or not EDGE.contains(cy):
                        continue
                    if any(cy.intersects(o) and cy.intersection(o).area > 1e-4 for o in others_b):
                        continue
                    if any(nn != n and pad.distance(o) < 0.2 for nn, o in bot):
                        continue
                    best = (round(vx, 3), round(vy, 3), round(tx, 3), round(ty, 3)); break
                if best:
                    break
            if best:
                break
        if best:
            break
    if best is None:
        print(f'{tp}: no via / bottom spot near {rref}.{rpad}'); sys.exit(1)
    vx, vy, tx, ty = best
    f.SetPosition(P(tx, ty))
    T(L1, [(px, py), (vx, vy)], 0.2, n); V(vx, vy, n, 0.6, 0.3)
    if math.dist((vx, vy), (tx, ty)) > 0.01:
        T(L4, [(vx, vy), (tx, ty)], 0.2, n)
    placed[tp] = (tx, ty, 'B')

b.Save(sys.argv[1])
for ref, (x, y, rot) in {**FIXED, **placed}.items():
    print(f'{ref:5s} -> ({x:.2f}, {y:.2f}) rot {rot}')
print(f'D+ {plen(dp_w) + plen(dp):.3f} mm, D- {math.dist(u7, (NX, u7[1])) + plen(dn):.3f} mm (U bottom at y {UB:.3f}); '
      f'A-row extras: D+ via {math.dist(jA6, va) + math.dist(va, vb) + math.dist(vb, (jB6[0], vb[1])):.2f} mm, '
      f'D- {math.dist(jB7, (B7X, JY)) + (jA7[0] - B7X):.2f} mm')
print(f'locked USB copper: {len(LOCKED)}')
