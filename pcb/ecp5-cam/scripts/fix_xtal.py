"""Clock stage, 2026-12-08: make the 12 MHz crystal routable on L1 alone (board side of the schematic change).

usage: pvenv/bin/python scripts/fix_xtal.py board.kicad_pcb   (in place; after the power stage, before clocks.py)

U7's OSCO (pin 3) sits above OSCI (pin 2) on its right edge, so leaving the pins east, OSCO is always the outer track.
The crystal had OSCO on Y1.3 (top-left) with C91 far left, OSCI on Y1.1 (bottom-right): the two lines had to cross.
L4 is no way round (the +5V corridor and the +3V3_PHY lane fill it there), and a via on a crystal line adds stray C
and a return-path break exactly where the oscillator is most sensitive.
A crystal is a symmetric two-terminal part and C90 / C91 are the same 30 pF part, so the nets swap ends at no cost
(usb.kicad_sch labels): OSCO = U7.3 -> Y1.1 -> C90, OSCI = U7.2 -> Y1.3 -> C91. Now OSCO runs down the outer lane
east of Y1 into Y1.1 and on to C90 below, OSCI the inner lane into Y1.3 and west to C91: no crossing.
For the outer lane, Y1.2's GND via moves from east of the pad (where the lane runs) to above-left of it, which puts a GND
via between the two crystal lines as well.
"""
import sys

import pcbnew
from shapely.geometry import Point

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from rast import P, mm, tomm, OX, OY   # noqa: E402

b = pcbnew.LoadBoard(sys.argv[1])
fp = {f.GetReference(): f for f in b.GetFootprints()}
osci, osco = b.FindNet('FT_OSCI'), b.FindNet('FT_OSCO')
swap = {('Y1', '1'): osco, ('Y1', '3'): osci, ('C90', '1'): osco, ('C91', '1'): osci}
for (ref, num), net in swap.items():
    for p in fp[ref].Pads():
        if p.GetNumber() == num:
            p.SetNet(net)
for t in list(b.GetTracks()):                 # nothing should be routed on them yet; clear any leftovers
    if t.GetNetCode() in (osci.GetNetCode(), osco.GetNetCode()):
        b.Delete(t)

# Y1.2's GND via: delete the dog-bone east of the pad, put a new one straight up.
y12 = next(p for p in fp['Y1'].Pads() if p.GetNumber() == '2')
gnd = y12.GetNetCode()
px, py = tomm(y12.GetPosition().x) - OX, tomm(y12.GetPosition().y) - OY
for t in list(b.GetTracks()):
    if t.GetNetCode() != gnd:
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        q = t.GetPosition()
        if Point(tomm(q.x) - OX, tomm(q.y) - OY).distance(Point(px, py)) < 1.3 and tomm(q.x) - OX > px:
            b.Delete(t)
    elif any(Point(tomm(e.x) - OX, tomm(e.y) - OY).distance(Point(px, py)) < 0.05 for e in (t.GetStart(), t.GetEnd())):
        b.Delete(t)
