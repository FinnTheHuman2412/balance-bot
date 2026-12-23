#!/usr/bin/python3
"""6-layer SDRAM stage, step 1: clear U10's east corridor for the bus (requirements.md D-6L-8a..c).

The bus needs, west of the BGA: L1 for the 'near' lines (U10 pins 29-53, which enter their pads from the east) and L3
for the 'far' lines (pins 2-26, which pass under the near pins and the U10 body). In the 4-layer placement that
corridor held the flash, the config pull-ups and U10's east decoupling, with a 0.6 mm via each, so L1 was walled and L3
was riddled with through-holes. This script:
  1. moves U6 (flash) 1.5 mm east, so the lower near lines (A12-A5) can fan into pins 32.5-37.3 west of it
  2. puts C116 / C115 in line with U10's two east-side +3V3 pins (49, 43): pin -> cap -> GND via on the pin's own row,
     so the bus lines into the neighbouring pins (0.8 mm away) pass them at 0.45 mm; C40 goes to the far side (pin 27)
  3. parks off the board the parts whose place depends on where the bus lands (SDRAM / config pull-ups, C72 / C81,
     TP17); sdram_place6.py legalises them back once the bus is routed
  4. runs SDRAM_CLK from R51 to U10 in one L6 piece (the old run hopped up to L1 through TP17 between two more vias)
  5. removes the copper outside the BGA field of the flash / config nets (rest stage re-routes them) and of the moved
     parts' supply pins (followed through the tracks that touch each pad, so U10's pin vias stay)
usage: /usr/bin/python3 scripts/sdram_prep6.py board.kicad_pcb
"""
import math
import sys

import pcbnew

PCB = sys.argv[1]
b = pcbnew.LoadBoard(PCB)
mm, T = pcbnew.FromMM, lambda v: pcbnew.ToMM(v) - 100
P = lambda x, y: pcbnew.VECTOR2I(mm(100 + x), mm(100 + y))
FIELD = (29.4, 18.4, 50.6, 38.6)
FPS = {f.GetReference(): f for f in b.GetFootprints()}
NC = {n: b.GetNetcodeFromNetname(n) for n in ('SDRAM_CLK', '+3V3', '+2V8', 'SDRAM_CLK_FB', 'SDRAM_CLK_FPGA')}   # before any Remove (swig goes stale)
TR = list(b.GetTracks())   # one snapshot: removals happen last (iterating the board after a Remove goes stale)
infield = lambda x, y: FIELD[0] <= x <= FIELD[2] and FIELD[1] <= y <= FIELD[3]

PARK = ['R21', 'R23', 'R25', 'R29', 'R32']                 # rest stage (CFG / flash pull-ups)
PLACE = ['R53', 'R55', 'C72', 'C81', 'TP17']               # SDRAM stage: placed below, into the space the lanes leave
MOVE = ['U6', 'C115', 'C116', 'C40', 'TP5'] + PLACE + PARK
CLK6 = [(28.1, 29.6), (26.8, 30.9), (18.75, 30.9)]   # SDRAM_CLK on L6 (over L5 GND)
NETS_OUT = {'FLASH_CS_N', 'FLASH_IO0', 'FLASH_IO1', 'FLASH_IO2', 'FLASH_IO3', 'FLASH_CLK', 'CCLK', 'CFG_1', 'INITN'}

# ------------------------------------------------------------------ 5. remove copper (before moving: pads at old spots)
gone = {}                                          # uuid -> item (swig items are unhashable)
K = lambda t: t.m_Uuid.AsString()
for t in TR:
    if t.GetNetname() in NETS_OUT:
        pts = [t.GetStart(), t.GetEnd()]
        if not all(infield(T(p.x), T(p.y)) for p in pts):
            gone[K(t)] = t
