#!/usr/bin/env python3
"""6-layer routing stage with the fan-out redone per net (camera / SDRAM / rest; requirements.md D-6L-7*).

Why: the 4-layer fan-out (bga.py) took every outer ball out on a full-length L1 finger at 0.4 mm pitch, and the tips end
against parts and locked copper with no room for a via (requirements.md, "camera, SDRAM and the rest"). Here a stage
first STRIPS the old fan-out of its own nets inside ZONE (tracks + vias of those nets only), then routes every net from
the bare ball to its far pad(s) in one search:
  - inside BGA_FIELD at 0.10 / 0.10 mm (the field rule) on L1 and L3 (and L6 at a higher cost). L3 is empty inside the
    field except for the dog-bone vias, so inner balls drop to it and pass under the perimeter parts;
  - new field vias (0.45 / 0.2) only on the diagonal dog-bone sites (centre of four balls: 0.14 mm to each 0.40 mm ball,
    never in a pad, CLAUDE.md "no via-in-pad");
  - outside the field at 0.2 / 0.2 (Default), with 0.3 mm to Clock-class copper (dru 'Clock spacing').
Holds (no copper, any layer) keep later stages' corridors free; the +2V5 L4 trunk keeps its no-via strip (D-6L-6a).
usage: <pvenv> scripts/route_stage6.py src.kicad_pcb dst.kicad_pcb STAGE NET1,NET2,...
  STAGE: cam | sdram | rest (selects the holds). env: STRIP=0 keeps the old fan-out; ROUTE=0 strips only; TURN (default 0.05);
  LC=l1,l3,l6 layer costs; VBAND=0 drops the camera's vertical-only band; L6=0 forbids L6; ONLY=L1 routes on L1 alone; WIN (search window margin round the pads, default 4 mm); VIA (via cost, default 1.0); FIELD_L6=0 keeps L6 out of the field;
  NOVIA=x0,y0,x1,y1;... no via centres in the boxes; ESTRIP=1 field vias in the east ball-free strip; HOLD=... extra no-copper boxes;
  PADBOX=x0,y0,x1,y1 routes only the pads inside the box.
"""
import os
import sys
import time

import numpy as np
import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rast import Raster, L1, L3, L4, G          # noqa: E402  (L4 = B.Cu = L6)
from route import NetRouter, FIELD              # noqa: E402
import reserves                                 # noqa: E402

src, dst, STAGE = sys.argv[1], sys.argv[2], sys.argv[3]
NETS = [n for n in sys.argv[4].split(',') if n]
T = lambda v: pcbnew.ToMM(v) - 100
ZONE = (27.5, 16.5, 52.5, 40.5)                  # field + fan-out band (same box as reassign.py)
b = pcbnew.LoadBoard(src)

# ------------------------------------------------------------------ 1. strip the old fan-out of this stage's nets
# YCUT (camera): keep the old fan-out inside the ball array (it escapes every camera ball on L1 already) and cut it at
# y = YCUT, just north of ball row A; only the part beyond, which ran into the walls, is re-routed. L6 pieces of the
# stage's nets inside ZONE move to L3 first (same geometry, through vias: L3 references L2 like L1, no GND via needed).
YCUT = {'cam': 21.6}.get(STAGE)
if os.environ.get('STRIP', '1') == '1':
    codes = {b.GetNetcodeFromNetname(n) for n in NETS}
    inz = lambda p: ZONE[0] <= T(p.x) <= ZONE[2] and ZONE[1] <= T(p.y) <= ZONE[3]
    gone = cut = moved = 0
    for t in list(b.GetTracks()):
        if t.GetNetCode() not in codes:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            if inz(t.GetPosition()) and (YCUT is None or T(t.GetY()) < YCUT):
                b.Remove(t); gone += 1
            continue
        a_, c_ = t.GetStart(), t.GetEnd()
        if not (inz(a_) and inz(c_)):
            continue
        if YCUT is None:
            b.Remove(t); gone += 1; continue
        if t.GetLayer() == pcbnew.B_Cu:
            t.SetLayer(pcbnew.In2_Cu); moved += 1
        ya, yc = T(a_.y), T(c_.y)
        if ya < YCUT and yc < YCUT:
            b.Remove(t); gone += 1
        elif ya < YCUT or yc < YCUT:               # crosses the cut: shorten it to the cut line
            (p_in, p_out) = (c_, a_) if ya < YCUT else (a_, c_)
            yi, yo = T(p_in.y), T(p_out.y)
            f = (yi - YCUT) / (yi - yo)
            x = T(p_in.x) + f * (T(p_out.x) - T(p_in.x))
            q = pcbnew.VECTOR2I(pcbnew.FromMM(100 + round(x / 0.05) * 0.05), pcbnew.FromMM(100 + YCUT))
            if ya < YCUT:
                t.SetStart(q)
            else:
                t.SetEnd(q)
            cut += 1
    print(f'stripped {gone} fan-out items of {len(NETS)} nets' + (f', cut {cut} at y {YCUT}, {moved} L6 -> L3' if YCUT else ''))
    b.Save(dst)
    if os.environ.get('ROUTE', '1') != '1':        # ROUTE=0: strip only (a stage routed in several calls)
        sys.exit(0)                    # route in a fresh process: swig objects go stale after Remove (and a 2nd LoadBoard)
    import subprocess
    sys.exit(subprocess.call([sys.executable, __file__, dst, dst, STAGE, ','.join(NETS)],
                             env=dict(os.environ, STRIP='0')))

