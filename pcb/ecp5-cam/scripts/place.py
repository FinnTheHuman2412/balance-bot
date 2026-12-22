#!/usr/bin/python3
"""ecp5-cam rev A: board outline, mounting holes, fiducials, BGA rule area and component placement.
Board-relative mm, origin O = (100, 100), y down, 80 x 60 mm (requirements.md §7).

Approach:
  1. Fixed anchors (holes, connectors, ICs) at hand-chosen positions; the WHY is in requirements.md §7.
  2. Every passive gets a TARGET: the pad it serves (decoupling cap -> a power pin of its IC; series
     resistor -> the driver end; pull-up -> the pin it pulls). Explicit targets/positions for the ones
     where the rule matters (clock series resistors, BGA ring caps).
  3. A legaliser puts each part at the free spot nearest its target (courtyard boxes + 0.15 mm, keepout
     circles round the holes, 0.5 mm from the edge), trying the preferred rotation first.
Idempotent: re-run on a synced board to re-place everything.
Usage: /usr/bin/python3 scripts/place.py ecp5-cam.kicad_pcb
"""
import math
import re
import sys

import pcbnew

PCB = sys.argv[1]
b = pcbnew.LoadBoard(PCB)
OX, OY, W, H = 100.0, 100.0, 80.0, 60.0
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
FPS = {f.GetReference(): f for f in b.GetFootprints()}
GAP = 0.15                                         # courtyard-to-courtyard gap the legaliser keeps

# ---------------------------------------------------------------- outline
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcbnew.Edge_Cuts:
        b.Delete(d)
r = pcbnew.PCB_SHAPE(b); r.SetShape(pcbnew.SHAPE_T_RECT)
r.SetStart(P(0, 0)); r.SetEnd(P(W, H)); r.SetLayer(pcbnew.Edge_Cuts); r.SetWidth(mm(0.1)); b.Add(r)

# ---------------------------------------------------------------- BGA rule area (see ecp5-cam.kicad_dru)
for z in list(b.Zones()):
    if z.GetZoneName() == 'BGA_FIELD':
        b.Delete(z)
U5X, U5Y = 40.0, 28.0
FL, FT = 10.6, 9.6     # BGA_FIELD half-size: left/right/bottom, top (camera side is tighter). Shared with bga.py
z = pcbnew.ZONE(b)
z.SetIsRuleArea(True); z.SetZoneName('BGA_FIELD')
for k in ('Tracks', 'Vias', 'Pads', 'CopperPour', 'Footprints'):
    getattr(z, 'SetDoNotAllow' + k)(False)
ls = pcbnew.LSET(); [ls.AddLayer(L) for L in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu)]
z.SetLayerSet(ls)
ol = z.Outline(); ol.NewOutline()
for x, y in ((-FL, -FT), (FL, -FT), (FL, FL), (-FL, FL)):   # escapes + decoupling band (see FL/FT below)
    ol.Append(mm(OX + U5X + x), mm(OY + U5Y + y))
b.Add(z)

# ---------------------------------------------------------------- legaliser state
rects, circles = [], []          # placed courtyard boxes (x0,y0,x1,y1) per side, keepout circles (x,y,r)
EDGE_OK = {'J1', 'J3', 'J4', 'J5'}  # connectors whose body is meant to reach the edge

def crt(f):
    side = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
    c = f.GetCourtyard(side)
    bb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False, False)
    return (tomm(bb.GetLeft()) - OX, tomm(bb.GetTop()) - OY, tomm(bb.GetRight()) - OX, tomm(bb.GetBottom()) - OY)

def fits(f, box, back):
    x0, y0, x1, y1 = box
    if f.GetReference() not in EDGE_OK and (x0 < 0.5 or y0 < 0.5 or x1 > W - 0.5 or y1 > H - 0.5):
        return False
    for (a0, b0, a1, b1, bk) in rects:
        if bk == back and x0 < a1 + GAP and x1 > a0 - GAP and y0 < b1 + GAP and y1 > b0 - GAP:
            return False
    if not back:
        for (cx, cy, cr) in circles:
            nx, ny = min(max(cx, x0), x1), min(max(cy, y0), y1)
            if (nx - cx) ** 2 + (ny - cy) ** 2 < cr ** 2:
                return False
    return True

