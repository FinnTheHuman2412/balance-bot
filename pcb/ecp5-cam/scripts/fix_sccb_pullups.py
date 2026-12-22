#!/usr/bin/env python3
"""Give the SCCB pull-up R66 its own +2V8 via, and drop the L1 +2V8 loop round R65's SIOC pad (camera stage, D-6L-7d).

Before: R65.1 (+2V8) had the via (53.1, 6.4) to the L6 +2V8 run; an L1 track (0.3-0.5 mm) went from R65.1 up round the
north and east sides of R65.2 (CAM_SIOC) to R66.1 (+2V8). With R90's GND via 0.56 mm to the west (a 0.2 mm track needs
0.6), R65.2 had no way out on L1 and no room for a via: CAM_SIOC could not reach its pull-up.
After: R66.1 -> 0.45 mm L1 stub -> via (52.95, 3.49) -> L6 0.5 mm -> the existing via (53.1, 6.4). Each pull-up has its
own via to the same L6 run. The current is ~1.3 mA (2.8 V / 2.2 kOhm), so 0.5 mm on L6 is far beyond need, and it
still follows "power never necked": the run keeps the 0.5 mm of the track it replaces.
usage: /usr/bin/python3 scripts/fix_sccb_pullups.py board.kicad_pcb
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
T = lambda v: round(pcbnew.ToMM(v) - 100, 2)
P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 + y))
net = b.GetNetcodeFromNetname('+2V8')
inr = lambda p: 52.2 <= T(p.x) <= 54.1 and 3.6 <= T(p.y) <= 5.6
gone = [t for t in b.GetTracks() if t.GetNetCode() == net and t.Type() == pcbnew.PCB_TRACE_T and
        t.GetLayer() == pcbnew.F_Cu and inr(t.GetStart()) and inr(t.GetEnd())]
assert 10 <= len(gone) <= 14, len(gone)
for t in gone:
    b.Remove(t)


def track(layer, a, c, w):
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(pcbnew.FromMM(w))
    t.SetLayer(layer); t.SetNetCode(net); t.SetLocked(True); b.Add(t)


track(pcbnew.F_Cu, (52.04, 3.49), (52.95, 3.49), 0.45)
v = pcbnew.PCB_VIA(b); v.SetPosition(P(52.95, 3.49)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3)); v.SetNetCode(net); v.SetLocked(True); b.Add(v)
track(pcbnew.B_Cu, (52.95, 3.49), (53.1, 6.4), 0.5)
b.Save(sys.argv[1])
print(f'removed {len(gone)} L1 +2V8 segments round R65.2; R66.1 -> via (52.95, 3.49) -> L6 -> via (53.1, 6.4)')
