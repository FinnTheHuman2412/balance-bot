#!/usr/bin/env python3
"""Move CAM_PCLK_F's middle section from L6 to L3 (6-layer camera stage, D-6L-7b).

Before: ball A7 -> L1 finger north to y 17.6 -> via (39.5, 16.9) -> L6 -> via (41.58, 15.28) -> L1 -> R61 pad 2,
with a GND return via at (38.63, 16.67) for the L2 -> L5 hop (CLAUDE.md 6-layer rule).
After: ball A7 -> 0.55 mm L1 stub -> field via (38.8, 21.45) -> L3 -> via (41.58, 15.28) -> L1 -> R61 pad 2.
Why:
  - L1 and L3 both reference L2 GND, so the return current never changes plane: no GND return via is needed, and the
    clock sees one unbroken plane end to end (better than before, where it hopped L2 -> L5 -> L2).
  - It frees L1 north of the BGA for the camera bus. The bus 0Rs (place_cam0r.py) are in bus order, and the PCLK ball
    (A7, x 38.8) sits between D7 and HREF / VSYNC; on L1 PCLK_F would have to cross HREF_F and VSYNC_F.
  - The old via and GND via sat where the last bus 0R has to go (0.23 mm < the 0.3 mm Clock spacing).
TP11 (bottom test pad on PCLK_F) keeps its L6 stub from via (41.58, 15.28): 1.15 mm, negligible at 24 MHz.
The field via is 0.45 / 0.2 (house BGA via), 0.125 mm from ball A7's pad: outside the pad, with a mask dam.
usage: <pvenv> scripts/pclk_l3.py board.kicad_pcb
"""
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rast import Raster, L1, L3, P, mm  # noqa: E402
from route import NetRouter             # noqa: E402

import subprocess

if len(sys.argv) == 2:          # part 1: edits (a fresh process routes: swig objects go stale after Remove + Add)
    b = pcbnew.LoadBoard(sys.argv[1])
    T = lambda v: round(pcbnew.ToMM(v) - 100, 3)
    net = b.GetNetcodeFromNetname('CAM_PCLK_F')
    keep = ((41.576, 15.276), (40.537, 15.769))     # L6 stub to TP11
    gone = 0
    for t in list(b.GetTracks()):
        if t.GetNetCode() == net:
            if t.Type() == pcbnew.PCB_VIA_T:
                if abs(T(t.GetX()) - 39.5) < 0.01 and abs(T(t.GetY()) - 16.9) < 0.01:
                    b.Remove(t); gone += 1
            elif t.GetLayer() == pcbnew.F_Cu and T(t.GetStart().x) <= 39.5 and T(t.GetEnd().x) <= 39.5 and \
                    min(T(t.GetStart().y), T(t.GetEnd().y)) >= 16.9:
                b.Remove(t); gone += 1
            elif t.GetLayer() == pcbnew.B_Cu:
                ends = {(T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))}
                if ends != set(keep):
                    b.Remove(t); gone += 1
        elif t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == 'GND' and abs(T(t.GetX()) - 38.63) < 0.01 and \
                abs(T(t.GetY()) - 16.67) < 0.01:
            b.Remove(t); gone += 1
    print(f'removed {gone} items (old L1 finger + diagonal, via (39.5,16.9), 4 L6 segments, GND via (38.63,16.67))')

    v = pcbnew.PCB_VIA(b); v.SetPosition(P(38.8, 21.45)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetWidth(mm(0.45)); v.SetDrill(mm(0.2)); v.SetNetCode(net); v.SetLocked(True); b.Add(v)
    s = pcbnew.PCB_TRACK(b); s.SetStart(P(38.8, 22.0)); s.SetEnd(P(38.8, 21.45)); s.SetWidth(mm(0.1))
    s.SetLayer(pcbnew.F_Cu); s.SetNetCode(net); s.SetLocked(True); b.Add(s)
    b.Save(sys.argv[1])
    sys.exit(subprocess.call([sys.executable, __file__, sys.argv[1], '--route']))

b = pcbnew.LoadBoard(sys.argv[1])
net = b.GetNetcodeFromNetname('CAM_PCLK_F')
R = Raster(b); R.add_zones()
NR = NetRouter(R, b); NR.layers = (L3,); NR.margin = 0.04; NR.turn_cost = 0.05
NR.hot = set()
pads = [(38.8, 22.0), (41.77, 16.0)]
out = NR.route('CAM_PCLK_F', 0.2, wmin=0.2, clr=0.2, via_cost=99, field_ok={L3: NR.infield}, step=1, pads=pads,
               clr_sig=0.3, log=print)
for t in b.GetTracks():
    if t.GetNetCode() == net:
        t.SetLocked(True)
L = sum(((s_[1][0] - s_[0][0]) ** 2 + (s_[1][1] - s_[0][1]) ** 2) ** 0.5 for _, s_, _ in out)
print(f'L3 route: {len(out)} segments, {L:.1f} mm')
assert out, 'no L3 path'
b.Save(sys.argv[1])
