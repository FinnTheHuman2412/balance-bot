"""Deterministic lane drawing for a bus (sdram_escape6.py): each line is a start point, then a list of steps
going west (decreasing x):
    ('jog', y_to, x_east, x_west)   horizontal at the current y, then a 45-degree jog to y_to. The jog's start x is
                                    scanned from x_east westwards (0.025 mm steps); the first position whose new
                                    copper clears everything already on the layer wins. The jog must end at or east
                                    of x_west.
    ('pt', x, y)                    straight segment to a fixed point.
    ('bumps', dy, n, pitch)         length tuning: n square U-bumps of height dy (negative = north), each `pitch`
                                    wide with `pitch` between them, starting at the current point (adds 2|dy| each).
Lines are placed one after another in the given order, so the order decides who gets the inner position:
for a bundle that steps DOWN going west, place the bottom line first (it jogs furthest east); for one that steps
UP, place the top line first. A line that cannot be placed raises, naming the step.

Clearance follows ecp5-cam.kicad_dru: 0.10 mm where either item touches the BGA field, else 0.30 mm to a clock
item (except GND / supply rails), else 0.20 mm. Width 0.10 mm inside the field, 0.20 mm outside; segments are split
at the field edge so that every outside piece is 0.20 mm.
Needs shapely (pvenv)."""
import pcbnew
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

FIELD = (29.4, 18.4, 50.6, 38.6)
T = lambda v: pcbnew.ToMM(v) - 100
mm = pcbnew.FromMM
P = lambda x, y: pcbnew.VECTOR2I(mm(100 + x), mm(100 + y))
EPS = 0.002


def in_field_pt(x, y):
    return FIELD[0] <= x <= FIELD[2] and FIELD[1] <= y <= FIELD[3]


class Layer:
    """Copper obstacles on one layer: (geometry, net, clock?, touches field?)."""

    def __init__(self, board, layer, clock_nets, quiet_nets):
        self.layer, self.items, self.clock, self.quiet = layer, [], clock_nets, quiet_nets
        fr = Polygon([(FIELD[0], FIELD[1]), (FIELD[2], FIELD[1]), (FIELD[2], FIELD[3]), (FIELD[0], FIELD[3])])
        self.fr = fr
        for t in board.GetTracks():
            n = t.GetNetname()
            if t.Type() == pcbnew.PCB_VIA_T:
                g = Point(T(t.GetX()), T(t.GetY())).buffer(pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2, 24)
            elif t.GetLayer() == layer:
                g = LineString([(T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))])
                g = g.buffer(pcbnew.ToMM(t.GetWidth()) / 2, 12) if g.length > 0 else Point(g.coords[0]).buffer(pcbnew.ToMM(t.GetWidth()) / 2)
            else:
                continue
            self.add(g, n)
        for f in board.GetFootprints():
            for p in f.Pads():
                if not p.IsOnLayer(layer):
                    continue
                ps = pcbnew.SHAPE_POLY_SET()
                p.TransformShapeToPolygon(ps, layer, 0, mm(0.005), pcbnew.ERROR_OUTSIDE)
                for k in range(ps.OutlineCount()):
                    o = ps.Outline(k)
                    pts = [(T(o.CPoint(i).x), T(o.CPoint(i).y)) for i in range(o.PointCount())]
                    if len(pts) >= 3:
                        self.add(Polygon(pts), p.GetNetname())
        self.tree = None

    def add(self, g, net):
        self.items.append((g, net, net in self.clock, g.intersects(self.fr)))
        self.tree = None

    def ok(self, seg, w, net, field, why=None):
        """True if seg (width w) clears everything; why: a list that gets (net, gap, need, bounds) of the blockers"""
        if self.tree is None:
            self.tree = STRtree([i[0] for i in self.items])
        good = True
        for k in self.tree.query(seg.buffer(w / 2 + 0.31)):
            g, n, clk, fld = self.items[k]
            if n == net:
                continue
            need = 0.10 if (field or fld) else (0.30 if (clk and n not in self.quiet) else 0.20)
            gap = seg.distance(g) - w / 2
            if gap < need - EPS:
                if why is None:
                    return False
                good = False
                why.append((n, round(gap, 3), need, tuple(round(v, 2) for v in g.bounds)))
        return good


def split(a, b):
    """split segment a-b where it crosses any edge of the field box; returns [(a, b, in_field)]"""
    (x0, y0), (x1, y1) = a, b
    ts = []
    for X in (FIELD[0], FIELD[2]):
        if (x0 - X) * (x1 - X) < 0:
            ts.append((X - x0) / (x1 - x0))
    for Y in (FIELD[1], FIELD[3]):
        if (y0 - Y) * (y1 - Y) < 0:
            ts.append((Y - y0) / (y1 - y0))
    pts = [a] + [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for t in sorted(ts)] + [b]
    return [(p, q, in_field_pt((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) for p, q in zip(pts, pts[1:])]


def segs_ok(L, pts, net):
    for a, b in zip(pts, pts[1:]):
        if abs(a[0] - b[0]) < 1e-9 and abs(a[1] - b[1]) < 1e-9:
            continue
        for p, q, f in split(a, b):
            w = 0.10 if f else 0.20
            if not L.ok(LineString([p, q]), w, net, f):
                return False
    return True


def commit(L, pts, net, out):
    for a, b in zip(pts, pts[1:]):
        if abs(a[0] - b[0]) < 1e-9 and abs(a[1] - b[1]) < 1e-9:
            continue
        for p, q, f in split(a, b):
            w = 0.10 if f else 0.20
            L.add(LineString([p, q]).buffer(w / 2, 12), net)
            out.append((net, p, q, w, L.layer))


def place(L, net, start, steps, out, step=0.025):
    cur = start
    pts = [start]
    for i, s in enumerate(steps):
        if s[0] == 'pt':
            nxt = [cur, (s[1], s[2])]
            if not segs_ok(L, nxt, net):
                raise RuntimeError(f'{net}: fixed step {i} {s} blocked')
            commit(L, nxt, net, out)
            cur = (s[1], s[2]); pts.append(cur)
            continue
        if s[0] == 'bumps':                       # ('bumps', dy, n, pitch): n U-bumps of height dy going west
            _, dy, n, pp = s
            x, y = cur
            cand = [cur]
            for k in range(n):
                cand += [(x - 2 * k * pp, y + dy), (x - (2 * k + 1) * pp, y + dy), (x - (2 * k + 1) * pp, y),
                         (x - (2 * k + 2) * pp, y)]
            if not segs_ok(L, cand, net):
                raise RuntimeError(f'{net}: bumps step {i} {s} blocked')
            commit(L, cand, net, out)
            cur = cand[-1]; pts += cand[1:]
            continue
        _, yt, xe, xw = s
        dy = abs(yt - cur[1])
        x = min(xe, cur[0])
        done = False
        nxt = steps[i + 1] if i + 1 < len(steps) else None
        while x - dy >= xw - 1e-9:
            cand = [cur, (x, cur[1]), (x - dy, yt)]
            look = cand + [(nxt[1], yt)] if nxt and nxt[0] == 'pt' else cand   # the run to the next fixed point
            if segs_ok(L, look, net):
                commit(L, cand, net, out)
                cur = (x - dy, yt); pts += cand[1:]
                done = True
                break
            x -= step
        if not done:
            raise RuntimeError(f'{net}: jog step {i} to y {yt} found no clear spot in x {xe}..{xw}')
    return pts


def write(board, out, netcodes):
    for net, a, b, w, layer in out:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(*a)); t.SetEnd(P(*b)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNetCode(netcodes[net])
        board.Add(t)
