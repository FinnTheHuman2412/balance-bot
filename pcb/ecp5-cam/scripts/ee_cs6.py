"""EE_CS (U7 pin 63 -> U8 / R47): out of U7 through a 0.9 mm notch in the +1V8_FT pour (approved crossing, 2026-12-24).

usage: pvenv/bin/python scripts/ee_cs6.py src.kicad_pcb dst.kicad_pcb   (then route_stage6.py EE_CS)

Before: pin 63 dog-boned inward to (48.9, 51.4). On L3 that via is boxed in (FT_PWRSAV_N's loop west / south, the
LINK lanes north / east); on L6 it sits in the +1V8_FT pour that feeds U7's VCORE pins (12, 37, 64) from VREGOUT
(pin 49). The router's crossing cut the pour diagonally from that via to the west edge, so the south half (pins 49,
64) reached the north half (pins 12, 37) only through a ~0.6 mm neck.

Now EE_CS stays on L1 across U7's empty interior (under a QFP with no exposed pad that copper is free, and L1
references the solid L2 GND): north past pin 62's via, then west along y 50.0 (between the R43 GND / FT_REF vias and
the EE dog-bones) to a field via at (42.0, 50.0) just inside the pour's WEST edge, between its two GND vias. On L6 it leaves west at once: the notch is 1.1 mm long and ends at the pour edge, so every
VCORE / VREGOUT via keeps its full connection and nothing is necked. A second +1V8_FT via at pin 64 is therefore not
needed (the pour around pin 64's via is no longer touched). From (40.5, 50.0) the router continues on L6 / L3 west
to U8, along the corridor the earlier trial found.
EE_CS is the 93LC56's chip select (static during a transfer, ~1 MHz clock on EE_CLK), so the 8 mm L1 interior run
and the layer change cost nothing in timing; the L1 -> L6 via gets a GND return via (gndret6.py).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanekit import Kit  # noqa: E402

K = Kit(sys.argv[1])
K.remove('EE_CS', segs=[((48.75, 53.675), (48.75, 52.9)), ((48.75, 52.9), (48.9, 51.4))], vias=[(48.9, 51.4)])
K.rebuild()
K.run('L1', 'EE_CS', [K.pad('U7', '63'), (48.75, 52.9), (48.9, 51.4), (48.9, 50.6), (48.3, 50.0), (42.0, 50.0)], w=0.2)
K.via('EE_CS', 42.0, 50.0, field=True)
K.run('L6', 'EE_CS', [(42.0, 50.0), (40.5, 50.0)], w=0.2)
sys.exit(0 if K.save(sys.argv[2]) else 1)
