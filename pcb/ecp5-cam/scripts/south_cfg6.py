#!/usr/bin/env python3
"""Rest stage, south step 2a: the three configuration-strap nets CFG_0 / CFG_1 / CFG_2 as fixed lanes
(requirements.md D-6L-11a).

CFG[2:0] = 010 selects SPI-master boot. The FPGA samples the straps once, at configuration; they carry no edges, only
the DC level set by R20 (CFG_0, 1k to GND), R21 (CFG_1, 10k to +3V3) and R22 (CFG_2, 1k to GND).

Why lanes and not the router: from the balls (N10 / P10 / R10) the only free way out is L3 east under the ball array
(L1 there holds the FIFO fan-out, L6 the FIFO D4-D7 / FT_TCK_OFF columns at x 42.4-44.0), and the router may drop
field vias only on ball dog-bone sites, so it can never surface again before the field edge (it closed 1 of 3).
  - L3: the three lanes leave the dog-bone vias east in ball order (CFG_0 y 32.4, CFG_1 33.2, CFG_2 34.0); the northern
    lane turns down furthest east, so none crosses another.
  - Vias to L6 in the free L1 pocket south of the FIFO L1 lines (x 46.6-47.75, y 33.7-35.75).
  - L6 east (under the FIFO L1 lines and the L3 FIFO_D1 column at x 51.8) to the resistors, via up, short L1 stubs.
  - Resistors: R22 stays (turned), R20 moves beside C64, R21 (parked) goes into the field-corner pocket; see the
    parts section for why each spot.
  - The old L6 fan-outs of CFG_0 / CFG_2 (south to y 39.15, toward nothing) are removed; that frees L6 x 40.8 / 42.0.
  - No GND via is added at the L3 -> L6 vias: a strap is a static level; there is no return current to hop planes
    (exception E-6L-5).
usage: <pvenv> scripts/south_cfg6.py in.kicad_pcb out.kicad_pcb
"""
import sys

from lanekit import Kit

src, dst = sys.argv[1], sys.argv[2]
K = Kit(src)

# ---- removals: L6 fan-outs that ran south
K.remove('CFG_0', segs=[((41.6, 32.0), (42.0, 32.4)), ((42.0, 32.4), (42.0, 38.65)), ((42.0, 38.65), (42.0, 39.15))])
K.remove('CFG_2', segs=[((40.8, 33.6), (40.8, 38.65)), ((40.8, 38.65), (40.8, 39.15))])

# ---- parts. Free top-side room here is scarce, and the +2V5 L4 trunk (D-6L-6a: a 1.4-1.8 mm strip from FB1 at
# (54.3, 33.2) south-west and along y 39.5-41.3) must not get a via hole. So:
#   R22 (CFG_2) keeps its place, turned 180 deg: its strap via takes the spot of its old GND via (56.64, 34.01), and
#       its GND pad ties to C64's GND via (54.72, 34.86);
#   R20 (CFG_0) stands in the free column west of C64, GND pad on top beside C64's GND pad, strap via (54.1, 37.85)
#       just clear of the trunk;
#   R21 (CFG_1, parked off-board) goes into the field corner pocket (48.1, 38.3); its +3V3 comes from C62's +3V3 via.
K.remove('GND', segs=[((55.94, 34.01), (56.64, 34.01))], vias=[(56.64, 34.01)])
K.place('R22', 55.43, 34.01, 180)
if K.pad('R22', 1)[0] < K.pad('R22', 2)[0]:
    K.place('R22', 55.43, 34.01, 0)
K.place('R20', 53.35, 36.4, 90)
if K.pad('R20', 1)[1] < K.pad('R20', 2)[1]:     # CFG_0 pad (1) at the bottom, GND pad (2) on top
    K.place('R20', 53.35, 36.4, 270)
K.place('R21', 48.1, 38.3, 0)
if K.pad('R21', 2)[0] > K.pad('R21', 1)[0]:     # CFG_1 pad (2) west
    K.place('R21', 48.1, 38.3, 180)
K.rebuild()

# ---- vias. Field pocket south of the FIFO L1 lines: CFG_2 west, CFG_1 middle, CFG_0 east (each L3 lane turns down
# east of the one below it, so none crosses).
K.via('CFG_2', 46.6, 33.7)
K.via('CFG_1', 47.25, 34.3)
K.via('CFG_0', 47.75, 35.75)
K.via('CFG_1', 47.3, 37.65)
K.via('CFG_2', 56.64, 34.01, field=False)
K.via('CFG_0', 54.1, 37.85, field=False)

# ---- L3 lanes: east in ball order (CFG_0 y 32.4, CFG_1 33.2, CFG_2 34.0)
K.lane('L3', 'CFG_2', (40.8, 33.6), [('pt', 41.2, 34.0), ('pt', 46.3, 34.0), ('pt', 46.6, 33.7)])
K.lane('L3', 'CFG_1', (41.6, 32.8), [('pt', 42.0, 33.2), ('pt', 47.25, 33.2), ('pt', 47.25, 34.3)])
K.lane('L3', 'CFG_0', (41.6, 32.0), [('pt', 42.0, 32.4), ('pt', 47.75, 32.4), ('pt', 47.75, 35.75)])

# ---- L6: CFG_2 north of the C62 / C53 via pairs (y 33.1) and between FB1's +2V5 via and C64's GND via;
# CFG_0 south of them (y 36.55); CFG_1 straight down to the pocket, west of CFG_0's via
K.run('L6', 'CFG_2', [(46.6, 33.7), (47.2, 33.1), (53.3, 33.1), (54.15, 33.95), (56.55, 33.95), (56.64, 34.01)])
K.run('L6', 'CFG_0', [(47.75, 35.75), (47.75, 36.55), (53.4, 36.55), (54.1, 37.25), (54.1, 37.85)])
K.run('L6', 'CFG_1', [(47.25, 34.3), (47.25, 37.6), (47.3, 37.65)])

# ---- L1 stubs to the strap pads
K.run('L1', 'CFG_2', [(56.64, 34.01), K.pad('R22', 1)])
K.run('L1', 'CFG_0', [(54.1, 37.85), K.pad('R20', 1)])
K.run('L1', 'CFG_1', [(47.3, 37.65), K.pad('R21', 2)])

# ---- supplies (0.3 mm; R21's runs inside the field at 0.2 to pass C51 / C62's vias)
K.run('L1', 'GND', [K.pad('R22', 2), (54.72, 34.86)], w=0.3)
K.run('L1', 'GND', [K.pad('R20', 2), K.pad('C64', 2)], w=0.3)
K.run('L1', '+3V3', [K.pad('R21', 1), (48.85, 37.3), (48.57, 36.09)], w=0.2)

ok = K.save(dst)
sys.exit(0 if ok else 1)
