"""FT_PWRSAV_N: R50 (10k, PWRSAV# divider to GND) moved onto the net's east branch (2026-12-24).

usage: pvenv/bin/python scripts/pwrsav6.py src.kicad_pcb dst.kicad_pcb

PWRSAV# (U7 pin 59) senses VBUS through R49 4.7k (from VBUS_F) and R50 10k (to GND). R49 sits by the south edge,
R50 sat 11 mm further west at (29.5, 58.2), and that link never closed: west of R49 the south edge is a wall on all
three signal layers (JP1's PTH pads, the GND stitching row at y 59, the VBUS_F / +5V pours on L6, TMS / TDO lanes).
No free 0402 spot exists beside R49 either.
The node is a static DC divider (VBUS 5 V -> 3.4 V, ~0.35 mA) and the FT2232H input draws no current, so the
pull-down works identically from ANY point of the net: no current flows along the trace, so its length doesn't
change the divider ratio. The net already runs up the east side to R100 (the DNP reset option), passing a via at
(60.45, 36.0) with an empty 0402 pocket beside it. R50 goes there: pad 1 -> 0.2 mm L1 to that via, pad 2 -> L1 to the
GND pad / via pair at (59.7-60.4, 36.81). The old GND stub at (30.0, 58.2) goes; its GND via stays as stitching.
Cost: R50 is no longer next to R49 on the board, which a reviewer expects of a divider. The silkscreen and
requirements.md note the split.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanekit import Kit  # noqa: E402

K = Kit(sys.argv[1])
K.remove('GND', segs=[((30.01, 58.205), (30.435, 58.941))])
K.place('R50', 59.3, 35.4, 180)          # pad 1 (FT_PWRSAV_N) east, toward the via
K.rebuild()
K.run('L1', 'FT_PWRSAV_N', [K.pad('R50', '1'), (60.45, 36.0)], w=0.2)
K.run('L1', 'GND', [K.pad('R50', '2'), (58.79, 36.3), (59.3, 36.81), (59.715, 36.81)], w=0.25)
sys.exit(0 if K.save(sys.argv[2]) else 1)
