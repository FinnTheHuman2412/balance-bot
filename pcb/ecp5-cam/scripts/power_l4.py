#!/usr/bin/env python3
"""6-layer step 3: move power trunks off L6 (B.Cu) into L4 (In3, L4.PWR) islands. requirements.md §7 "6-layer migration".

Why: on 4 layers these rails had to run as 0.5 mm tracks on the bottom signal layer. There they walled the BGA off
from U7 (+2V5 under the field's south edge) and crossed the camera's north corridor (+2V8, +3V3_CAM). On 6 layers L4
is a power layer that nothing references for its return (L3 is 0.1 mm from L2 GND and 1.12 mm from L4), so a power
island there costs no signal its return path. Unlike a track, a zone also flows round the antipad of any via that
comes later, so the escape vias of later stages aren't blocked by it.

For each net in MOVE:
  - its B.Cu tracks (as selected) are deleted; the locked vias at their ends stay and now meet the island on L4;
  - the island is the union of those tracks buffered by HALF_W (a strip 2 mm wide), minus the +1V1 region (+ 0.3 mm)
    so that it never overrides the core-supply comb, at priority 2 over the +3V3 plane (priority 0).
Every via the deleted tracks touched must lie inside the island; the script checks it. Run refill.py afterwards and
check that no Power net appears in DRC's unconnected list.

usage: <python with pcbnew + shapely, e.g. the pvenv> scripts/power_l4.py ecp5-cam.kicad_pcb
"""
import sys

import pcbnew
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

OX = OY = 100.0
HALF_W = 1.0                     # strip 2.0 mm wide: a 1.0 mm antipad (0.6 via + 2 x 0.2) still leaves 0.5 mm each side
T = pcbnew.ToMM


def mm(v): return pcbnew.FromMM(v)


# Island shape per net: a polyline of (x, y, half-width) points, instead of the old track's path. +2V5, tried and why:
#  1. Buffering the old track: it hugged the field's south edge and turned NE along the SE corner, which sealed a +3V3
#     pocket between the strip and the +1V1 comb (one +3V3 open) and wrapped round J2.1 (starved thermal).
#  2. A path of its own from the regulator via (28.1, 43.6): it still crossed the mouth of the +3V3 tongue between the
#     comb arms at x 31-34, and the middle arm's tip leaves no room (~0.15 mm) between itself and any strip.
#  3. (this) SPLIT the trunk at (39.2, 41.8), east of the comb arms: L6 keeps the short west run (regulator corner ->
#     x 39.2, beside J2 / U13 where nothing else wants L6), a new 0.6 / 0.3 via drops it to L4, and the island runs
#     E along y 40.4 (1.0 mm wide; +2V5 carries ~50 mA), 1.8 mm clear of the field so +3V3 keeps a band along its
#     south edge, then N at x 52.5, 1.9 mm east of the field, to the FB1 via (54.3, 33.2). The band joins the open
#     +3V3 plane north of there.
SPLIT = {'+2V5': (39.2, 41.8)}
PATHS = {
    '+2V5': [(39.2, 41.8, 0.9), (40.2, 40.4, 0.9), (52.5, 40.4, 0.9), (52.5, 34.6, 0.9), (54.3, 33.2, 0.9)],   # widened at the FIFO stage (widen_l4.py)
}
FIELD = (29.4, 18.4, 50.6, 38.6)   # BGA_FIELD; islands stay 0.3 mm outside it so filler and DRC resolve the same clearance

# net -> which of its B.Cu tracks to move (board-relative mm)
MOVE = {
    '+2V5': lambda a, b: min(a[0], b[0]) >= 39.2 - 1e-6,   # the trunk east of the split (see SPLIT)
}
# Tried and NOT moved (2026-12-22): +2V8 and +3V3_CAM. Their islands in the north (x 26-58, y 6-25) enclosed +3V3 vias
# between them and cut those off the +3V3 plane (4 Power opens), and the two same-priority islands split +3V3_CAM.
# They stay as tracks on L6: the camera bus escapes north on L1 (and L3), so on L6 they cost only via sites.
# +2V5A stays too: its trunk joins 0.1 mm stubs inside the BGA field, where L4 is the +1V1 comb.

path = sys.argv[1]
brd = pcbnew.LoadBoard(path)


def rel(p): return (T(p.x) - OX, T(p.y) - OY)


