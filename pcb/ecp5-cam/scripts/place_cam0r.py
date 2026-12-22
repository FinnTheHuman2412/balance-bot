#!/usr/bin/env python3
"""Re-place the camera bus 0R placeholders (R70-R79) in one row, in bus order (6-layer camera stage, D-6L-7a).

Why: the 0R row had been placed in schematic order, not bus order: CAM_D5's 0R sat at the far west (x 27.4), D4 / D6 /
D7 far east (x 45-51) and HREF / VSYNC beyond the CLK_25M lane (x 52-53). The J3 pins and the BGA balls are both in
bus order (D0 < D1 < ... < D7 < VSYNC < HREF, west to east, after the bank-0 map pinmap/bank0_cam.map), so every scrambled 0R forced a crossing, a layer change
and a long detour; the first camera trial routed 13/26. CLAUDE.md (camera boards): route the bus as a group, no vias
where you can avoid them. In bus order the row is planar: J3 side straight north, FPGA side straight south.

Row: vertical 0402 (pad 1 = J3 side, north; pad 2 = FPGA side, south), y 16.15, pitch 1.04 mm (0402 courtyard 1.03 mm
wide), x 29.30 ... 38.66. Bounded by J3's courtyard (y <= 15.14), the GND via of C80 (28.6, 17.25) and the PCLK_F
via (39.5, 16.9) area: run scripts/pclk_l3.py first, which moves PCLK_F's middle to L3 and removes that via and its GND
return via (38.63, 16.67); otherwise the last 0R is 0.23 mm from the PCLK_F via (Clock spacing 0.3).
usage: /usr/bin/python3 scripts/place_cam0r.py board.kicad_pcb
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 + y))
T = lambda v: pcbnew.ToMM(v) - 100
ORDER = ['CAM_D0', 'CAM_D1', 'CAM_D2', 'CAM_D3', 'CAM_D4', 'CAM_D5', 'CAM_D6', 'CAM_D7', 'CAM_VSYNC', 'CAM_HREF']
X0, PITCH, Y = 29.30, 1.04, 16.15
ref = {}
for f in b.GetFootprints():
    if f.GetReference().startswith('R7') and len(f.Pads()) == 2:
        n = {p.GetNumber(): p.GetNetname() for p in f.Pads()}
        if n.get('1') in ORDER:
            ref[n['1']] = f
assert len(ref) == 10, sorted(ref)
for k, net in enumerate(ORDER):
    f = ref[net]
    # tracks of the J3-side / FPGA-side nets may not touch the old pads: the stage strips / routes them afterwards
    f.SetOrientationDegrees(270)
    f.SetPosition(P(X0 + k * PITCH, Y))
    p1 = next(p for p in f.Pads() if p.GetNumber() == '1')
    assert T(p1.GetY()) < Y, 'pad 1 must face J3 (north)'
    print(f'{f.GetReference()} {net:10s} -> ({X0 + k * PITCH:.2f}, {Y})')
b.Save(sys.argv[1])