def put(ref, x, y, rot=0, back=False, lock=False, force=False):
    f = FPS[ref]
    if f.IsFlipped() != back:
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    f.SetOrientationDegrees(rot); f.SetPosition(P(x, y))
    box = crt(f)
    if not force and not fits(f, box, back):
        hit = [r for r in rects if r[4] == back and box[0] < r[2] + GAP and box[2] > r[0] - GAP and box[1] < r[3] + GAP and box[3] > r[1] - GAP]
        print('  hits', [tuple(round(v, 2) for v in r[:4]) for r in hit])
        print(f'COLLIDES: {ref} at ({x},{y}) rot {rot}, box {tuple(round(v, 2) for v in box)}')
    rects.append(box + (back,)); f.SetLocked(lock); PLACED.add(ref)

def near(ref, tx, ty, rots=(0, 90), back=False, rmax=22.0):
    """Free spot nearest (tx, ty): rings of 0.25 mm, every rotation in rots tried at each point."""
    f = FPS[ref]
    if f.IsFlipped() != back:
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    step = 0.25
    for k in range(int(rmax / step) + 1):
        pts = [(0, 0)] if k == 0 else sorted(
            {(round(k * step * math.cos(t), 2), round(k * step * math.sin(t), 2))
             for t in [2 * math.pi * i / (8 * k) for i in range(8 * k)]})
        for dx, dy in pts:
            for rot in rots:
                f.SetOrientationDegrees(rot); f.SetPosition(P(tx + dx, ty + dy))
                box = crt(f)
                if fits(f, box, back):
                    rects.append(box + (back,)); PLACED.add(ref)
                    return
    print(f'NO SPOT: {ref} within {rmax} mm of ({tx:.1f},{ty:.1f})'); FAILED.append(ref)

def pad_xy(ref, num=None, net=None):
    f = FPS[ref]
    for p in f.Pads():
        if (num is not None and p.GetNumber() == num) or (net is not None and p.GetNetname() == net):
            q = p.GetPosition(); return tomm(q.x) - OX, tomm(q.y) - OY
    raise KeyError(ref, num, net)

def away(ref, xy, d):
    """Point d mm beyond pad xy, pushed outward from the centre of ref (so the part sits outside the body)."""
    c = FPS[ref].GetPosition(); cx, cy = tomm(c.x) - OX, tomm(c.y) - OY
    vx, vy = xy[0] - cx, xy[1] - cy
    if abs(vx) > abs(vy):
        return xy[0] + math.copysign(d, vx), xy[1]
    return xy[0], xy[1] + math.copysign(d, vy)

PLACED = set(); FAILED = []

# ---------------------------------------------------------------- 1. mounting holes first, locked
for ref, x, y in (('H1', 4, 4), ('H2', 76, 4), ('H3', 4, 56), ('H4', 76, 56), ('H5', 20, 5)):
    put(ref, x, y, lock=True); circles.append((x, y, 3.5))   # 7 mm keepout (CLAUDE.md, M3 head/washer)
for ref, x, y in (('FID1', 10, 2.5), ('FID2', 2.5, 49.0), ('FID3', 77.5, 50.5)):
    put(ref, x, y, lock=True); circles.append((x, y, 1.0))   # asymmetric L; 2 mm mask, nothing within 1 mm

