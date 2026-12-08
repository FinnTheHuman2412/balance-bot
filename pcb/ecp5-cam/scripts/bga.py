#!/usr/bin/python3
"""ecp5-cam rev A: BGA fan-out, escape routing and BGA decoupling placement (requirements.md §7).

Why a script and not Freerouting: inside the BGA the house rule is 0.10 mm track/space (the only way through a
0.8 mm ball pitch), outside it is 0.20 mm. Freerouting has one width per net class and no area rules, so it
can't do both. This script routes each U5 signal from its ball to the edge of the BGA_FIELD rule area at 0.10 mm,
ends it with a 0.20 mm stub at >= 0.4 mm pitch, and Freerouting continues from those stubs at 0.20 mm.

Steps (all copper checked on a 0.05 mm raster of L1/L4, clearance 0.10 mm):
  1. Power/GND balls: dog-bone via (0.45/0.2) on a diagonal site, 0.2 mm stub. Ring 1 outward, ring 2 inward
     diagonal (keeps the ring-2 escape channels open), inner rings outward diagonal.
  2. Signal escapes, outer ring first. Each tries L1 (no via) first; if L1 is blocked, a dog-bone via to L4.
     A* on the raster with a bend penalty so the escapes stay straight.
  3. Top-side decoupling C50-C81 into the gaps the escapes left, each cap with its OWN via pair at its pad ends
     (D-SIDE condition 1), within 3 mm of the package edge where possible (condition 2).
  4. Back-side DNP caps C140-C148 under the BGA (condition 5): vias on two free diagonal sites 2.4 mm apart.
Usage: /usr/bin/python3 scripts/bga.py ecp5-cam.kicad_pcb [BALL ...]   (on the placed board, before routing)
       Balls listed are routed first (scripts/bga_retry.sh feeds back the failures of the previous pass).
"""
import heapq
import math
import sys

import numpy as np
import pcbnew

PCB = sys.argv[1]
b = pcbnew.LoadBoard(PCB)
OX = OY = 100.0
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
FPS = {f.GetReference(): f for f in b.GetFootprints()}
CX, CY, FL, FT = 40.0, 28.0, 10.6, 9.6          # U5 centre, field half-size (left/right/bottom, top); see place.py
PITCH = 0.8
G, HR = 0.05, 26.0                               # raster cell, raster half-size (26: reaches the free area right of U9/X1)
N0 = int(round(HR / G)); N = 2 * N0 + 1
L1, L4 = pcbnew.F_Cu, pcbnew.B_Cu
W_SIG, CLR = 0.1, 0.1
INF = CLR + W_SIG / 2                            # obstacles are painted inflated by this (0.15)
VIA_F = (0.45, 0.2); VIA_G = (0.6, 0.3)
WEB = 0.1                                         # via ring to SMD pad: JLC minimum solder-mask bridge (green)          # in-field / general via (diameter, drill)
ROWS = 'ABCDEFGHJKLMNPRT'
POWER = ('GND', '+1V1', '+3V3', '+2V5A')
log = []

# ---------------------------------------------------------------- 0. start clean: no tracks or vias
for t in list(b.GetTracks()):
    b.Delete(t)

def in_field(x, y, m=0.0):
    return CX - FL + m <= x <= CX + FL - m and CY - FT + m <= y <= CY + FL - m

# ---------------------------------------------------------------- raster world
mask = {L1: np.zeros((N, N), np.int32), L4: np.zeros((N, N), np.int32)}
ys = CY + (np.arange(N) - N0) * G; xs = CX + (np.arange(N) - N0) * G
def ij(x, y): return int(round((y - CY) / G)) + N0, int(round((x - CX) / G)) + N0
def xy(i, j): return CX + (j - N0) * G, CY + (i - N0) * G

def _win(x0, y0, x1, y1):
    i0, j0 = ij(x0, y0); i1, j1 = ij(x1, y1)
    i0, j0 = max(i0, 0), max(j0, 0); i1, j1 = min(i1 + 1, N), min(j1 + 1, N)
    return i0, i1, j0, j1

def _dist(shape, X, Y):
    k = shape[0]
    if k == 'c':
        _, x, y, r = shape; return np.hypot(X - x, Y - y) - r
    if k == 'r':
        _, x0, y0, x1, y1 = shape
        dx = np.maximum(np.maximum(x0 - X, X - x1), 0); dy = np.maximum(np.maximum(y0 - Y, Y - y1), 0)
        return np.hypot(dx, dy)
    _, x0, y0, x1, y1, hw = shape                # segment
    vx, vy = x1 - x0, y1 - y0; L2 = vx * vx + vy * vy or 1e-12
    t = np.clip(((X - x0) * vx + (Y - y0) * vy) / L2, 0, 1)
    return np.hypot(X - (x0 + t * vx), Y - (y0 + t * vy)) - hw

