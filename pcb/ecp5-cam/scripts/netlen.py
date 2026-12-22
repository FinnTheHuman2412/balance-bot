"""Routed length of a net between two pads, along its copper (the signal's path, not the sum of all its copper).

usage: pvenv/bin/python scripts/netlen.py board.kicad_pcb NET REF.PAD REF.PAD     (or import: path_length())

Graph: track ends and via centres are nodes; tracks are edges of their length; a via joins its L1 and L4 nodes at
VIA_MM (the barrel from L1 to L4, ~1.5 mm on a 1.6 mm board: the signal really travels it); a pad joins every track
end whose disc overlaps its copper at 0 mm (pad-to-pad length is measured centre to track end). A track end that lands on the
middle of another track (a T) is joined to that track's nearer end plus the distance along it. Dijkstra from pad A to
pad B. Branches off the path (a pull-up, a test point, the DNP R56 stub) don't count: they are stubs, not path.
"""
import heapq
import math
import sys

import pcbnew

VIA_MM = 1.5
VIA_L3 = 0.21                                # L1 -> L3 on JLC06161H-3313E: 0.0994 + 0.1 mm dielectric + copper


def _k(v, L):
    return (round(v.x / 1000), round(v.y / 1000), L)     # 1 um key


def build(b, net):
    code = b.GetNetcodeFromNetname(net)
    adj = {}

    def edge(a, c, w):
        adj.setdefault(a, []).append((c, w)); adj.setdefault(c, []).append((a, w))
    tracks = [t for t in b.GetTracks() if t.GetNetCode() == code and t.Type() != pcbnew.PCB_VIA_T]
    vias = [t for t in b.GetTracks() if t.GetNetCode() == code and t.Type() == pcbnew.PCB_VIA_T]
    for t in tracks:
        L = t.GetLayer()
        edge(_k(t.GetStart(), L), _k(t.GetEnd(), L), t.GetLength() / 1e6)
    for v in vias:                           # 6 layers: L1 -> L3 is 0.21 mm of barrel, L3 -> L6 the rest
        edge(_k(v.GetPosition(), pcbnew.F_Cu), _k(v.GetPosition(), pcbnew.In2_Cu), VIA_L3)
        edge(_k(v.GetPosition(), pcbnew.In2_Cu), _k(v.GetPosition(), pcbnew.B_Cu), VIA_MM - VIA_L3)
    # a track end inside a via's ring (not at its centre) joins the via, as KiCad joins it
    for v in vias:
        c = v.GetPosition(); r = v.GetWidth(pcbnew.F_Cu) / 2
        for t in tracks:
            for e in (t.GetStart(), t.GetEnd()):
                d = math.hypot(e.x - c.x, e.y - c.y)
                if 0 < d <= r:
                    edge(_k(e, t.GetLayer()), _k(c, t.GetLayer()), d / 1e6)
    # T-junctions: an end lying on another track of the same layer (within half its width, + 1 um)
    for t in tracks:
        for e in (t.GetStart(), t.GetEnd()):
            for u in tracks:
                if u is t or u.GetLayer() != t.GetLayer():
                    continue
                a, c = u.GetStart(), u.GetEnd()
                if e == a or e == c:
                    continue
                dx, dy = c.x - a.x, c.y - a.y; L2 = dx * dx + dy * dy
                if L2 == 0:
                    continue
                s = max(0.0, min(1.0, ((e.x - a.x) * dx + (e.y - a.y) * dy) / L2))
                px, py = a.x + s * dx, a.y + s * dy
                if math.hypot(e.x - px, e.y - py) <= u.GetWidth() / 2 + 1000:
                    ln = math.sqrt(L2) / 1e6
                    edge(_k(e, t.GetLayer()), _k(a, u.GetLayer()), s * ln)
                    edge(_k(e, t.GetLayer()), _k(c, u.GetLayer()), (1 - s) * ln)
    pads = {}
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetCode() != code:
                continue
            node = ('pad', f.GetReference(), p.GetNumber())
            pads[f'{f.GetReference()}.{p.GetNumber()}'] = node
            for L in (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
                if not p.IsOnLayer(L):
                    continue
                sh = p.GetEffectiveShape(L)
                for t in tracks:
                    if t.GetLayer() != L:
                        continue
                    for e in (t.GetStart(), t.GetEnd()):
                        if sh.Collide(e, t.GetWidth() // 2 - 1000):   # the end's disc overlaps the pad (as KiCad joins it)
                            edge(node, _k(e, L), 0.0)
                for v in vias:
                    if sh.Collide(v.GetPosition(), 0):
                        edge(node, _k(v.GetPosition(), L), 0.0)
    return adj, pads


def path_length(b, net, a, z):
    adj, pads = build(b, net)
    s, t = pads[a], pads[z]
    dist = {s: 0.0}; pq = [(0.0, 0, s)]; n = 1
    while pq:
        d, _, u = heapq.heappop(pq)
        if u == t:
            return d
        if d > dist.get(u, 1e18):
            continue
        for v, w in adj.get(u, []):
            nd = d + w
            if nd < dist.get(v, 1e18):
                dist[v] = nd; n += 1; heapq.heappush(pq, (nd, n, v))
    return None


if __name__ == '__main__':
    b = pcbnew.LoadBoard(sys.argv[1])
    print(path_length(b, sys.argv[2], sys.argv[3], sys.argv[4]))
