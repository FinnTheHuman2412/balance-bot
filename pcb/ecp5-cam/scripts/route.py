"""Grid maze router for the nets Claude routes by hand-rules (power traces, clocks): pcb/CLAUDE.md routing steps 1-2.

Not an autorouter for the board. It routes ONE net at a time to the rules given for that net (width, clearance,
layers, via cost), so that each choice can be explained, and it never thins a track except where it has to
neck into a pad (or inside the BGA field, where 0.10 mm is the house rule).

Method: the copper raster (rast.py, 0.05 mm) gives, per layer, the distance from every cell to the nearest
copper of ANOTHER net (scipy EDT). A cell is usable if a track of width w fits there with clearance c. A* runs
on a 0.1 mm grid, 8 directions, both outer layers; a layer change costs `via_cost` mm and needs room for a
0.6/0.3 via (0.45/0.2 in the field) and 0.5 mm hole-to-hole. Multi-pad nets grow as a tree: the nearest
unconnected pad is routed to the copper already joined to the first pad, until all pads are one piece.
Every emitted segment is checked again against the exact geometry before it is added.
"""
import heapq
import math

import numpy as np
import pcbnew
from scipy import ndimage

from rast import WEB, G, L1, L3, L4, OX, OY, SIG, tomm

FIELD = (29.4, 18.4, 50.6, 38.6)              # BGA_FIELD rule area
LAYERS = SIG                                   # L1, L3 (In2), L6 (B.Cu); NetRouter.layers can restrict it
S = 2                                          # default routing grid = S x raster cell = 0.1 mm
DIRS = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
        (-1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)), (1, 1, math.sqrt(2))]
MARGIN = 0.03                                  # raster rounding allowance
NECK = 1.0                                     # mm from a pad within which a power track may neck down
VMARGIN = 0.04                                 # via sites: an off-grid via's disc is misjudged by up to half a
                                               # cell diagonal (0.035 mm); MARGIN 0.03 missed one by 0.0009 mm
PIN_ESC = 0.5                                  # clr_sig is waived this close to the net's own pads (a pin escape)
ESC_R = 1.2                                    # clr_sig fallback: escape radius round a stuck piece
ESC_GAIN = 0.8                                 # clr_sig: take the near-pad escape if it costs < this x the strict route
ESC_BAND = 1.0                                 # clr_sig fallback: band outside the BGA field (finger ends, vias)