def _bbox(shape, e):
    k = shape[0]
    if k == 'c':
        return shape[1] - shape[3] - e, shape[2] - shape[3] - e, shape[1] + shape[3] + e, shape[2] + shape[3] + e
    if k == 'r':
        return shape[1] - e, shape[2] - e, shape[3] + e, shape[4] + e
    hw = shape[5] + e
    return min(shape[1], shape[3]) - hw, min(shape[2], shape[4]) - hw, max(shape[1], shape[3]) + hw, max(shape[2], shape[4]) + hw

def paint(layer, shape, net, e=INF):
    """Mark cells within e of the copper shape: owned by net, or -1 where two nets' zones overlap."""
    i0, i1, j0, j1 = _win(*_bbox(shape, e))
    if i0 >= i1 or j0 >= j1:
        return
    X, Y = np.meshgrid(xs[j0:j1], ys[i0:i1])
    hit = _dist(shape, X, Y) <= e
    m = mask[layer][i0:i1, j0:j1]
    m[hit & (m == 0)] = net
    m[hit & (m != net) & (m != 0)] = -1 if net > 0 else -1

def free(layer, shape, net):
    """True if no other net's zone reaches into the copper shape (=> clearance >= 0.1 mm, see header)."""
    i0, i1, j0, j1 = _win(*_bbox(shape, 0.0))
    if i0 >= i1 or j0 >= j1:
        return True
    X, Y = np.meshgrid(xs[j0:j1], ys[i0:i1])
    hit = _dist(shape, X, Y) <= 0.0
    m = mask[layer][i0:i1, j0:j1][hit]
    return bool(np.all((m == 0) | (m == net)))

def netcode(name):
    return b.GetNetsByName()[name].GetNetCode() if name else 0

# paint every pad in the raster area (THT pads on both layers)
for f in b.GetFootprints():
    for p in f.Pads():
        q = p.GetPosition(); x, y = tomm(q.x) - OX, tomm(q.y) - OY
        if abs(x - CX) > HR + 2 or abs(y - CY) > HR + 2:
            continue
        nc = p.GetNetCode() or -1
        if f.GetReference() == 'U5':
            shape = ('c', x, y, tomm(p.GetSize().x) / 2)
        else:
            bb = p.GetBoundingBox(); shape = ('r', tomm(bb.GetLeft()) - OX, tomm(bb.GetTop()) - OY,
                                               tomm(bb.GetRight()) - OX, tomm(bb.GetBottom()) - OY)
        for L in (L1, L4):
            if p.IsOnLayer(L):
                paint(L, shape, nc)

# ---------------------------------------------------------------- copper creation helpers
def track(layer, pts, width, net):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(OX + x0), mm(OY + y0)))
        t.SetEnd(pcbnew.VECTOR2I(mm(OX + x1), mm(OY + y1))); t.SetWidth(mm(width)); t.SetLayer(layer)
        t.SetNetCode(net); t.SetLocked(True); b.Add(t)
        paint(layer, ('s', x0, y0, x1, y1, width / 2), net)

VIAS = []                                         # (x, y, r) of every via placed, any net

def via(x, y, net):
    d, h = VIA_F if in_field(x, y) else VIA_G
    VIAS.append((x, y, d / 2))
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetWidth(mm(d)); v.SetDrill(mm(h)); v.SetNetCode(net)
    v.SetLocked(True); b.Add(v)
    for L in (L1, L4):
        paint(L, ('c', x, y, d / 2), net)
    return d / 2

def via_free(x, y, net):
    d = (VIA_F if in_field(x, y) else VIA_G)[0]
    return free(L1, ('c', x, y, d / 2), net) and free(L4, ('c', x, y, d / 2), net)

# ---------------------------------------------------------------- balls
U5 = FPS['U5']
balls = {}
for p in U5.Pads():
    q = p.GetPosition(); r, c = ROWS.index(p.GetNumber()[0]), int(p.GetNumber()[1:]) - 1
    balls[p.GetNumber()] = dict(r=r, c=c, x=tomm(q.x) - OX, y=tomm(q.y) - OY, net=p.GetNetname(), nc=p.GetNetCode(),
                                ring=min(r, c, 15 - r, 15 - c))
sites_used = set()
def site_key(x, y): return (round(x, 2), round(y, 2))

