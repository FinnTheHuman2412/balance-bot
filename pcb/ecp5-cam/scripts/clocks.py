"""Routing stage 2: clocks, by Claude, before anything else gets the space (pcb/CLAUDE.md routing procedure step 2).

usage: pvenv/bin/python scripts/clocks.py board.kicad_pcb   (in place; after the power stage, pdn4.py)

Every net of the Clock class gets (the USB pair is drawn by usb.py, before power):
  - 0.2 mm on L1, directly over the solid L2 GND: its return current runs in L2 right under it. L4 only where L1 has
    no path at all (via cost 4, L4 cost 3 per mm against 1 on L1), because an L4 track returns in L3 (power planes,
    split) and every via is a return-path discontinuity.
  - 0.3 mm to every other SIGNAL (the dru's "Clock spacing"; 0.2 mm to power / GND, which are AC ground), so the
    stage-5 L1 GND pour fills in beside it as the guard. route.py's clr_sig does this; a piece that cannot make it
    escapes at 0.2 mm within 1.2 mm of the net's pads / in the fan-out band round the field, and is logged. Exceptions,
    each a dru rule: the lane (E-CLK-2), a clock's own chain (E-CLK-3, CHAINS below), two escapes (E-CLK-4).
  - inside the BGA field the 0.10 mm field geometry (route.py does that by itself).
The series resistors sit at each driver (R37 X1, R61 sensor PCLK, R51 FPGA SDRAM_CLK, R94 FT2232H CLKOUT, R26 CCLK),
except R60: its driver U11 (XCLK buffer) is ~30 mm of track away, R60 sits at the camera header (review item, stage 2b).

Shortest / most sensitive first: the 12 MHz crystal (pA-level drive, every mm adds stray C), then the oscillator and the
camera clocks, SDRAM clock + feedback, FIFO clock, configuration clock.
Test points TP10 / TP11 (CAM_XCLK / CAM_PCLK_F) already hang off R60.2 / R61.2 through one via each (usb.py).
All clock copper is locked at the end.
"""
import sys

import numpy as np
import pcbnew

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from rast import Raster, L1, L4, G, tomm, OX, OY   # noqa: E402
from route import NetRouter                        # noqa: E402
import reserves                                    # noqa: E402

FIFO_STRIP = (28.2, 39.8, 54.0, 41.25)
FIFO_CORR = (51.8, 28.6, 54.1, 45.0)
XTAL_GAP = (52.4, 50.7, 53.5, 54.95)
# order matters where nets share an exit: CAM_XCLK_F before CAM_XCLK_BUF (U11.2 can only leave north, between U11.4 and
# U11.5; routed first, CAM_XCLK_BUF takes that exit and strands it, and holding the exit for it sends CAM_XCLK_BUF the
# long way anyway); CAM_PCLK / _F, then CLK_25M, before CAM_XCLK_BUF: the strip between the 0R row
# (y 16.4) and the finger ends (y 17.85) holds one track west, and it goes to the FPGA's master clock (jitter on it
# reaches every PLL output). CAM_XCLK_BUF then crosses on L4 over the unbroken +3V3 plane on L3 (y 14.5-16.3).
# CLK_25M right after its source: it has its own lane (CLK_LANE), and routed later its exits round R37 and ball C8
# depend on how the camera clocks happened to go (with the 0.3 mm signal spacing it was pushed out of the lane).
ORDER = ['FT_OSCI', 'FT_OSCO', 'OSC_OUT', 'CLK_25M', 'CAM_PCLK', 'CAM_PCLK_F', 'CAM_XCLK_F', 'CAM_XCLK_BUF', 'CAM_XCLK',
         'SDRAM_CLK_FPGA', 'SDRAM_CLK', 'SDRAM_CLK_FB', 'FIFO_CLKOUT', 'FIFO_CLK', 'CCLK', 'FLASH_CLK']
SKIP_PADS = set()
CLR = 0.2       # to power / GND (Power class clearance)
CLR_SIG = 0.3   # to every other signal: the dru's "Clock spacing" rule (crosstalk margin, pcb/CLAUDE.md clock routing)
OWN_RESERVE = {'FT_OSCI': XTAL_GAP, 'FT_OSCO': XTAL_GAP, 'FIFO_CLKOUT': FIFO_STRIP, 'FIFO_CLK': FIFO_STRIP}
if len(sys.argv) > 2:
    ORDER = sys.argv[2].split(',')

