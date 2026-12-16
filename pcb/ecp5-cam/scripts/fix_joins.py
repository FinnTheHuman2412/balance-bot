"""Close track ends that stop at (or short of) their own pad's copper without overlapping it.

usage: pvenv/bin/python scripts/fix_joins.py board.kicad_pcb NET[,NET...]     (in place)

Why (found 2026-12-16, before the SDRAM stage): rast.py painted every pad as its bounding box. On a round pad
(J3's header pins, the 1.5 mm test points TP10 / TP11) the router then finished a track in the box corner, up to
0.27 mm outside the copper circle. On Y1.3 a track ended tangent to the pad edge, with 0 mm of overlap. KiCad DRC
reports these as unconnected items, not as errors, so the clock stage's "0 errors" hid five open clock joins:
CAM_PCLK -> J3.7, CAM_XCLK -> J3.8, CAM_XCLK through TP10, CAM_PCLK_F through TP11, FT_OSCI -> Y1.3.
rast.py now paints true pad shapes and route.py aims 0.1 mm inside the target copper, so new routes can't do this.

For each named net: every track end on a pad's layer that is dangling (no other track / via of the net there) and
lies within 1.2 mm of a pad of the same net, but doesn't overlap that pad by at least 0.05 mm, gets a straight
segment of the same width to the pad centre. Within the pad's bounding box, so it stays where the router had
already cleared its own copper (the old raster counted the whole box as this net's). The new segment is locked
like the track it extends. DRC afterwards is the check.
"""
import math
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
names = sys.argv[2].split(',')
fixed = 0
for name in names:
    code = b.GetNetcodeFromNetname(name)
    pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == code]
    items = [t for t in b.GetTracks() if t.GetNetCode() == code]
    tracks = [t for t in items if t.Type() != pcbnew.PCB_VIA_T]
    vias = [t for t in items if t.Type() == pcbnew.PCB_VIA_T]
    for t in tracks:
        for end in (t.GetStart(), t.GetEnd()):
            others = sum(1 for u in tracks if u is not t and u.GetLayer() == t.GetLayer() and (u.GetStart() == end or u.GetEnd() == end))
            if others or any(v.GetPosition() == end for v in vias):
                continue
            r = t.GetWidth() // 2
            if any(p.IsOnLayer(t.GetLayer()) and p.GetEffectiveShape(t.GetLayer()).Collide(end, r - pcbnew.FromMM(0.05))
                   for p in pads):
                continue                          # already overlaps one of its pads: joined
            for p in pads:
                if not p.IsOnLayer(t.GetLayer()):
                    continue
                sh = p.GetEffectiveShape(t.GetLayer())
                if sh.Collide(end, r - pcbnew.FromMM(0.05)):
                    continue                      # overlaps by >= 0.05 mm: a real join
                c = p.GetPosition()
                d = math.hypot(c.x - end.x, c.y - end.y) / 1e6
                if not sh.Collide(end, pcbnew.FromMM(1.2)):
                    continue
                n = pcbnew.PCB_TRACK(b); n.SetStart(end); n.SetEnd(c); n.SetWidth(t.GetWidth())
                n.SetLayer(t.GetLayer()); n.SetNetCode(code); n.SetLocked(t.IsLocked()); b.Add(n)
                fixed += 1
                fp = p.GetParentFootprint().GetReference()
                print(f'{name}: end ({end.x/1e6-100:.3f},{end.y/1e6-100:.3f}) {t.GetLayerName()} -> {fp}.{p.GetNumber()} centre, {d:.2f} mm')
                break
print('joins added:', fixed)
b.Save(sys.argv[1])
