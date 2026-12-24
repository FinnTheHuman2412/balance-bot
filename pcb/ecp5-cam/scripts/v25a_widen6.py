"""+2V5A (VCCAUX after FB1): widen every track outside BGA_FIELD to >= 0.3 mm (pre-export review, 2026-12-24).

A segment that crosses the field edge is split there: the part inside keeps 0.10 mm (the 0.8 mm ball pitch leaves
0.40 mm between balls, see CLAUDE.md), the part outside gets 0.30 mm. Every change is checked by DRC afterwards.
usage: python scripts/v25a_widen6.py src.kicad_pcb dst.kicad_pcb
"""
import sys
import pcbnew
from shapely.geometry import LineString, box

FIELD = box(29.4, 18.4, 50.6, 38.6)
mm = pcbnew.FromMM
T = lambda v: pcbnew.ToMM(v) - 100
P = lambda x, y: pcbnew.VECTOR2I(mm(x + 100), mm(y + 100))
b = pcbnew.LoadBoard(sys.argv[1])
W = 0.3
for t in list(b.GetTracks()):
    if t.GetNetname() != '+2V5A' or t.Type() == pcbnew.PCB_VIA_T or t.GetWidth() >= mm(W) - 1:
        continue
    a, c = (T(t.GetStartX()), T(t.GetStartY())), (T(t.GetEndX()), T(t.GetEndY()))
    s = LineString([a, c])
    if not s.intersects(FIELD):
        print('  widen', t.GetLayerName(), a, c, round(pcbnew.ToMM(t.GetWidth()), 2), '->', W)
        t.SetWidth(mm(W))
        continue
    out = s.difference(FIELD)
    if out.is_empty or out.length < 0.05:
        continue
    k = s.intersection(FIELD.exterior)                     # the crossing point
    if k.geom_type != 'Point':
        continue
    m = (round(k.x, 3), round(k.y, 3))
    inside_end = a if FIELD.contains(LineString([a, m]).interpolate(0.5, normalized=True)) else c
    outside_end = c if inside_end == a else a
    t.SetStart(P(*inside_end)); t.SetEnd(P(*m))           # inside part stays 0.10
    n = pcbnew.PCB_TRACK(b); n.SetLayer(t.GetLayer()); n.SetNet(t.GetNet())
    n.SetStart(P(*m)); n.SetEnd(P(*outside_end)); n.SetWidth(mm(W)); b.Add(n)
    print('  split at field edge', t.GetLayerName(), m, 'outside part', round(LineString([m, outside_end]).length, 2), 'mm ->', W)
b.Save(sys.argv[2])