b = pcbnew.LoadBoard(sys.argv[1])
R = Raster(b)
R.add_zones()
NR = NetRouter(R, b)


def block(boxes):
    m = np.zeros_like(R.occ[L1], bool)
    for (x0, y0, x1, y1) in boxes:
        m[int(y0 / G):int(y1 / G) + 1, int(x0 / G):int(x1 / G) + 1] = True
    return m


# Escape vias (mechanism kept, currently unused). CLK_25M (ball C8, a PCLK input, so it cannot be re-pinned freely)
# leaves the BGA's top row on a 0.10 mm L1 finger that ends at y 17.85 under the 0R row: no L1 path onwards (the
# fingers are on a 0.4 mm pitch). It gets a 0.45 mm via on its own finger just inside the field (0.125 mm to the
# neighbouring 0.10 mm fingers, the field rule), the finger above it is removed (no stub), and it drops to L4 only
# as far as the first via site outside the field (~1.5 mm), then back to L1.
# (CAM_XCLK_F had the same problem on A12 and was re-pinned to A15 instead: clk_prep.py.)
ESC = {}   # was {'CLK_25M': (40.0, 18.9)}; with CLK_LANE (reserves.py) ball C8's finger runs straight north into the lane
# L1 corridors inside the field (route.py shuts the field by default): CAM_XCLK_F leaves ball A15 north-east, above
# row A and east of A14's finger, to the field's east edge.
L1_FIELD = {'CAM_XCLK_F': (44.85, 18.4, 50.6, 21.95)}   # to the pad edge (raster)
for name, (ex, ey) in ESC.items():
    if name not in ORDER:
        continue
    net = b.GetNetcodeFromNetname(name)
    for t in list(b.GetTracks()):
        if t.GetNetCode() != net or t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() != pcbnew.F_Cu:
            continue
        s_, e_ = t.GetStart(), t.GetEnd()
        xs, ys, xe, ye = tomm(s_.x) - OX, tomm(s_.y) - OY, tomm(e_.x) - OX, tomm(e_.y) - OY
        if abs(xs - ex) > 0.01 or abs(xe - ex) > 0.01:
            continue
        if max(ys, ye) <= ey + 0.01:                   # wholly north of the via: the stub to remove
            b.Delete(t)
        elif min(ys, ye) < ey:                         # crosses the via line: cut it there
            if ys < ye:
                t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(OX + ex), pcbnew.FromMM(OY + ey)))
            else:
                t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(OX + ex), pcbnew.FromMM(OY + ey)))
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(OX + ex), pcbnew.FromMM(OY + ey)))
    v.SetWidth(pcbnew.FromMM(0.45)); v.SetDrill(pcbnew.FromMM(0.2)); v.SetNetCode(net); b.Add(v)
if ESC:
    R = Raster(b); R.add_zones(); NR = NetRouter(R, b)

# Clock chains: nets joined through a series part (R37, R61, R60 / U11, R51 / R56, R26, R94) or the crystal. The dru's
# "Clock to its own chain" (E-CLK-3) allows 0.2 mm between members, so the router's clr_sig skips them too.
CHAINS = [('FT_OSCI', 'FT_OSCO'),
          ('OSC_OUT', 'CLK_25M'),
          ('CAM_PCLK', 'CAM_PCLK_F'),
          ('CAM_XCLK_F', 'CAM_XCLK_BUF', 'CAM_XCLK'),
          ('SDRAM_CLK_FPGA', 'SDRAM_CLK', 'SDRAM_CLK_FB'),
          ('CCLK', 'FLASH_CLK'),
          ('FIFO_CLKOUT', 'FIFO_CLK')]

# CLK_LANE is 0.64 mm wide (0.2 track + 0.2 each side), between the camera 0R row and the BGA's top finger ends: it
# cannot give the 0.3 mm clock-to-signal spacing without moving that row again. CLK_25M keeps 0.2 mm inside it only
# (exception E-CLK-2, dru rule "25 MHz clock in CLK_LANE"); everywhere else it keeps 0.3 mm.
LANE_WAIVE = {'CLK_25M': list(reserves.CLK_LANE)}

