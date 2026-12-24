"""TP21 on the main +2V5 rail (pre-export review, 2026-12-24).

Bottom side, on U3's L6 +2V5 trunk (26.2, 46.2 - 48.1), so it needs no via: the pad overlaps the trunk.
Top-side spots near U3 are >= 3 mm from any +2V5 copper through a packed corner; the board already has bottom test
points (TP10, TP11, TP17). Schematic: power.kicad_sch, next to TP4 (TP4 is +2V5A, after FB1; its value is now
TP_2V5A).  usage: python scripts/tp21_6.py src.kicad_pcb dst.kicad_pcb
"""
import sys
import pcbnew
mm = pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1])
X, Y = 26.4, 46.9
f = pcbnew.FootprintLoad('/usr/share/kicad/footprints/TestPoint.pretty', 'TestPoint_Pad_D1.5mm')
f.SetReference('TP21'); f.SetValue('TP_2V5')
f.SetPath(pcbnew.KIID_PATH('/a6d55f2e-317f-4dd4-a959-8a4499fcc3a9/9302c277-817e-457d-9b11-4d0daa045059'))
f.SetFPIDAsString('TestPoint:TestPoint_Pad_D1.5mm') if hasattr(f, 'SetFPIDAsString') else None
b.Add(f)
f.SetPosition(pcbnew.VECTOR2I(mm(X + 100), mm(Y + 100)))
f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT) if hasattr(pcbnew, 'FLIP_DIRECTION_LEFT_RIGHT') else f.Flip(f.GetPosition(), False)
tp4 = b.FindFootprintByReference('TP4')
f.SetAttributes(tp4.GetAttributes())          # same BOM / placement attributes as the other test points
tp4.SetValue('TP_2V5A')                         # TP4 sits after FB1 (+2V5A)
net = b.FindNet('+2V5')
for p in f.Pads():
    p.SetNet(net)
print('TP21', f.GetLayerName(), pcbnew.ToMM(f.GetX()) - 100, pcbnew.ToMM(f.GetY()) - 100)
b.Save(sys.argv[2])
