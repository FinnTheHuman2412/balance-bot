"""R47 (10k EE_CS pull-up to +3V3) moved from the south edge to U8, across its pins 5 (CS) and 6 (VCC) (2026-12-24).

usage: pvenv/bin/python scripts/r47_6.py src.kicad_pcb dst.kicad_pcb

R47 sat at (42.0, 58.5) by the south edge, on the same wall that blocked R50 (JP1, the GND stitching row, the
VBUS_F / +5V pours, the TMS / TDO lanes), so its EE_CS pad had no way to the net. A pull-up only sets the DC level
while the FT2232H's EECS pin is not driving (power-up, reset), so it works from any point of the net. The natural
place is at the EEPROM it protects: on the 93LC56 (SOT-23-6) CS (pin 5) and VCC (pin 6) are neighbours, so R47 now
stands just north of them with two 0.2 mm L1 drops of < 1 mm. (R47 is the EECS pull-up of the FT2232H datasheet's
93LC56 circuit; it only defines the line's DC level, it is not a select guard, since the 93LC56's CS is active-high.)
A GND stitching via at (17.29, 53.65) is removed to make room (it carried no track; the GND via at (15.85, 52.59)
next to it keeps the stitching).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanekit import Kit  # noqa: E402

K = Kit(sys.argv[1])
K.remove('GND', vias=[(17.293, 53.65)])
K.remove('+3V3', segs=[((41.47, 58.505), (41.045, 57.769))], vias=[(41.045, 57.769)])   # R47's old +3V3 stub
K.place('R47', 16.5, 54.1, 0)            # pad 1 (+3V3) west over U8.6, pad 2 (EE_CS) east over U8.5
K.rebuild()
K.run('L1', '+3V3', [K.pad('R47', '1'), (16.59, 54.7), K.pad('U8', '6')], w=0.2)
K.run('L1', 'EE_CS', [K.pad('R47', '2'), (17.54, 54.7), K.pad('U8', '5')], w=0.2)
sys.exit(0 if K.save(sys.argv[2]) else 1)
