"""B-SOUTH-1 lever (a), approved: the FTDI -> JTAG series resistors move from U7's east corner to the pocket north-west
of U7, next to U13 and J2. Step 1: move the parts and strip the copper that has to be re-routed.

usage: python scripts/jtag_west6.py src.kicad_pcb dst.kicad_pcb  REF:x:y:rot  REF:x:y:rot ...

Strips: all copper of TCK_GATE_IN and TCK_OE_N; JTAG_TCK / TDI / TMS outside the BGA field (their ball stubs stay).
The FIFO_D0 / D1 / D3 branches to the old resistor positions are left to prune6.py.
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
T = lambda v: pcbnew.ToMM(v) - 100  # noqa: E731
trash = []
for t in list(b.GetTracks()):
    n = t.GetNetname()
    if n in ('TCK_GATE_IN', 'TCK_OE_N'):
        trash.append(t); b.Remove(t)
    elif n in ('JTAG_TCK', 'JTAG_TDI', 'JTAG_TMS'):
        pts = [t.GetPosition()] if t.Type() == pcbnew.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
        if any(not (29.4 <= T(p.x) <= 50.6 and 18.4 <= T(p.y) <= 38.7) for p in pts):
            trash.append(t); b.Remove(t)
for a in sys.argv[3:]:
    ref, x, y, rot = a.split(':')
    f = b.FindFootprintByReference(ref)
    f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(float(x) + 100), pcbnew.FromMM(float(y) + 100)))
    f.SetOrientationDegrees(float(rot))
b.Save(sys.argv[2])
