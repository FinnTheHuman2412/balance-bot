"""Stage 2e (routing step 1, power): connect the last stranded plane / pour pads, then lock every power route.

usage: pvenv/bin/python scripts/pdn4.py board.kicad_pcb   (in place; after pdn2.py, refill and pdn3.py --stitch)

A pad on a plane / pour net is "stranded" when the copper it sits on (L1 or L4) holds no via and no plated hole of its
net, so nothing takes it down to its plane: the caps whose own stitching via found no spot (pdn.py prints them), U7.12
whose short to C96 is fenced off from the +1V8_FT pour by U7's GND vias, R49.1 next to the VBUS_F pour. Each one gets
the shortest path (A*, route.py) to the nearest same-net copper that does have one, 0.4 mm (house minimum for power,
these carry a decoupling cap's current or less) necking to 0.2 only at pads.

Then J1's shield tabs: they are plated slots, and the router treats them as their bounding box, so a track can end in a
corner of the box that the oval copper doesn't cover. Such an end is extended onto the slot's centre line.

Last, every track / via of a power net is locked, so the signal stages (and Freerouting) can't move them.
"""
import sys

import numpy as np
import pcbnew

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from rast import Raster, L1, L4, G, tomm, OX, OY   # noqa: E402
import route                                       # noqa: E402
from route import NetRouter                        # noqa: E402
import reserves                                # noqa: E402  (signal lanes the power stage leaves free)

PLANE = ['GND', '+3V3', '+1V1', '+5V', 'VBUS_F', '+1V8_FT']
POWER = PLANE + ['VBUS', '+5V_EXT', '+2V5A', '+2V5', 'USB_SHIELD', '+3V3_PLL', '+3V3_PHY', '+3V3_OSC', '+3V3_CAM',
                 '+2V8', '+1V2', '+1V8']

b = pcbnew.LoadBoard(sys.argv[1])
R = Raster(b)
R.add_zones()
NR = NetRouter(R, b)
reserves.power_reserve(R)
blk = np.zeros_like(R.occ[L1], bool)          # same L1 reserves as pdn2.py
for (x0, y0, x1, y1) in [(28.2, 39.8, 54.0, 41.25), (51.8, 28.6, 54.1, 45.0), (52.4, 50.7, 53.5, 54.95)]:
    blk[int(y0 / G):int(y1 / G) + 1, int(x0 / G):int(x1 / G) + 1] = True


def xy(p):
    return tomm(p.GetPosition().x) - OX, tomm(p.GetPosition().y) - OY


fixed, left = [], []
for name in PLANE:
    net = b.GetNetcodeFromNetname(name)
    if net <= 0:
        continue
    pads = [(f, p) for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == net]
    for _ in range(len(pads)):
        comp = NR.components(net)

        def cid(x, y):
            i, j = R.ij(x, y)
            return comp[L1][i, j] or comp[L4][i, j]
        anchors = {cid(x, y) for (x, y, r, rd, n) in R.vias if n == net}
        anchors |= {cid(*xy(p)) for f, p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH}
        anchors.discard(0)
        stranded = [(f, p) for f, p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and cid(*xy(p)) not in anchors
                    and f'{f.GetReference()}.{p.GetNumber()}' not in left]
        if not stranded:
            break
        f, p = stranded[0]
        c = cid(*xy(p))
        padbox = []
        for f2, p2 in pads:
            bb = p2.GetBoundingBox()
            padbox.append(((tomm(bb.GetLeft()) + tomm(bb.GetRight())) / 2 - OX, (tomm(bb.GetTop()) + tomm(bb.GetBottom())) / 2 - OY,
                           tomm(bb.GetWidth()) / 2, tomm(bb.GetHeight()) / 2))
        route.S = 1
        dist, ok, via = NR.maps(net, 0.2, 0.2, {}, blk, 0.4, padbox)
        target = {L: np.isin(comp[L], list(anchors)) for L in (L1, L4)}
        starts = [(L, i, j) for L in (L1, L4) for (i, j) in np.argwhere(comp[L] == c)]
        for (L, i, j) in starts:
            ok[L][i, j] = True
        for L in (L1, L4):
            ok[L] |= target[L]
        path = NR.astar(starts, target, ok, via, 1.5, {L1: 1.0, L4: 1.0})
        tag = f'{f.GetReference()}.{p.GetNumber()} {name}'
        if path is None:
            left.append(f'{f.GetReference()}.{p.GetNumber()}')
            print(f'  {tag}: NO PATH')
            continue
        out = NR.emit(path, net, dist, 0.4, 0.2, 0.2)
        L = sum(np.hypot(t[1][1][0] - t[1][0][0], t[1][1][1] - t[1][0][1]) for t in out)
        nv = sum(1 for k in range(1, len(path)) if path[k][0] != path[k - 1][0])
        fixed.append(f'{tag} {L:.1f} mm {nv} via')
