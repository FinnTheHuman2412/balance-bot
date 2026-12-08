"""Check the USB 2.0 HS pair on the routed board: reference plane under it, lengths, widths.

usage: pvenv/bin/python scripts/usb_check.py board.kicad_pcb      (after a zone refill)

1. Reference: the return current of an L1 trace flows in L2 directly beneath it, spread over about +-3h
   (h = 0.21 mm prepreg), so the L2 GND fill must cover each USB track buffered by 0.6 mm. Any hole there (an
   antipad of a non-GND via, a split, a fill neck) is reported with its area.
2. Lengths: the through path J1 (A7 / B6) -> U9 -> U7 (pins 7 / 8), measured on the copper as the shortest
   track path between those pads (the A-row join stubs are not on it). Target: |D+ - D-| <= 0.1 mm.
3. Widths: every L1 USB track is 0.30 mm, except the 0.20 mm neck into U7's pins and the A/B-row join tracks.
"""
import heapq
import sys
from collections import defaultdict

import pcbnew
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

OX, OY = 100.0, 100.0
b = pcbnew.LoadBoard(sys.argv[1])
def mm(p): return (round(p.x / 1e6 - OX, 4), round(p.y / 1e6 - OY, 4))

def zone_fill(layer, netname):
    polys = []
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != netname or not z.IsOnLayer(layer):
            continue
        ps = z.GetFilledPolysList(layer)
        for i in range(ps.OutlineCount()):
            ol = ps.Outline(i)
            shell = [mm(ol.CPoint(k)) for k in range(ol.PointCount())]
            holes = []
            for h in range(ps.HoleCount(i)):
                hl = ps.Hole(i, h); holes.append([mm(hl.CPoint(k)) for k in range(hl.PointCount())])
            if len(shell) >= 3:
                polys.append(Polygon(shell, holes))
    return unary_union(polys)

l2 = zone_fill(pcbnew.In1_Cu, 'GND')
bad = 0
for net in ('USB_DP', 'USB_DN'):
    for t in b.GetTracks():
        if t.GetNetname() != net or t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() != pcbnew.F_Cu:
            continue
        a, c = mm(t.GetStart()), mm(t.GetEnd())
        if a == c:
            continue
        under = LineString([a, c]).buffer(t.GetWidth() / 2e6).difference(l2)
        foot = LineString([a, c]).buffer(t.GetWidth() / 2e6 + 0.6)
        miss = foot.difference(l2)
        if under.area > 1e-4:
            bad += 1
            print(f'  {net}: L2 GND missing UNDER the track {a}->{c}: {under.area:.3f} mm2 at ({under.centroid.x:.2f}, {under.centroid.y:.2f})')
        elif miss.area > 0.01:
            print(f'  {net}: antipad in the return spread beside {a}->{c}: {miss.area:.3f} mm2 at ({miss.centroid.x:.2f}, {miss.centroid.y:.2f})')
print(f'reference: {"L2 GND solid directly under every USB track" if not bad else f"{bad} track(s) with L2 missing under the copper"}')

# lengths along the copper: graph of track ends (L1 + L4 + vias), Dijkstra between pads
def path_len(net, pa, pb):
    g = defaultdict(list)
    segs = [(mm(t.GetStart()), mm(t.GetEnd()), t.GetLayer()) for t in b.GetTracks()
            if t.GetNetname() == net and t.Type() != pcbnew.PCB_VIA_T]
    ends = {(p, l) for a, c, l in segs for p in (a, c)}
    for a, c, l in segs:                            # split a segment where another track ends on it (T-junction)
        line = LineString([a, c])
        cuts = sorted({a, c} | {p for p, pl in ends if pl == l and line.distance(LineString([p, p]).buffer(1e-9)) < 0.005},
                      key=lambda p: (p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2)
        for u, v in zip(cuts, cuts[1:]):
            d = ((u[0] - v[0]) ** 2 + (u[1] - v[1]) ** 2) ** 0.5
            g[(u, l)].append(((v, l), d)); g[(v, l)].append(((u, l), d))
    for t in b.GetTracks():                         # a via joins its position on L1 and L4 at zero length
        if t.GetNetname() == net and t.Type() == pcbnew.PCB_VIA_T:
            q = mm(t.GetPosition())
            g[(q, pcbnew.F_Cu)].append(((q, pcbnew.B_Cu), 0.0)); g[(q, pcbnew.B_Cu)].append(((q, pcbnew.F_Cu), 0.0))
    def pad(ref, num):
        for p in b.FindFootprintByReference(ref).Pads():
            if p.GetNumber() == num:
                return mm(p.GetPosition())
    s, e = (pad(*pa), pcbnew.F_Cu), (pad(*pb), pcbnew.F_Cu)
    # flow-through pads: a track ending inside U9's pad connects to the other track end in the same pad
    for f in (b.FindFootprintByReference('U9'),):
        for p in f.Pads():
            if p.GetNetname() != net:
                continue
            bb = p.GetBoundingBox(); ends = [n for n in g if n[1] == pcbnew.F_Cu and
                                             bb.GetLeft() / 1e6 - OX - 0.01 <= n[0][0] <= bb.GetRight() / 1e6 - OX + 0.01 and
                                             bb.GetTop() / 1e6 - OY - 0.01 <= n[0][1] <= bb.GetBottom() / 1e6 - OY + 0.01]
            for i in ends:
                for j in ends:
                    if i != j:
                        g[i].append((j, ((i[0][0] - j[0][0]) ** 2 + (i[0][1] - j[0][1]) ** 2) ** 0.5))
    dist = {s: 0.0}; pq = [(0.0, s)]
    while pq:
        d, n = heapq.heappop(pq)
        if n == e:
            return d
        if d > dist.get(n, 1e9):
            continue
        for m, w in g[n]:
            if d + w < dist.get(m, 1e9):
                dist[m] = d + w; heapq.heappush(pq, (d + w, m))
    return None

dp = path_len('USB_DP', ('J1', 'B6'), ('U7', '8'))
dn = path_len('USB_DN', ('J1', 'A7'), ('U7', '7'))
dpa = path_len('USB_DP', ('J1', 'A6'), ('U7', '8'))
dnb = path_len('USB_DN', ('J1', 'B7'), ('U7', '7'))
print(f'through path (A7 / B6): D+ {dp:.3f} mm, D- {dn:.3f} mm, skew {abs(dp - dn):.3f} mm '
      f'{"OK" if abs(dp - dn) <= 0.1 else "> 0.1 mm"}')
print(f'other plug orientation (A6 / B7): D+ {dpa:.3f} mm, D- {dnb:.3f} mm, skew {abs(dpa - dnb):.3f} mm '
      f'(~{abs(dpa - dnb) * 5.7:.0f} ps at 5.7 ps/mm, eps_eff 2.9)')
ws = defaultdict(set)
for t in b.GetTracks():
    if t.GetNetname() in ('USB_DP', 'USB_DN') and t.Type() != pcbnew.PCB_VIA_T:
        ws[(t.GetNetname(), t.GetLayerName())].add(round(t.GetWidth() / 1e6, 3))
print('widths:', dict(ws))
