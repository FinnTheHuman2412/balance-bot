#!/usr/bin/python3
"""6-layer SDRAM stage, step 2: the planned escape (requirements.md D-6L-8d). Run after sdram_prep6.py and the strip
(route_stage6.py ... sdram ... with ROUTE=0). Adds fixed copper only; route_stage6.py then joins the pieces.

Why planned and not searched: 38 lines leave 3 ball columns for two pin columns 11.5 mm apart, in a fixed order on each
layer. The greedy router takes the shortest path for each line in turn and walls off the next (6/18 L1 lines in the
first trial); here every ball gets its channel from the ball map (pinmap/bank6_addr.map, bank7_dq.map), and the
router only fills the gaps between fixed ends, one layer at a time.

  near lines (U10 pins 29-53, entered from the east on L1):
    - rows B-E and M-R, cols 1-2 (+ C3, E3, P3): L1 escape west to the field edge, in U10 pin order (top to bottom)
    - DQ15 / DQ14 / DQ13 (pins 53-50, top): the corridor north of the bus is the camera's (U12, R63 / R64, L1 + L3
      routes), so they drop to L3 in the field margin and come up under U10's body, 1 mm west of their pads
    - A4 (pin 29, bottom): same, past U6's top-left pad
    - CKE (pin 37): its ball sits above SDRAM_CLK_FPGA's channel but its pin below SDRAM_CLK's, so it crosses the clock
      on L3 and comes up just east of its pin (where its pull-up R53 goes)
  far lines (pins 2-26): L3 from a via to a via 0.4 mm east of the far pad, under the near pins and the U10 body
    - cols 1-2 (rows F-K): L1 escape, then a via in the ball-free field margin (staggered, 0.5 mm hole to hole)
    - col 3 (+ M4, T2): dog-bone via at the diagonal site (the 4-layer fan-out's sites, which passed DRC)
L1 and L3 both reference L2, so none of these layer changes needs a GND return via (pcb/CLAUDE.md 6-layer rules).
usage: <pvenv python> scripts/sdram_escape6.py board.kicad_pcb   (needs shapely: lanesolve.py)
"""
import sys

import pcbnew

PCB = sys.argv[1]
b = pcbnew.LoadBoard(PCB)
mm, T = pcbnew.FromMM, lambda v: pcbnew.ToMM(v) - 100
P = lambda x, y: pcbnew.VECTOR2I(mm(100 + x), mm(100 + y))
NC = {n.GetNetname(): c for c, n in b.GetNetInfo().NetsByNetcode().items()}
NC = {k: v for k, v in NC.items()}
code = lambda n: b.GetNetcodeFromNetname('SDRAM_' + n)
COL = {1: 34.0, 2: 34.8, 3: 35.6, 4: 36.4}
ROW = dict(zip('ABCDEFGHJKLMNPRT', [22.0 + 0.8 * i for i in range(16)]))
ball = lambda s: (COL[int(s[1:])], ROW[s[0]])
EDGE = 29.5                                       # L1 escapes end just inside the field edge (29.4)

items = []


def track(net, pts, w, layer=pcbnew.F_Cu):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(w))
        t.SetLayer(layer); t.SetNetCode(code(net)); b.Add(t)


def via(net, x, y, d, h):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(h)); v.SetNetCode(code(net))
    b.Add(v)


def esc(net, b_, chan=None, end=EDGE):
    """L1 escape from ball b_: straight west (col 1) or via the 45-degree jog into channel y=chan, to x=end."""
    x, y = ball(b_)
    pts = [(x, y)]
    if chan is not None:
        pts.append((x - 0.4, chan)); y = chan
    pts.append((end, y))
    track(net, pts, 0.1)
    return pts[-1]


# near, L1 to the field edge (router continues)
DQ12_END = 31.7                                   # DQ12's length-tuning bumps sit in the margin (lanes below)
esc('DQ12', 'C1', None, end=DQ12_END)
for net, b_, ch in [('DQ11', 'C3', 24.0), ('DQ10', 'D1', None), ('DQ9', 'E2', 24.8),
                    ('DQ8', 'E1', None), ('UDQM', 'E3', 25.6),
                    ('A12', 'M1', None), ('A11', 'M2', 31.2), ('A9', 'N1', None), ('A8', 'P3', 32.0),
                    ('A7', 'P1', None), ('A6', 'P2', 32.8), ('A5', 'R1', None)]:
    esc(net, b_, ch)