vx, vy = px - 1.25, py - 1.45   # up-left, between Y1.2 and Y1.3: clear of the +3V3_PHY L4 track that runs diagonally under Y1
v = pcbnew.PCB_VIA(b); v.SetPosition(P(vx, vy)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNetCode(gnd)
v.SetLocked(True); b.Add(v)
s = pcbnew.PCB_TRACK(b); s.SetStart(P(px, py)); s.SetEnd(P(vx, vy)); s.SetWidth(mm(0.4)); s.SetLayer(pcbnew.F_Cu)
s.SetNetCode(gnd); s.SetLocked(True); b.Add(s)
print(f'Y1 / C90 / C91 nets swapped; Y1.2 GND via now at ({vx:.2f}, {vy:.2f})')

# C90 (FT_OSCO load cap) into the crystal gap, on the OSCO line (approved 2026-12-08, clock-stage review).
# After the swap OSCO ends on Y1.1 (bottom-right pad), but C90 sat bottom-left beyond Y1.4 (GND): board edge south,
# J1 east, 0.5 mm between the crystal pads, so no track could reach it. Turning Y1 instead does not fit (0/180 deg
# makes its courtyard 4.3 mm wide: into J1 on one side, C91 / C13 on the other). In the gap the only legal spots are
# vertical, x 52.80-53.10 (probe): C90 at (53.05, 53.7), 90 deg -> pin 1 (OSCO) south, facing Y1, so the OSCO track
# comes down the gap, through C90.1 and on to Y1.1 (~3 mm, trace C ~0.3 pF, inside the load-cap tolerance);
# pin 2 (GND) north, with its own via.
c90 = fp['C90']
old = []
for p in c90.Pads():
    bb = p.GetBoundingBox()
    old.append((p.GetNetCode(), bb))
for t in list(b.GetTracks()):                 # its old dog-bone: tracks ending on its pads, then their far vias
    if t.Type() == pcbnew.PCB_VIA_T or t.GetNetCode() != gnd:
        continue
    for a_, c_ in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
        if any(n == gnd and bb.Contains(a_) for n, bb in old):
            far = c_
            b.Delete(t)
            for v_ in list(b.GetTracks()):
                if v_.Type() == pcbnew.PCB_VIA_T and v_.GetNetCode() == gnd and (v_.GetPosition() - far).EuclideanNorm() < 1000:
                    b.Delete(v_)
            break
for t in list(b.GetTracks()):                 # a via sitting right on the old GND pad
    if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == gnd and any(bb.Contains(t.GetPosition()) for n, bb in old):
        b.Delete(t)
c90.SetPosition(P(53.05, 53.7)); c90.SetOrientationDegrees(90)
# +3V3_PHY's drop to L4 (pdn: L1 down x 53.55 from U7's VPHY side, 0.6 via at (53.55, 53.85), L4 diagonal SW) sat
# where C90 now goes: the via would overlap C90.1 and the L1 track pass 0.07 mm from C90's pads. Move the drop north,
# to (53.65, 51.3), above C90's GND via and clear of J1's shield pad (S1 starts y 51.82), and run L4 down x 53.72
# (0.25 mm from the GND via, 0.21 mm from S1) to the old diagonal. Still 0.5 mm wide on L4: the rail is not necked.
phy = b.GetNetcodeFromNetname('+3V3_PHY')
def at(pt, x, y):
    return abs(tomm(pt.x) - OX - x) < 0.02 and abs(tomm(pt.y) - OY - y) < 0.02
gone = 0
for t in list(b.GetTracks()):
    if t.GetNetCode() != phy:
        continue
    if t.Type() == pcbnew.PCB_VIA_T and at(t.GetPosition(), 53.55, 53.85):
        b.Delete(t); gone += 1
    elif t.Type() != pcbnew.PCB_VIA_T and any(at(q, 53.55, 53.85) for q in (t.GetStart(), t.GetEnd())):
        b.Delete(t); gone += 1                 # the L1 0.3 mm run from (53.55, 50.7) and the L4 diagonal
if gone != 3:
    raise SystemExit(f'+3V3_PHY drop: expected 3 items at (53.55, 53.85), found {gone}')
def trk(pts, w, layer):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(x0, y0)); t.SetEnd(P(x1, y1)); t.SetWidth(mm(w)); t.SetLayer(layer)
        t.SetNetCode(phy); t.SetLocked(True); b.Add(t)
trk([(53.55, 50.7), (53.55, 51.2), (53.65, 51.3)], 0.3, pcbnew.F_Cu)
pv = pcbnew.PCB_VIA(b); pv.SetPosition(P(53.65, 51.3)); pv.SetWidth(mm(0.6)); pv.SetDrill(mm(0.3)); pv.SetNetCode(phy)
pv.SetLocked(True); b.Add(pv)
trk([(53.65, 51.3), (53.72, 51.37), (53.72, 53.85), (51.35, 56.05)], 0.5, pcbnew.B_Cu)
c2 = next(p for p in c90.Pads() if p.GetNumber() == '2')
gx, gy = tomm(c2.GetPosition().x) - OX, tomm(c2.GetPosition().y) - OY
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from rast import Raster                       # noqa: E402
R = Raster(b)
# Directly above the pad. The OSCO track comes down the west side, between U7's pin tips (x 51.98) and this via, and
# needs 0.66 mm there (0.2 track, 0.2 each side, raster margin): a 0.6 mm via would have to sit at x >= 53.0, where
# J1's copper leaves no room for it. The spot is inside FT_DECAP, so the 0.45 / 0.2 via is allowed there (exception
# E-PDN-5): at (53.0, 52.35) it leaves 0.8 mm for the track and 0.36 mm to C90.2's pad.
spot, vr = None, 0.225
for x, y in [(gx - 0.05, gy - 0.87), (gx, gy - 0.87), (gx - 0.05, gy - 0.95), (gx, gy - 0.95)]:
    if x - vr - 51.98 >= 0.68 and R.via_free(x, y, vr, 0.1, gnd, 0.2):
        spot = (x, y); break
if spot is None:
    raise SystemExit('C90.2: no GND via spot')
v = pcbnew.PCB_VIA(b); v.SetPosition(P(*spot)); v.SetWidth(mm(2 * vr)); v.SetDrill(mm(0.2)); v.SetNetCode(gnd)
v.SetLocked(True); b.Add(v)
s = pcbnew.PCB_TRACK(b); s.SetStart(P(gx, gy)); s.SetEnd(P(*spot)); s.SetWidth(mm(0.4)); s.SetLayer(pcbnew.F_Cu)
s.SetNetCode(gnd); s.SetLocked(True); b.Add(s)
print(f'C90 -> (53.05, 53.70) 90 deg; C90.2 GND via at ({spot[0]:.2f}, {spot[1]:.2f})')
b.Save(sys.argv[1])
