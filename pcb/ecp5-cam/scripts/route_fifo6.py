"""6-layer FIFO stage (requirements.md D-6L-6a): route the bank-3 FIFO bus U5 -> U7 and its pull-up / series branches on
L1 / L3 / L6.

As run for the commit (from pcb/ecp5-cam, ~30 s):
  TWO=1 TURN=0.05 <pvenv python> scripts/route_fifo6.py ecp5-cam.kicad_pcb ecp5-cam.kicad_pcb \
    FIFO_D3,FIFO_D2,FIFO_D1,FIFO_D0,FIFO_WR_N,FIFO_RD_N,FIFO_TXE_N,FIFO_RXF_N,FIFO_D7,FIFO_D6,FIFO_D5,FIFO_D4,FIFO_SIWU,FIFO_OE_N,FT_TCK_OFF
then scripts/clk_gnd_vias.py ecp5-cam.kicad_pcb --fifo.
TWO=1: phase 1 routes U5 <-> U7 only (L1 preferred), phase 2 the branches to the resistors (L6 preferred), so the
bus claims the direct corridor first. Order: east group inner-first (D3..D0), then the south tips in U7 pin order.
TURN: mm-equivalent cost per change of direction (NetRouter.turn_cost). DIRS / HOT: trial switches (default off / on).
"""
import sys, time, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pcbnew
from rast import Raster, L1, L3, L4, G
from route import NetRouter
import reserves
src, dst = sys.argv[1], sys.argv[2]
ORDER = sys.argv[3].split(',')
b = pcbnew.LoadBoard(src)
R = Raster(b); R.add_zones(); NR = NetRouter(R, b); NR.band_margin = -0.001; NR.margin = 0.04; NR.band_dirs = os.environ.get('DIRS', '0') == '1'
NR.hot = {ni.GetNetCode() for ni in b.GetNetInfo().NetsByNetcode().values() if ni.GetNetClassName() == 'Clock'}; NR.hot_clr = 0.3
if os.environ.get('HOT', '1') != '1': NR.hot = set()
NR.turn_cost = float(os.environ.get('TURN', '0'))
# keep via centres outside the L4 +2V5 island trunk (power_l4.PATHS, widened to half-width 0.9): a via at the edge
# leaves >= 0.8 mm of the 1.8 mm trunk even with vias on both sides
ISL = [(39.2, 41.8, 0.9), (40.2, 40.4, 0.9), (52.5, 40.4, 0.9), (52.5, 34.6, 0.9), (54.3, 33.2, 0.9)]
Yv, Xv = np.mgrid[0:NR.ny, 0:NR.nx]
NR.via_block = np.zeros((NR.ny, NR.nx), bool)
for (ax, ay, h0), (bx, by, h1) in zip(ISL, ISL[1:]):
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = np.clip(((Xv * G - ax) * dx + (Yv * G - ay) * dy) / L2, 0, 1)
    d = np.hypot(Xv * G - ax - t * dx, Yv * G - ay - t * dy)
    blk_ = d < min(h0, h1)
    if ay == by:     # the east run under the field: vias allowed in a strip along the south (U7) edge only, so they come
        blk_ &= ~((Yv * G - ay) >= 0.55)     # from one side and leave >= 0.9 + 0.55 - 0.5 = 0.95 mm of the 1.8 mm neck
    NR.via_block |= blk_
Yg, Xg = np.mgrid[0:NR.ny, 0:NR.nx]
def box(bxs):
    m = np.zeros((NR.ny, NR.nx), bool)
    for x0, y0, x1, y1 in bxs: m |= (Xg*G >= x0) & (Xg*G <= x1) & (Yg*G >= y0) & (Yg*G <= y1)
    return m
HOLD = [(18.5, 16.8, 29.4, 39.5),          # SDRAM corridor (step 5 / SDRAM stage)
        (4.0, 0.0, 58.0, 17.0), (24.6, 17.0, 35.8, 22.15),   # camera
        (52.4, 50.7, 53.5, 54.95)]          # crystal gap
blk = box(HOLD + list(reserves.CLK_LANE))
reserves.mark(NR.R, [(L, bx) for L in (L3, L4) for bx in HOLD], value=-2)
fok = {L1: box([(29.4, 18.4, 50.6, 38.6)]) & False}
ok_n, fail = 0, []
t0 = time.time()
TWO = os.environ.get('TWO', '0') == '1'
def padlist(n, refs=None):
    return [(pcbnew.ToMM(p.GetX()) - 100, pcbnew.ToMM(p.GetY()) - 100) for f in b.GetFootprints() for p in f.Pads()
            if p.GetNetname() == n and (refs is None or f.GetReference() in refs)]
def done_(n):
    comp = NR.components(b.GetNetcodeFromNetname(n))
    ids = {next((comp[L][R.ij(x, y)] for L in (L1, L3, L4) if comp[L][R.ij(x, y)]), 0) for x, y in padlist(n)}
    return len(ids) == 1 and 0 not in ids
phases = [('main', {'U5', 'U7'}, {L1: 1.0, L3: 1.1, L4: 1.5}), ('branch', None, {L1: 1.4, L3: 1.2, L4: 1.0})] if TWO else \
         [('main', {'U5', 'U7'}, {L1: 1.0, L3: 1.1, L4: 1.5})] if os.environ.get('MAIN') else \
         [('branch', None, {L1: 1.4, L3: 1.2, L4: 1.0})] if os.environ.get('BRANCH') else \
         [('all', None, {L1: 1.0, L3: 1.1, L4: 1.5})]
for ph, refs, lc in phases:
    for n in ORDER:
        pads = padlist(n, refs)
        if len(pads) < 2:
            continue
        out = NR.route(n, 0.2, wmin=0.2, clr=0.2, via_cost=2.0, layer_cost=lc, l1_block=blk, step=1, pads=pads, log=lambda m: None)
        L = sum(float(np.hypot(s[1][0]-s[0][0], s[1][1]-s[0][1])) for _, s, _ in out)
        if out: print(f'  {ph:6s} {n:12s} +{L:5.1f} mm', flush=True)
for n in ORDER:
    d = done_(n); ok_n += d
    if not d: fail.append(n)
print(f'routed {ok_n}/{len(ORDER)} in {time.time()-t0:.0f}s; failed {fail}')
b.Save(dst)
