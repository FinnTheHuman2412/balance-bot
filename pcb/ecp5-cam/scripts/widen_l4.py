#!/usr/bin/env python3
"""Widen an existing L4 (In3) power island along a polyline, with the same subtractions as power_l4.py (+1V1 + 0.3 mm,
BGA field box + 0.3 mm). Used where routing puts through vias next to an island's neck: a plane flows round a via, but
a 1.0 mm antipad in a 1.0 mm neck splits the island (6-layer FIFO stage, requirements.md D-6L-6a).

usage: <pvenv python> scripts/widen_l4.py board.kicad_pcb ZONE_NAME "x,y,hw;x,y,hw;..."
"""
import sys
import pcbnew
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

FIELD = (29.4, 18.4, 50.6, 38.6)
T = pcbnew.ToMM; mm = pcbnew.FromMM; O = 100.0
path, zname, spec = sys.argv[1], sys.argv[2], sys.argv[3]
pts = [tuple(map(float, p.split(','))) for p in spec.split(';')]
b = pcbnew.LoadBoard(path)


def poly(z):
    ol = z.Outline()
    return unary_union([Polygon([(T(ol.Outline(k).CPoint(i).x) - O, T(ol.Outline(k).CPoint(i).y) - O)
                                 for i in range(ol.Outline(k).PointCount())]) for k in range(ol.OutlineCount())])


zs = [z for z in b.Zones() if z.GetZoneName() == zname]
assert len(zs) == 1, f'{zname}: {len(zs)} zones'
z = zs[0]
v11 = unary_union([poly(q) for q in b.Zones() if not q.GetIsRuleArea() and q.GetLayer() == pcbnew.In3_Cu
                   and q.GetNetname() == '+1V1'])
add = unary_union([LineString([a[:2], c[:2]]).buffer(min(a[2], c[2]), quad_segs=4) for a, c in zip(pts, pts[1:])] +
                  [Point(x, y).buffer(h, quad_segs=8) for x, y, h in pts])
new = unary_union([poly(z), add]).difference(v11.buffer(0.3)).difference(box(*FIELD).buffer(0.3, join_style=2)).simplify(0.02)
assert new.geom_type == 'Polygon', new.geom_type
before = poly(z).area
ol = z.Outline(); ol.RemoveAllContours(); ol.NewOutline()
for x, y in list(new.exterior.coords)[:-1]:
    ol.Append(mm(x + O), mm(y + O))
b.Save(path)
print(f'{zname}: area {before:.1f} -> {new.area:.1f} mm2')
