#!/usr/bin/env python3
"""6-layer step 4: re-size the USB 2.0 HS pair for JLC06161H-3313E (L1 over L2 at 0.0994 mm). Centrelines unchanged.

The 4-layer pair (usb.py: 0.30 mm at 0.50 mm pitch, 90.5 ohm over 0.2104 mm) reads 65 ohm on the 6-layer stackup.
The centrelines are fixed by two 0.50 mm pitches, J1's contacts and U7's pins (scripts/zsolve.py):
  - coupled runs at 0.50 mm pitch (U7 pins 7/8 -> x 54.2, and the J1 run below y 49.55): 0.18 mm / 0.32 mm gap = 89.9 ohm;
  - uncoupled runs (through U9's flow-through rows, 1.9 mm apart): 0.20 mm = 45.0 ohm each, 2 x 45 = 90 ohm;
  - J1's other-orientation contact stubs (A6 / B7) and the 1.6 mm L6 crossing stay 0.20 mm (stubs at the connector).
Lengths don't change, so the pair's skew doesn't either. Exception E-6L-1 (requirements.md): 0.18 mm, under the 0.2 mm
house width, only on the coupled runs, for impedance.
usage: /usr/bin/python3 scripts/usb6.py ecp5-cam.kicad_pcb
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
mm, T = pcbnew.FromMM, pcbnew.ToMM
def rel(p): return (round(T(p.x) - 100, 4), round(T(p.y) - 100, 4))
def P(x, y): return pcbnew.VECTOR2I(mm(100 + x), mm(100 + y))

WC, WU = 0.18, 0.20
SPLIT_Y = 49.55                     # D+ on x 59.75 is coupled to D- (x 59.25) only below y 49.55

# D+'s vertical run to J1.B6 starts uncoupled: cut it at y 49.55 into an uncoupled and a coupled piece
for t in list(b.GetTracks()):
    if t.GetNetname() == 'USB_DP' and t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == pcbnew.F_Cu:
        a, c = rel(t.GetStart()), rel(t.GetEnd())
        if a[0] == c[0] == 59.75 and min(a[1], c[1]) < SPLIT_Y < max(a[1], c[1]):
            lo, hi = sorted((a, c), key=lambda q: q[1])
            t.SetStart(P(*lo)); t.SetEnd(P(59.75, SPLIT_Y))
            n = pcbnew.PCB_TRACK(b); n.SetLayer(pcbnew.F_Cu); n.SetNetCode(t.GetNetCode())
            n.SetStart(P(59.75, SPLIT_Y)); n.SetEnd(P(*hi)); n.SetWidth(t.GetWidth()); n.SetLocked(True)
            b.Add(n)
            print('split D+ at y', SPLIT_Y)


def coupled(a, c):
    xs, ys = (a[0], c[0]), (a[1], c[1])
    if ys[0] == ys[1] and ys[0] in (48.25, 48.75) and max(xs) <= 54.3 + 1e-6:      # U7 end, horizontal, 0.5 pitch
        return True
    if xs[0] == xs[1] and xs[0] in (59.25, 59.75) and min(ys) >= SPLIT_Y - 1e-6:   # J1 end, vertical, 0.5 pitch
        return True
    return False


n = {}
for t in b.GetTracks():
    if t.GetNetname() not in ('USB_DP', 'USB_DN') or t.Type() == pcbnew.PCB_VIA_T:
        continue
    a, c = rel(t.GetStart()), rel(t.GetEnd())
    if t.GetLayer() != pcbnew.F_Cu or abs(T(t.GetWidth()) - 0.2) < 1e-6 and not coupled(a, c):
        kind = 'stub/crossing, kept'
    elif coupled(a, c):
        t.SetWidth(mm(WC)); kind = f'coupled {WC}'
    else:
        t.SetWidth(mm(WU)); kind = f'uncoupled {WU}'
    n[kind] = n.get(kind, 0) + 1
print(n)
b.Save(sys.argv[1])
