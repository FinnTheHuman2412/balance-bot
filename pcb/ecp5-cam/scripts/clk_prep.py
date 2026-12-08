"""Clock-stage prep (run after fix_xtal.py + refill, before clocks.py).  Usage: python clk_prep.py board.kicad_pcb

1. R37 (33 R series resistor at the 25 MHz oscillator) turned 180 deg in place: pin 1 (OSC_OUT) now faces X1.3 to
   the south-east and pin 2 (CLK_25M) faces the FPGA to the west. The old way round, OSC_OUT could not pass under the
   pad (the +3V3_OSC via leaves 0.42 mm, a 0.2 mm track needs 0.6), looped round R37 and walled CLK_25M in.
2. CAM_XCLK_F re-pinned from ball A12 to A15 (same bank, PT67B; matches usb.kicad_sch and ecp5-cam.lpf). A12's
   fan-out finger ends under C59 with no L1 way on; A15 is at the east end of the top row and escapes north-east
   on L1 to U11. The old A12 finger is deleted and A12 gets its own no-connect net, as the netlist has it.
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])

r37 = b.FindFootprintByReference('R37')
r37.SetOrientationDegrees((r37.GetOrientationDegrees() + 180) % 360)

u5 = b.FindFootprintByReference('U5')
pads = {p.GetNumber(): p for p in u5.Pads()}
xclk = b.GetNetsByName()['CAM_XCLK_F']
if pads['A12'].GetNetCode() == xclk.GetNetCode():
    old15 = pads['A15'].GetNet()
    nc = pcbnew.NETINFO_ITEM(b, 'unconnected-(U5D-PT53B-PadA12)')
    b.Add(nc)
    a12 = pads['A12'].GetPosition()
    # the finger: every CAM_XCLK_F track inside the BGA field (the net has no other copper yet)
    for t in list(b.GetTracks()):
        if t.GetNetCode() == xclk.GetNetCode():
            b.Delete(t)
    pads['A12'].SetNet(nc)
    pads['A15'].SetNet(xclk)
    if old15 is not None and old15.GetNetCode() > 0:
        b.Remove(old15)
    print('CAM_XCLK_F: A12 -> A15; A12 finger removed')
print('R37 now at', round(r37.GetOrientationDegrees()), 'deg')
b.Save(sys.argv[1])