supply = {'+3V3', 'GND', '+2V8'}
for ref in MOVE:
    for pad in FPS[ref].Pads():
        if pad.GetNetname() not in supply:
            continue
        net, front = pad.GetNetCode(), [pad.GetPosition()]
        seen = 0
        while front and seen < 6:                  # follow the pad's own tracks (a few hops) to its via
            seen += 1
            p0 = front.pop()
            for t in TR:
                if K(t) in gone or t.GetNetCode() != net:
                    continue
                if t.Type() == pcbnew.PCB_VIA_T:
                    if (t.GetPosition() - p0).EuclideanNorm() < mm(0.05) or (
                            seen == 1 and pad.HitTest(t.GetPosition())):
                        gone[K(t)] = t
                    continue
                for e, o in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
                    if (e - p0).EuclideanNorm() < mm(0.05) or (seen == 1 and pad.HitTest(e)):
                        gone[K(t)] = t; front.append(o)
# keep U10's own pin vias: a via joined to a U10 pad by a track stays
u10 = FPS['U10']
for t in list(gone.values()):
    if t.Type() == pcbnew.PCB_VIA_T:
        for u in TR:
            if u.Type() == pcbnew.PCB_TRACE_T and K(u) not in gone and u.GetNetCode() == t.GetNetCode() and any(
                    (e - t.GetPosition()).EuclideanNorm() < mm(0.05) for e in (u.GetStart(), u.GetEnd())):
                gone.pop(K(t), None)

# ------------------------------------------------------------------ 1-4. moves
def put(ref, x, y, rot):
    f = FPS[ref]
    f.SetOrientationDegrees(rot); f.SetPosition(P(x, y))

