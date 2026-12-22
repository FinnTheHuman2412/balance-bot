"""Stage 2c (routing step 1, power): L4 pours for the input rails and the FT2232H core, GND stitching at their edges.

usage: pvenv/bin/python scripts/pdn3.py board.kicad_pcb [--stitch]   (in place, board in the project folder)
  without --stitch: pours + pad vias (after pdn.py); with --stitch: only the GND edge stitching, run after pdn2.py
  (vias placed before the track rails would wall them in; placed last, they take the gaps the tracks leave)

Why pours here (approved 2026-12-08, exception E-PDN-2 in requirements.md): routed as 0.8 mm tracks, VBUS_F and
+5V had to detour 134-146 mm round the board, because the local rails had walled off L4. As pours they take the
direct ~35 mm path along the bottom edge, with far more copper than a track. L4 is an outer layer (about twice
the current of L3 for the same width), and these pours don't split the L3 plane that the L4 signals reference.
Layout on L4 (all clear of the SDRAM side, the FIFO strip / corridor and the FIFO controls under U7's top edge):
  +5V      riser from D2 (x 56.9-58.9) down to a band y 54.4-56.0 running west to the bucks, with fingers up to
           each buck input cap (C2 / C5 / C8) and a pad for D1.1 / C1 / TP1
  VBUS_F   F1 / D3 / U9 corner, riser between J1 and J6 (x 64.1-66.3), board-edge band y 58.1-59.4 west to R49 and
           D1. D1.2 is reached by a via + short L1 hop so that the +5V band can pass under D1
  +1V8_FT  under U7's body only (FT2232H VCORE / VREGOUT); pins 12 / 37 / 49 / 64 get an inward via each
Each pad of these nets gets its own via into its pour. GND vias every ~2.5 mm along every pour edge tie the L1/L4
GND pours (added after routing) to L2 there, so a pour edge never faces a long unstitched GND edge (a slot antenna).
"""
import math
import sys

import pcbnew
from shapely.geometry import Point, box
from shapely.ops import unary_union

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from rast import Raster, L1, L4, P, mm, tomm, OX, OY, stitch_pad   # noqa: E402
import reserves                                # noqa: E402  (signal lanes the power stage leaves free)

bfile = sys.argv[1]
b = pcbnew.LoadBoard(bfile)
NC = b.GetNetcodeFromNetname

import os                                       # noqa: E402
import corridors                                # noqa: E402
POURS = dict(corridors.BANDS)


def add_pour(net, geom, name):
    z = pcbnew.ZONE(b)
    z.SetLayer(L4); z.SetNetCode(NC(net)); z.SetZoneName(name); z.SetAssignedPriority(2)
    z.SetMinThickness(mm(0.25)); z.SetLocalClearance(0)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.5))
    ol = z.Outline(); ol.NewOutline()
    for (x, y) in list(geom.exterior.coords)[:-1]:
        ol.Append(mm(OX + x), mm(OY + y))
    for h in geom.interiors:                   # a corridor that loops back encloses other copper: keep it a hole
        hi = ol.NewHole()
        for (x, y) in list(h.coords)[:-1]:
            ol.Append(mm(OX + x), mm(OY + y), -1, hi)
    b.Add(z)
    return z


R = Raster(b)
reserves.power_reserve(R)
log = []
# buck VIN / EN pins join their input cap on L1 (pdn.py); D1.2 is the L1 hop below
SKIP = {('U1', '3'), ('U1', '5'), ('U2', '3'), ('U3', '3'), ('D1', '2')}   # D1.2: VBUS_F L1 track (pdn.py)

# ---- the corridors claimed by pdn.py before the vias went in guarantee continuity; the bands add area
CORR = corridors.load(os.path.join(os.path.dirname(os.path.abspath(bfile)), 'power_corridors.json'))
POURS['+5V'] = unary_union([POURS['+5V'], CORR['+5V']]).difference(CORR['VBUS_F'].buffer(0.3))
POURS['VBUS_F'] = unary_union([POURS['VBUS_F'], CORR['VBUS_F']]).difference(CORR['+5V'].buffer(0.3))
for k in ('+5V', 'VBUS_F'):
    g = POURS[k]
    if g.geom_type == 'MultiPolygon':
        POURS[k] = max(g.geoms, key=lambda q: q.area)

STITCH = '--stitch' in sys.argv
# ---- vias from every pad of the pour nets into their pour
for net, geom in ({} if STITCH else POURS).items():
    inner = geom.buffer(-0.45)                 # via fully inside the pour, with the pour's 0.2 clearance margin
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetCode() != NC(net) or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or (f.GetReference(), p.GetNumber()) in SKIP:
                continue
            if net == '+1V8_FT' and f.GetReference() != 'U7':
                continue                       # its caps join their pins on L1 (stage 2d), the pins drop into the pour
            ok = stitch_pad(R, f, p, inside=lambda x, y: inner.contains(Point(x, y)))
            log.append(f"{net} {f.GetReference()}.{p.GetNumber()} -> {'via' if ok else 'NO VIA'}")
for net, geom in ({} if STITCH else POURS).items():
    add_pour(net, geom, 'L6_' + net.strip('+'))   # B.Cu = L6 on 6 layers (was L4)

# ---- GND stitching along the pour edges, 0.75 mm outside, every ~2.5 mm where a via fits
gnd = NC('GND'); n_st = 0
R.add_zones()                                  # pours are filled by now (refill.py before --stitch)
allp = unary_union(list(POURS.values()))
# Not in the L1 reserves (FIFO strip / corridor) nor round the 12 MHz crystal (U7's OSCI / OSCO pins down to Y1):
# a via there would sit in the path the clock stage needs (clocks.py).
KEEP = unary_union([box(28.2, 39.8, 54.0, 41.25), box(51.8, 28.6, 54.1, 45.0), box(49.8, 50.4, 53.6, 59.6)]
                   + [box(*bx) for bx in reserves.CLK_LANE + reserves.ESC_BAND]).buffer(0.3)
for net, geom in (POURS if STITCH else {}).items():
    ring = geom.buffer(0.75, join_style=2).exterior
    k = 0.0
    while k < ring.length:
        q = ring.interpolate(k)
        x, y = q.x, q.y
        if 0.8 < x < 79.2 and 0.8 < y < 59.2 and not allp.buffer(0.55).contains(Point(x, y)) and not KEEP.contains(Point(x, y)) \
                and R.via_free(x, y, 0.3, 0.15, gnd, 0.25):
            R.add_via(x, y, 0.3, 0.15, gnd); n_st += 1; k += 2.5
        else:
            k += 0.25
print('\n'.join(l for l in log if 'NO VIA' in l) or 'all pour pads have a via')
print(f'pour pad vias: {sum("-> via" in l for l in log)}, GND edge stitching vias: {n_st}')
b.Save(bfile)
