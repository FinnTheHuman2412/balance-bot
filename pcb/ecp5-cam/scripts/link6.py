"""LINK group, FPGA side (B-LINK-1 follow-up): the fixed parts of the run. Called by scripts/link6.sh, which reproduces
the whole group:

  1. route_stage6.py, HOLD over the east corridor -> LINK_TX south: L1 out of M16, L3 down the field's east strip,
     under U7, between J1's shell legs, via (63.5, 55.35) -> R84.
  2. this script, part 'rx':    LINK_RX as a fixed lane on TX's inside (west / south). Greedy can't place it: the
     strip and the leg gap hold exactly the two lines, side by side.
  3. this script, part 'pmoda': PMODA_10 / PMODA_4 change layer north of the LINK band. They used to drop to vias at
     (48.55, 30.4) / (50.2, 30.4) and climb back north on L3, crossing the band the SPI lines need. Now their vias
     sit at (46.6, 28.4) / (48.6, 28.8) and their L3 runs east at y 28.35 / 28.85 (same as before from x 50.6 / 51.75).
  4. route_stage6.py: LINK_SCK, MOSI, MISO (and CS_N, which stays open: blocker B-LINK-2).

usage: pvenv/bin/python scripts/link6.py rx|pmoda board.kicad_pcb
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanekit import Kit  # noqa: E402

part, brd = sys.argv[1], sys.argv[2]
K = Kit(brd)
if part == 'rx':
    K.rebuild()
    K.run('L1', 'LINK_RX', [K.pad('U5', 'N16'), (46.2, 31.4), (48.0, 31.4)])
    K.via('LINK_RX', 48.0, 31.4, field=True)
    # field strip at x 50.2 (TX at 50.6), west of U7's decap via column at x 49.9 (x 48.9), diagonal under U7's
    # south-east corner, between J1's shell legs at y 55.95 (TX at 55.35), down x 64.3 to R85
    K.run('L3', 'LINK_RX', [(48.0, 31.4), (48.4, 31.8), (49.8, 31.8), (50.2, 32.2), (50.2, 38.0), (48.9, 39.3),
                            (48.9, 50.5), (54.35, 55.95), (64.3, 55.95), (64.3, 58.3)])
    K.via('LINK_RX', 64.3, 58.3, field=False)
    K.run('L1', 'LINK_RX', [(64.3, 58.3), K.pad('R85', '1')])
elif part == 'pmoda':
    K.remove('PMODA_10', segs=[((46.15, 28.0), (48.55, 30.4)), ((48.55, 30.4), (50.55, 28.4)),
                               ((50.55, 28.4), (50.6, 28.35))], vias=[(48.55, 30.4)])
    K.remove('PMODA_4', segs=[((46.65, 26.85), (50.2, 30.4)), ((50.2, 30.4), (50.55, 30.05)),
                              ((50.55, 30.05), (51.75, 28.85))], vias=[(50.2, 30.4)])
    K.rebuild()
    K.run('L1', 'PMODA_10', [(46.15, 28.0), (46.55, 28.4), (46.6, 28.4)])
    K.via('PMODA_10', 46.6, 28.4, field=True)
    K.run('L3', 'PMODA_10', [(46.6, 28.4), (46.65, 28.35), (50.6, 28.35)])
    K.run('L1', 'PMODA_4', [(46.65, 26.85), (48.6, 28.8)])
    K.via('PMODA_4', 48.6, 28.8, field=True)
    K.run('L3', 'PMODA_4', [(48.6, 28.8), (48.65, 28.85), (51.75, 28.85)])
else:
    raise SystemExit('part: rx | pmoda')
K.save(brd)
