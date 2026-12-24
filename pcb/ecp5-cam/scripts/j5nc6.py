"""J5 pins 4 / 7 / 8 -> NC (your decision 2026-12-24): PMODB_4 / 7 / 8 had no route at any length. Their schematic
labels became no-connect flags and gen_lpf.py dropped the ports; here the six pads take KiCad's unconnected-net names,
and J5's legend reads "10: TRIG", "1-9: NC".
usage: python scripts/j5nc6.py src.kicad_pcb dst.kicad_pcb"""
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
NC = {('J5', '4'): 'unconnected-(J5-Pin_4-Pad4)', ('J5', '7'): 'unconnected-(J5-Pin_7-Pad7)',
      ('J5', '8'): 'unconnected-(J5-Pin_8-Pad8)', ('U5', 'H15'): 'unconnected-(U5E-PR20B-PadH15)',
      ('U5', 'J15'): 'unconnected-(U5E-PR23B{slash}PCLKC2_1-PadJ15)', ('U5', 'K16'): 'unconnected-(U5E-PR23C{slash}PCLKT2_0-PadK16)'}
for (ref, pad), name in NC.items():
    p = b.FindFootprintByReference(ref).FindPadByNumber(pad)
    old = p.GetNetname()
    n = pcbnew.NETINFO_ITEM(b, name); b.Add(n); p.SetNet(n)
    print(ref, pad, old, '->', name)
for d in list(b.GetDrawings()):
    if isinstance(d, pcbnew.PCB_TEXT):
        t = d.GetText()
        if t == '10:TRIG 4:LED': d.SetText('10: TRIG')
        elif t == '1-3,9: n.c.': d.SetText('1-9: NC')
        elif t == '7:MRK0 8:MRK1': b.Remove(d)
b.Save(sys.argv[2])
