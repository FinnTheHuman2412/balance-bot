"""Stage 2a of routing (pcb/CLAUDE.md routing procedure, step 1: power): planes + stitching vias.

usage: pvenv/bin/python scripts/pdn.py in.kicad_pcb out.kicad_pcb

1. Moves the two 10 uF +1V1 bulk caps C56/C57: bga.py's fallback had parked them 20 mm from the core,
   top-left, where no +1V1 copper can reach them without slicing the +3V3 plane in two. New spots touch the
   +1V1 lobes on L3 (found by a free-spot search: courtyards, L1 copper and the FIFO reserves all clear).
2. Gives every SMD pad on GND / +3V3 / +1V1 that has no copper yet its own short dog-bone + via
   (0.3/0.6 mm, house rule), so it reaches L2 (GND) or L3 (rails). One via per pad: a shared via adds the
   via's ~0.6 nH to every loop that shares it.
3. Draws the planes: In1 = GND, whole board; In4 = GND (6-layer). In3 = +3V3 whole board (priority 0) with a +1V1 region
   (priority 1) whose shape is set by RAILS_1V1 below; see the comment there for why it looks like a comb.
Zones are filled at the end so that check_planes() can find any via its plane doesn't reach.
"""
import math
import sys

import pcbnew
from shapely.geometry import Point, Polygon, box, LineString
from shapely.ops import unary_union

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from rast import Raster, L1, L4, P, mm, tomm, OX, OY, W, H   # noqa: E402
import reserves                                # noqa: E402  (signal lanes the power stage leaves free)

src, dst = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
NET = {n: b.GetNetcodeFromNetname(n) for n in ('GND', '+3V3', '+1V1')}
CLR = 0.2                                     # Power class clearance
VIA_R, VIA_RD = 0.3, 0.15                     # 0.6 / 0.3 mm house via

# Reserved copper (place.py keepouts + the BGA field): no new stitching copper may land in them.
RESERVE = [(28.2, 39.8, 54.0, 41.25),         # FIFO strip, L1 bus from U7 to bank 3
           (51.8, 28.6, 54.1, 45.0),          # FIFO data corridor
           (52.4, 50.7, 53.5, 54.95),         # crystal gap (Y1 to U7)
           (29.4, 18.4, 50.6, 38.6)]          # BGA field: fanned out already


def fp(ref):
    return b.FindFootprintByReference(ref)


def xy(item):
    q = item.GetPosition()
    return tomm(q.x) - OX, tomm(q.y) - OY


# ------------------------------------------------------------ 1. bulk-cap moves
# C59 / C60 (VCCAUX 100 nF) to the exits of the G11 / L7 escapes, so each VCCAUX ball has its cap at the end
# of a ~8 mm L4 escape instead of 8-14 mm further on. C61 (10 uF) beside FB1's output; TP4 makes room for it.
MOVES = {'C56': (46.5, 17.5, 0), 'C57': (61.25, 27.0, 90),
         'C59': (43.2, 17.3, 0),   # 0.1 mm south of the original spot: clears CLK_LANE (reserves.py)
         'C60': (37.8, 38.8, 90), 'C61': (56.67, 31.45, 90), 'TP4': (61.83, 24.1, 0)}
for ref, (x, y, rot) in MOVES.items():
    # remove only the copper that belongs to this part: tracks with an end on one of its pads, then the vias at
    # the far end of those tracks (its dog-bones). Neighbours' copper of the same net stays.
    f = fp(ref)
    boxes = []
    for p in f.Pads():
        bb = p.GetBoundingBox()
        boxes.append((p.GetNetCode(), tomm(bb.GetLeft()) - 0.01, tomm(bb.GetTop()) - 0.01, tomm(bb.GetRight()) + 0.01, tomm(bb.GetBottom()) + 0.01))
    far = []
    for t in list(b.GetTracks()):
        if t.GetClass() == 'PCB_VIA':
            continue
        for a_, c_ in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
            if any(n == t.GetNetCode() and x0 <= tomm(a_.x) <= x1 and y0 <= tomm(a_.y) <= y1 for n, x0, y0, x1, y1 in boxes):
                far.append((t.GetNetCode(), c_.x, c_.y)); b.Delete(t); break
    for t in list(b.GetTracks()):
        if t.GetClass() == 'PCB_VIA':
            q = t.GetPosition()
            if any(n == t.GetNetCode() and abs(q.x - fx) < 1000 and abs(q.y - fy) < 1000 for n, fx, fy in far):
                b.Delete(t)
    f.SetPosition(P(x, y)); f.SetOrientationDegrees(rot)

