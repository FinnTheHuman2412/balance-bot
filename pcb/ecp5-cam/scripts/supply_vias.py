#!/usr/bin/env python3
"""Give each listed part's supply pads (GND / +3V3 / +2V8 / +1V1 / +2V5) their own via into the planes, if the pad has
no copper yet: the nearest spot (0.05 mm grid, within RMAX of the pad centre) where a house 0.6 / 0.3 via keeps 0.2 mm
copper clearance on every layer, 0.5 mm hole to hole, and stays off every pad (no via-in-pad). A straight track of the
pad's width-limited size joins via and pad (pcb/CLAUDE.md decoupling: the via sits right at the cap's pad).
usage: <pvenv python> scripts/supply_vias.py board.kicad_pcb REF1,REF2,...  [env KEEPOUT=x0,y0,x1,y1;... no-via boxes]
"""
import math
import os
import sys

import numpy as np
import pcbnew
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

PCB, REFS = sys.argv[1], sys.argv[2].split(',')
b = pcbnew.LoadBoard(PCB)
mm, T = pcbnew.FromMM, lambda v: pcbnew.ToMM(v) - 100
P = lambda x, y: pcbnew.VECTOR2I(mm(100 + x), mm(100 + y))
SUP = {'GND', '+3V3', '+2V8', '+1V1', '+2V5'}
VD, VH, CLR, H2H, RMAX = 0.6, 0.3, 0.2, 0.5, 1.6
LAYERS = [pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]          # signal layers (planes are zones: they clear themselves)
KEEP = [tuple(map(float, k.split(','))) for k in os.environ.get('KEEPOUT', '').split(';') if k]


def obstacles():
    """per-layer {netcode: shapely geometry} of tracks / vias / pads, and the hole centres."""
    geo = {L: [] for L in LAYERS}
    holes = []
    for t in b.GetTracks():
        n = t.GetNetCode()
        if t.Type() == pcbnew.PCB_VIA_T:
            c = Point(T(t.GetX()), T(t.GetY())).buffer(t.GetWidth(pcbnew.F_Cu) / 2e6)
            for L in LAYERS:
                geo[L].append((n, c))
            holes.append((T(t.GetX()), T(t.GetY()), t.GetDrillValue() / 2e6))
        else:
            if t.GetLayer() in geo:
                g = LineString([(T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))])
                geo[t.GetLayer()].append((n, g.buffer(t.GetWidth() / 2e6)))
    for f in b.GetFootprints():
        for p in f.Pads():
            bb = p.GetBoundingBox()
            g = box(T(bb.GetX()), T(bb.GetY()), T(bb.GetRight()), T(bb.GetBottom()))
            for L in LAYERS:
                if p.IsOnLayer(L):
                    geo[L].append((p.GetNetCode(), g))
            if p.GetDrillSize().x > 0:
                holes.append((T(p.GetX()), T(p.GetY()), p.GetDrillSize().x / 2e6))
    return geo, holes


def connected(pad):
    for t in b.GetTracks():
        if t.GetNetCode() != pad.GetNetCode():
            continue
        pts = [t.GetPosition()] if t.Type() == pcbnew.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
        if any(pad.HitTest(q) for q in pts):
            return True
    return False


added = 0
for ref in REFS:
    f = b.FindFootprintByReference(ref)
    for pad in f.Pads():
        if pad.GetNetname() not in SUP or connected(pad):
            continue
        geo, holes = obstacles()
        net = pad.GetNetCode()
        others = {L: unary_union([g for n, g in geo[L] if n != net]) for L in LAYERS}
        allpads = unary_union([g for L in LAYERS for n, g in geo[L] if False]) if False else None
        padboxes = []
        for ff in b.GetFootprints():
            for p in ff.Pads():
                bb = p.GetBoundingBox()
                padboxes.append(box(T(bb.GetX()), T(bb.GetY()), T(bb.GetRight()), T(bb.GetBottom())))
        padu = unary_union(padboxes)
        px, py = T(pad.GetX()), T(pad.GetY())
        best = None
        for r in np.arange(0.5, RMAX + 1e-9, 0.05):
            for k in range(int(2 * math.pi * r / 0.05)):
                a = 2 * math.pi * k / int(2 * math.pi * r / 0.05)
                x, y = round((px + r * math.cos(a)) / 0.05) * 0.05, round((py + r * math.sin(a)) / 0.05) * 0.05
                if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in KEEP):
                    continue
                c = Point(x, y).buffer(VD / 2)
                if c.distance(padu) < 0.1 + 1e-6:              # no via-in-pad / ring on a pad
                    continue
                if any(c.distance(others[L]) < CLR + 1e-6 for L in LAYERS):
                    continue
                if any(math.hypot(x - hx, y - hy) - VH / 2 - hr < H2H for hx, hy, hr in holes):
                    continue
                # the joining track must clear other nets on F.Cu too
                w = 0.3
                tr = LineString([(px, py), (x, y)]).buffer(w / 2)
                if tr.distance(others[pcbnew.F_Cu]) < CLR + 1e-6:
                    continue
                best = (x, y, w); break
            if best:
                break
        if not best:
            print(f'{ref}.{pad.GetNumber()} {pad.GetNetname()}: NO via spot within {RMAX} mm'); continue
        x, y, w = best
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(VD)); v.SetDrill(mm(VH)); v.SetNetCode(net)
        b.Add(v)
        t = pcbnew.PCB_TRACK(b); t.SetStart(pad.GetPosition()); t.SetEnd(P(x, y)); t.SetWidth(mm(w))
        t.SetLayer(pcbnew.F_Cu); t.SetNetCode(net); b.Add(t)
        added += 1
        print(f'{ref}.{pad.GetNumber()} {pad.GetNetname()}: via ({x:.2f}, {y:.2f})')
b.Save(PCB)
print(f'added {added} supply vias')