# ---------------------------------------------------------------- 1. power/GND dog-bones
def sgn(v): return 1 if v > 0 else -1
npow = 0
for name, B in sorted(balls.items(), key=lambda kv: kv[1]['ring']):
    if B['net'] not in POWER:
        continue
    x, y, ring = B['x'], B['y'], B['ring']
    sx, sy = sgn(x - CX), sgn(y - CY)
    corner = (B['r'] in (0, 15)) and (B['c'] in (0, 15))
    if ring == 0 and not corner:
        if B['r'] in (0, 15):
            cands = [(x, y + sy * PITCH)]
        else:
            cands = [(x + sx * PITCH, y)]
    elif ring == 1:
        cands = [(x - sx * 0.4, y - sy * 0.4), (x + sx * 0.4, y - sy * 0.4), (x - sx * 0.4, y + sy * 0.4)]
    else:
        cands = [(x + sx * 0.4, y + sy * 0.4), (x + sx * 0.4, y - sy * 0.4), (x - sx * 0.4, y + sy * 0.4),
                 (x - sx * 0.4, y - sy * 0.4)]
    for vx, vy in cands:
        if site_key(vx, vy) in sites_used or not via_free(vx, vy, B['nc']) \
                or not free(L1, ('s', x, y, vx, vy, 0.1), B['nc']):
            continue
        sites_used.add(site_key(vx, vy)); via(vx, vy, B['nc']); track(L1, [(x, y), (vx, vy)], 0.2, B['nc'])
        npow += 1
        break
    else:
        log.append(f'power ball {name} ({B["net"]}): no via site')

# ---------------------------------------------------------------- 2. signal escapes
NETPOS = {}
for f in b.GetFootprints():
    if f.GetReference() == 'U5':
        continue
    for p in f.Pads():
        q = p.GetPosition(); NETPOS.setdefault(p.GetNetname(), []).append((tomm(q.x) - OX, tomm(q.y) - OY))

def side_of(B):
    cand = {'T': B['r'], 'B': 15 - B['r'], 'L': B['c'], 'R': 15 - B['c']}
    m = min(cand.values()); opts = [k for k, v in cand.items() if v == m]
    if len(opts) > 1 and NETPOS.get(B['net']):
        pts = NETPOS[B['net']]; dx = sum(p[0] for p in pts) / len(pts) - CX; dy = sum(p[1] for p in pts) / len(pts) - CY
        score = {'T': -dy, 'B': dy, 'L': -dx, 'R': dx}; opts = [max(opts, key=lambda k: score[k])]
    return opts[0]

EDGE = {'T': CY - FT, 'B': CY + FL, 'L': CX - FL, 'R': CX + FL}
OUT = {'T': (0, -1), 'B': (0, 1), 'L': (-1, 0), 'R': (1, 0)}
exits = {(s, L): [] for s in 'TBLR' for L in (L1, L4)}
DIRS = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]   # (di, dj)

def is_goal(side, layer, i, j):
    x, y = xy(i, j)
    if side == 'T':
        ok, lat, lo, hi = y < EDGE['T'], x, CX - FL + 0.5, CX + FL - 0.5
    elif side == 'B':
        ok, lat, lo, hi = y > EDGE['B'], x, CX - FL + 0.5, CX + FL - 0.5
    elif side == 'L':
        ok, lat, lo, hi = x < EDGE['L'], y, CY - FT + 0.5, CY + FL - 0.5
    else:
        ok, lat, lo, hi = x > EDGE['R'], y, CY - FT + 0.5, CY + FL - 0.5
    if not ok or not (lo <= lat <= hi):
        return False
    if not all(abs(lat - e) >= 0.4 - 1e-6 for e in exits[(side, layer)]):
        return False
    ox, oy = OUT[side]                 # the 0.2 mm stub outside the field needs 0.2 mm clearance: 0.3 from its axis
    return free(layer, ('s', x, y, x + ox * 0.5, y + oy * 0.5, 0.14), GOAL_NET[0])   # 0.14: exact 0.4 pitch is legal

GOAL_NET = [0]
def astar(layer, start, side, net, max_exp=60000):
    """A* from start (x, y) to just past the side's field edge. Returns list of cells or None."""
    GOAL_NET[0] = net
    m = mask[layer]; si, sj = ij(*start)
    ilo, ihi = ij(0, CY - FT - 0.3)[0], ij(0, CY + FL + 0.3)[0]
    jlo, jhi = ij(CX - FL - 0.3, 0)[1], ij(CX + FL + 0.3, 0)[1]
    ex, ey = EDGE[side], EDGE[side]
    def h(i, j):
        x, y = xy(i, j)
        d = {'T': y - ey, 'B': ey - y, 'L': x - ex, 'R': ex - x}[side]
        return max(d, 0) / G
    openq = [(h(si, sj), 0.0, si, sj, -1)]; best = {(si, sj, -1): 0.0}; prev = {}
    n = 0
    while openq:
        f, g, i, j, d = heapq.heappop(openq); n += 1
        if n > max_exp:
            return None
        if is_goal(side, layer, i, j):
            path = [(i, j)]; k = (i, j, d)
            while k in prev:
                k = prev[k]; path.append((k[0], k[1]))
            return path[::-1]
        for nd, (di, dj) in enumerate(DIRS):
            if d >= 0:
                turn = min((nd - d) % 8, (d - nd) % 8)
                if turn > 2:
                    continue
                pen = (0, 0.6, 1.5)[turn]
            else:
                pen = 0
            ni, nj = i + di, j + dj
            if not (ilo <= ni <= ihi and jlo <= nj <= jhi):
                continue
            v = m[ni, nj]
            if v != 0 and v != net:
                continue
            if di and dj:                                  # no corner cutting past an obstacle
                v1, v2 = m[i + di, j], m[i, j + dj]
                if (v1 != 0 and v1 != net) or (v2 != 0 and v2 != net):
                    continue
            # lateral bias: moving sideways toward the middle of the side costs extra, so each escape takes the
            # channel on its corner side and neighbours don't steal each other's channels
            if side in 'TB':
                lat0, lat1, mid = j, nj, N0
            else:
                lat0, lat1, mid = i, ni, N0
            if abs(lat1 - mid) < abs(lat0 - mid):
                pen += 0.35
            ng = g + (1.41421 if di and dj else 1.0) + pen
            key = (ni, nj, nd)
            if ng < best.get(key, 1e18):
                best[key] = ng; prev[key] = (i, j, d)
                heapq.heappush(openq, (ng + h(ni, nj), ng, ni, nj, nd))
    return None

