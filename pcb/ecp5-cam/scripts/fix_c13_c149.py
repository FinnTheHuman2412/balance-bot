"""Placement changes approved 2026-12-08 (power-stage review), applied to the fan-out board before pdn.py.

usage: /usr/bin/python3 scripts/fix_c13_c149.py board.kicad_pcb   (in place; board in the project folder)

C13 (USB shield HF bypass, 4.7 nF 50 V X7R) moves from the pocket under U7 to J1: a shield bypass cap only works
with a short path to the shield, and in the pocket its track took the lane +3V3_PHY needs. Next to J1 the only free
spot is the 1.03 mm gap between R12 (the shield's 1 M bleed) and U9, so it changes 0603 -> 0402 (C1538, JLC Basic,
same value / voltage / dielectric). Pad 1 (USB_SHIELD) sits beside R12.1, pad 2 (GND) at the top.

C149 (DNP back-side +3V3 cap) is dropped: with the via ring kept 0.1 mm off every pad there is no spot left for it
under the BGA, and the other three +3V3 back caps stay.
"""
import sys

import pcbnew

OX, OY = 100.0, 100.0
b = pcbnew.LoadBoard(sys.argv[1])
fps = {f.GetReference(): f for f in b.GetFootprints()}

if 'C149' in fps:
    b.Delete(fps['C149'])

old = fps['C13']
if old.GetFPID().GetLibItemName() != 'C_0402_1005Metric':
    new = pcbnew.FootprintLoad('/usr/share/kicad/footprints/Capacitor_SMD.pretty', 'C_0402_1005Metric')
    new.SetParent(b)
    new.SetReference('C13'); new.SetValue(old.GetValue())
    new.SetFPID(pcbnew.LIB_ID('Capacitor_SMD', 'C_0402_1005Metric'))
    new.SetPath(old.GetPath())                       # keeps the link to the schematic symbol
    for fld in old.GetFields():                      # LCSC etc.
        if fld.GetName() not in ('Reference', 'Value', 'Footprint'):
            new.SetField(fld.GetName(), fld.GetText())
    new.SetField('LCSC', 'C1538')
    nets = {p.GetNumber(): p.GetNetCode() for p in old.Pads()}
    for p in new.Pads():
        p.SetNetCode(nets[p.GetNumber()])
    b.Delete(old)
    b.Add(new)
    old = new
old.SetOrientationDegrees(90)                        # pad 1 below (y + 0.48), next to R12.1 at (55.36, 48.65)
old.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(OX + 56.40), pcbnew.FromMM(OY + 47.95)))
b.Save(sys.argv[1])
for p in old.Pads():
    q = p.GetPosition()
    print(f'C13.{p.GetNumber()} {p.GetNetname()} at ({q.x / 1e6 - OX:.2f}, {q.y / 1e6 - OY:.2f})')