R = Raster(b); R.add_zones()
NR = NetRouter(R, b)
NR.margin = float(os.environ.get('MARGIN', '0.04')); NR.band_margin = None
NR.turn_cost = float(os.environ.get('TURN', '0.05'))
NR.field_vmargin = float(os.environ.get('FVM', '0.04'))   # field via margin (0.02 only for an on-grid finger gap)
NR.field_margin = float(os.environ.get('FTM', '0.045'))  # field track margin
# (0.01-0.02 let vias land 0.075 mm from thin diagonal L3 tracks in the first camera runs; FVM=0.02 is only for a via
#  midway between two on-grid fingers 0.8 mm apart, 0.125 mm from each, e.g. CAM_SIOD)
NR.hot = {ni.GetNetCode() for ni in b.GetNetInfo().NetsByNetcode().values() if ni.GetNetClassName() == 'Clock'}
NR.hot_clr = 0.31    # dru 'Clock spacing' 0.3 + 0.01: the raster misjudged a round J3 pad by 0.002 mm
if os.environ.get('L6', '1') != '1':
    NR.layers = (L1, L3)
if os.environ.get('ONLY') == 'L1':               # a planar group (exit order = target order): one layer, no vias
    NR.layers = (L1,)
elif os.environ.get('ONLY') == 'L3':             # a run between pre-placed vias (sdram_escape6.py): L3 only
    NR.layers = (L3,)
Yg, Xg = np.mgrid[0:NR.ny, 0:NR.nx]
X, Y = Xg * G, Yg * G

# +2V5 L4 island trunk: no via centres on it except its south-edge strip (D-6L-6a; power_l4.PATHS at half-width 0.9)
ISL = [(39.2, 41.8, 0.9), (40.2, 40.4, 0.9), (52.5, 40.4, 0.9), (52.5, 34.6, 0.9), (54.3, 33.2, 0.9)]
NR.via_block = np.zeros((NR.ny, NR.nx), bool)
for (ax, ay, h0), (bx, by, h1) in zip(ISL, ISL[1:]):
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1)
    blk_ = np.hypot(X - ax - t * dx, Y - ay - t * dy) < min(h0, h1)
    if ay == by:
        blk_ &= ~((Y - ay) >= 0.55)
    NR.via_block |= blk_
# NOVIA=x0,y0,x1,y1;... : no via centres in these boxes (this call only). Rest stage, east: vias just outside the field
# edge need 0.8 mm each and spread 22 lines over 18 mm; blocking them makes the lines change layer on the in-field
# dog-bone sites and leave the field on L3 at 0.4 mm pitch.
for bx_ in [tuple(map(float, h.split(','))) for h in os.environ.get('NOVIA', '').split(';') if h]:
    NR.via_block |= (X >= bx_[0]) & (X <= bx_[2]) & (Y >= bx_[1]) & (Y <= bx_[3])

# field vias: the diagonal dog-bone sites only (centre of each 2 x 2 block of balls)
u5 = [(T(p.GetX()), T(p.GetY())) for p in b.FindFootprintByReference('U5').Pads()]
xs = sorted({round(x, 2) for x, _ in u5}); ys = sorted({round(y, 2) for _, y in u5})
NR.field_via = np.zeros((NR.ny, NR.nx), bool)
for x in xs[:-1]:
    for y in ys[:-1]:
        i, j = int(round((y + 0.4) / G)), int(round((x + 0.4) / G))
        NR.field_via[i, j] = True
# ... and anywhere in the ball-free strip between the field's north edge and ball row A (house 0.45 / 0.2 field via:
# no ball there, so no pad to wick into; the router checks 0.10 mm copper clearance and 0.5 mm hole to hole)
if STAGE == 'cam':
    NR.field_via |= (Y > FIELD[1] + 0.3) & (Y < min(ys) - 0.55)
# ... and, with ESTRIP=1, in the ball-free strip east of ball column 16 (rest stage: 22 east lines change layer there,
# staggered at 0.45 / 0.2, instead of at 0.8 mm spacing on the field edge)
if os.environ.get('ESTRIP') == '1':
    NR.field_via |= (X > max(xs) + 0.55) & (X < FIELD[2] - 0.3) & (Y > FIELD[1] + 0.3) & (Y < FIELD[3] - 0.3)