# margin vias (0.45 / 0.2, BGA_FIELD rule): L1 escape ends on the via, L3 continues
MARGIN = [('DQ15', 'B2', 22.4, 32.2), ('DQ14', 'B1', None, 32.8), ('DQ13', 'C2', 23.2, 32.2),
          ('DQ5', 'F1', None, 32.2), ('DQ6', 'F2', 26.4, 32.8), ('DQ7', 'G1', None, 32.2),
          ('LDQM', 'G2', 27.2, 31.6), ('WE_N', 'H2', 28.0, 32.2), ('CAS_N', 'J2', 28.8, 32.8),
          ('RAS_N', 'K2', 29.6, 32.2), ('CKE', 'L1', None, 32.8)]
for net, b_, ch, vx in MARGIN:
    x, y = esc(net, b_, ch, end=vx)
    via(net, x, y, 0.45, 0.2)
# A4: its via goes 0.4 mm lower than its channel (y 34.0), so A2's L3 run (y 33.6) passes above it and A3's below
track('A4', [ball('R2'), (34.4, 33.6), (33.2, 33.6), (32.8, 34.0)], 0.1)
via('A4', 32.8, 34.0, 0.45, 0.2)
MARGIN.append(('A4', 'R2', 33.6, 32.8))
# col-3 dog-bones (ball -> diagonal site)
# sites chosen so each group leaves in U10 pin order: DQ0-DQ4 climb (nested L's) over the margin vias of DQ5-RAS;
# CS..A3 leave straight west below CKE's margin via, one lane each between the col-3 vias and the GND via (35.2, 31.2)
DOG = [('DQ0', 'D3', 36.0, 24.0), ('DQ1', 'F3', 36.0, 25.6), ('DQ2', 'G3', 35.2, 26.4), ('DQ3', 'H3', 35.2, 27.2),
       ('DQ4', 'J3', 35.2, 28.0), ('CS_N', 'K3', 35.2, 29.6), ('BA0', 'L3', 35.2, 30.4), ('BA1', 'M3', 36.0, 30.4),
       ('A10', 'M4', 36.0, 31.2), ('A0', 'N3', 36.0, 32.0), ('A1', 'R3', 35.2, 32.8), ('A2', 'T3', 35.2, 33.6),
       ('A3', 'T2', 34.4, 34.4)]
for net, b_, vx, vy in DOG:
    track(net, [ball(b_), (vx, vy)], 0.1)
    via(net, vx, vy, 0.45, 0.2)
# U10 end
U10 = {p.GetNetname()[6:]: (T(p.GetX()), T(p.GetY())) for p in b.FindFootprintByReference('U10').Pads()
       if p.GetNetname().startswith('SDRAM_')}
# DQ15 / DQ14 (L6) and DQ13, A4 (L3) come up just east of their pin (0.75 mm stub into the pad): under the U10 body
# they would take lanes the far lines need. CKE comes up in the column of U10's near-side supply vias (x 19.55), on
# the pin-41 GND / pin-37 row, through a 0.75 mm L1 stub west from its pad (SDRAM_CLK's via went further in, prep).
for net in ('DQ15', 'DQ14', 'DQ13', 'A4'):
    x, y = U10[net]
    via(net, 22.25, y, 0.6, 0.3); track(net, [(x + 0.5, y), (22.25, y)], 0.2)
