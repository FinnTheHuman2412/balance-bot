"""R43 (FT2232H REF, 12k 1 % to GND) next to U7 pin 6 (approved).

usage: pvenv/bin/python scripts/r43_6.py src.kicad_pcb dst.kicad_pcb

Why it matters: the FT2232H derives its USB PHY bias current from pin 6 through R43. A long REF trace picks up noise
and adds capacitance to a high-impedance node, which shifts the HS transmit levels. It sat 14 mm away, east of the
LINK band, unrouted.
Where: there is no top-side room beside pin 6 (USB pair to the north, OSC / +3V3_PHY to the south), and the board is
already assembled on both sides (C140-C148), so R43 goes on the BOTTOM, under U7's pin-6 corner, at no extra
assembly cost:
  pin 6 -> 0.2 mm inward L1 stub (y 49.1, clear of pin 5's GND via) -> 0.45 / 0.2 via (49.5, 49.1)
  -> short L6 stub -> R43 pad 1; R43 pad 2 -> GND via (47.05, 49.1) right beside it (short GND return to L5 / L2).
The +1V8_FT L6 feed's last segment ends 0.4 mm earlier, at (49.75, 48.5) inside the +1V8_FT pour, to clear the via.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew  # noqa: E402
from lanekit import Kit  # noqa: E402

src, dst = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
f = b.FindFootprintByReference('R43')
if not f.IsFlipped():
    f.Flip(f.GetPosition(), False)
f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(148.3), pcbnew.FromMM(149.1)))
f.SetOrientationDegrees(0)
pads = {p.GetNumber(): pcbnew.ToMM(p.GetX()) - 100 for p in f.Pads()}
if pads['1'] < pads['2']:              # pad 1 (FT_REF) must face east, toward the via
    f.SetOrientationDegrees(180)
b.Save(dst)
K = Kit(dst)
K.remove('+1V8_FT', segs=[((50.5, 48.3), (49.9, 48.9))])
K.rebuild()
K.run('L6', '+1V8_FT', [(50.5, 48.3), (49.75, 48.5)], w=0.4)
K.run('L1', 'FT_REF', [K.pad('U7', '6'), (50.35, 49.25), (50.2, 49.1), (49.5, 49.1)], w=0.2)
K.via('FT_REF', 49.5, 49.1, field=True)
K.run('L6', 'FT_REF', [(49.5, 49.1), K.pad('R43', '1')], w=0.2)
K.via('GND', 47.05, 49.1, field=True)
K.run('L6', 'GND', [K.pad('R43', '2'), (47.05, 49.1)], w=0.25)
K.save(dst)
