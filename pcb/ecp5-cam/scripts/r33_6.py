"""R33 (TCK 4.7k pull-down) to the bottom beside J2 (2026-12-24). With JP1 bridged (gate closed) and no FTDI side,
TCK is driven only by a cable on J2; R33 must hold it low otherwise. Its old spot (30.3, 56.4) had no route to TCK.
On the bottom at (31.9, 44.08) its GND pad sits next to J2.2 (GND) and its TCK pad 1.4 mm from TCK's own L6 run
(31.4, 42.05)-(29.2, 44.25): two short L6 stubs, no new vias. (A stub to J2.3 instead would cross FIFO_WR_N's L6 run.)
usage: python scripts/r33_6.py src.kicad_pcb dst.kicad_pcb"""
import sys
import pcbnew
sys.path.insert(0, 'scripts')
from lanekit import Kit
src, dst = sys.argv[1], sys.argv[2]
mm = pcbnew.FromMM
b = pcbnew.LoadBoard(src)
r = b.FindFootprintByReference('R33')
r.SetPosition(pcbnew.VECTOR2I(mm(131.9), mm(144.08)))
if not r.IsFlipped():
    r.Flip(r.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
r.SetOrientationDegrees(0)
for p in r.Pads():
    print('R33', p.GetNumber(), p.GetNetname(), round(pcbnew.ToMM(p.GetX()) - 100, 2), round(pcbnew.ToMM(p.GetY()) - 100, 2))
b.Save(dst)
K = Kit(dst)
K.run('L6', 'JTAG_TCK', [(31.39, 44.08), (30.475, 42.975)], w=0.2)
K.run('L6', 'GND', [(32.41, 44.08), (32.8, 44.44)], w=0.3)
K.save(dst)