x, y = U10['CKE']
via('CKE', 19.55, y, 0.6, 0.3); track('CKE', [(x - 0.45, y), (19.55, y)], 0.2)
# DQ0-DQ4 inside the field, drawn (A* cuts the corner and seals the others in): nested L's from the col-3 vias, each
# rising in its own lane under the col-1/2 balls and turning west above the DQ5-RAS margin vias, in pin order, 0.4 mm
# apart at the field edge (so they widen to 0.2 / 0.2 there). Lanes x 33.8-34.7 at 0.3 mm, 45-degree corners 0.3 apart.
L3 = pcbnew.In2_Cu
track('DQ4', [(35.2, 28.0), (34.2, 28.0), (33.8, 27.6), (33.8, 26.1), (33.0, 25.3), (EDGE, 25.3)], 0.1, L3)
track('DQ3', [(35.2, 27.2), (34.5, 27.2), (34.1, 26.8), (34.1, 25.5), (33.5, 24.9), (EDGE, 24.9)], 0.1, L3)
track('DQ2', [(35.2, 26.4), (34.8, 26.4), (34.4, 26.0), (34.4, 24.9), (34.0, 24.5), (EDGE, 24.5)], 0.1, L3)
track('DQ1', [(36.0, 25.6), (34.7, 25.6), (34.7, 24.3), (34.5, 24.1), (EDGE, 24.1)], 0.1, L3)
track('DQ0', [(36.0, 24.0), (35.7, 23.7), (EDGE, 23.7)], 0.1, L3)
# far pins: via 1.2 mm east of the pad centre (0.45 mm past its inner end), L1 stub into the pad
FAR = ['DQ0', 'DQ1', 'DQ2', 'DQ3', 'DQ4', 'DQ5', 'DQ6', 'DQ7', 'LDQM', 'WE_N', 'CAS_N', 'RAS_N', 'CS_N', 'BA0', 'BA1',
       'A10', 'A0', 'A1', 'A2', 'A3']
for net in FAR:
    x, y = U10[net]
    via(net, x + 1.2, y, 0.6, 0.3); track(net, [(x + 0.5, y), (x + 1.2, y)], 0.2)

# far-side pull-ups (R52 CS, R54 LDQM sit just west of their pins): short L1 links into the pad's outer end
track('CS_N', [(7.6, 31.99), (8.11, 32.5), (8.8, 32.5)], 0.2)
track('LDQM', [(7.28, 30.18), (8.16, 29.3), (8.8, 29.3)], 0.2)


# GND return vias where a line changes between L6 (over L5) and L1 (over L2) (pcb/CLAUDE.md 6-layer rules: within
# ~1 mm): DQ15 / DQ14 at both ends; SDRAM_CLK at R51 and under U10 (its vias are placed by sdram_prep6.py)
def gvia(x, y, d, h):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(h))
    v.SetNetCode(b.GetNetcodeFromNetname('GND')); b.Add(v)


gvia(22.25, 19.7, 0.6, 0.3)     # between DQ15 / DQ14's U10 vias (0.8 mm each), on pin 52's (GND) row
gvia(32.8, 22.0, 0.45, 0.2)     # DQ15 / DQ14 margin vias, 0.72 / 0.8 mm
gvia(28.95, 29.55, 0.6, 0.3)    # SDRAM_CLK at R51, 0.85 mm
gvia(17.75, 30.9, 0.6, 0.3)     # SDRAM_CLK under U10, 1.0 mm

# ---------------------------------------------------------------------------------------------------------------
# The bus between the escape and U10, drawn as fixed lanes (lanesolve.py). Station plan (y at each x):
#   field edge -> x ~23.4 -> U10's near-side supply-via column (x 19.55) -> far pin (x 10.45)
# L3 (over L2), top to bottom at the field edge:
#   DQ13 (23.2, straight to its via) | DQ0-DQ3 (23.7-24.9): nested L's north at x 21.45-20.25, through the column
#   above y 24.5 | DQ4-DQ6 -> 25.3/25.7/26.1 (column gap 24.5-26.9) | DQ7, LDQM -> 27.5/27.9 (gap 26.9-28.5) |
#   WE, CAS, RAS -> 29.1/29.5/29.9 (gap 28.5-31.7; they pass ABOVE the SDRAM_CLK via at R51) | CKE -> 31.7 (its
#   via) | CS..A2 -> 32.35-34.75 (below CKE's via), A4 -> 35.15 then south to its via, A3 -> 35.55 then south
#   and under A4's via. Every group steps down going west, so the bottom line of each is placed first.
#   CAS reaches its pin (30.9) only west of the SDRAM_CLK via under the body: that jog is the "spare lane".
# L6 (over L5): DQ15 / DQ14, from their margin vias to their U10 vias (L6 is empty there; the camera's vias at
#   y 22.0-22.7 sit in the band an L3 run would need, and L3 is full).
# L1 (over L2): the 13 near lines from their field-edge ends to their pads, nested L's (lower group: A5 passes
#   between U6's pads 8 and 7, where U6's +3V3 / IO3 vias go later at y 36.2).
import lanesolve as LS
CLOCKS = {n.GetNetname() for n in b.GetNetInfo().NetsByNetcode().values() if n.GetNetClassName() == 'Clock'}
QUIET = {n.GetNetname() for n in b.GetNetInfo().NetsByNetcode().values()
         if n.GetNetname() == 'GND' or (n.GetNetClassName() == 'Power' and not n.GetNetname().startswith('SW_'))}