print('connected:', fixed)
print('still stranded:', left)

# U7.12 + C96.1 (+1V8_FT, joined on L1): U7's GND vias fence the pour's east edge and the only via spot is just inside
# the tail of the FIFO corridor's L1 reserve, past U7's last FIFO pin (y 44.25), so A* (which honours the reserve) can't
# use it. Placed by hand: via above C96.1 (0.1 mm web to its pad), L4 diagonally to the pour's corner below U7's GND vias.
if 'U7.12' in left:
    net = b.GetNetcodeFromNetname('+1V8_FT')
    R.add_track(L1, [(52.92, 45.75), (52.85, 44.95)], 0.4, net)
    R.add_via(52.85, 44.95, 0.3, 0.15, net)
    R.add_track(L4, [(52.85, 44.95), (50.5, 48.3), (49.9, 48.9)], 0.4, net)
    left = [r for r in left if r not in ('U7.12', 'C96.1')]
    print('U7.12 / C96.1 +1V8_FT: by hand, 1 via')


# C59.2 / C60.2 (VCCAUX caps at the BGA's top and bottom edge, GND side): boxed in by fan-out stubs at 0.4 mm pitch,
# no 0.6 mm via fits and A* (0.2 mm general minimum) finds nothing. Both are placed with BGA-field geometry:
#   C59.2: 0.2 mm track between the FTDI_TXD / FTDI_RTS_N stubs to a 0.45 / 0.2 via just inside BGA_FIELD.
#   C60.2: 0.15 mm up the free lane between the +3V3 via and FLASH_IO2 to the GND ball-T5 via, 4 mm (~4 nH: weak, so
#          C60 is the one VCCAUX cap whose loop misses the 2 mm target; logged in requirements.md).
gnd = b.GetNetcodeFromNetname('GND')
if 'C59.2' in left:
    R.add_track(L1, [(43.68, 17.2), (44.0, 17.6), (44.0, 18.75)], 0.2, gnd)
    R.add_via(44.0, 18.75, 0.225, 0.1, gnd)
    left.remove('C59.2'); print('C59.2 GND: by hand, 1 via (0.45)')
if 'C60.2' in left:
    R.add_track(L1, [(37.8, 38.32), (38.1, 38.0), (38.1, 35.3), (37.6, 34.4)], 0.15, gnd)
    left.remove('C60.2'); print('C60.2 GND: by hand, 4.2 mm to the T5 ball via')
print('still stranded:', left)


# J1 shield tabs: pull track ends that stop in the slot's bounding box onto the slot's centre line.
net = b.GetNetcodeFromNetname('USB_SHIELD')
tabs = [p for f in b.GetFootprints() if f.GetReference() == 'J1' for p in f.Pads() if p.GetNetCode() == net
        and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
ext = 0
for t in list(b.GetTracks()):
    if t.Type() != pcbnew.PCB_TRACE_T or t.GetNetCode() != net:
        continue
    for end in (t.GetStart(), t.GetEnd()):
        for p in tabs:
            if p.GetBoundingBox().Contains(end) and not p.GetEffectiveShape(t.GetLayer()).Collide(pcbnew.VECTOR2I(end), 0):
                c = p.GetPosition(); hh = p.GetSize().y // 2 - p.GetSize().x // 2
                y = min(max(end.y, c.y - hh), c.y + hh)
                s = pcbnew.PCB_TRACK(b); s.SetLayer(t.GetLayer()); s.SetWidth(t.GetWidth()); s.SetNetCode(net)
                s.SetStart(end); s.SetEnd(pcbnew.VECTOR2I(c.x, y)); b.Add(s); ext += 1
print('shield tab ends extended:', ext)

lock = 0
names = b.GetNetsByName()
# + the buck switch nodes: their SW-pin -> inductor stubs come from placement, not from this stage, so POWER misses them
codes = {b.GetNetcodeFromNetname(n) for n in POWER + ['SW_3V3', 'SW_1V1', 'SW_2V5'] if names.has_key(n)} - {-1, 0}
for t in b.GetTracks():
    if t.GetNetCode() in codes:
        t.SetLocked(True); lock += 1
print('locked power tracks / vias:', lock)
b.Save(sys.argv[1])