R = Raster(b)
reserves.power_reserve(R)
for (x0, y0, x1, y1) in RESERVE:
    for L in (L1, L4):
        (i0, i1, j0, j1), m = R.rect_mask(x0, y0, x1, y1)
        sub = R.occ[L][i0:i1, j0:j1]; sub[m & (sub == 0)] = -1


# ------------------------------------------------------------ 2a. buck converters, by hand
# TLV62569 (SOT-563): 1 FB, 2 GND, 3 VIN, 4 SW, 5 EN, 6 PG. The input loop (Cin -> VIN ... GND -> Cin) is the
# hot loop: its di/dt is the switch current chopped at 1.5 MHz, so it gets the shortest copper. Pin pitch is
# 0.5 mm, so tracks neck to 0.25-0.35 mm only where they enter a pin (0.2 mm gap to the neighbour pin).
def T(layer, pts, w, net):
    R.add_track(layer, pts, w, b.GetNetcodeFromNetname(net))


def V(x, y, net):
    R.add_via(x, y, VIA_R, VIA_RD, b.GetNetcodeFromNetname(net))


for dx, rail, Lref, Cin, Cout in ((0.0, '+3V3', 'L1', 'C2', 'C3'), (7.5, '+1V1', 'L2', 'C5', 'C6'), (15.0, '+2V5', 'L3', 'C8', 'C9')):
    px = 8.29 + dx; qx = 9.71 + dx; cx = 7.04 + dx
    T(L1, [(cx, 48.6), (px, 47.65)], 0.5, '+5V'); T(L1, [(px, 47.65), (px, 47.05)], 0.3, '+5V')     # Cin -> VIN
    T(L1, [(px, 46.5), (px - 1.04, 46.5)], 0.24, 'GND'); V(px - 1.04, 46.5, 'GND')                  # GND pin -> L2 (0.24: 0.2 to pins 1/3)
    sw = b.GetNetcodeFromNetname('SW_' + rail.strip('+'))
    R.add_track(L1, [(qx, 47.0), (qx + 0.74, 47.0)], 0.25, sw)                                      # SW: 0.25 past EN/PG pin 5,
    R.add_track(L1, [(qx + 0.74, 47.0), (qx + 1.25, 47.0)], 0.5, sw)                                # then full width into the inductor
    if rail != '+2V5':                        # L1 / L2 sit flat: output pad 2 straight down to Cout pad 1
        lx = 13.59 + dx; ox = 12.6 + dx
        T(L1, [(lx, 47.4), (ox, 48.4), (ox, 50.65), (11.29 + dx, 50.65)], 0.5, rail)
T(L1, [(8.29, 47.0), (9.0, 47.0), (9.0, 46.5), (9.71, 46.5)], 0.25, '+5V')                       # U1 EN tied to VIN

# ------------------------------------------------------------ 2. stitching vias
def has_copper(p):
    bb = p.GetBoundingBox()
    x0, y0, x1, y1 = (tomm(bb.GetLeft()) - OX, tomm(bb.GetTop()) - OY, tomm(bb.GetRight()) - OX, tomm(bb.GetBottom()) - OY)
    for t in b.GetTracks():
        if t.GetNetCode() != p.GetNetCode():
            continue
        ends = [t.GetPosition()] if t.GetClass() == 'PCB_VIA' else [t.GetStart(), t.GetEnd()]
        for e in ends:
            if x0 - 0.01 <= tomm(e.x) - OX <= x1 + 0.01 and y0 - 0.01 <= tomm(e.y) - OY <= y1 + 0.01:
                return True
    return False


# No stitching via here: L4 between the GND vias of C93 and J1 is USB_SHIELD's one way from C13 / R12 (via beside C13)
# down to J1's left shield tab. +3V3_PHY's via already takes the west half of that gap (pdn2.py).
NO_STITCH = box(53.85, 50.2, 54.9, 52.0)


