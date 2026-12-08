"""Stage 2d (routing step 1, power): the rails that stay tracks, after the planes (pdn.py) and L4 pours (pdn3.py).

usage: pvenv/bin/python scripts/pdn2.py board.kicad_pcb [net,net]   (in place; the board must sit in the project folder)

Planes / pours already carry GND (L2), +3V3 / +1V1 (L3), +5V / VBUS_F / +1V8_FT (L4). What is left is short or
low-current, routed here by route.py one rail at a time:
  VBUS, +5V_EXT   0.8 mm   connector -> fuse / OR-ing diode; fused at 1.1 A. House table >= 0.4 mm at 1 A; 0.8 halves
                           the drop and matches the pour corridors they feed.
  +2V5A (VCCAUX)  0.5 mm   first of the local rails: its G11 / L7 balls are boxed in by 1V1 / 3V3 vias, so it is the
                           one rail allowed 0.10 mm on L4 inside the BGA field (rule exception E-PDN-3).
  the rest        0.5 mm   Power class minimum; 10-100 mA each.
  +1V8_FT         0.5 mm   only the caps to their pins on L1 (the pins already reach the L4 pour by via).
Necks only where a track enters a pad (route.py, within 1 mm of its own pad) or in the BGA field. L4 is preferred
(1.0 vs 1.3 on L1) so that L1 over the unbroken L2 stays free for the clocks and the SDRAM bus.
"""
import sys

import numpy as np
import pcbnew

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from rast import Raster, L1, L4, G          # noqa: E402
from route import NetRouter                 # noqa: E402
import reserves                                # noqa: E402  (signal lanes the power stage leaves free)

b = pcbnew.LoadBoard(sys.argv[1])
R = Raster(b)
R.add_zones()                                  # L1 / L4 pours: obstacles for others, connected copper for their own net
NR = NetRouter(R, b)
reserves.power_reserve(R)
blk = np.zeros_like(R.occ[L1], bool)          # L1 reserves (FIFO strip / corridor, crystal gap): L4 may pass under
for (x0, y0, x1, y1) in [(28.2, 39.8, 54.0, 41.25), (51.8, 28.6, 54.1, 45.0), (52.4, 50.7, 53.5, 54.95)]:
    blk[int(y0 / G):int(y1 / G) + 1, int(x0 / G):int(x1 / G) + 1] = True

# The 0.8 mm input rails first: they need the widest corridor and have the furthest to go (J1/J6 at the right
# edge to the three bucks at the bottom-left), so they get first pick of L4 along the bottom of the board.
# Then the local rails, which only have to reach their own few parts.
# FB3 (+3V3_PHY) and FB4 (+3V3_PLL) leave the pocket under U7's bottom row through one gap between the +5V corridor
# and VBUS_F; C13 (USB_SHIELD) moved to J1 on 2026-12-08 so that both fit at full Power-class width.
# +3V3_PLL then +3V3_PHY go first: FB4 / FB3 sit deepest in the pocket and share its one way out (L4, between the +5V
# corridor and VBUS_F). PLL first takes the outer lane along the board edge, PHY the inner one; the other order, or any
# rail routed before them, takes the lane and strands one.
# VBUS (J1's own pins to the fuse, 7 mm) goes before them so their detours round J1 leave it alone.
PLAN = [('VBUS', 0.8), ('+3V3_PLL', 0.5), ('+3V3_PHY', 0.5), ('+5V_EXT', 0.8), ('+2V5A', 0.5), ('+2V5', 0.5),
        ('USB_SHIELD', 0.5), ('+1V8_FT', 0.5), ('+3V3_OSC', 0.5), ('+3V3_CAM', 0.5),
        ('+2V8', 0.5)]
FINE = ('+1V8_FT', '+3V3_PHY', '+3V3_PLL')    # FT2232H pins: 0.5 pitch on x.x5 centres -> 0.05 mm grid
if len(sys.argv) > 2:                          # net[:width],net[:width],...  -> that order, those widths
    PLAN = [(t.split(':')[0], float(t.split(':')[1]) if ':' in t else dict(PLAN)[t]) for t in sys.argv[2].split(',')]
# Temporary keep-outs (layer, box) while one net routes, so it leaves room for a later one. USB_SHIELD's only way from
# C13 / R12 to J1's left shield tab is a via beside C13, then L4 west between the +5V corridor and the VBUS_F arm and
# straight into the tab (a plated slot, so on L4 too): +3V3_PLL / +3V3_PHY, routed earlier, must leave that strip alone.
USB_LANE = [(L4, (54.0, 48.2, 57.8, 52.1)), (L1, (56.9, 48.0, 57.7, 48.9)),
            (L1, (54.2, 52.5, 63.8, 58.4))]   # L1 under J1's shell: only the shield's own tab-to-tab link
HOLD = {'+3V3_PLL': USB_LANE, '+3V3_PHY': USB_LANE}
# +2V5A drop (exception E-CLK-2): C59.1 -> 0.45 / 0.2 via in TOP_DROP, between CLK_LANE and the finger ends, where a
# 0.6 mm via no longer fits; route.py (0.6 mm vias only) then carries it on L4 into the G11 escape as before.
_v = b.GetNetcodeFromNetname('+2V5A')
_c59 = next(p for p in b.FindFootprintByReference('C59').Pads() if p.GetNumber() == '1')
_cx, _cy = _c59.GetPosition().x / 1e6 - 100, _c59.GetPosition().y / 1e6 - 100
R.add_track(L1, [(_cx, _cy), (41.3, 17.33)], 0.5, _v)
R.add_via(41.3, 17.33, 0.225, 0.1, _v)
for net, w in PLAN:
    held = []
    for (lay, (x0, y0, x1, y1)) in HOLD.get(net, []):
        sl = (slice(int(y0 / G), int(y1 / G) + 1), slice(int(x0 / G), int(x1 / G) + 1))
        free = R.occ[lay][sl] == 0
        R.occ[lay][sl][free] = -1; held.append((lay, sl, free))
    fo = {L4: True} if net == '+2V5A' else {}          # VCCAUX balls G11 / L7 escape on L4 between the vias
    wmin = 0.2 if net in FINE else 0.25   # FT2232H LQFP pins: 0.5 pitch, 0.2 gaps
    out = NR.route(net, w, wmin=wmin, clr=0.2, via_cost=1.5, layer_cost={L1: 1.6 if w > 0.6 else 1.3, L4: 1.0}, field_ok=fo, l1_block=blk,
                   step=1 if net in FINE else 2)
    for lay, sl, free in held:
        R.occ[lay][sl][free] = 0
    necks = sorted({round(t[2], 2) for t in out if t[2] < w})
    L = sum(np.hypot(t[1][1][0] - t[1][0][0], t[1][1][1] - t[1][0][1]) for t in out)
    print(f'{net:10s} {len(out):3d} segs {L:6.1f} mm  necks {necks}')
b.Save(sys.argv[1])
