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

from rast import WEB, G, L1, L4, OX, OY, tomm

FIELD = (29.4, 18.4, 50.6, 38.6)              # BGA_FIELD rule area
LAYERS = (L1, L4)
S = 2                                          # default routing grid = S x raster cell = 0.1 mm
DIRS = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
        (-1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)), (1, 1, math.sqrt(2))]
MARGIN = 0.03                                  # raster rounding allowance
NECK = 1.0                                     # mm from a pad within which a power track may neck down


class NetRouter:
    def __init__(self, R, board):
        self.R, self.b = R, board
        self.ny, self.nx = R.occ[L1].shape
        Y, X = np.mgrid[0:self.ny, 0:self.nx]
        self.infield = (X * G > FIELD[0]) & (X * G < FIELD[2]) & (Y * G > FIELD[1]) & (Y * G < FIELD[3])

    # -------------------------------------------------------------- maps
    def maps(self, net, clr, wmin, field_ok, l1_block=None, wmax=None, pads=()):
        """dist[layer]: mm from each raster cell to other-net copper. ok[layer]: cell usable by a wmin track."""
        dist, ok = {}, {}
        padm = np.zeros_like(self.R.occ[L1], bool)
        for (x, y, hw, hh) in pads:
            i0, j0 = self.R.ij(x - hw, y - hh); i1, j1 = self.R.ij(x + hw, y + hh)
            padm[i0:i1 + 1, j0:j1 + 1] = True
        near_pad = ndimage.distance_transform_edt(~padm) * G <= NECK
        for L in LAYERS:
            other = (self.R.occ[L] != 0) & (self.R.occ[L] != net)
            d = ndimage.distance_transform_edt(~other) * G
            if L == L1 and l1_block is not None:
                d = np.where(l1_block, 0.0, d)
            dist[L] = d
            # full width everywhere; the narrower wmin only within NECK mm of one of the net's own pads
            # ("never neck a power track", pcb/CLAUDE.md: it may only narrow where it enters a pad)
            u = (d > (wmax or wmin) / 2 + clr + MARGIN) | ((d > wmin / 2 + clr + MARGIN) & near_pad)
            fu = d > 0.05 + 0.10 + MARGIN          # 0.10 / 0.10 in the field
            ok[L] = np.where(self.infield, fu & field_ok.get(L, False), u)
        # via sites: copper room on both layers + 0.5 mm hole-to-hole from every hole (own net too)
        holes = np.zeros_like(self.R.occ[L1], bool)
        for (x, y, r, rd, n) in self.R.vias:
            self._disc(holes, x, y, rd + 0.5)
        for (x, y, hr) in self.R.holes:
            self._disc(holes, x, y, hr + 0.5)
        hd = ndimage.distance_transform_edt(~holes) * G
        via_out = (dist[L1] > 0.3 + clr + MARGIN) & (dist[L4] > 0.3 + clr + MARGIN) & (hd > 0.15 + MARGIN)
        for L in LAYERS:                         # ring >= WEB from every SMD pad, the net's own too (rast.Raster.smd)
            via_out &= ndimage.distance_transform_edt(~self.R.smd[L]) * G > 0.3 + WEB + MARGIN
        via = np.where(self.infield, False, via_out)   # no new vias inside the fanned-out field
        if l1_block is not None:
            via &= ~l1_block
        return dist, ok, via

    def _disc(self, m, x, y, r):
        i0, i1 = max(int((y - r) / G), 0), min(int((y + r) / G) + 2, self.ny)
        j0, j1 = max(int((x - r) / G), 0), min(int((x + r) / G) + 2, self.nx)
        Y, X = np.mgrid[i0:i1, j0:j1]
        m[i0:i1, j0:j1] |= np.hypot(X * G - x, Y * G - y) <= r

    # -------------------------------------------------------------- connectivity of the net's own copper
    def components(self, net):
        lab, off = {}, 0
        for L in LAYERS:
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
            a, c = lab[L1][i, j], lab[L4][i, j]
            if a and c:
                parent[find(a)] = find(c)
        lut = np.array([find(k) for k in range(off + 1)])
        comp = {L: lut[lab[L]] * (lab[L] > 0) for L in LAYERS}
        return comp

    # -------------------------------------------------------------- A*
    def astar(self, starts, target, ok, via, via_cost, layer_cost):
        """starts: list of (layer, i, j) on the routing grid; target[L]: bool array on the routing grid."""
        ny, nx = target[L1].shape
        tgt_any = target[L1] | target[L4]
        h = ndimage.distance_transform_edt(~tgt_any) * (G * S)      # admissible: straight-line mm to target
        INF = 1e18
        gsc = {L: np.full((ny, nx), INF) for L in LAYERS}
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
            for di, dj, c in DIRS:
                a, bb = i + di, j + dj
                if not (0 <= a < ny and 0 <= bb < nx) or not ok[L][a, bb]:
                    continue
                if di and dj and not (ok[L][i, bb] or ok[L][a, j]):
                    continue
                ng = g + c * G * S * layer_cost[L]
                if ng < gsc[L][a, bb]:
                    gsc[L][a, bb] = ng; prev[(L, a, bb)] = (L, i, j)
                    heapq.heappush(pq, (ng + h[a, bb], ng, L, a, bb))
            if via[i, j]:
                L2 = L4 if L == L1 else L1
                if ok[L2][i, j]:
                    ng = g + via_cost
                    if ng < gsc[L2][i, j]:
                        gsc[L2][i, j] = ng; prev[(L2, i, j)] = (L, i, j)
                        heapq.heappush(pq, (ng + h[i, j], ng, L2, i, j))
        return None

    # -------------------------------------------------------------- one net
    def route(self, netname, wmax, wmin=0.25, clr=0.2, via_cost=1.5, layer_cost=None, field_ok=None,
              l1_block=None, pads=None, max_iter=40, log=print, step=None, _retry=True):
        """Route all pads of netname into one connected tree. Returns list of emitted (layer, pts, w)."""
        global S
        S = step or 2                          # 1 = 0.05 mm grid, for 0.5 mm-pitch pins whose centres sit at x.x5
        net = self.b.GetNetcodeFromNetname(netname)
        layer_cost = layer_cost or {L1: 1.0, L4: 1.0}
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
                ids.append(comp[L1][i, j] or comp[L4][i, j])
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
            dist, ok, via = self.maps(net, clr, wmin, field_ok, l1_block, wmax, padbox)
            okg = {L: ok[L][::S, ::S].copy() for L in LAYERS}
            viag = via[::S, ::S]
            target = {L: (comp[L] == root)[::S, ::S] for L in LAYERS}
            # nearest unconnected piece first; start from every cell of that piece (it may already have tracks)
            tcells = np.argwhere(target[L1] | target[L4])
            x, y, c = min(todo, key=lambda t: np.min(np.hypot(tcells[:, 1] * G * S - t[0], tcells[:, 0] * G * S - t[1])))
            starts = []
            for L in LAYERS:
                for (i, j) in np.argwhere((comp[L] == c)[::S, ::S]):
                    starts.append((L, i, j)); okg[L][i, j] = True
            for L in LAYERS:
                okg[L] |= target[L]
            path = self.astar(starts, target, okg, viag, via_cost, layer_cost)
            if path is None:
                log(f'  {netname}: NO PATH for piece at ({x:.2f},{y:.2f})')
                failed.append(next(pp for pp, cc in zip(pads, ids) if cc == c))
                continue
            emitted += self.emit(path, net, dist, wmax, wmin, clr)
        return emitted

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
                (_, ax, ay, _, _), (_, bx, by, _, _) = cur[-2], cur[-1]
                if abs((bx - ax) * (p[2] - by) - (by - ay) * (p[1] - bx)) > 1e-9:
                    pieces.append(cur); cur = [cur[-1], p]
                else:
                    cur.append(p)
            pieces.append(cur)
            for pc in pieces:
                dmin = min(dist[L][ri, rj] for (_, _, _, ri, rj) in pc)
                inf = any(self.infield[ri, rj] for (_, _, _, ri, rj) in pc)
                w = 0.1 if inf else max(wmin, min(wmax, math.floor((dmin - clr - MARGIN) * 2 / 0.05) * 0.05))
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