class NetRouter:
    def __init__(self, R, board):
        self.R, self.b = R, board
        self.layers = LAYERS         # routing layers; a 6-layer route may use L1, L3 and L6 (through vias join all three)
        self.ny, self.nx = R.occ[L1].shape
        Y, X = np.mgrid[0:self.ny, 0:self.nx]
        self.infield = (X * G > FIELD[0]) & (X * G < FIELD[2]) & (Y * G > FIELD[1]) & (Y * G < FIELD[3])
        # nets the dru's "Clock spacing" rule exempts (GND and the Power class, except the bucks' switch nodes);
        # copper of every other net is "signal" copper for clr_sig (see maps). Reserves (occ -1) count as exempt.
        self.relaxed = {-1}
        for code, ni in board.GetNetInfo().NetsByNetcode().items():
            nm = ni.GetNetname()
            if nm == 'GND' or (ni.GetNetClassName() == 'Power' and not nm.startswith('SW_')):
                self.relaxed.add(code)
        self.clr_sig = None
        self.relax_extra = set()     # per route: nets the caller exempts from clr_sig too (e.g. the same clock's chain)
        self.waive = None            # per route: cells where the caller waives clr_sig (a documented narrow lane)
        # per route: nets this route keeps hot_clr (instead of clr) away from, outside the field. The reverse of
        # clr_sig: a SIGNAL route (SDRAM) keeping the dru's 0.3 mm 'Clock spacing' from Clock-class copper.
        self.hot, self.hot_clr = set(), None
        # per route: track raster margin. MARGIN (0.03) keeps off-grid geometry safe, but it also forbids running
        # at exactly 0.2 mm beside another 0.2 mm track, i.e. the 0.4 mm pitch the BGA fan-out ends at. A bus that
        # leaves those fingers on the 0.05 grid (sdram.py) passes margin=-0.001: on-grid distances are exact on the
        # raster, and DRC checks the rest.
        self.margin = MARGIN
        # per route: a separate margin for the fan-out band just outside the field (finger ends at 0.4 mm pitch). A bus
        # that leaves the fingers needs -0.001 there, but nowhere else: between 0.5 mm-pitch QFP pins (U7) an on-grid
        # raster distance of exactly 0.2 mm can be 0.2 minus a rounding error in DRC. None = self.margin everywhere.
        self.band_margin = None
        # per route: in the fan-out band, move only straight out from the field (horizontal in the east / west bands,
        # vertical in the north / south ones). Lines leaving 0.4 mm-pitch finger tips then run side by side at exactly
        # 0.2 mm; a diagonal jog at a tip is what breaks that (DRC 0.17-0.19 mm in the 6-layer FIFO trials).
        self.band_dirs = False      # (tried in the 6-layer FIFO trials: costs 3 of 15 nets; off by default)
        # per route: mm-equivalent cost of a change of direction. On the 0.05 mm grid A* otherwise picks freely among
        # equal-cost staircases, and a staircase's 0.05 mm jogs are what come within 0.17-0.19 mm of a neighbour at a
        # 0.4 mm-pitch finger tip. A small cost prefers straight runs without forbidding anything. (The predecessor's
        # direction is read from the search tree, so it's a tie-breaker, not an exact turn-aware search.)
        self.turn_cost = 0.0
        self.esc = None              # per piece: cells where clr_sig is waived (fallback escape region, see route)
        # per route: cells where no via may go, e.g. an L4 power island's trunk (power_l4.PATHS). A plane flows round
        # a via, but a 1.0 mm via + clearance hole in a 1.6 mm neck splits the island.
        self.via_block = None
        # per route: raster margin for FIELD via sites (default VMARGIN 0.04, for off-grid geometry). Between two 0.10 mm
        # fingers 0.8 mm apart on the 0.05 grid a 0.45 via clears each by exactly 0.125 mm (rule 0.10): on-grid
        # distances are exact on the raster, so a caller routing on-grid fan-out may pass 0.01; DRC checks the rest.
        self.field_vmargin = None
        # per route: raster margin for 0.10 mm FIELD tracks (default MARGIN 0.03). A thin diagonal track is painted only
        # where cell centres fall inside it, so it reads up to ~0.035 mm farther away than it is: 6-layer camera stage DRC
        # found 0.075-0.093 mm gaps (rule 0.10) at 0.03 / 0.02.
        self.field_margin = None
        self.window = None           # per route: bool mask; A* stays inside it (None = whole board)
        self.field_via = None        # per route: field cells where a 0.45 / 0.2 via may go (default: none in the field)
        # the fan-out band just outside the field (finger ends, dog-bone vias): 0.8 mm pitch, no room for 0.3 mm
        self.band = ~self.infield & (ndimage.distance_transform_edt(~self.infield) * G <= ESC_BAND)
        Yb, Xb = np.mgrid[0:self.ny, 0:self.nx]
        xin = (Xb * G > FIELD[0]) & (Xb * G < FIELD[2]); yin = (Yb * G > FIELD[1]) & (Yb * G < FIELD[3])
        self.hband = self.band & yin & ~xin          # east / west of the field: horizontal moves only
        self.vband = self.band & xin & ~yin          # north / south: vertical moves only

    # -------------------------------------------------------------- maps
    def maps(self, net, clr, wmin, field_ok, l1_block=None, wmax=None, pads=()):
        """dist[layer]: mm from each raster cell to other-net copper. ok[layer]: cell usable by a wmin track."""
        dist, ok = {}, {}
        padm = np.zeros_like(self.R.occ[L1], bool)
        for (x, y, hw, hh) in pads:
            i0, j0 = self.R.ij(x - hw, y - hh); i1, j1 = self.R.ij(x + hw, y + hh)
            padm[i0:i1 + 1, j0:j1 + 1] = True
        pad_d = ndimage.distance_transform_edt(~padm) * G
        near_pad = pad_d <= NECK
        pin_esc = pad_d <= PIN_ESC
        extra = max(0.0, (self.clr_sig or clr) - clr)
        dvia = {}                                # distances for via sites: no pin-escape waiver (a via is not a pin escape)
        for L in self.layers:
            other = (self.R.occ[L] != 0) & (self.R.occ[L] != net)
            d = ndimage.distance_transform_edt(~other) * G
            if extra:
                # a larger clearance to other SIGNALS only (clock routing: dru 'Clock spacing' 0.3 vs 0.2 to power / GND).
                # Shortening the distance to signal copper by the difference makes every threshold below (track
                # width, neck, via sites) apply clr_sig to signals and clr to power. Not within PIN_ESC of the net's
                # own pads: a clock leaving a 0.5 mm-pitch pin is 0.25 mm from the next pin, set by the package.
                sig = other & ~np.isin(self.R.occ[L], list(self.relaxed | self.relax_extra))
                ds = ndimage.distance_transform_edt(~sig) * G
                # Outside BGA_FIELD only, like the dru rule: between the balls the 0.10 mm field rule is the limit.
                waive = np.zeros_like(pin_esc)
                for m in (self.esc, self.waive):
                    if m is not None:
                        waive = waive | m
                dvia[L] = np.where(self.infield, d, np.minimum(d, np.where(waive, ds, ds - extra)))
                d = np.where(self.infield, d, np.minimum(d, np.where(waive | pin_esc, ds, ds - extra)))
            else:
                dvia[L] = d
            if self.hot and self.hot_clr:
                hm = np.isin(self.R.occ[L], list(self.hot)) & (self.R.occ[L] != net)
                if hm.any():
                    dh = ndimage.distance_transform_edt(~hm) * G - (self.hot_clr - clr)
                    d = np.where(self.infield, d, np.minimum(d, dh))
                    dvia[L] = np.where(self.infield, dvia[L], np.minimum(dvia[L], dh))
            if L == L1 and l1_block is not None:
                d = np.where(l1_block, 0.0, d)
            dist[L] = d
            # full width everywhere; the narrower wmin only within NECK mm of one of the net's own pads
            # ("never neck a power track", pcb/CLAUDE.md: it may only narrow where it enters a pad)
            mg = self.margin if self.band_margin is None else np.where(self.band, self.band_margin, self.margin)
            u = (d > (wmax or wmin) / 2 + clr + mg) | ((d > wmin / 2 + clr + mg) & near_pad)
            fu = d > 0.05 + 0.10 + (MARGIN if self.field_margin is None else self.field_margin)   # 0.10 / 0.10 in the field
            ok[L] = np.where(self.infield, fu & field_ok.get(L, False), u)
        # via sites: copper room on both layers + 0.5 mm hole-to-hole from every hole (own net too)
        holes = np.zeros_like(self.R.occ[L1], bool)
        for (x, y, r, rd, n) in self.R.vias:
            self._disc(holes, x, y, rd + 0.5)
        for (x, y, hr) in self.R.holes:
            self._disc(holes, x, y, hr + 0.5)
        hd = ndimage.distance_transform_edt(~holes) * G
        if l1_block is not None:
            dvia[L1] = np.where(l1_block, 0.0, dvia[L1])
        # a through via cuts every signal layer, routed on or not: room on all of them
        for L in SIG:
            if L not in dvia:
                dvia[L] = ndimage.distance_transform_edt(~((self.R.occ[L] != 0) & (self.R.occ[L] != net))) * G
        via_out = (hd > 0.15 + VMARGIN)
        for L in SIG:
            via_out &= dvia[L] > 0.3 + clr + VMARGIN
        for L in SIG:                         # ring >= WEB from every SMD pad, the net's own too (rast.Raster.smd)
            via_out &= ndimage.distance_transform_edt(~self.R.smd[L]) * G > 0.3 + WEB + VMARGIN
        via = np.where(self.infield, False, via_out)   # no new vias inside the fanned-out field
        if self.field_via is not None:
            # opt-in: 0.45 / 0.2 field vias (house rule) in the cells the caller allows, e.g. the BGA's ball-free strip
            # (sdram.py). Copper room for the 0.225 ring + 0.10 field clearance on both layers; hole edge >= 0.5 mm
            # from every hole (hd is measured from discs of radius rd_other + 0.5, so the own 0.1 drill radius + margin)
            vm = VMARGIN if self.field_vmargin is None else self.field_vmargin
            fv = hd > 0.10 + vm
            for L in SIG:
                fv &= dvia[L] > 0.225 + 0.10 + vm
            for L in SIG:
                fv &= ndimage.distance_transform_edt(~self.R.smd[L]) * G > 0.225 + WEB + vm
            via = via | (self.field_via & self.infield & fv)
        if l1_block is not None:
            via &= ~l1_block
        if self.via_block is not None:
            via &= ~self.via_block
        return dist, ok, via

    def _disc(self, m, x, y, r):
        i0, i1 = max(int((y - r) / G), 0), min(int((y + r) / G) + 2, self.ny)
        j0, j1 = max(int((x - r) / G), 0), min(int((x + r) / G) + 2, self.nx)
        Y, X = np.mgrid[i0:i1, j0:j1]
        m[i0:i1, j0:j1] |= np.hypot(X * G - x, Y * G - y) <= r

    # -------------------------------------------------------------- connectivity of the net's own copper
    def components(self, net):
        lab, off = {}, 0
        for L in SIG:
            l, n = ndimage.label(self.R.occ[L] == net, structure=np.ones((3, 3)))
            lab[L] = np.where(l > 0, l + off, 0); off += n
        parent = list(range(off + 1))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]; a = parent[a]
            return a
        for (x, y, r, rd, n) in self.R.vias:
            if n != net:
                continue
            i, j = self.R.ij(x, y)
            ls = [lab[L][i, j] for L in SIG if lab[L][i, j]]
            for a in ls[1:]:
                parent[find(a)] = find(ls[0])
        lut = np.array([find(k) for k in range(off + 1)])
        comp = {L: lut[lab[L]] * (lab[L] > 0) for L in SIG}
        return comp

    # -------------------------------------------------------------- A*
    def astar(self, starts, target, ok, via, via_cost, layer_cost, hb=None, vb=None):
        """starts: list of (layer, i, j) on the routing grid; target[L]: bool array on the routing grid."""
        Ls = list(target)
        ny, nx = target[Ls[0]].shape
        tgt_any = np.logical_or.reduce([target[L] for L in Ls])
        h = ndimage.distance_transform_edt(~tgt_any) * (G * S)      # admissible: straight-line mm to target
        INF = 1e18
        gsc = {L: np.full((ny, nx), INF) for L in Ls}
        prev = {}
        pq = []
        for (L, i, j) in starts:
            gsc[L][i, j] = 0.0
            heapq.heappush(pq, (h[i, j], 0.0, L, i, j))
        while pq:
            f, g, L, i, j = heapq.heappop(pq)
            if g > gsc[L][i, j]:
                continue
            if target[L][i, j]:
                path = [(L, i, j)]
                while (L, i, j) in prev:
                    L, i, j = prev[(L, i, j)]; path.append((L, i, j))
                return path[::-1]
            pp = prev.get((L, i, j))
            d0 = (i - pp[1], j - pp[2]) if pp is not None and pp[0] == L else None
            for di, dj, c in DIRS:
                a, bb = i + di, j + dj
                if not (0 <= a < ny and 0 <= bb < nx) or not ok[L][a, bb]:
                    continue
                if di and dj and not (ok[L][i, bb] or ok[L][a, j]):
                    continue
                if hb is not None and di and (hb[i, j] or hb[a, bb]):
                    continue
                if vb is not None and dj and (vb[i, j] or vb[a, bb]):
                    continue
                ng = g + c * G * S * layer_cost.get(L, 1.0)
                if d0 is not None and (di, dj) != d0:
                    ng += self.turn_cost
                if ng < gsc[L][a, bb]:
                    gsc[L][a, bb] = ng; prev[(L, a, bb)] = (L, i, j)
                    heapq.heappush(pq, (ng + h[a, bb], ng, L, a, bb))
            if via[i, j]:
                for L2 in Ls:                    # a through via: to any other routing layer
                    if L2 == L or not ok[L2][i, j]:
                        continue
                    ng = g + via_cost
                    if ng < gsc[L2][i, j]:
                        gsc[L2][i, j] = ng; prev[(L2, i, j)] = (L, i, j)
                        heapq.heappush(pq, (ng + h[i, j], ng, L2, i, j))
        return None

    # -------------------------------------------------------------- one net
    def route(self, netname, wmax, wmin=0.25, clr=0.2, via_cost=1.5, layer_cost=None, field_ok=None,
              l1_block=None, pads=None, max_iter=40, log=print, step=None, _retry=True, clr_sig=None):
        """Route all pads of netname into one connected tree. Returns list of emitted (layer, pts, w)."""
        global S
        S = step or 2
        if _retry:
            self.clr_sig = clr_sig                          # 1 = 0.05 mm grid, for 0.5 mm-pitch pins whose centres sit at x.x5
        net = self.b.GetNetcodeFromNetname(netname)
        layer_cost = dict(layer_cost or {})
        for L in self.layers:
            layer_cost.setdefault(L, 1.0)
        field_ok = field_ok or {}
        if pads is None:
            pads = [(tomm(p.GetPosition().x) - OX, tomm(p.GetPosition().y) - OY)
                    for f in self.b.GetFootprints() for p in f.Pads() if p.GetNetCode() == net]
        padbox = []
        for f in self.b.GetFootprints():
            for p in f.Pads():
                if p.GetNetCode() == net:
                    bb = p.GetBoundingBox()
                    padbox.append(((tomm(bb.GetLeft()) + tomm(bb.GetRight())) / 2 - OX, (tomm(bb.GetTop()) + tomm(bb.GetBottom())) / 2 - OY,
                                   tomm(bb.GetWidth()) / 2, tomm(bb.GetHeight()) / 2))
        emitted = []
        failed = []                            # pads of pieces with no path: skip them, keep routing the others
        for it in range(max_iter):
            comp = self.components(net)
            ids = []
            for (x, y) in pads:
                i, j = self.R.ij(x, y)
                ids.append(next((comp[L][i, j] for L in SIG if comp[L][i, j]), 0))
            # root = the piece holding most of the net's pads (e.g. a pour), not just the first pad: if the first pad is
            # itself stranded, every other piece would be sent towards it and fail
            cnt = {}
            for c_ in ids:
                if c_ and not any(pp in failed for pp, cc in zip(pads, ids) if cc == c_):
                    cnt[c_] = cnt.get(c_, 0) + 1
            root = max(cnt, key=cnt.get) if cnt else ids[0]
            bad = {ids[k] for k, pp in enumerate(pads) if pp in failed}
            todo = [(x, y, c) for (x, y), c in zip(pads, ids) if c != root and c not in bad]
            if not todo:
                if failed and _retry and len(failed) > 1:   # second round: the stranded pieces among themselves
                    emitted += self.route(netname, wmax, wmin, clr, via_cost, layer_cost, field_ok, l1_block,
                                          failed, max_iter, log, step, _retry=False)
                return emitted
            # target = the root copper shrunk by 0.1 mm (2 raster cells), so a track ends INSIDE it, overlapping by at
            # least 0.1 mm plus its own half-width. On the raw raster the 3x3 labelling counts copper that only touches
            # (0 mm overlap) as joined, and KiCad doesn't: FT_OSCI -> Y1.3 was left open that way. Thin root copper
            # (0.10 mm field fingers) vanishes under the erosion, so it stays a target as it is.
            target = {}
            for L in self.layers:
                rm = comp[L] == root
                er = ndimage.binary_erosion(rm, iterations=2)
                thin = rm & ~ndimage.binary_dilation(er, iterations=2)
                target[L] = (er | thin)[::S, ::S]
            # nearest unconnected piece first; start from every cell of that piece (it may already have tracks)
            tcells = np.argwhere(np.logical_or.reduce([target[L] for L in self.layers]))
            x, y, c = min(todo, key=lambda t: np.min(np.hypot(tcells[:, 1] * G * S - t[0], tcells[:, 0] * G * S - t[1])))
            # with clr_sig, three tries, each logged when used: (1) clr_sig everywhere; (2) clr_sig except within
            # ESC_R of this piece or any of the net's pads, and in the fan-out band round the field (an escape from a tight pin row / ball);
            # (3) clr everywhere. The tighter spacing is kept wherever it fits; DRC lists what is left.
            sig = self.clr_sig
            piece = np.zeros_like(self.infield)
            for L in SIG:
                piece |= comp[L] == c
            # ...and round every pad of the net: the target end may sit in a tight cluster too (CCLK -> R26 / U6)
            for (px, py, hw, hh) in padbox:
                i0, j0 = self.R.ij(px - hw, py - hh); i1, j1 = self.R.ij(px + hw, py + hh)
                piece[i0:i1 + 1, j0:j1 + 1] = True
            escm = (ndimage.distance_transform_edt(~piece) * G <= ESC_R) | self.band
            tries = [(sig, None), (sig, escm), (None, None)] if sig else [(None, None)]
            found = []                         # (k, path, dist, cost) of tries 0 / 1, or try 2 alone
            for k, (self.clr_sig, self.esc) in enumerate(tries):
                if found and k == 2:
                    break
                dist, ok, via = self.maps(net, clr, wmin, field_ok, l1_block, wmax, padbox)
                okg = {L: ok[L][::S, ::S].copy() for L in self.layers}
                if self.window is not None:          # per route: search only inside this mask (speed; a failed
                    for L in self.layers:            # search otherwise floods the whole board)
                        okg[L] &= self.window[::S, ::S]
                viag = via[::S, ::S]
                starts = []
                for L in self.layers:
                    for (i, j) in np.argwhere((comp[L] == c)[::S, ::S]):
                        starts.append((L, i, j)); okg[L][i, j] = True
                for L in self.layers:
                    okg[L] |= target[L]
                hb = self.hband[::S, ::S] if self.band_dirs else None
                vb = self.vband[::S, ::S] if self.band_dirs else None
                p_ = self.astar(starts, target, okg, viag, via_cost, layer_cost, hb, vb)
                if p_ is not None:
                    found.append((k, p_, dist, self.path_cost(p_, via_cost, layer_cost)))
                    if not sig or k == 2:
                        break
            # The strict route wins unless the escape is clearly cheaper (< ESC_GAIN x its cost): a path that exists at
            # clr_sig may still be absurd (FT_OSCO: 74 mm and 4 vias round the board, instead of 7 mm down the crystal
            # gap past U7's FT_REF pin at 0.25 mm). Coupled length matters more than 0.05 mm of spacing.
            path = None
            if found:
                if len(found) == 2 and found[1][3] < ESC_GAIN * found[0][3]:
                    k, path, dist, _ = found[1]
                    log(f'  {netname}: piece at ({x:.2f},{y:.2f}) escapes at {clr} mm near its pads '
                        f'(cost {found[1][3]:.1f} vs {found[0][3]:.1f} at {sig} all the way)')
                else:
                    k, path, dist, _ = found[0]
                    if k == 1:
                        log(f'  {netname}: piece at ({x:.2f},{y:.2f}) escapes at {clr} mm to signals (within {ESC_R} mm of its pads / fan-out band)')
                    elif k == 2:
                        log(f'  {netname}: piece at ({x:.2f},{y:.2f}) needs {clr} mm to signals all the way (no path at {sig})')
            self.clr_sig, self.esc = sig, None
            if path is None:
                log(f'  {netname}: NO PATH for piece at ({x:.2f},{y:.2f})')
                failed.append(next(pp for pp, cc in zip(pads, ids) if cc == c))
                continue
            emitted += self.emit(path, net, dist, wmax, wmin, clr)
        return emitted

    def path_cost(self, path, via_cost, layer_cost):
        """mm-equivalent cost of a grid path, as astar weighs it: length x layer cost, + via_cost per layer change."""
        lc = layer_cost or {}
        cost = 0.0
        for (L0, i0, j0), (L1_, i1, j1) in zip(path, path[1:]):
            if L0 != L1_:
                cost += via_cost
            else:
                cost += math.hypot(i1 - i0, j1 - j0) * S * G * lc.get(L0, 1.0)
        return cost

    def emit(self, path, net, dist, wmax, wmin, clr):
        """Turn a grid path into tracks + vias; width per straight run = widest that fits (<= wmax)."""
        pts = [(L, j * S * G, i * S * G, i * S, j * S) for (L, i, j) in path]
        out, run = [], [pts[0]]

        def flush(run):
            """One same-layer stretch: split at direction changes, each straight piece gets its own width
            (so a neck at a pad doesn't thin the whole track)."""
            if len(run) < 2:
                return
            L = run[0][0]
            pieces, cur = [], [run[0], run[1]]
            for p in run[2:]:
                (_, ax, ay, _, _), (_, bx, by, bi, bj) = cur[-2], cur[-1]
                # split at a direction change, and where the run crosses the field edge: 0.10 mm is the house rule
                # inside BGA_FIELD only, so a straight run that leaves the field widens at the edge
                if abs((bx - ax) * (p[2] - by) - (by - ay) * (p[1] - bx)) > 1e-9 or \
                        self.infield[bi, bj] != self.infield[p[3], p[4]]:
                    pieces.append(cur); cur = [cur[-1], p]
                else:
                    cur.append(p)
            pieces.append(cur)
            for pc in pieces:
                dmin = min(dist[L][ri, rj] for (_, _, _, ri, rj) in pc)
                inf = bool(self.infield[pc[1][3], pc[1][4]])   # the 2nd cell: the 1st may be the shared edge cell
                w = 0.1 if inf else max(wmin, min(wmax, math.floor((dmin - clr - max(self.margin, 0.0)) * 2 / 0.05 + 1e-6) * 0.05))
                seg = [(pc[0][1], pc[0][2]), (pc[-1][1], pc[-1][2])]
                self.R.add_track(L, seg, w, net); out.append((L, seg, w))

        for p in pts[1:]:
            if p[0] != run[-1][0]:                 # layer change: via at this cell
                flush(run)
                inf = self.infield[p[3], p[4]]
                self.R.add_via(p[1], p[2], 0.225 if inf else 0.3, 0.1 if inf else 0.15, net)
                run = [p]
            else:
                run.append(p)
        flush(run)
        return out