def stitch(f, p):
    """Short dog-bone from pad p to a new via, pointing away from the part's body where it can."""
    layer = L4 if f.IsFlipped() else L1
    px, py = xy(p); cx, cy = xy(f)
    sx, sy = tomm(p.GetSize().x), tomm(p.GetSize().y)
    w = min(0.5, sx, sy)                      # neck to the pad's width only where the pad is narrower
    net = p.GetNetCode()
    ox, oy = px - cx, py - cy; n = math.hypot(ox, oy) or 1.0; ox, oy = ox / n, oy / n
    cands = []
    for k in range(24):
        a = 2 * math.pi * k / 24; ux, uy = math.cos(a), math.sin(a)
        for d in [0.5 + 0.05 * i for i in range(40)]:   # to 2.45 mm: big pads need the via past their own edge
            cands.append((d - 0.6 * (ux * ox + uy * oy), d, px + ux * d, py + uy * d))
    for _, d, vx, vy in sorted(cands):
        if not R.via_free(vx, vy, VIA_R, VIA_RD, net, CLR + 0.05):     # +0.05: the 0.05 mm raster rounds pad edges
            continue
        if NO_STITCH.intersects(Point(vx, vy).buffer(VIA_R)):
            continue
        if not R.seg_free(layer, px, py, vx, vy, w, net, CLR - 0.01):   # fine-pitch pins sit exactly 0.2 apart
            continue
        R.add_track(layer, [(px, py), (vx, vy)], w, net)
        R.add_via(vx, vy, VIA_R, VIA_RD, net)
        return (vx, vy)
    # Fallback: no own via fits (the ring must clear every pad by 0.1 mm, and round U7 / the BGA the pads sit too
    # close for that). Share the nearest same-net via within 1.5 mm through a straight track instead. Two caps on
    # one via share its ~0.5 nH; that costs far less than a cap whose only way to the plane is a pour on L1.
    for d, vx, vy in sorted((math.hypot(vx - px, vy - py), vx, vy) for (vx, vy, vr, vrd, vn) in R.vias if vn == net):
        if d > 1.5:
            break
        if R.seg_free(layer, px, py, vx, vy, w, net, CLR - 0.01):
            R.add_track(layer, [(px, py), (vx, vy)], w, net)
            shared.append(f'{f.GetReference()}.{p.GetNumber()}')
            return (vx, vy)
    # Last resort, only inside FT_DECAP (exception E-PDN-5) or TOP_DROP (E-CLK-2): the 0.45 / 0.2 mm BGA-field via.
    area = next((a for a in (FT_DECAP, TOP_DROP) if a.buffer(0.6).contains(Point(px, py))), None)
    if area is not None:
        for _, d, vx, vy in sorted(cands):
            if not area.buffer(-0.25).contains(Point(vx, vy)):
                continue
            if not R.via_free(vx, vy, 0.225, 0.1, net, CLR + 0.05):
                continue
            if NO_STITCH.intersects(Point(vx, vy).buffer(0.225)):
                continue
            if not R.seg_free(layer, px, py, vx, vy, w, net, CLR - 0.01):
                continue
            R.add_track(layer, [(px, py), (vx, vy)], w, net)
            R.add_via(vx, vy, 0.225, 0.1, net)
            small.append(f'{f.GetReference()}.{p.GetNumber()}')
            return (vx, vy)
    return None


shared, small = [], []
# Rule area FT_DECAP round U7 and its decoupling caps (exception E-PDN-5, see ecp5-cam.kicad_dru)
FT_DECAP = box(36.9, 43.4, 55.2, 57.6)
for z in list(b.Zones()):
    if z.GetIsRuleArea() and z.GetZoneName() == 'FT_DECAP':
        b.Delete(z)
_z = pcbnew.ZONE(b); _z.SetIsRuleArea(True); _z.SetZoneName('FT_DECAP')
_z.SetLayerSet(pcbnew.LSET.AllCuMask())
_z.SetDoNotAllowCopperPour(False); _z.SetDoNotAllowVias(False); _z.SetDoNotAllowTracks(False)
_z.SetDoNotAllowPads(False); _z.SetDoNotAllowFootprints(False)
_ol = _z.Outline(); _ol.NewOutline()
for (x, y) in list(FT_DECAP.exterior.coords)[:-1]:
    _ol.Append(mm(OX + x), mm(OY + y))
b.Add(_z)
reserves.add_rule_area(b, 'TOP_DROP', reserves.TOP_DROP)        # exception E-CLK-2 (C56.1's +1V1 drop, C59's +2V5A)
TOP_DROP = box(*reserves.TOP_DROP)


# Order matters: the power corridors (2b) are claimed before any stitching via, because every via punches a ~1 mm
# hole in L4 and the +5V corridor has two 1-1.5 mm wide passages to get through (east of U7, and past the J2 / JP1
# pin columns). The corridors are kept off the via spots the U7 decoupling caps need (corridors.EXTRA_AVOID).
done, failed = 0, []


