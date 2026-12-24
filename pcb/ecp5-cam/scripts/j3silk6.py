"""J3 camera orientation marks on F.Silkscreen (2026-12-24, pre-order review):
- arrow toward the top edge + "CAM" in the free patch west of J3 (between H5's keep-out and C78): the module stands up
  beyond the top edge, lens facing out (D24);
- "3V3" beside pin 1 (east end) and "PWDN" beside pin 18 (west end): the module's 3V3 pin goes to the 3V3 end.
  Turned 180 deg, the module's 3V3/GND would land on pins 18/17 (U12's PWDN/RESET outputs). The end labels are the
  safety mark; "CAM ↑" is the intended stance, still to be confirmed with a real module (D24 item 2).
Text 1.0 mm / 0.15 mm stroke (house minimum), all outside J3's body so they stay visible once the socket is fitted.
usage: python scripts/j3silk6.py src.kicad_pcb dst.kicad_pcb"""
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
O = 100.0
P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x + O), pcbnew.FromMM(y + O))

def text(s, x, y, rot):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s); t.SetLayer(pcbnew.F_SilkS); t.SetPosition(P(x, y))
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.0), pcbnew.FromMM(1.0))); t.SetTextThickness(pcbnew.FromMM(0.15))
    t.SetTextAngleDegrees(rot); b.Add(t)

def seg(x0, y0, x1, y1):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.F_SilkS)
    s.SetStart(P(x0, y0)); s.SetEnd(P(x1, y1)); s.SetWidth(pcbnew.FromMM(0.2)); b.Add(s)

seg(25.4, 5.8, 25.4, 1.2); seg(25.4, 1.2, 24.6, 2.2); seg(25.4, 1.2, 26.2, 2.2)   # arrow toward the edge
text('CAM', 25.4, 7.0, 0)
text('3V3', 51.45, 11.9, 90)     # pin 1 end (pad 1 at 49.5, 13.3)
text('PWDN', 27.45, 12.0, 90)    # pin 18 end (pad 18 at 29.18, 10.76)
b.Save(sys.argv[2])
