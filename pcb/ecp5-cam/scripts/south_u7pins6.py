"""South group, step 3a: dog-bone vias for the FT2232H (U7) pins the router can't leave (B-SOUTH-1).

usage: pvenv/bin/python scripts/south_u7pins6.py src.kicad_pcb dst.kicad_pcb

U7 is an LQFP-64 at 0.5 mm pitch: a 0.2 mm stub between two pins leaves 0.15 mm, and the house via (0.6 mm) doesn't
fit beside a pin. U7 has no exposed pad, so the area inside its pin ring is empty on L1. The four bottom-row pins
dog-bone INWARD to 0.45 / 0.2 mm vias (allowed inside the FT_DECAP rule area, E-PDN-5), staggered so every 0.2 mm
stub keeps 0.2 mm from the neighbouring via:
    59 FT_PWRSAV_N (46.75, 52.25)   61 EE_DATA (47.45, 52.1)   62 EE_CLK (48.25, 51.0)   63 EE_CS (48.9, 51.4)
Pin 14 (FT_RESET_N) sits between GND pins whose stubs fill the inside, so it goes outward. The only via spot in
reach is (52.45, 44.3), north of C96; to clear the stub, C96's +1V8_FT drop via moves 0.2 mm from (52.85, 44.95) to
(53.05, 45.0) (0.13 mm mask web to C96.1, 0.62 mm to the stub). Same 0.6 / 0.3 via, same 0.4 mm L1 and L6 tracks, the L6 feed 0.1 mm shorter, so the rail isn't necked.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanekit import Kit  # noqa: E402

K = Kit(sys.argv[1])
K.remove('+1V8_FT', segs=[((52.92, 45.75), (52.85, 44.95)), ((52.85, 44.95), (50.5, 48.3))], vias=[(52.85, 44.95)])
K.rebuild()
K.via('+1V8_FT', 53.05, 45.0, field=False)
K.run('L1', '+1V8_FT', [(52.92, 45.75), (53.05, 45.0)], w=0.4)
K.run('L6', '+1V8_FT', [(53.05, 45.0), (50.5, 48.3)], w=0.4)
for net, pin, pts, v in [('FT_PWRSAV_N', '59', [(46.75, 52.9)], (46.75, 52.25)),
                         ('EE_DATA', '61', [(47.75, 52.9)], (47.45, 52.1)),
                         ('EE_CLK', '62', [(48.25, 52.9)], (48.25, 51.0)),
                         ('EE_CS', '63', [(48.75, 52.9)], (48.9, 51.4)),
                         ('FT_RESET_N', '14', [(52.05, 45.25), (52.45, 44.85)], (52.45, 44.3))]:
    K.run('L1', net, [K.pad('U7', pin)] + pts + [v], w=0.2)
    K.via(net, v[0], v[1], field=True)
K.save(sys.argv[2])