def stitch_all(pred):
    global done
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetCode() not in NET.values() or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            forced = (f.GetReference(), p.GetNumber()) in (('C3', '1'), ('C6', '1'))   # buck Cout: own via even though L1 feeds it
            if f.GetReference() == 'U5' or (has_copper(p) and not forced) or not pred(Point(*xy(p))):
                continue
            if stitch(f, p):
                done += 1
            else:
                failed.append(f'{f.GetReference()}.{p.GetNumber()} {p.GetNetname()}')


# ------------------------------------------------------------ 2b. power corridors + VBUS_F's L1 hop (between the two via passes)
import os                                       # noqa: E402
from route import NetRouter                     # noqa: E402
import corridors                                # noqa: E402
NR = NetRouter(R, b)
CORR = corridors.claim(R, NR, b, os.path.join(os.path.dirname(os.path.abspath(dst)), 'power_corridors.json'))
# VBUS_F: own via at the west end of its corridor, then a 0.8 mm track on L1 to D1.2 (L4 there is the +5V pour)
vb = b.GetNetcodeFromNetname('VBUS_F')
hop = next((x / 10, y / 10) for x in range(384, 480, 2) for y in (591, 589, 587, 585)   # westmost free spot: shortest L1 hop
           if CORR['VBUS_F'].buffer(-0.3).contains(Point(x / 10, y / 10)) and R.via_free(x / 10, y / 10, VIA_R, VIA_RD, vb, CLR + 0.05))
R.add_via(*hop, VIA_R, VIA_RD, vb)
d1 = [p for p in fp('D1').Pads() if p.GetNumber() == '2'][0]
out = NR.route('VBUS_F', 0.8, wmin=0.4, clr=0.2, via_cost=50, layer_cost={L1: 1.0, L4: 50.0},
               pads=[hop, xy(d1)])
print(f'VBUS_F hop: via {hop}, L1 track {sum(LineString(t[1]).length for t in out):.1f} mm, widths {sorted({t[2] for t in out})}')

stitch_all(lambda q: True)
print(f'stitching vias: {done} placed ({len(shared)} sharing a neighbour via: {shared}; {len(small)} 0.45 mm in FT_DECAP / TOP_DROP: {small}), {len(failed)} failed: {failed}')

# ------------------------------------------------------------ 3. planes
# Why +1V1 is a comb and not a rectangle: the ECP5 caBGA256 interleaves VCC (1V1) balls with VCCIO (3V3)
# balls in the centre, and the perimeter decoupling caps alternate 1V1 / 3V3 as well. Each 3V3 via that
# ends up enclosed by 1V1 copper is cut off from its plane. So the 1V1 region is a trunk that touches every
# 1V1 via, and every 3V3 via keeps a corridor out to the 3V3 sea. Inside the field a corridor between two
# vias 0.8 mm apart is 0.15 mm wide (0.8 - 0.45 via - 2 x 0.10 clearance), which is normal for a BGA plane.
RAILS_1V1 = [
    # core (rows G..L, columns 6..11); x/y are board mm, U5 centre (40, 28)
    box(39.5, 23.2, 40.5, 31.0),              # spine down column 8.5: the only via-free column
    box(36.4, 26.0, 41.2, 27.0), box(36.4, 26.0, 37.2, 27.6),   # G6 G7 C142 C141 G9 (through the 0.15 necks either side of the GND via at 39.2/26.4)
    box(40.0, 27.6, 45.2, 28.4),              # C140 -> C145 channel between H11 and J11
    box(42.9, 26.1, 44.4, 28.4),              # C144 joins C145
    box(38.8, 30.0, 42.0, 30.8),              # L8 L9 L10
    # bottom trunk (below row L) and fingers down to the perimeter 1V1 caps
    box(38.7, 30.8, 39.7, 33.0),              # spine -> trunk down column 8 (column 8.5 is full of signal vias below row L)
    box(30.6, 32.9, 50.2, 34.2),
    box(37.2, 33.0, 38.0, 34.2),              # C143
    box(33.5, 34.2, 35.2, 39.3),              # C50 (1.7 wide: a GND via sits on its axis, copper passes beside it)
    box(30.55, 34.2, 31.95, 39.0),            # C55 (same)
    box(45.4, 34.2, 46.2, 37.5),              # C51
    box(49.2, 34.2, 50.2, 36.4),              # C53
    # strip from the C55 finger down to the 1V1 buck (U2 / L2 / C6 / R6 / TP3)
    LineString([(31.0, 38.6), (27.6, 41.8), (22.4, 44.0), (21.4, 45.2)]).buffer(0.9, cap_style=2, join_style=2),
    box(14.6, 44.7, 22.2, 54.2), box(12.7, 43.4, 15.0, 45.1),   # U2 output + feedback (C7 feed-forward via)
    # top-right lobe: spine top -> C52 / C54 / C56 (new)
    box(39.5, 22.7, 49.6, 23.7), box(47.9, 19.4, 49.9, 23.7),
    LineString([(48.6, 19.8), (46.5, 17.5), (44.6, 17.1)]).buffer(0.8, cap_style=2),   # to C56.1's via (web rule: 0.4 mm further out)
    # east peninsula along the C145 channel to the bulk caps C58 / C57 (new)
    box(44.8, 27.4, 62.2, 28.6), box(57.5, 28.6, 58.7, 30.0), box(60.5, 28.6, 62.2, 29.4),   # last: C57.1's via
]