put('U6', 26.5, 38.0, 90)         # 1.5 mm east (C66 bounds it: courtyard 29.4 vs 29.49); y kept (R9 / R97 below)
put('C116', 23.2, 22.1, 0)        # pin 49 (+3V3): pad 1 +3V3 west, pad 2 GND east
put('C115', 22.78, 26.9, 0)       # pin 43 (+3V3)
put('C40', 7.5, 38.0, 90)         # far side, pin 27 (+3V3, y 38.9)
put('TP5', 23.75, 20.35, 0)       # +2V8 probe, 0.65 mm north of C116
# parts whose spot depends on where the bus lands: parked off the board while it routes, then legalised into the space
# that is left (sdram_place6.py). Off-board copper-free parking: the router's raster ends at the board edge.
for k, ref in enumerate(PARK):
    put(ref, 95.0 + 3 * (k % 4), 10.0 + 3 * (k // 4), 0)



def trk(net, pts, w=0.2, layer=pcbnew.F_Cu):
    nc = b.GetNetcodeFromNetname(net)
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(w)); t.SetLayer(layer)
        t.SetNetCode(nc); b.Add(t)


def via_at(net, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
    v.SetNetCode(b.GetNetcodeFromNetname(net)); b.Add(v)


# The SDRAM pull-ups / decaps that stood in the old corridor, in the space the drawn bus leaves (positions checked
# against the lane plan in sdram_escape6.py; their GND / +3V3 vias, except R55's, come from supply_vias.py):
# - R55 (UDQM pull-up) in the L1 pocket between DQ8 (y 27.7) and UDQM (30.1), east of U10's near pins; pad 2 drops
#   onto UDQM's last run. Its +3V3 via must sit at y 28.5, the one L3 slot between the LDQM (27.9) and WE (29.1)
#   lanes (0.6 mm each side: 0.3 via radius + 0.1 half track + 0.2 clearance).
put('R55', 24.0, 28.8, 0)
via_at('+3V3', 22.75, 28.5); trk('+3V3', [(23.49, 28.8), (23.2, 28.5), (22.75, 28.5)])
trk('SDRAM_UDQM', [(24.51, 28.8), (24.51, 30.1)])
# - R53 (CKE pull-up) south of U10: CKE has no free L1 or L3 space near its pin, so a DC stub leaves CKE's through
#   via under U10's body on L6 (empty there) and comes up beside R53. A pull-up stub carries no signal edge worth a
#   return via; at 9 mm it adds ~60 ps of stub to a line that only changes at power-up / self-refresh.
put('R53', 17.0, 40.8, 0)
trk('SDRAM_CKE', [(19.55, 31.7), (19.55, 38.35), (18.0, 39.9)], 0.2, pcbnew.B_Cu)
via_at('SDRAM_CKE', 18.0, 39.9); trk('SDRAM_CKE', [(18.0, 39.9), (17.51, 40.39), (17.51, 40.8)])
# - C72 (100 nF) / C81 (22 uF), bank 6/7 VCCIO: south of U10, the nearest free top-side spot (~15 mm from the
#   field). Cost recorded in requirements.md: the L4/L5 plane pair (0.1 mm) carries the current to the balls, so
#   the extra distance adds plane spreading inductance (well under 0.1 nH), small against the caps' via pairs.
put('C72', 15.0, 40.8, 0)
put('C81', 12.5, 40.8, 0)
# - TP17 (SDRAM_CLK probe) on the bottom, on the L6 clock run under U10's body: no stub, and a 1.5 mm pad there
#   is ~0.3 pF. A bare pad has no part, so the top-side-only assembly rule (R29) is unaffected.
put('TP17', 22.6, 30.9, 0); FPS['TP17'].Flip(P(22.6, 30.9), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)

# SDRAM_CLK: R51 -> via (28.1, 29.6) -> L6 -> via (18.75, 30.9) under U10's body -> L1 stub under the body -> pin 38.
# The far-pin lines cross under the near pins on L3; a via in the column of U10's near-side supply vias (x 19.5)
# would cost two L3 lanes (a clock keeps 0.3 mm), so the via sits 1.25 mm further in, on pin 38's own row (the far
# lines there jog to their pins west of it), and the pin reaches it on L1 between the pad rows (over L2 GND like any L1 line). CKE's via takes the column slot instead.
ck = NC['SDRAM_CLK']
keep_v = [(28.1, 29.8)]
for t in TR:
    if t.GetNetCode() != ck:
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        if not any(abs(T(t.GetX()) - x) < 0.02 and abs(T(t.GetY()) - y) < 0.02 for x, y in keep_v):
            gone[K(t)] = t
    elif t.GetLayer() == pcbnew.B_Cu or any(T(e.x) < 26.5 and T(e.y) > 30.5 for e in (t.GetStart(), t.GetEnd())):
        gone[K(t)] = t
# R51 / R56 and their L1 stubs 0.2 mm north: below R51 the seven lower near-side address lines need 2.8 mm (seven
# 0.4 mm lanes) between the clock pads (0.3 mm clock spacing) and the tops of U6's pads; at R51's old place there
# was 2.6 mm. The CLK_FB / CLK_FPGA lines keep their in-field ends and take the 0.2 mm as a slant outside it.
DY = -0.2
CLKN = {NC['SDRAM_CLK'], NC['SDRAM_CLK_FB'], NC['SDRAM_CLK_FPGA']}
inbox = lambda e: 26.5 <= T(e.x) <= 29.0 and 26.5 <= T(e.y) <= 31.0
for ref in ('R51', 'R56'):
    f = FPS[ref]; f.SetPosition(P(T(f.GetX()), T(f.GetY()) + DY))
for t in TR:
    if K(t) in gone or t.GetNetCode() not in CLKN:
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        if inbox(t.GetPosition()):
            t.SetPosition(P(T(t.GetX()), T(t.GetY()) + DY))
    elif t.GetLayer() == pcbnew.F_Cu:
        for get, set_ in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            e = get()
            if inbox(e):
                set_(P(T(e.x), T(e.y) + DY))
# ...and step the 0.2 mm inside the field (a 0.1 mm slant, x 29.6 -> 29.4), so the 0.2 mm pieces outside it run at
# the new height: an outside clock piece at the old height would sit 0.2 mm from the top lower-group lane (needs 0.3)
for net, y0 in (('SDRAM_CLK_FPGA', 30.4), ('SDRAM_CLK_FB', 28.4)):
    nc = NC[net]
    for t in TR:
        if K(t) in gone or t.GetNetCode() != nc or t.Type() != pcbnew.PCB_TRACE_T or t.GetLayer() != pcbnew.F_Cu:
            continue
        for get, set_, oth in ((t.GetStart, t.SetStart, t.GetEnd), (t.GetEnd, t.SetEnd, t.GetStart)):
            e = get()
            if abs(T(e.x) - 29.35) < 0.02 and abs(T(e.y) - y0) < 0.02:
                set_(P(29.6, y0) if T(oth().x) > 29.4 else P(29.4, y0 + DY))
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(29.6, y0)); t.SetEnd(P(29.4, y0 + DY)); t.SetWidth(mm(0.1))
    t.SetLayer(pcbnew.F_Cu); t.SetNetCode(nc); b.Add(t)
for a, c in zip(CLK6, CLK6[1:]):
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(0.2))
    t.SetLayer(pcbnew.B_Cu); t.SetNetCode(ck); b.Add(t)