def simplify(cells):
    pts = [xy(*c) for c in cells]
    out = [pts[0]]
    for k in range(1, len(pts) - 1):
        a, bb, c = out[-1], pts[k], pts[k + 1]
        if abs((bb[0] - a[0]) * (c[1] - bb[1]) - (bb[1] - a[1]) * (c[0] - bb[0])) > 1e-9:
            out.append(bb)
    out.append(pts[-1])
    return out

def commit(layer, side, path, net, start_pt):
    pts = simplify(path); pts[0] = start_pt
    ex, ey = pts[-1]; ox, oy = OUT[side]
    lat = ex if side in 'TB' else ey
    exits[(side, layer)].append(lat)
    track(layer, pts, W_SIG, net)
    track(layer, [(ex, ey), (ex + ox * 0.5, ey + oy * 0.5)], 0.2, net)     # 0.2 mm stub: Freerouting continues here

sig = [(B['ring'], side_of(B), name, B) for name, B in balls.items()
       if B['net'] not in POWER and not B['net'].startswith('unconnected') and B['net']]
# order: outer ring; then camera + clock nets (they get first pick of the L1 channels: no vias on the camera bus
# or clocks); then the rest ring by ring. Within a group, from the corners inward (matches the lateral bias).
PRIO = ('CAM_', 'CLK_25M', 'SDRAM_CLK', 'FIFO_CLK')   # FIFO_CLK (P11): 60 MHz PLL input, L1 preferred
def lat_key(t):
    lat = t[3]['c'] if t[1] in 'TB' else t[3]['r']
    return -abs(lat - 7.5)
FIRST = [a for a in sys.argv[2:]]              # balls that failed in an earlier pass: route them right after ring 1
sig.sort(key=lambda t: (0 if t[0] == 0 else (1 if t[2] in FIRST else (2 if t[3]['net'].startswith(PRIO) else 3)),
                        FIRST.index(t[2]) if t[2] in FIRST else 0, t[0], t[1], lat_key(t)))