NET_HOLD = {}   # per-net extra L1 holds (boxes), none needed at present
# Per-net L4 holds (boxes; the cells are marked for this net's route only, then freed). CAM_XCLK_F: keep U11.4's
# escape free for CAM_XCLK_BUF, which routes later: its only way out of the SOT-23 is a via just east of the pin
# (54.3, 21.9) and an L4 run NE. With the 0.3 mm clock-to-signal spacing CAM_XCLK_F otherwise takes that L4 diagonal.
NET_HOLD4 = {'CAM_XCLK_F': [(53.8, 21.2, 55.4, 22.7)]}

report = []
for name in ORDER:
    net = b.GetNetcodeFromNetname(name)
    pads = [(tomm(p.GetPosition().x) - OX, tomm(p.GetPosition().y) - OY)
            for f in b.GetFootprints() if f.GetReference() not in SKIP_PADS for p in f.Pads() if p.GetNetCode() == net]
    blk = block([r for r in (FIFO_STRIP, FIFO_CORR, XTAL_GAP) if r != OWN_RESERVE.get(name)]
                + ([] if name == 'CLK_25M' else reserves.CLK_LANE)      # the lane north of the BGA is CLK_25M's
                + NET_HOLD.get(name, []))
    fok = {}
    if name in ESC:                  # route.py shuts the whole field; open L4 only from the escape via to the field edge
        ex, ey = ESC[name]
        Yg, Xg = np.mgrid[0:NR.ny, 0:NR.nx]
        fok = {L4: (np.abs(Xg * G - ex) <= 0.35) & (Yg * G <= ey + 0.3)}
    if name in L1_FIELD:
        x0, y0, x1, y1 = L1_FIELD[name]
        Yg, Xg = np.mgrid[0:NR.ny, 0:NR.nx]
        fok[L1] = (Xg * G >= x0) & (Xg * G <= x1) & (Yg * G >= y0) & (Yg * G <= y1)
    NR.relax_extra = {b.GetNetcodeFromNetname(n) for ch in CHAINS if name in ch for n in ch if n != name}
    NR.waive = None
    if name in LANE_WAIVE:
        Yg, Xg = np.mgrid[0:NR.ny, 0:NR.nx]
        NR.waive = np.zeros((NR.ny, NR.nx), bool)
        for x0, y0, x1, y1 in LANE_WAIVE[name]:
            NR.waive |= (Xg * G >= x0) & (Xg * G <= x1) & (Yg * G >= y0) & (Yg * G <= y1)
    reserves.mark(NR.R, [(L4, bx) for bx in NET_HOLD4.get(name, [])], value=-2)
    out = NR.route(name, 0.2, wmin=0.2, clr=CLR, clr_sig=CLR_SIG, via_cost=4.0, layer_cost={L1: 1.0, L4: 3.0}, l1_block=blk, pads=pads,
                   field_ok=fok,
                   step=1 if name in ('FT_OSCI', 'FT_OSCO', 'FIFO_CLKOUT', 'CLK_25M', 'CAM_XCLK_BUF') else 2)   # CLK_25M: the lane's centreline is y 16.65, off the 0.1 grid; CAM_XCLK_BUF: its gaps past U11 and the header are off it too
    NR.R.occ[L4][NR.R.occ[L4] == -2] = 0
    L = {L1: 0.0, L4: 0.0}
    for lay, seg, w in out:
        L[lay] += float(np.hypot(seg[1][0] - seg[0][0], seg[1][1] - seg[0][1]))
    nv = sum(1 for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == net)
    report.append((name, L[L1], L[L4], nv))
    print(f'{name:15s} L1 {L[L1]:5.1f} mm  L4 {L[L4]:5.1f} mm  vias {nv}')

codes = {b.GetNetcodeFromNetname(n) for n in ORDER}
lock = 0
for t in b.GetTracks():
    if t.GetNetCode() in codes:
        t.SetLocked(True); lock += 1
print('locked clock tracks / vias:', lock)
# label the lane for the dru (E-CLK-2: CLK_25M keeps 0.2 mm to its neighbours only inside it)
# (0.6 mm longer at each end than the router's lane: a segment that starts in the lane and turns just past its end
# must still count as "enclosed"; past that the router kept 0.3 mm anyway)
for nm, (x0, y0, x1, y1) in zip(('CLK_LANE', 'CLK_LANE_RISER'), reserves.CLK_LANE):
    reserves.add_rule_area(b, nm, (x0 - 0.6, y0, x1 + 0.6, y1) if nm == 'CLK_LANE' else (x0, y0, x1, y1))
b.Save(sys.argv[1])
