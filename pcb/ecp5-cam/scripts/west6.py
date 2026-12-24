"""JTAG west-cluster leftovers (2026-12-24, after jtag6.py / jp1_smd6.py).
1. R92 (470R, FT_TCK_OFF -> TCK_OE_N) rotated 180 deg: its TCK_OE_N pad was boxed in on L1 (+3V3 via / track north,
   R98 west, FT_TCK_OFF east) with no via spot. Turned round, the TCK_OE_N pad faces R93.1 (TCK_OE_N, 1.2 mm SW) and
   joins it on L1; FT_TCK_OFF re-attaches on the north pad. Same netlist.
usage: python scripts/west6.py src.kicad_pcb dst.kicad_pcb"""
import sys
import pcbnew
sys.path.insert(0, 'scripts')
from lanekit import Kit

src, dst = sys.argv[1], sys.argv[2]
mm = pcbnew.FromMM
P = lambda x, y: pcbnew.VECTOR2I(mm(x + 100), mm(y + 100))
b = pcbnew.LoadBoard(src)
r = b.FindFootprintByReference('R92')
r.SetOrientationDegrees(r.GetOrientationDegrees() + 180)
for p in r.Pads():
    print('R92', p.GetNumber(), p.GetNetname(), round(pcbnew.ToMM(p.GetX()) - 100, 2), round(pcbnew.ToMM(p.GetY()) - 100, 2))
for t in b.GetTracks():                                # FT_TCK_OFF (30.55, 49.15)-(31.6, 48.1) -> (30.3, 48.39)-(30.59, 48.1)-(31.6, 48.1)
    if t.GetNetname() == 'FT_TCK_OFF' and t.GetClass() == 'PCB_TRACK' and abs(pcbnew.ToMM(t.GetStart().x) - 130.55) < 0.01:
        t.SetStart(P(30.59, 48.1))
        n = pcbnew.PCB_TRACK(b); n.SetLayer(pcbnew.F_Cu); n.SetWidth(mm(0.2)); n.SetNet(t.GetNet())
        n.SetStart(P(30.3, 48.39)); n.SetEnd(P(30.59, 48.1)); b.Add(n)
b.Save(dst)

K = Kit(dst)
K.run('L1', 'TCK_OE_N', [(30.3, 49.41), (29.29, 50.42), (29.29, 50.6)], w=0.2)
K.save(dst)