# ---- top side: planned, not searched. 14 escapes from rows B/C need the 7 row-A channels between columns 2.5
# and 8.5 (one trace per channel), so two must leave on L4; only row-C balls can take a via without blocking a
# channel, and C6/C7 (camera D6/D7) are the ones whose removal makes the rest fit. Everything else goes straight
# up at exactly 0.4 mm pitch (row-A balls at integer columns, the others in the .5 channels between them).
# Neighbours this gives: PCLK (A7) between SIOD and HREF; CLK_25M (C8, channel 8.5) between VSYNC and BTN;
# XCLK (A12) between LED3 and UART RX. See requirements.md §7.
TOP_B = {'B4': 3.5, 'B5': 5.5, 'B7': 6.5, 'B8': 7.5, 'B9': 9.5, 'B10': 10.5, 'B11': 11.5, 'B13': 12.5, 'B14': 14.5}
TOP_C = {'C4': 2.5, 'C5': 4.5, 'C8': 8.5}     # channel; C4 jogs sideways between rows B and C (B3 is NC)
FORCE_VIA = {'C6', 'C7', 'M12', 'R10', 'R9', 'M15', 'P9', 'P10', 'N10', 'J15', 'N11', 'N12', 'P13'}
# Static or slow balls in the bottom-right corner take a dog-bone via and leave the scarce L1 channels between the
# ring-1 balls to FIFO_CLK (P11) and the 60 MHz FIFO bus: M12 FIFO_SIWU, M15 FT_TCK_OFF, the config straps/status
# R10 CFG_2, P10 CFG_1, N10 CFG_0, P9 DONE, R9 PROGRAMN (button), and Pmod A GPIO J15. (Pmod B's inner-ring
# balls moved to free bank-2 balls F15/G16/H15/K16 on 2026-12-08 to thin out this corner.) FIFO OE#/RD#/TXE#
# (N11/N12/P13) also go via: on L1 they found the corner channels taken and snaked 4-5 mm left under rows M/N,
# walling in the flash/config balls. L4 runs over the +3V3 plane (L3), the same rail as both ends' I/O.
def colx(k): return CX + (k - 8.5) * PITCH
yA, yB = balls['A1']['y'], balls['B1']['y']
done = {'L1': 0, 'via+L4': 0, 'planned L1': 0}
METHOD = {}
FAILED = []
planned = set()
for name, B in balls.items():
    if B['net'] in POWER or B['net'].startswith('unconnected') or not B['net'] or side_of(B) != 'T':
        continue
    x, y, net = B['x'], B['y'], B['nc']
    if B['r'] == 0:
        pts = [(x, y)]; lane = x
    elif name in TOP_B:
        lane = colx(TOP_B[name]); pts = [(x, y), (lane, y - abs(lane - x))]
    elif name in TOP_C:
        lane = colx(TOP_C[name]); xh = x - PITCH / 2 * sgn(x - lane) if abs(lane - x) > 1e-6 else x
        pts = [(x, y), (xh, y - PITCH / 2), (lane, y - PITCH / 2)]
    else:
        continue
    pts.append((lane, EDGE['T'] - 0.05))
    pts = [pts[0]] + [p_ for k_, p_ in enumerate(pts[1:], 1) if math.hypot(p_[0] - pts[k_ - 1][0], p_[1] - pts[k_ - 1][1]) > 1e-6]
    for a_, b_ in zip(pts, pts[1:]):
        if not free(L1, ('s', *a_, *b_, W_SIG / 2), net):
            log.append(f'PLANNED ROUTE {name} clashes at {a_}->{b_}')
    track(L1, pts, W_SIG, net)
    ex, ey = pts[-1]; track(L1, [(ex, ey), (ex, ey - 0.5)], 0.2, net); exits[('T', L1)].append(ex)
    planned.add(name); METHOD[name] = 'L1'; done['planned L1'] += 1
PENDING_SIG = {site_key(B['x'], B['y']) for _, _, n_, B in sig if n_ not in planned}
def contested(vx, vy, own):
    """Unrouted signal balls (other than own) that also touch via site (vx, vy): taking it may wall them in."""
    return sum(1 for a in (-0.4, 0.4) for c in (-0.4, 0.4)
               if site_key(vx + a, vy + c) in PENDING_SIG and site_key(vx + a, vy + c) != own)
for ring, side, name, B in sig:
    if name in planned:
        continue
    x, y, net = B['x'], B['y'], B['nc']
    PENDING_SIG.discard(site_key(x, y))
    path = None if name in FORCE_VIA else astar(L1, (x, y), side, net)
    if path:
        commit(L1, side, path, net, (x, y)); done['L1'] += 1; METHOD[name] = 'L1'
        continue
    sx, sy = sgn(x - CX), sgn(y - CY); ox, oy = OUT[side]
    cands = sorted([(x + a * 0.4, y + c * 0.4) for a in (-1, 1) for c in (-1, 1)],   # least contested, then most outward
                   key=lambda p: (contested(p[0], p[1], site_key(x, y)), -((p[0] - x) * ox + (p[1] - y) * oy)))
    ok = False
    for vx, vy in cands:
        if site_key(vx, vy) in sites_used or not via_free(vx, vy, net) \
                or not free(L1, ('s', x, y, vx, vy, W_SIG / 2), net):
            continue
        path = astar(L4, (vx, vy), side, net)
        if not path:
            continue
        sites_used.add(site_key(vx, vy)); via(vx, vy, net); track(L1, [(x, y), (vx, vy)], W_SIG, net)
        commit(L4, side, path, net, (vx, vy)); done['via+L4'] += 1; ok = True; METHOD[name] = 'L4'
        break
    if not ok:
        log.append(f'escape FAILED: {name} {B["net"]} (ring {ring + 1}, side {side})'); FAILED.append(name)

# ---------------------------------------------------------------- 3./4. decoupling placement
def cap_parts(ref, x, y, rot, layer, via_off=None, via_pts=None):
    """Copper of a 2-pad cap at (x, y): pads (rects), vias, connecting traces. rot 0 = pads along x."""
    f = FPS[ref]
    if f.IsFlipped() != (layer == L4):
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    f.SetOrientationDegrees(rot); f.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
    pads = []
    for p in f.Pads():
        bb = p.GetBoundingBox(); q = p.GetPosition()
        pads.append((p.GetNetCode(), ('r', tomm(bb.GetLeft()) - OX, tomm(bb.GetTop()) - OY,
                                       tomm(bb.GetRight()) - OX, tomm(bb.GetBottom()) - OY),
                     (tomm(q.x) - OX, tomm(q.y) - OY)))
    vias = []
    for k, (nc, shape, (px, py)) in enumerate(pads):
        if via_pts:
            vx, vy = via_pts[k]
        else:
            ux, uy = px - x, py - y; L = math.hypot(ux, uy); ux, uy = ux / L, uy / L
            # at least pad half-length + via ring + WEB past the pad centre: the ring must not touch its own pad,
            # or there is no solder-mask dam and the joint's solder runs down the via at reflow
            half = abs(ux) * (shape[3] - shape[1]) / 2 + abs(uy) * (shape[4] - shape[2]) / 2
            vr = (VIA_F if in_field(px + ux * via_off, py + uy * via_off) else VIA_G)[0] / 2
            o = max(via_off, half + vr + WEB + 0.02)       # +0.02: the 0.05 mm raster / bbox rounding
            vx, vy = round(px + ux * o, 3), round(py + uy * o, 3)
        vias.append((nc, vx, vy, (px, py)))
    return pads, vias

