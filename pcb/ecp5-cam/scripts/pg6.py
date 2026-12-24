"""PG_3V3 (U1 power-good -> EN of U2 / U3, the rail sequencing): U2's EN escape.

usage: pvenv/bin/python scripts/pg6.py src.kicad_pcb dst.kicad_pcb   (then route_stage6.py PG_3V3)

The TLV62569 (SOT-563, 0.5 mm pitch) puts EN (pin 5) between PG / pin 6 and SW / pin 4. East of the pad sits the
inductor's SW pad, north the feedback divider (FB nodes must stay short and untouched), so no via fits beside it.
The package has no centre pad, so EN leaves INWARD: 0.2 mm track between the two pad columns (0.74 mm gap, 0.27 mm
clearance to each), south under the body to a 0.6 / 0.3 via at (16.6, 47.65) below the package.
Cost: the EN track passes 0.27 mm from the SW pin. EN is pulled up by 100k (R5) and driven by U1's open-drain PG, a
few pF to GND; the SW-EN coupling is tens of fF, so a 5 V SW edge couples in ~20 mV, far below the 1 V EN threshold.
U3 is NOT done: its only escape, the same gap, carries PROGRAMN (pin 6) to its via, and east / north are SW_2V5,
the +2V5 trunk and the FB divider (B-SOUTH-1).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanekit import Kit  # noqa: E402

K = Kit(sys.argv[1])
K.rebuild()
K.run('L1', 'PG_3V3', [K.pad('U2', '5'), (16.5, 46.5), (16.5, 47.2), (16.6, 47.3), (16.6, 47.65)])
K.via('PG_3V3', 16.6, 47.65, field=False)
K.save(sys.argv[2])
