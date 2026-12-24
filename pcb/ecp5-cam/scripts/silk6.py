"""Silk pass (pre-export review, 2026-12-24): reference fields off pads and off each other, board name block.

Rules (pcb/CLAUDE.md "Silkscreen"): text >= 1.0 mm, no silk on pads (JLC clips silk inside mask openings, which can
delete a label), every connector named. For every visible reference on F/B.Silkscreen that touches a pad opening
(+0.15 mm), another silk item, or comes within 0.5 mm of the edge, try spots round its part (rings up to 3 mm,
0 / 90 deg) and take the nearest clear one. If none is clear, hide it and list it: on this board the 0402 field round
the BGA and U7 is denser than 1.0 mm text allows, and those parts stay identified on F.Fab (assembly drawing).
usage: python scripts/silk6.py src.kicad_pcb dst.kicad_pcb
"""
import math
import sys

import pcbnew
from shapely.geometry import Polygon, box
from shapely.strtree import STRtree

mm = pcbnew.FromMM
T = lambda v: pcbnew.ToMM(v) - 100
b = pcbnew.LoadBoard(sys.argv[1])
SILK = {pcbnew.F_SilkS: pcbnew.F_Cu, pcbnew.B_SilkS: pcbnew.B_Cu}
BOARD = box(0.5, 0.5, 79.5, 59.5)                      # 80 x 60 outline less 0.5 mm


def bb(item):
    r = item.GetBoundingBox()
    return box(T(r.GetLeft()), T(r.GetTop()), T(r.GetRight()), T(r.GetBottom()))


# obstacles per silk side: pad mask openings (+0.15), footprint silk graphics, board silk texts, holes
obst = {L: [] for L in SILK}
for f in b.GetFootprints():
    for p in f.Pads():
        g = bb(p).buffer(0.15)
        for L, cu in SILK.items():
            if p.IsOnLayer(cu) or p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                obst[L].append(g)
    for g in f.GraphicalItems():
        if g.GetLayer() in SILK and not isinstance(g, pcbnew.PCB_TEXT):
            obst[g.GetLayer()].append(bb(g))
for d in b.GetDrawings():
    if d.GetLayer() in SILK:
        obst[d.GetLayer()].append(bb(d))

for f in b.GetFootprints():                            # fiducials: no silk near them (CLAUDE.md "Fiducials")
    if f.GetReference().startswith('FID'):
        f.Reference().SetVisible(False)
refs = [(f, f.Reference()) for f in b.GetFootprints() if f.Reference().IsVisible() and f.Reference().GetLayer() in SILK]
placed = {L: [] for L in SILK}                       # reference boxes accepted so far
moved, hidden, kept = [], [], 0


def clear(L, g, own):
    if not BOARD.contains(g):
        return False
    for o in obst[L] + placed[L]:
        if o is not own and g.intersects(o):
            return False
    return True


def text_box(t):                                     # the ink (stroke outlines), not the font's line box
    r = t.GetEffectiveTextShape().BBox()
    return box(T(r.GetLeft()), T(r.GetTop()), T(r.GetRight()), T(r.GetBottom())).buffer(0.05)


# first pass: keep every reference that is already clear of pads / graphics (other refs decided in order)
KEY = ('J', 'U', 'TP', 'D', 'JP', 'SW', 'X', 'Y', 'F', 'L', 'FB')   # labels a bench user needs first


def prio(fr):
    r = fr[0].GetReference(); p = r.rstrip('0123456789')
    return (0 if p in KEY else 1, r)


order = sorted(refs, key=prio)
pending = []
for f, t in order:
    L = t.GetLayer()
    g = text_box(t)
    if clear(L, g, None):
        placed[L].append(g); kept += 1
    else:
        pending.append((f, t))
for f, t in sorted(pending, key=prio):
    L = t.GetLayer()
    RMAX = 24 if prio((f, t))[0] == 0 else 12          # rings of 0.25 mm: 6 mm for key parts, 3 mm for passives
    cx, cy = T(f.GetX()), T(f.GetY())
    best = None
    for ang in (0, 90):
        t.SetTextAngleDegrees(ang)
        for r in [i * 0.25 for i in range(2, RMAX + 1)]:
            for k in range(16):
                a = 2 * math.pi * k / 16
                x, y = cx + r * math.cos(a), cy + r * math.sin(a)
                t.SetPosition(pcbnew.VECTOR2I(mm(x + 100), mm(y + 100)))
                g = text_box(t)
                if clear(L, g, None):
                    best = (r, ang, x, y, g); break
            if best:
                break
        if best:
            break
    if best:
        r, ang, x, y, g = best
        t.SetTextAngleDegrees(ang); t.SetPosition(pcbnew.VECTOR2I(mm(x + 100), mm(y + 100)))
        placed[L].append(g); moved.append(f.GetReference())
    else:
        t.SetVisible(False); hidden.append(f.GetReference())

# board name / revision / date block (CLAUDE.md: name, revision, date, balance-bot): top if a spot is clear,
# else bottom silk (mirrored), which has room: the bottom carries only the BGA caps and three test points
NAME = ['balance-bot', 'ecp5-cam rev A', '2026-12']
done = False
for L in (pcbnew.F_SilkS, pcbnew.B_SilkS):
    for spot in [(x * 0.5, y * 0.5) for y in range(2, 116) for x in range(2, 150)]:
        lines, ok = [], True
        for i, s_ in enumerate(NAME):
            tx = pcbnew.PCB_TEXT(b); tx.SetText(s_); tx.SetLayer(L)
            tx.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0))); tx.SetTextThickness(mm(0.15))
            tx.SetMirrored(L == pcbnew.B_SilkS)
            tx.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if L == pcbnew.F_SilkS else pcbnew.GR_TEXT_H_ALIGN_RIGHT)
            tx.SetPosition(pcbnew.VECTOR2I(mm(spot[0] + 100), mm(spot[1] + 100 + 1.5 * i)))
            b.Add(tx)
            g = text_box(tx); lines.append((tx, g))
            if not clear(L, g, None):
                ok = False; break
        if ok:
            for tx, g in lines:
                placed[L].append(g)
            print('name block', pcbnew.LayerName(L), spot); done = True
            break
        for tx, g in lines:
            b.Remove(tx)
    if done:
        break
print(f'references: {kept} kept, {len(moved)} moved, {len(hidden)} hidden')
print('hidden:', ' '.join(sorted(hidden, key=lambda r: (r.rstrip("0123456789"), int(r[len(r.rstrip("0123456789")):] or 0)))))
b.Save(sys.argv[2])