def crt_box(ref, vias):
    f = FPS[ref]; c = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd); bb = c.BBox()
    xs_ = [tomm(bb.GetLeft()) - OX, tomm(bb.GetRight()) - OX] + [v[1] - 0.3 for v in vias] + [v[1] + 0.3 for v in vias]
    ys_ = [tomm(bb.GetTop()) - OY, tomm(bb.GetBottom()) - OY] + [v[2] - 0.3 for v in vias] + [v[2] + 0.3 for v in vias]
    return (min(xs_), min(ys_), max(xs_), max(ys_))

def cap_ok(pads, vias, layer, crt_boxes, box):
    for (a0, b0, a1, b1) in crt_boxes:
        if box[0] < a1 and box[2] > a0 and box[1] < b1 and box[3] > b0:
            return False
    for nc, shape, _ in pads:
        if not free(layer, shape, nc):
            return False
    for nc, vx, vy, (px, py) in vias:
        if site_key(vx, vy) in sites_used or not via_free(vx, vy, nc):
            return False
        vr = (VIA_F if in_field(vx, vy) else VIA_G)[0] / 2
        for _, (_, x0, y0, x1, y1), _ in pads:                 # ring >= WEB from both of the cap's own pads
            if math.hypot(max(x0 - vx, 0, vx - x1), max(y0 - vy, 0, vy - y1)) < vr + WEB:
                return False
        if not free(layer, ('s', px, py, vx, vy, 0.15), nc):
            return False
    for _, (_, x0, y0, x1, y1), _ in pads:                     # and no existing via (same net too) under a pad
        for (ex, ey, er) in VIAS:
            if ex < x0 - 0.5 or ex > x1 + 0.5 or ey < y0 - 0.5 or ey > y1 + 0.5:
                continue
            if math.hypot(max(x0 - ex, 0, ex - x1), max(y0 - ey, 0, ey - y1)) < er + WEB:
                return False
    return True

def cap_commit(ref, pads, vias, layer):
    for nc, shape, _ in pads:
        paint(layer, shape, nc)
    for nc, vx, vy, (px, py) in vias:
        sites_used.add(site_key(vx, vy)); via(vx, vy, nc); track(layer, [(px, py), (vx, vy)], 0.3, nc)

def boxes_top():
    out = []
    for f in b.GetFootprints():
        if f.IsFlipped() or f.GetReference().startswith('C') and f.GetReference() in PENDING:
            continue
        c = f.GetCourtyard(pcbnew.F_CrtYd); bb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False, False)
        x0, y0 = tomm(bb.GetLeft()) - OX, tomm(bb.GetTop()) - OY
        if x0 < -5:                                      # parked
            continue
        out.append((x0, y0, tomm(bb.GetRight()) - OX, tomm(bb.GetBottom()) - OY))
    return out

RING = {'C50': '+1V1', 'C51': '+1V1', 'C52': '+1V1', 'C53': '+1V1', 'C54': '+1V1', 'C55': '+1V1',
        'C59': '+2V5A', 'C60': '+2V5A'}