def check_planes(poly1v1):
    """Every +3V3 via must lie outside the +1V1 region AND in the part of the board connected to the rest of
    +3V3; every +1V1 via must lie inside. Returns problems as text."""
    probs = []
    outline = box(0.5, 0.5, W - 0.5, H - 0.5)
    sea = outline.difference(poly1v1.buffer(CLR))
    parts = list(sea.geoms) if sea.geom_type == 'MultiPolygon' else [sea]
    main = max(parts, key=lambda g: g.area)
    for t in b.GetTracks():
        if t.GetClass() != 'PCB_VIA':
            continue
        x, y = xy(t); pt = Point(x, y); n = t.GetNetname()
        if n == '+3V3' and not main.contains(pt):
            probs.append(f'+3V3 via ({x:.2f},{y:.2f}) is cut off from the +3V3 plane')
        if n == '+1V1' and not poly1v1.contains(pt):
            probs.append(f'+1V1 via ({x:.2f},{y:.2f}) is outside the +1V1 region')
    return probs


r3 = []
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA' and t.GetNetname() == '+3V3':
        x, y = xy(t); inside = 29.4 < x < 50.6 and 18.4 < y < 38.6
        r3.append(Point(x, y).buffer((0.225 + 0.1 + 0.05) if inside else (VIA_R + CLR + 0.05)))
poly = unary_union(RAILS_1V1).difference(unary_union(r3))
for msg in check_planes(poly):
    print('PLANE:', msg)


def add_zone(layer, net, geom, prio, name):
    """One ZONE per net and layer, with one outline per separate piece (two zones of one net that touch are
    a DRC error, zones_intersect)."""
    polys = list(geom.geoms) if geom.geom_type == 'MultiPolygon' else [geom]
    z = pcbnew.ZONE(b)
    z.SetLayer(layer); z.SetNetCode(b.GetNetcodeFromNetname(net)); z.SetZoneName(name)
    z.SetAssignedPriority(prio)
    z.SetMinThickness(mm(0.12))               # keeps the 0.15 mm webs between BGA vias
    z.SetLocalClearance(0)                    # no zone override: the net-class + .kicad_dru clearances apply (the 0.5 default would beat them)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.4))
    ol = z.Outline()
    for g in polys:
        if g.interiors:
            print(f'PLANE: {name} has holes (enclosed other-net copper) at', [tuple(round(c, 2) for c in h.centroid.coords[0]) for h in g.interiors])
        ol.NewOutline()
        for (x, y) in list(g.exterior.coords)[:-1]:
            ol.Append(mm(OX + x), mm(OY + y))
    b.Add(z)


edge = box(0.5, 0.5, W - 0.5, H - 0.5)        # 0.5 mm copper-to-edge house rule
add_zone(pcbnew.In1_Cu, 'GND', edge, 0, 'L2_GND')
# 6 layers (2026-12-22): the rails moved from In2 to In3 (L4.PWR); In2 is the L3 signal layer now, and In4 (L5) is a
# second GND plane, 0.1 mm under L4 (scripts/board_setup.py migrates an existing board the same way).
add_zone(pcbnew.In3_Cu, '+3V3', edge, 0, 'L4_3V3')
add_zone(pcbnew.In3_Cu, '+1V1', poly.simplify(0.01), 1, 'L4_1V1')
add_zone(pcbnew.In4_Cu, 'GND', edge, 0, 'L5_GND')

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(dst)
print('saved', dst)
