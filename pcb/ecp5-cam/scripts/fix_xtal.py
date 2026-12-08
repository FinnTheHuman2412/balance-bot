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
b.Save(sys.argv[1])
print(f'Y1 / C90 / C91 nets swapped; Y1.2 GND via now at ({vx:.2f}, {vy:.2f})')