v = pcbnew.PCB_VIA(b); v.SetPosition(P(18.75, 30.9)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNetCode(ck); b.Add(v)
STUB = [(20.3, 30.9), (18.75, 30.9)]
for a, c in zip(STUB, STUB[1:]):
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(0.2))
    t.SetLayer(pcbnew.F_Cu); t.SetNetCode(ck); b.Add(t)
# the old SDRAM_CLK route's return via (GND, beside its former via at 23.8 / 32.0) stands in the bus now
for t in TR:
    if t.Type() == pcbnew.PCB_VIA_T and abs(T(t.GetX()) - 23.506) < 0.03 and abs(T(t.GetY()) - 31.111) < 0.03:
        gone[K(t)] = t
# R64 (CAM_PWDN_F pull-up): its +3V3 via moves 0.69 mm north, out of the L3 lane DQ13 takes at y 23.2
for t in TR:
    if t.GetNetCode() != NC['+3V3'] or K(t) in gone:
        continue
    if t.Type() == pcbnew.PCB_VIA_T and abs(T(t.GetX()) - 25.04) < 0.03 and abs(T(t.GetY()) - 22.688) < 0.03:
        t.SetPosition(P(25.04, 22.0))
    elif t.Type() == pcbnew.PCB_TRACE_T and abs(T(t.GetEnd().x) - 25.04) < 0.03 and abs(T(t.GetEnd().y) - 22.688) < 0.03:
        t.SetEnd(P(25.04, 22.0))
# U10's east-pin supply vias all in one column under the body (x 19.55, where pins 52 / 43 already have theirs): pins
# 49 / 46 / 41 had theirs east of the pad at x 21.95. Two staggered columns leave the far lines, which cross under the
# near pins on L3, only the gaps both columns share (14 lanes for 15 lines); one column at 0.8 mm pin pitch leaves 18.
for t in TR:
    if t.Type() == pcbnew.PCB_VIA_T and abs(T(t.GetX()) - 21.95) < 0.02 and any(abs(T(t.GetY()) - y) < 0.02
                                                                                for y in (22.1, 24.5, 28.5)):
        t.SetPosition(P(19.55, T(t.GetY())))
    elif t.Type() == pcbnew.PCB_TRACE_T and abs(T(t.GetEnd().x) - 21.95) < 0.02 and abs(T(t.GetStart().x) - 20.75) < 0.02 \
            and any(abs(T(t.GetEnd().y) - y) < 0.02 for y in (22.1, 24.5, 28.5)):
        t.SetEnd(P(19.55, T(t.GetEnd().y)))
# TP5 (+2V8 probe) on L1 to C12's +2V8 pad, 2 mm north (+2V8 has no plane for a via to land on)
t = pcbnew.PCB_TRACK(b); t.SetStart(P(23.752, 18.39)); t.SetEnd(P(23.75, 20.35)); t.SetWidth(mm(0.3))
t.SetLayer(pcbnew.F_Cu); t.SetNetCode(NC['+2V8']); b.Add(t)
# C116 / C115 +3V3 pads straight to their pins' pad ends (21.5): the cap sits on the
# pin's own row, so the link is 0.5-0.8 mm of 0.3 mm track and no via lands between bus lines
v3 = NC['+3V3']
for a, c in (((21.3, 22.1), (22.72, 22.1)), ((21.3, 26.9), (22.3, 26.9))):
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(0.3))
    t.SetLayer(pcbnew.F_Cu); t.SetNetCode(v3); b.Add(t)
for t in gone.values():
    b.Remove(t)
b.Save(PCB)
print(f'removed {len(gone)} tracks / vias;', 'moved', ', '.join(MOVE), '| parked', ', '.join(PARK))
