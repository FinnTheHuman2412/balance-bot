"""Bottom-silk name block -> your text (2026-12-24): "ECP5 Readout Lab" / "rev A · 2026-12" / "F. E. Gjøsteen · UiO".
Replaces the three lines silk6.py placed (balance-bot / ecp5-cam rev A / 2026-12); same layer, size 1.0 mm, stroke
0.15 mm, mirrored, right-aligned at the same anchor. Exception to pcb/CLAUDE.md ("balance-bot" on silk), your choice.
usage: python scripts/namesilk6.py src.kicad_pcb dst.kicad_pcb"""
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
OLD = ['balance-bot', 'ecp5-cam rev A', '2026-12']
NEW = ['ECP5 Readout Lab', 'rev A · 2026-12', 'F. E. Gjøsteen · UiO']
found = 0
for d in b.GetDrawings():
    if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() == pcbnew.B_SilkS and d.GetText() in OLD:
        d.SetText(NEW[OLD.index(d.GetText())]); found += 1
        r = d.GetEffectiveTextShape().BBox()
        print(repr(d.GetText()), [round(pcbnew.ToMM(v) - 100, 2) for v in (r.GetLeft(), r.GetTop(), r.GetRight(), r.GetBottom())])
assert found == 3, found
b.Save(sys.argv[2])