# ---------------------------------------------------------------- 2. anchors
put('U5', U5X, U5Y, 0, lock=True)
rects.append((U5X - FL - 1.2, U5Y - FT - 1.0, U5X + FL + 1.2, U5Y + FL + 1.2, False))   # reserve the field + 1.2 mm for the escape stubs
put('J3', 49.5, 13.3, 270, lock=True)       # right-angle socket, opening on the top edge (lens outward)
# Block 3 rev B (2026-12-07): U7 +7 mm right so its FIFO pins sit under their bank-3 balls. That pushes J1 right,
# J6 to the right edge below Pmod B, and both Pmods up (spacing 22.86 -> 21.50 mm; J4 is at the H2 courtyard limit).
put('J4', 66.9, 22.15, 180, lock=True)      # Pmod A, opening on the right edge (moved up 1.2 mm, H2 courtyard limit)
put('J5', 66.9, 43.65, 180, lock=True)      # Pmod B, moved up 2.56 mm so J6 fits below it
put('J2', 32.8, 41.9, 0)                    # JTAG 1x6 just below-left of the BGA: JTAG stubs ~15 mm, not ~45 mm
put('U10', 15.0, 28.5, 0)                   # pins 28-54 face the BGA: see §7 (orientation study)
put('U7', 45.5, 48.0, 180)                  # FIFO edge (top) under the bank-3 balls; 1.45 mm strip above it for R94
put('J1', 59.0, 56.0, 0)                    # USB-C mouth on the bottom edge; 1.4 mm gap to U7 for the crystal lines
put('J6', 67.85, 47.5, 0)                   # robot link 2x5, right edge below Pmod B (3.8 mm from H4), cable upward
# FIFO strip: the 1.45 mm between the BGA reserve and U7's top edge carries the 15 FIFO lines at U7's 0.5 mm pitch.
# Only R94 (CLKOUT 33R, at the driver) may sit in it; reserve the rest.
put('R94', pad_xy('U7', '32')[0] - 0.5, 40.55, 180)          # pad 1 (CLKOUT) straight above pin 32, pad 2 -> P11
rects.append((U5X - FL - 1.2, U5Y + FL + 1.2, 54.0, 41.25, False))
# FIFO data corridor: D7..D0 leave the BGA's right side (rows K-N) and run down to U7's top-right corner; D0 leaves
# pin 16 to the right. 8 lines at 0.4 mm pitch need x 50.6-53.8 (field edge to D0). Keep parts out of it.
rects.append((U5X + FL + 1.2, U5Y + 0.6, 54.1, 45.0, False))
rects.append((52.4, 50.7, 53.5, 54.95, False))      # U7-J1 gap: OSCI/OSCO run down it to Y1
put('U6', 25.0, 38.0, 90)                    # flash, under the bank-8 corner
put('X1', 54.6, 19.0, 0)                    # 25 MHz near C8 (bank 1)
put('U9', 59.0, 46.6, 0)                    # ESD directly above J1's data pins, in the U7 -> J1 USB path
put('Y1', 51.6, 57.3, 90)                   # 12 MHz under U7's OSC corner (pins 2/3 drop down the 1.4 mm U7-J1 gap)
# U7 decoupling, one 100 nF per power pin within ~2 mm (CLAUDE.md), placed before anything else can take the spot.
# Pins 20 and 31 (VCCIO) sit in the FIFO edge: no room for a cap; they get a via straight to the L3 +3V3 plane.
for ref, x, y in (('C96', 53.4, 45.75), ('C95', 53.4, 47.2), ('C93', 53.4, 50.0),      # pins 12 / 9 / 4 (right),
                  ('C94', 55.6, 46.0), ('C92', 55.6, 50.0),                             # USB pair passes between
                  ('C98', 37.6, 46.4), ('C102', 37.6, 48.75), ('C105', 37.6, 50.0),    # pins 37 / 42 (left)
                  ('C99', 40.9, 55.45), ('C103', 43.1, 55.45), ('C104', 45.25, 55.45),  # pins 49 / 50 / 56 (bottom)
                  ('C97', 48.6, 55.45)):                                                # pin 64
    put(ref, x, y, 0)
put('U13', 36.7, 43.55, 90)                 # TCK gate in the slot between J2 and U7, under the BGA's JTAG balls
put('U4', 24.5, 15.0, 0)                    # 2.8 V LDO next to the camera (its only load)
# buck cells: IC, inductor beside SW, Cin on VIN/GND, Cout after the inductor (hot loop < 5 mm)
put('U1', 9.0, 46.5, 0); put('U2', 16.5, 46.5, 0); put('U3', 24.0, 46.5, 0)
# LED row on the top edge (visible from above), buttons below it
for i, ref in enumerate(('D4', 'D5', 'D7', 'D8', 'D9', 'D10')):
    put(ref, 55.0 + 2.2 * i, 2.2, 90)
put('SW2', 55.0, 10.5, 90); put('SW1', 61.5, 10.5, 90)