RING.update({'C%d' % n: '+3V3' for n in range(62, 75)})
BULK = ['C80', 'C81', 'C56', 'C57', 'C58', 'C61', 'C76', 'C77', 'C78', 'C75', 'C79']   # 22u first: largest parts get first pick
TARGET = {                                       # spread round the package; 1V1 nearest the core's sides
    'C50': (CX - 1.0, CY + 9.0), 'C51': (CX + 1.5, CY + 9.0), 'C52': (CX + 9.0, CY - 1.0), 'C53': (CX + 9.0, CY + 1.5),
    'C54': (CX + 9.0, CY - 8.0), 'C55': (CX - 9.0, CY + 9.0), 'C59': (CX + 9.0, CY - 4.0), 'C60': (CX - 3.5, CY + 9.0),
    'C62': (CX + 4.0, CY + 9.0), 'C63': (CX - 6.0, CY + 9.0), 'C64': (CX + 9.0, CY + 4.0), 'C65': (CX + 9.0, CY - 6.0),
    'C66': (CX + 6.5, CY + 9.0), 'C67': (CX + 9.0, CY + 6.5), 'C68': (CX - 9.0, CY - 8.0), 'C69': (CX + 6.0, CY - 8.5),
    'C70': (CX - 9.0, CY + 6.0), 'C71': (CX - 9.0, CY - 5.0), 'C72': (CX + 9.0, CY + 9.0), 'C73': (CX - 4.0, CY - 8.5),
    'C74': (CX + 2.0, CY - 8.5),
    'C56': (CX - 9.5, CY + 9.5), 'C57': (CX + 10.0, CY - 9.0), 'C58': (CX + 11.5, CY + 0.0), 'C61': (CX + 11.5, CY - 3.0),
    'C75': (CX + 11.5, CY - 7.0), 'C76': (CX + 11.0, CY - 5.0), 'C79': (CX - 12.0, CY - 11.0), 'C77': (CX - 11.0, CY - 9.0),
    'C78': (CX - 6.0, CY + 11.5), 'C80': (CX - 11.5, CY - 7.5), 'C81': (CX - 11.5, CY + 9.0)}
PENDING = set(RING) | set(BULK)
FALLBACK = {'C81': [(CX - 12.0, CY + 2.0), (CX - 12.0, CY - 3.0), (CX + 12.0, CY + 10.0), (CX + 12.0, CY - 11.0), (CX - 13.0, CY + 12.0)],
            'C75': [(CX + 12.0, CY - 11.0), (CX - 12.0, CY - 11.0), (CX - 12.5, CY + 5.0)],   # +3V3 bulk: any spot on the plane works;
            'C79': [(CX - 12.0, CY - 11.0), (CX + 12.0, CY - 11.0), (CX - 12.5, CY - 1.0)]}   # bottom-right is kept for the FIFO
# generic fallback for bulk caps (10-22 uF): their job is the low-MHz band, where a few mm of plane spreading
# inductance doesn't matter, so any free spot around the package on the rail's plane will do
RING_FB = [(CX + dx, CY + dy) for dx, dy in ((-13, -12), (13, -12), (-14, 0), (14, 0), (-13, 13), (0, -12.5), (-7, 13.5),
                                              (21, -1), (21, 2.5), (22.5, -1), (22.5, 2.5))]   # last 4: free area x 59-64
FALLBACK.update({'C66': [(CX - 7.5, CY + 9.0), (CX - 9.0, CY + 3.0), (CX + 9.0, CY - 2.5)],   # +3V3 100n: bottom-right is
                 'C72': [(CX - 9.0, CY - 2.0), (CX + 9.0, CY - 9.0), (CX - 9.0, CY + 1.0)]})  # full of FIFO escapes
cbox = boxes_top()
# Block 3 rev B keepouts (place.py reserves the same areas for parts): no cap or cap via may sit in
#  - the FIFO strip under the BGA (control lines, CLKOUT->P11, JTAG balls -> U13/J2), and
#  - the FIFO data corridor on the BGA's right (D7..D0 from rows K-N down to U7's top-right corner).
FIFO_KEEPOUT = [(CX - 4.0, CY + FL - 0.2, 54.1, 41.3), (CX + FL - 0.2, 28.6, 54.1, 45.0)]
cbox += FIFO_KEEPOUT
CRT_U5 = (CX - 8.05, CY - 8.05, CX + 8.05, CY + 8.05)
placed_caps = {}
for ref in list(RING) + BULK:
    best = None; f0 = FPS[ref]; home = (f0.GetPosition(), f0.GetOrientationDegrees())
    off = 0.65 if ref in RING else 0.75
    for tx, ty in [TARGET[ref]] + FALLBACK.get(ref, []) + (RING_FB if ref in BULK else []):
     if best:
        break
     for rad in [k10 / 10 for k10 in range(100)]:
         n = max(1, int(2 * math.pi * rad / 0.1))
         for k in range(n):
             a = 2 * math.pi * k / n; x, y = round(float(tx + rad * math.cos(a)), 2), round(float(ty + rad * math.sin(a)), 2)
             if max(abs(x - CX), abs(y - CY)) > HR - 2.5:      # outside the raster: copper not modelled
                 continue
             if CRT_U5[0] - 1.6 < x < CRT_U5[2] + 1.6 and CRT_U5[1] - 1.6 < y < CRT_U5[3] + 1.6 and \
                     CRT_U5[0] < x < CRT_U5[2] and CRT_U5[1] < y < CRT_U5[3]:
                 continue
             for rot in ((0, 90) if abs(x - CX) > abs(y - CY) else (90, 0)):
                 pads, vias = cap_parts(ref, x, y, rot, L1, via_off=off)
                 xs_ = [s[1] for _, s, _ in pads] + [s[3] for _, s, _ in pads] + [v[1] for v in vias]
                 ys_ = [s[2] for _, s, _ in pads] + [s[4] for _, s, _ in pads] + [v[2] for v in vias]
                 box = crt_box(ref, vias)
                 if box[0] < CRT_U5[2] and box[2] > CRT_U5[0] and box[1] < CRT_U5[3] and box[3] > CRT_U5[1]:
                     continue
                 if box[1] < CY - FT and box[3] > CY - FT - 3.0 and abs(x - CX) < FL:   # keep the camera band free
                     continue
                 if cap_ok(pads, vias, L1, cbox, box):
                     best = (x, y, rot, pads, vias, box); break
             if best:
                 break
         if best:
             break
    if not best:
        f0.SetPosition(home[0]); f0.SetOrientationDegrees(home[1])      # back to its parking spot
        log.append(f'cap {ref}: no spot near target'); continue
    x, y, rot, pads, vias, box = best
    cap_parts(ref, x, y, rot, L1, via_off=off)
    cap_commit(ref, pads, vias, L1); cbox.append(box); placed_caps[ref] = (x, y, rot)
    d_edge = max(abs(x - CX), abs(y - CY)) - 7.0
    if ref in RING and d_edge > 3.0:
        log.append(f'note: {ref} centre {d_edge:.1f} mm from the package edge (> 3 mm)')

