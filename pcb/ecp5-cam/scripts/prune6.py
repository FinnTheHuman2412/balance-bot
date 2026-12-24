"""Remove dangling copper of the given nets: track ends that touch nothing of their net (pad, via, other track) and
vias with no track, repeated until nothing changes. Used after a part move strands the old branch to its pads.

usage: python scripts/prune6.py src.kicad_pcb dst.kicad_pcb NET1,NET2,...
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
nets = set(sys.argv[3].split(','))
trash = []
TOL = pcbnew.FromMM(0.01)


def near(a, c):
    return abs(a.x - c.x) <= TOL and abs(a.y - c.y) <= TOL


while True:
    tr = [t for t in b.GetTracks() if t.GetNetname() in nets]
    pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() in nets]
    gone = []
    for t in tr:
        if t.Type() == pcbnew.PCB_VIA_T:
            if not any(o is not t and o.Type() != pcbnew.PCB_VIA_T and o.GetNetname() == t.GetNetname()
                       and o.HitTest(t.GetPosition(), TOL) for o in tr) \
                    and not any(p.GetNetname() == t.GetNetname() and p.HitTest(t.GetPosition()) for p in pads):
                gone.append(t)
            continue
        for e in (t.GetStart(), t.GetEnd()):
            # connected = the track's end (its width, not just its centre line) overlaps same-net copper on its layer:
            # a pad, a via ring, or any part of another track (T-junctions)
            acc = t.GetWidth() // 2
            hit = any(p.GetNetname() == t.GetNetname() and p.IsOnLayer(t.GetLayer()) and p.HitTest(e, acc) for p in pads)
            hit = hit or any(o is not t and o.GetNetname() == t.GetNetname() and (
                (o.Type() == pcbnew.PCB_VIA_T and o.HitTest(e, acc)) or
                (o.Type() != pcbnew.PCB_VIA_T and o.GetLayer() == t.GetLayer() and o.HitTest(e, acc)))
                for o in tr)
            if not hit:
                gone.append(t)
                break
    if not gone:
        break
    for t in gone:
        trash.append(t)
        b.Remove(t)
print('pruned', len(trash))
b.Save(sys.argv[2])
