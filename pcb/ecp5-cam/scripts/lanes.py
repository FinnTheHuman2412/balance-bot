"""Placement nudges that open the signal reserves (reserves.py). Run after fix_c13_c149.py, before usb.py.

usage: python lanes.py board.kicad_pcb   (in place)

R61 (CAM_PCLK 33 R, under camera header pin 7) moves 0.4 mm north, from y 16.4 to 16.0, so that its pads (now
y 15.68-16.32) clear CLK_LANE (y 16.36-17.00). It stays under J3.7, at the driver end of PCLK as before; the extra
0.4 mm is in the stub from the header pin, not in the line to the FPGA. usb.py then places TP11's via from R61.2's
new position. (C59, the other part in the lane, is placed by pdn.py: 0.1 mm further south there.)
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
f = b.FindFootprintByReference('R61')
q = f.GetPosition()
f.SetPosition(pcbnew.VECTOR2I(q.x, pcbnew.FromMM(100 + 16.0)))
print(f'R61 -> ({q.x / 1e6 - 100:.2f}, 16.00)')
b.Save(sys.argv[1])