# back side: cap between two free diagonal via sites 2.4 mm apart (sites at the ball-grid half positions)
BACK = {'C140': '+1V1', 'C141': '+1V1', 'C142': '+1V1', 'C143': '+1V1', 'C144': '+1V1', 'C145': '+1V1',
        'C146': '+3V3', 'C147': '+3V3', 'C148': '+3V3'}   # C149 dropped 2026-12-08: no via-safe spot
core = [(B['x'], B['y']) for B in balls.values() if B['net'] == '+1V1']
ccx = sum(p[0] for p in core) / len(core); ccy = sum(p[1] for p in core) / len(core)
sites = [(CX + k * 0.4, CY + m * 0.4) for k in range(-16, 17, 2) for m in range(-16, 17, 2)]   # even = between balls
bcbox = []
for ref, rail in BACK.items():
    best = None
    opts = []
    for (sx_, sy_) in sites:
        # 2.4 mm pairs first; 3.2 mm pairs (0.4 mm longer stubs each side) only where no 2.4 mm pair is free
        for (dx, dy, rot) in ((2.4, 0, 0), (0, 2.4, 90), (3.2, 0, 0), (0, 3.2, 90)):
            mx, my = sx_ + dx / 2, sy_ + dy / 2
            lim = 9.0 if rail == '+3V3' else 7.0      # 1V1 under the core; 3V3 serves outer-ring VCCIO: field band OK
            if abs(mx - CX) > lim or abs(my - CY) > lim:
                continue
            opts.append((math.hypot(mx - ccx, my - ccy) + (20.0 if dx + dy > 3 else 0.0), mx, my, rot, (sx_, sy_), (sx_ + dx, sy_ + dy)))
    opts.sort()
    for _, mx, my, rot, s1, s2 in opts:
        pads, _ = cap_parts(ref, mx, my, rot, L4, via_off=0)
        # pad 1 (rail) takes the via on its side
        p1 = min((s1, s2), key=lambda s: math.hypot(s[0] - pads[0][2][0], s[1] - pads[0][2][1]))
        p2 = s2 if p1 == s1 else s1
        pads, vias = cap_parts(ref, mx, my, rot, L4, via_pts=[p1, p2])
        box = crt_box(ref, vias)
        if cap_ok(pads, vias, L4, bcbox, box):
            best = (mx, my, rot, pads, vias, box, [p1, p2]); break
    if not best:
        f0 = FPS[ref]; f0.Flip(f0.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
        f0.SetPosition(pcbnew.VECTOR2I(mm(OX - 60), mm(OY + 10)))
        log.append(f'back cap {ref}: no spot (parked off-board)'); continue
    mx, my, rot, pads, vias, box, vp = best
    cap_parts(ref, mx, my, rot, L4, via_pts=vp)
    cap_commit(ref, pads, vias, L4); bcbox.append(box)

b.Save(PCB)
print(f'power dog-bones {npow}, escapes {done}, caps placed {len(placed_caps)}/{len(RING) + len(BULK)}')
for l in log:
    print(' ', l)
v12 = sorted(n for r_, s_, n, B in sig if METHOD.get(n) == 'L4' and r_ <= 1)
print('ring 1-2 balls that needed a via:', ' '.join(f'{n}({balls[n]["net"]})' for n in v12))
crit = [n for r_, s_, n, B in sig if B['net'].startswith(('CAM_', 'CLK_25M', 'SDRAM_CLK'))]
print('FAILED_BALLS', ' '.join(FAILED))
print('camera/clock escapes:', ' '.join(f'{n}:{METHOD.get(n, "FAIL")}' for n in sorted(crit)))
