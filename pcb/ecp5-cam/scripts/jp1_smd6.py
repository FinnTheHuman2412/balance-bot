"""JP1 (TCK gate jumper) 1x3 THT header -> 3-pad SMD solder jumper, your decision 2026-12-24.
The THT pads sealed the TCK_OE_N net on every layer; an SMD footprint frees L3 / L6 under it, and its GND / +3V3 pads
drop to their planes by via. The only clear top spot within 10 mm of R93 is JP1's own area, inside VBUS_F's 0.8 mm
L1 U-loop, where the middle pad (TCK_OE_N) has 0.35 mm each side: no via, no track. So the jumper goes on the BOTTOM
(the bottom already has SMT parts). On the bottom JP1's old spot would cut the +5V L6 pour's only west-east strip,
so it sits next to TCK_OE_N's through via (28.55, 50.85) and R93, with existing GND / +3V3 vias beside it.
Default BRIDGED 1-2 by a thin cuttable trace (Bridged12 footprint; schematic symbol mirrored so pin 1 = +3V3):
TCK_OE_N tied high = TCK gate CLOSED. Why closed: the FTDI side (R40 -> U13 input) is not routed (time-boxed), so U13's
input floats, and an open gate would drive that noise onto TCK. Cut the bridge only once USB JTAG is wired.
Pad 3 = GND (bridge 2-3 with solder = gate forced open).
usage: python scripts/jp1_smd6.py src.kicad_pcb dst.kicad_pcb"""
import sys
import pcbnew
f = pcbnew.FootprintLoad('/usr/share/kicad/footprints/Jumper.pretty', 'SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm')
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.FromMM
old = b.FindFootprintByReference('JP1')
old_nets = {p.GetNetname(): p.GetNet() for p in old.Pads()}
nets = {'1': old_nets['+3V3'], '2': old_nets['TCK_OE_N'], '3': old_nets['GND']}   # symbol mirrored: pin 1 +3V3
f.SetReference('JP1'); f.SetValue(old.GetValue()); f.SetPath(old.GetPath())
f.SetFPIDAsString('Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm')
b.Add(f)
f.SetPosition(pcbnew.VECTOR2I(mm(129.95), mm(151.65)))
f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
f.SetOrientationDegrees(270)
for p in f.Pads():
    p.SetNet(nets[p.GetNumber()])
    print('pad', p.GetNumber(), p.GetNetname(), round(pcbnew.ToMM(p.GetX()) - 100, 2), round(pcbnew.ToMM(p.GetY()) - 100, 2))
# R93's GND via (31.01, 50.6) sits 0.01 mm from pad 3: move it 0.24 mm east and stretch its L1 stub
for t in b.GetTracks():
    if t.GetNetname() == 'GND' and abs(pcbnew.ToMM(t.GetStart().y) - 150.6) < 0.01 and abs(pcbnew.ToMM(t.GetStart().x) - 131.01) < 0.01:
        t.SetStart(pcbnew.VECTOR2I(mm(131.25), mm(150.6)))
    if t.GetNetname() == 'GND' and t.GetClass() == 'PCB_TRACK' and abs(pcbnew.ToMM(t.GetEnd().y) - 150.6) < 0.01 and abs(pcbnew.ToMM(t.GetEnd().x) - 131.01) < 0.01:
        t.SetEnd(pcbnew.VECTOR2I(mm(131.25), mm(150.6)))
b.Remove(old)
b.Save(sys.argv[2])
