#!/usr/bin/env python3
"""Rest stage, south step 2b: INITN ball T9 -> R23 (4.7k pull-up), one L1 run, no via (requirements.md D-6L-11c).

T9 sits in the last ball row, so its dog-bone corner (40.8, 34.4) is already outside the array: the line steps there
and runs straight south on L1 at x 40.8, between the flash pull-ups R25 / R29 (west) and JTAG_TCK's L1 line (x 41.2,
east), to R23 just below them. R23 was parked off-board; its +3V3 pad shares R25 / R29's +3V3 via (38.95, 39.0).
TP8 (INITN probe, north-east) is joined later with the north group.
usage: <pvenv> scripts/south_initn6.py in.kicad_pcb out.kicad_pcb
"""
import sys

from lanekit import Kit

src, dst = sys.argv[1], sys.argv[2]
K = Kit(src)
K.place('R23', 39.3, 40.0, 0)
if K.pad('R23', 2)[0] < K.pad('R23', 1)[0]:      # INITN pad (2) east, +3V3 pad (1) west
    K.place('R23', 39.3, 40.0, 180)
K.rebuild()
K.run('L1', 'INITN', [(40.4, 34.0), (40.8, 34.4), (40.8, 39.2), (40.3, 39.7), K.pad('R23', 2)])
K.run('L1', '+3V3', [K.pad('R23', 1), (38.95, 39.0)], w=0.3)
ok = K.save(dst)
sys.exit(0 if ok else 1)