# ---------------------------------------------------------------- 3./4. BGA decoupling: NOT placed here
# C50-C81 (top-side ring + bulk) and C140-C148 (back-side DNP) are placed by scripts/bga.py AFTER the escape
# routing, into the gaps the escapes leave (each cap with its own via pair). Park them off the board for now.
BGA_CAPS = ['C%d' % n for n in list(range(50, 82)) + list(range(140, 150))]
for i, ref in enumerate(BGA_CAPS):
    FPS[ref].SetPosition(P(-20 - 4 * (i % 10), 10 + 4 * (i // 10))); PLACED.add(ref)

# ---------------------------------------------------------------- 5. explicit targets (where the rule matters)
T = {}
T['R37'] = (pad_xy('X1', '3')[0] - 2.0, pad_xy('X1', '3')[1])           # 25 MHz series R at the oscillator
T['R51'] = away('U5', pad_xy('U5', 'L2'), 2.5)                          # SDRAM CLK series R at the FPGA ball
T['R56'] = away('U5', pad_xy('U5', 'J1'), 2.5)                          # DNP feedback link next to ball J1
T['TP17'] = (T['R51'][0] - 2.0, T['R51'][1] + 2.5)
T['R26'] = away('U5', pad_xy('U5', 'N9'), 4.0)                          # CCLK series R at the FPGA (driver)
T['R61'] = (pad_xy('J3', '7')[0] - 0.62, 16.4)                      # PCLK series R at the sensor (driver)
T['R60'] = (pad_xy('J3', '8')[0] + 0.62, 16.4)                      # XCLK R under pin 8 (U11 output runs to it)
T['U11'] = (pad_xy('J3', '3')[0], 16.9)                             # under J3's SCCB column (no 0R there)
T['U12'] = (pad_xy('J3', '17')[0], 16.9)
for r, pin in (('R70', '16'), ('R71', '15'), ('R72', '14'), ('R73', '13'), ('R74', '12'),
               ('R75', '11'), ('R76', '10'), ('R77', '9'), ('R78', '6'), ('R79', '5')):
    odd = int(pin) % 2                                                  # two pins per J3 column: one R each side
    T[r] = (pad_xy('J3', pin)[0] + (-0.62 if odd else 0.62), 16.4)      # 0R data placeholders, in pin order
# bulk caps: one 10 uF per VCCIO bank next to that bank's side, 22 uF pair at the SDRAM banks' corners,
# 1V1/2V5A bulk on the bottom side (core balls) - all outside the camera band (y < 20)
for ref, xy in (('C56', (U5X - 3.0, U5Y + 11.3)), ('C57', (U5X + 0.0, U5Y + 11.3)), ('C58', (U5X + 3.0, U5Y + 11.3)),
                ('C61', (U5X + 6.0, U5Y + 11.3)), ('C75', (U5X + 11.0, U5Y - 7.0)), ('C76', (U5X + 11.0, U5Y + 1.0)),
                ('C79', (U5X + 11.0, U5Y + 8.0)), ('C77', (U5X - 10.5, U5Y - 8.5)), ('C78', (U5X - 10.5, U5Y + 9.5)),
                ('C80', (U5X - 10.3, U5Y - 6.0)), ('C81', (U5X - 10.3, U5Y + 6.0))):
    T[ref] = xy
# FIFO/JTAG branch point (Block 3 rev B): ADBUS0-3 = FIFO_D0-3 and JTAG. One resistor per branch, in a column just
# right of the D0-D3 corridor at U7's top-right corner, so every long JTAG run (to the BGA's JTAG balls, U13 and J2)
# sits behind a resistor and the FIFO line only carries the short tee to the resistor pad.
for i, ref in enumerate(('R40', 'R41', 'R42', 'R99')):                # D0 (TCK), D1 (TDI), D3 (TMS), D2 (TDO)
    T[ref] = (55.0, 44.4 - 1.2 * i)
for i, ref in enumerate(('C150', 'R91', 'R92', 'R93')):               # round U13 (placed above), so its fast output
    T[ref] = (35.8, 46.5 + 1.3 * i)                                   # drives only short lines (T10, J2)
T['JP1'] = (36.9, 51.0)
T['U8'] = (36.9, 54.4)                                                # EEPROM rotated into the column left of U7
T['R97'] = away('U7', pad_xy('U7', '33'), 1.4)                        # OE# pull-up at its pin (left side)
for i, ref in enumerate(('R95', 'R96', 'R98')):                       # RD#/WR#/SIWU pull-ups: left of U7, tee on L4
    T[ref] = (37.6, 46.0 + 1.3 * i)
T['R100'] = away('U7', pad_xy('U7', '14'), 1.4)
for i, ref in enumerate(('R11', 'R27', 'R86', 'R87', 'R88', 'R89')):    # LED resistors under their LEDs
    T[ref] = (55.0 + 2.2 * i, 5.2)
T['Q1'] = (57.2, 6.8)
for i, ref in enumerate(('R80', 'R81', 'R82', 'R83', 'R84', 'R85')):    # link 100R in the column between J1 and J6
    T[ref] = (65.2, 47.0 + 2.1 * i)
T['D6'] = (63.0, 41.5); T['D2'] = (59.0, 42.0)
# power path: J1 -> F1 -> (D3 TVS) -> VBUS_F on an L3 strip along the bottom -> D1 -> +5V to the buck row
T['F1'] = (62.5, 47.5); T['D3'] = (62.5, 42.6); T['D1'] = (29.0, 57.0); T['C1'] = (27.0, 56.5)
T['R1'] = (57.0, 49.95); T['R2'] = (62.2, 49.95)                     # CC 5.1k between U9 and J1's CC pins
for ref, ic, sw, cin, cout, rt, rb, cff, tp in (
        ('U1', 'U1', 'L1', 'C2', 'C3', 'R3', 'R4', 'C4', 'TP2'),
        ('U2', 'U2', 'L2', 'C5', 'C6', 'R6', 'R7', 'C7', 'TP3'),
        ('U3', 'U3', 'L3', 'C8', 'C9', 'R8', 'R9', 'C10', None)):
    x, y = pad_xy(ic, '2')
    T[sw] = (x + 3.0, y); T[cin] = (x - 0.3, y + 2.6); T[cout] = (x + 3.0, y + 3.2)
    T[rt] = (x - 0.2, y - 2.4); T[rb] = (x + 1.2, y - 2.4); T[cff] = (x - 1.6, y - 2.4)
    if tp:
        T[tp] = (x + 3.0, y + 6.6)
T['R5'] = (pad_xy('U1', '6')[0], 42.0); T['TP1'] = (24.5, 56.5); T['TP6'] = (21.0, 56.5); T['TP5'] = (24.0, 21.0)
T['TP4'] = (U5X + 9.5, U5Y + 11.0)
T['FB1'] = (U5X + 10.0, U5Y + 5.0)                                         # VCCAUX filter at the BGA (G11/L7)
T['R10'] = (64.8, 6.2); T['TP7'] = (59.2, 14.8); T['TP8'] = (52.0, 14.8); T['TP9'] = (55.5, 14.8)
T['R90'] = (51.8, 6.0)
T['TP18'] = (58.0, 40.6); T['TP19'] = (60.6, 40.6); T['TP16'] = (60.5, 31.0); T['TP20'] = (63.0, 44.5)
for i, ref in enumerate(('TP10', 'TP11', 'TP12', 'TP13', 'TP14', 'TP15')):  # camera TPs left of J3
    T[ref] = (9.5 + 2.6 * (i % 3), 9.5 + 2.6 * (i // 3))

# ---------------------------------------------------------------- 6. generic rule for everything else
RAILS = {'GND', '+3V3', '+1V1', '+2V5', '+2V5A', '+2V8', '+5V', '+5V_EXT', '+3V3_CAM', '+3V3_OSC',
         '+3V3_PHY', '+3V3_PLL', '+1V8_FT', 'VBUS', 'VBUS_F'}
OWNER = {'C40': 'U6', 'C41': 'X1', 'C42': 'X1', 'FB2': 'X1', 'C130': 'J4', 'C131': 'J5',
         'C110': 'U10', 'C111': 'U10', 'C112': 'U10', 'C113': 'U10', 'C114': 'U10', 'C115': 'U10',
         'C116': 'U10', 'C117': 'U10', 'C120': 'J3', 'C121': 'J3', 'FB5': 'J3', 'C122': 'U11', 'C123': 'U12',
         'C11': 'U4', 'C12': 'U4', 'C90': 'Y1', 'C91': 'Y1',
         **{c: 'U7' for c in ('C92', 'C93', 'C94', 'C95', 'C96', 'C97', 'C98', 'C99', 'C100', 'C101', 'C102',
                              'C103', 'C104', 'C105', 'C106', 'FB3', 'FB4')}}
RAIL_OF = {'FB3': '+3V3_PHY', 'FB4': '+3V3_PLL', 'FB2': '+3V3_OSC', 'FB5': '+3V3_CAM'}   # filter beads: the side they feed
used_pins = {}

def target(ref):
    if ref in T:
        return T[ref]
    f = FPS[ref]
    nets = [p.GetNetname() for p in f.Pads() if p.GetNetname()]
    sig = [n for n in nets if n not in RAILS]
    if sig:                                         # pull-ups, filters: the IC/connector pad on the signal net
        best = None
        for n in sig:
            for g in b.GetFootprints():
                gr = g.GetReference()
                if gr == ref or gr not in PLACED or not re.match(r'(U|J|X|Y|SW)\d', gr):
                    continue
                for p in g.Pads():
                    if p.GetNetname() == n:
                        pri = 1 if gr == 'U5' else 0      # prefer the non-FPGA end (pull-ups near the part they serve)
                        q = p.GetPosition(); xy = (tomm(q.x) - OX, tomm(q.y) - OY)
                        if best is None or pri < best[0]:
                            best = (pri, gr, xy)
        if best:
            return away(best[1], best[2], 1.6)
    owner = OWNER.get(ref)
    if owner is None:                               # decoupling: the IC whose rail pin this cap serves
        rail = [n for n in nets if n != 'GND'][0]
        cands = [g.GetReference() for g in b.GetFootprints() if g.GetReference() in PLACED and
                 re.match(r'U\d', g.GetReference()) and any(p.GetNetname() == rail for p in g.Pads())]
        owner = cands[0]
    rail = RAIL_OF.get(ref) or [n for n in nets if n != 'GND'][0]
    pins = [p for p in FPS[owner].Pads() if p.GetNetname() == rail] or list(FPS[owner].Pads())
    k = used_pins.get(owner, 0); used_pins[owner] = k + 1
    q = pins[k % len(pins)].GetPosition()
    return away(owner, (tomm(q.x) - OX, tomm(q.y) - OY), 1.5)

# camera band and clock parts first (their position is the point), then other explicit targets, then the rest
FIRST = ['R40', 'R41', 'R42', 'R99', 'U11', 'U12', 'R61', 'R60', 'R70', 'R71', 'R72', 'R73', 'R74', 'R75', 'R76', 'R77', 'R78', 'R79',
         'R37', 'R51', 'R56', 'R26', 'TP17']
ROTS = {r: (90, 0) for r in FIRST[6:18] + ['R11', 'R27', 'R86', 'R87', 'R88', 'R89']}
ROTS.update({r: (0,) for r in ('R40', 'R41', 'R42', 'R99')})
ROTS.update({r: (90,) for r in ('R80', 'R81', 'R82', 'R83', 'R84', 'R85', 'U8', 'F1', 'D3')})
ROTS.update({r: (0,) for r in ('R1', 'R2')})
rest = [r for r in FPS if r not in PLACED]
rest.sort(key=lambda r: (FIRST.index(r) if r in FIRST else 99, r not in T, r))
for ref in rest:
    tx, ty = target(ref)
    near(ref, tx, ty, rots=ROTS.get(ref, (0, 90)))
retry, FAILED[:] = list(FAILED), []
for ref in retry:                                   # DC parts squeezed out near their pin: wider search, say so
    tx, ty = target(ref)
    near(ref, tx, ty, rots=ROTS.get(ref, (0, 90)), rmax=40.0)
    c = FPS[ref].GetPosition(); print(f'FAR: {ref} placed {math.hypot(tomm(c.x) - OX - tx, tomm(c.y) - OY - ty):.1f} mm from its target')

# ---------------------------------------------------------------- 7. report
b.Save(PCB)
over = 0
boxes = [(f.GetReference(), crt(f), f.IsFlipped()) for f in b.GetFootprints()]
for i in range(len(boxes)):
    for j in range(i + 1, len(boxes)):
        (ra, a, fa), (rb, c, fb) = boxes[i], boxes[j]
        if fa == fb and a[0] < c[2] and a[2] > c[0] and a[1] < c[3] and a[3] > c[1]:
            over += 1; print('overlap', ra, rb)
print(f'placed {len(PLACED)}/{len(FPS)} footprints, courtyard-box overlaps: {over}')