def zone_poly(z):
    from shapely.geometry import Polygon
    ol = z.Outline()
    polys = []
    for k in range(ol.OutlineCount()):
        o = ol.Outline(k)
        polys.append(Polygon([rel(o.CPoint(i)) for i in range(o.PointCount())]))
    return unary_union(polys)


v11 = unary_union([zone_poly(z) for z in brd.Zones()
                   if not z.GetIsRuleArea() and z.GetLayer() == pcbnew.In3_Cu and z.GetNetname() == '+1V1'])
existing = {z.GetZoneName() for z in brd.Zones()}
ALL = [t for t in brd.GetTracks()]               # one snapshot: removing items invalidates later GetTracks() proxies
to_remove = []
for net, sel in MOVE.items():
    name = 'L4_' + net.strip('+')
    if name in existing:
        print(net, 'already moved'); continue
    if net in SPLIT:
        sx, sy = SPLIT[net]
        for t in ALL:
            if t.GetNetname() != net or t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() != pcbnew.B_Cu:
                continue
            a, b = rel(t.GetStart()), rel(t.GetEnd())
            if min(a[0], b[0]) < sx - 1e-6 < max(a[0], b[0]) - 2e-6 and abs(a[1] - sy) < 1e-3 and abs(b[1] - sy) < 1e-3:
                w = t if a[0] < b[0] else None
                (t.SetEnd if a[0] < b[0] else t.SetStart)(pcbnew.VECTOR2I(mm(OX + sx), mm(OY + sy)))
                print(f'{net}: trunk segment {a}->{b} cut at x {sx}')
        v = pcbnew.PCB_VIA(brd)
        v.SetPosition(pcbnew.VECTOR2I(mm(OX + sx), mm(OY + sy))); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
        v.SetNetCode(brd.GetNetcodeFromNetname(net)); v.SetLocked(True)
        brd.Add(v); ALL.append(v)
    tr = [t for t in ALL if t.GetNetname() == net and t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == pcbnew.B_Cu
          and sel(rel(t.GetStart()), rel(t.GetEnd()))]
    if not tr:
        print(net, 'no B.Cu tracks'); continue
    lines = [LineString([rel(t.GetStart()), rel(t.GetEnd())]) if t.GetStart() != t.GetEnd() else Point(rel(t.GetStart()))
             for t in tr]
    if net in PATHS:
        pts = PATHS[net]
        shape = unary_union([LineString([(a[0], a[1]), (b[0], b[1])]).buffer(min(a[2], b[2]), quad_segs=4) for a, b in zip(pts, pts[1:])] +
                            [Point(x, y).buffer(h, quad_segs=8) for x, y, h in pts])
    else:
        shape = unary_union([g.buffer(HALF_W, quad_segs=4) for g in lines])
    poly = shape.difference(v11.buffer(0.3)).difference(box(*FIELD).buffer(0.3, join_style=2)).simplify(0.02)
    ends = {rel(p) for t in tr for p in (t.GetStart(), t.GetEnd())}
    vias = [v for v in ALL if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == net and rel(v.GetPosition()) in
            {e for e in ends}]
    # every via that the tracks touch must sit in the island with room for its thermal spokes
    for v in vias:
        if not poly.contains(Point(rel(v.GetPosition())).buffer(0.6)):
            sys.exit(f'{net}: via at {rel(v.GetPosition())} not inside the island, stop')
    z = pcbnew.ZONE(brd)
    z.SetLayer(pcbnew.In3_Cu); z.SetNetCode(brd.GetNetcodeFromNetname(net)); z.SetZoneName(name)
    z.SetAssignedPriority(2)
    z.SetMinThickness(mm(0.25)); z.SetLocalClearance(0)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.4))
    ol = z.Outline()
    for g in (poly.geoms if poly.geom_type == 'MultiPolygon' else [poly]):
        ol.NewOutline()
        for (x, y) in list(g.exterior.coords)[:-1]:
            ol.Append(mm(OX + x), mm(OY + y))
    brd.Add(z)
    L = sum(t.GetLength() for t in tr) / 1e6
    to_remove += tr
    print(f'{net}: {len(tr)} B.Cu tracks ({L:.1f} mm) -> L4 island {name}, {poly.area:.1f} mm2, '
          f'{len(vias)} vias at its ends, parts {len(getattr(poly, "geoms", [poly]))}')
for t in to_remove:
    brd.Remove(t)
brd.Save(path)