def box(bxs):
    m = np.zeros((NR.ny, NR.nx), bool)
    for x0, y0, x1, y1 in bxs:
        m |= (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
    return m


# holds: corridors of later stages, all layers (copper there now would wall them off, the lesson of the FIFO stage)
HOLDS = {
    'cam':   [(18.5, 23.3, 29.4, 39.5)],          # SDRAM corridor west of the field, south of U12 + R63 / R64
    'sdram': [],
    'rest':  [],
}[STAGE]
# HOLD=x0,y0,x1,y1;... : extra holds for this call only (keeps a group out of the space the next group needs)
HOLDS = HOLDS + [tuple(map(float, h.split(','))) for h in os.environ.get('HOLD', '').split(';') if h]
FIELD_BOX = [FIELD]
infield = box(FIELD_BOX)
fok = {L1: infield, L3: infield}
if os.environ.get('FIELD_L6', '1') == '1':
    fok[L4] = infield
blk = box(HOLDS + list(reserves.CLK_LANE)) if HOLDS else box(list(reserves.CLK_LANE))
if HOLDS:
    reserves.mark(NR.R, [(L, bx) for L in (L3, L4) for bx in HOLDS], value=-2)
LC = {L1: 1.0, L3: 1.05, L4: 1.5}
if os.environ.get('LC'):                         # e.g. LC=2,1,1.5 (L1, L3, L6)
    LC = dict(zip((L1, L3, L4), map(float, os.environ['LC'].split(','))))
# camera: in the band between the bus 0R row's south pads (y 16.93) and the field edge (y 18.4), vertical moves only.
# Each line then enters its 0R pad straight from the south, and does its sideways travel in the ball-free strip of the
# field, where the 0.10 mm rule packs lines at 0.2 mm pitch; a line running sideways under the row would seal off the
# pads of every line after it (camera trial 4: D0_F did exactly that).
if STAGE == 'cam' and os.environ.get('VBAND', '1') == '1':
    NR.band_dirs = True
    NR.hband = np.zeros((NR.ny, NR.nx), bool)
    NR.vband = box([(28.75, 16.95, 39.2, 18.4)])
VIA = float(os.environ.get('VIA', '1.0'))


PB = tuple(map(float, os.environ['PADBOX'].split(','))) if os.environ.get('PADBOX') else (0, 0, 80, 60)


def padlist(n):                                   # on-board pads only (parts parked off the board are placed later);
    # PADBOX=x0,y0,x1,y1 limits this call to the pads in the box (a net joined in two groups, e.g. INITN's pull-up now,
    # its far test point with the north group)
    return [(T(p.GetX()), T(p.GetY())) for f in b.GetFootprints() for p in f.Pads()
            if p.GetNetname() == n and PB[0] < T(p.GetX()) < PB[2] and PB[1] < T(p.GetY()) < PB[3]]


def done_(n):
    comp = NR.components(b.GetNetcodeFromNetname(n))
    ids = {next((comp[L][R.ij(x, y)] for L in (L1, L3, L4) if comp[L][R.ij(x, y)]), 0) for x, y in padlist(n)}
    return len(ids) == 1 and 0 not in ids


if os.environ.get('PROBE'):                       # debug: PROBE=x,y prints the first net's L1 map at that point
    px, py = map(float, os.environ['PROBE'].split(','))
    dist_, ok_, via_ = NR.maps(b.GetNetcodeFromNetname(NETS[0]), 0.2, 0.2, fok, blk, 0.2, [])
    print('PROBE', {L: (round(float(dist_[L][R.ij(px, py)]), 3), bool(ok_[L][R.ij(px, py)])) for L in NR.layers})
t0 = time.time()
for n in NETS:
    pads = padlist(n)
    if len(pads) < 2:
        continue
    m = float(os.environ.get('WIN', '4'))         # search window: the pads' bounding box + WIN mm
    xs_, ys_ = [x for x, _ in pads], [y for _, y in pads]
    NR.window = box([(min(xs_) - m, min(ys_) - m, max(xs_) + m, max(ys_) + m)])
    out = NR.route(n, 0.2, wmin=0.2, clr=0.2, via_cost=VIA, layer_cost=LC, field_ok=fok, l1_block=blk, step=1,
                   pads=pads, log=print if os.environ.get('DEBUG') else (lambda m: None))
    L = sum(float(np.hypot(s[1][0] - s[0][0], s[1][1] - s[0][1])) for _, s, _ in out)
    print(f'  {n:16s} +{L:5.1f} mm {"" if done_(n) else "OPEN"}', flush=True)
fail = [n for n in NETS if len(padlist(n)) >= 2 and not done_(n)]
print(f'routed {len(NETS) - len(fail)}/{len(NETS)} in {time.time() - t0:.0f}s; failed {",".join(fail)}')
b.Save(dst)