NCODE = {n.GetNetname(): c for c, n in b.GetNetInfo().NetsByNetcode().items()}
S = lambda n: 'SDRAM_' + n
out = []
FX, PIN = 10.45, {n: U10[n][1] for n in U10}
WEST = (18.9, 11.3)                                   # under-body fan window

L3w = LS.Layer(b, pcbnew.In2_Cu, CLOCKS, QUIET)
def l3(net, start, steps):
    LS.place(L3w, S(net), start, steps, out)
# fixed in-field starts (via -> first point) are part of the step lists
# lower group, bottom first
l3('A3', (34.4, 34.4), [('pt', 34.0, 34.8), ('jog', 35.55, 28.7, 23.4), ('pt', 23.25, 35.55), ('pt', 23.25, 38.75),
                        ('jog', PIN['A3'], 12.6, 11.3), ('pt', FX, PIN['A3'])])
l3('A4', (32.8, 34.0), [('pt', 32.33, 33.53), ('jog', 35.15, 28.7, 23.4), ('pt', 22.85, 35.15), ('pt', 22.85, PIN['A4']),
                        ('pt', 22.25, PIN['A4'])])
LOW = [('A2', (35.2, 33.6), 33.13, 34.75), ('A1', (35.2, 32.8), 32.73, 34.35), ('A0', (36.0, 32.0), 32.33, 33.95),
       ('A10', (35.6, 31.6), 31.93, 33.55), ('BA1', (35.6, 30.8), 31.53, 33.15), ('BA0', (35.2, 30.4), 31.13, 32.75),
       ('CS_N', (35.2, 29.6), 30.73, 32.35)]
pre = {'A10': [(36.0, 31.2)], 'BA1': [(36.0, 30.4)]}
for net, st, yfe, ym in LOW:
    p0 = pre.get(net, [st])[0]
    steps = ([('pt', *st)] if net in pre else []) + [('jog', yfe, 35.0, 32.9), ('jog', ym, 28.7, 23.4),
                                                     ('jog', PIN[net], WEST[0], WEST[1]), ('pt', FX, PIN[net])]
    l3(net, p0, steps)
l3('CKE', (32.8, 30.0), [('pt', 32.47, 30.33), ('jog', PIN['CKE'], 28.7, 20.2), ('pt', 19.55, PIN['CKE'])])
# upper group: WE / CAS / RAS step down twice (bottom first), then DQ7 / LDQM
l3('RAS_N', (32.2, 29.6), [('pt', 31.4, 28.8), ('jog', 29.9, 27.6, 23.4), ('jog', PIN['RAS_N'], 17.0, 11.3),
                           ('pt', FX, PIN['RAS_N'])])
l3('CAS_N', (32.8, 28.8), [('pt', 32.4, 28.4), ('jog', 29.5, 27.6, 23.4), ('jog', PIN['CAS_N'], 17.9, 11.3),
                           ('pt', FX, PIN['CAS_N'])])
l3('WE_N', (32.2, 28.0), [('jog', 29.1, 27.6, 23.4), ('jog', PIN['WE_N'], WEST[0], WEST[1]), ('pt', FX, PIN['WE_N'])])
l3('LDQM', (31.6, 27.2), [('jog', 27.9, 28.5, 23.4), ('jog', PIN['LDQM'], WEST[0], WEST[1]), ('pt', FX, PIN['LDQM'])])
l3('DQ7', (32.2, 26.8), [('jog', 27.5, 28.5, 23.4), ('jog', PIN['DQ7'], WEST[0], WEST[1]), ('pt', FX, PIN['DQ7'])])
# DQ13 straight, DQ0-DQ3 nested L's, then the ones that step up (top first)
l3('DQ13', (32.2, 23.2), [('pt', 22.25, 23.2), ('pt', 22.25, PIN['DQ13'])])
for net, y, xv in (('DQ0', 23.7, 21.45), ('DQ1', 24.1, 21.05), ('DQ2', 24.5, 20.65), ('DQ3', 24.9, 20.25)):
    l3(net, (EDGE, y), [('pt', xv, y), ('pt', xv, PIN[net]), ('pt', FX, PIN[net])])
l3('DQ4', (EDGE, 25.3), [('jog', PIN['DQ4'], WEST[0], WEST[1]), ('pt', FX, PIN['DQ4'])])
l3('DQ5', (32.2, 26.0), [('jog', 25.7, 31.9, 23.4), ('jog', PIN['DQ5'], WEST[0], WEST[1]), ('pt', FX, PIN['DQ5'])])
l3('DQ6', (32.8, 26.4), [('pt', 32.0, 26.4), ('jog', 26.1, 31.9, 23.4), ('pt', FX, PIN['DQ6'])])

L6w = LS.Layer(b, pcbnew.B_Cu, CLOCKS, QUIET)
LS.place(L6w, S('DQ14'), (32.8, 22.8), [('jog', 23.7, 32.0, 24.5), ('pt', 23.25, 23.7), ('pt', 23.25, PIN['DQ14']),
                                        ('pt', 22.25, PIN['DQ14'])], out)
LS.place(L6w, S('DQ15'), (32.2, 22.4), [('jog', 23.3, 31.9, 24.5), ('pt', 23.65, 23.3), ('pt', 23.65, PIN['DQ15']),
                                        ('pt', 22.25, PIN['DQ15'])], out)

L1w = LS.Layer(b, pcbnew.F_Cu, CLOCKS, QUIET)
XP = 21.25                                            # inside the pad (pads x 20.0-21.5)
def l1(net, start, steps):
    LS.place(L1w, S(net), start, steps, out)
for net, y, xv in (('UDQM', 25.6, 26.45), ('DQ8', 25.2, 26.05), ('DQ9', 24.8, 25.65)):
    l1(net, (EDGE, y), [('pt', xv, y), ('pt', xv, PIN[net]), ('pt', XP, PIN[net])])
DQ10_TUNE = [('pt', 25.25, 24.4), ('pt', 25.25, PIN['DQ10']), ('pt', 24.65, PIN['DQ10']), ('bumps', -0.8, 1, 0.4)]
# length tuning (netlen.py: SDRAM_CLK 23.5 mm; DQ12 12.9 and DQ10 13.6 were short of the -10 mm window): DQ12 gets
# two 0.7 mm bumps in the empty field margin above its escape (+2.8 mm), DQ10 one 0.8 mm bump north of its last
# run, in the space DQ11 leaves when it steps up to its pin (+1.6 mm)
l1('DQ12', (DQ12_END, 23.6), [('bumps', -0.7, 2, 0.3), ('pt', EDGE, 23.6), ('jog', PIN['DQ12'], 29.2, 22.0), ('pt', XP, PIN['DQ12'])])
l1('DQ11', (EDGE, 24.0), [('jog', PIN['DQ11'], 29.2, 22.0), ('pt', XP, PIN['DQ11'])])
l1('DQ10', (EDGE, 24.4), DQ10_TUNE + [('pt', XP, PIN['DQ10'])])
for net, y, xv in (('A5', 33.2, 25.225), ('A6', 32.8, 23.95), ('A7', 32.4, 23.55), ('A8', 32.0, 23.15),
                   ('A9', 31.6, 22.75), ('A11', 31.2, 22.35), ('A12', 30.8, 21.95)):
    l1(net, (EDGE, y), [('pt', xv, y), ('pt', xv, PIN[net]), ('pt', XP, PIN[net])])
LS.write(b, out, NCODE)
b.Save(PCB)
print(f'escape: 13 near L1, {len(MARGIN)} margin vias, {len(DOG)} dog-bones, U10-end vias, 4 GND return vias; '
      f'lanes: {len(out)} segments on L1 / L3 / L6')
