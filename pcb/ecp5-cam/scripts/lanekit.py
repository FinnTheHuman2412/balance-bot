"""Shared helpers for the fixed-lane group scripts (south_cfg6.py, ...; south_flash6.py has the same code inline).

    K = Kit(src)                    load the board, build L1 / L3 / L6 obstacle maps (lanesolve.Layer)
    K.remove(net, segs=[(a, c)], vias=[(x, y)], all_on=None)   delete copper (asserts each item was found)
    K.place(ref, x, y, rot)         put a part on the top side; K.pad(ref, n) -> (x, y)
    K.via(net, x, y, field=True)    0.45 / 0.2 field via or 0.6 / 0.3 house via, checked on all three layers + holes
    K.run(layer, net, pts, w=None)  fixed polyline (w=None: 0.10 in the field / 0.20 outside, else that width)
    K.lane(layer, net, start, steps)  lanesolve.place steps ('pt' / 'jog' / 'bumps')
    K.save(dst)                     write tracks, print the summary and every blocked item

Nothing is written for an item that fails its check: it is listed under BLOCKED, so a run either is clean or says
exactly which via / segment hit what (net, gap, needed gap, where).
Needs shapely (pvenv)."""
import os
import sys

import pcbnew
from shapely.geometry import LineString, Point, Polygon, box as sbox

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanesolve as LS                                    # noqa: E402

mm = pcbnew.FromMM
T = lambda v: pcbnew.ToMM(v) - 100
P = lambda x, y: pcbnew.VECTOR2I(mm(x + 100), mm(y + 100))
FBOX = sbox(*LS.FIELD)
FV, OV = (0.45, 0.2), (0.6, 0.3)                          # field via / house via
TRUNK_NETS = {'+2V5'}


def near(a, b, e=0.02):
    return abs(a[0] - b[0]) < e and abs(a[1] - b[1]) < e


class Kit:
    def __init__(self, src):
        self.b = b = pcbnew.LoadBoard(src)
        self.NC = {n.GetNetname(): c for c, n in b.GetNetInfo().NetsByNetcode().items()}
        nets = b.GetNetInfo().NetsByNetcode().values()
        self.CLOCKS = {n.GetNetname() for n in nets if n.GetNetClassName() == 'Clock'}
        self.QUIET = {n.GetNetname() for n in nets
                      if n.GetNetname() == 'GND' or (n.GetNetClassName() == 'Power' and not n.GetNetname().startswith('SW_'))}
        self.out, self.errs, self.nvia, self.gone, self.pending, self.trash = [], [], 0, 0, [], []
        self.LAY = None                                    # built by rebuild(), after the removals

    def _maps(self):
        b = self.b
        # narrow L4 rail islands (D-6L-6a): no foreign via inside or within 0.3 mm of them. The wide planes (+3V3,
        # +1V1) take a via hole without losing continuity; the +2V5 trunk is a 1.4-1.8 mm strip and does not.
        self.TRUNKS = []
        for z in b.Zones():
            if z.GetNetname() in TRUNK_NETS and z.GetLayerSet().Contains(pcbnew.In3_Cu):
                o = z.Outline().Outline(0)
                self.TRUNKS.append((z.GetNetname(), Polygon([(T(o.CPoint(i).x), T(o.CPoint(i).y)) for i in range(o.PointCount())])))
        self.LAY = {k: LS.Layer(b, l, self.CLOCKS, self.QUIET)
                    for k, l in (('L1', pcbnew.F_Cu), ('L3', pcbnew.In2_Cu), ('L6', pcbnew.B_Cu))}
        self.holes = [(T(t.GetX()), T(t.GetY()), pcbnew.ToMM(t.GetDrillValue()))
                      for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]

    # ---- edits that change the obstacle maps: do them all before the first via / run / lane
    def remove(self, net, segs=(), vias=(), expect=None):
        gone = []
        for t in list(self.b.GetTracks()):
            if t.GetNetname() != net:
                continue
            if t.Type() == pcbnew.PCB_VIA_T:
                if any(near((T(t.GetX()), T(t.GetY())), v) for v in vias):
                    gone.append(t)
                continue
            s, e = (T(t.GetStartX()), T(t.GetStartY())), (T(t.GetEndX()), T(t.GetEndY()))
            if any((near(s, a) and near(e, c)) or (near(s, c) and near(e, a)) for a, c in segs):
                gone.append(t)
        n = len(segs) + len(vias) if expect is None else expect
        assert len(gone) == n, f'{net}: expected {n} removals, found {len(gone)}'
        self.pending += gone                               # removed in rebuild()
        self.gone += len(gone)

    def place(self, ref, x, y, rot):
        fp = self.b.FindFootprintByReference(ref)
        if fp.IsFlipped():
            fp.Flip(fp.GetPosition(), False)
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(P(x, y))

    def rebuild(self):
        """called once after remove() / place(), before routing (via / run / lane call it if needed)"""
        for t in self.pending:
            self.b.Remove(t)
        self.trash += self.pending      # keep the Python wrappers alive: freeing a removed item corrupts the board's
        self.pending = []               # track list (GetTracks() then fails with "SwigPyObject is not iterable")
        self._maps()

    def pad(self, ref, num):
        p = next(p for p in self.b.FindFootprintByReference(ref).Pads() if p.GetNumber() == str(num))
        return (T(p.GetX()), T(p.GetY()))

    # ---- copper
    def via_ok(self, net, x, y, field=True, why=None):
        """the via checks without placing anything (used by via() and by spot searches)"""
        if self.LAY is None:
            self.rebuild()
        d, h = FV if field else OV
        g = Point(x, y)
        fld = g.buffer(d / 2).intersects(FBOX)
        why = [] if why is None else why
        for k, L in self.LAY.items():
            w_ = []
            if not L.ok(g, d, net, fld, w_):
                why.append(f'via {net} ({x},{y}) on {k}: {w_}')
        for hx, hy, hd in self.holes:
            if 1e-6 < ((hx - x) ** 2 + (hy - y) ** 2) ** 0.5 < (hd + h) / 2 + 0.5:
                why.append(f'via {net} ({x},{y}) hole-to-hole to ({hx:.2f},{hy:.2f})')
        for zn, poly in self.TRUNKS:
            if zn != net and poly.distance(g) < d / 2 + 0.3:
                why.append(f'via {net} ({x},{y}) in the L4 {zn} trunk (a hole there can cut it)')
        return not why

    def via(self, net, x, y, field=True):
        if self.LAY is None:
            self.rebuild()
        d, h = FV if field else OV
        g = Point(x, y)
        fld = g.buffer(d / 2).intersects(FBOX)
        bad = False
        for zn, poly in self.TRUNKS:
            if zn != net and poly.distance(g) < d / 2 + 0.3:
                self.errs.append(f'via {net} ({x},{y}) in the L4 {zn} trunk (a hole there can cut it)'); bad = True
        for k, L in self.LAY.items():
            w_ = []
            if not L.ok(g, d, net, fld, w_):
                self.errs.append(f'via {net} ({x},{y}) on {k}: {w_}'); bad = True
        for hx, hy, hd in self.holes:
            if 1e-6 < ((hx - x) ** 2 + (hy - y) ** 2) ** 0.5 < (hd + h) / 2 + 0.5:
                self.errs.append(f'via {net} ({x},{y}) hole-to-hole to ({hx:.2f},{hy:.2f})'); bad = True
        if bad:
            return
        for L in self.LAY.values():
            L.add(g.buffer(d / 2, 24), net)
        self.holes.append((x, y, h))
        v = pcbnew.PCB_VIA(self.b); v.SetPosition(P(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(h))
        v.SetNetCode(self.NC[net]); self.b.Add(v); self.nvia += 1

    def run(self, layer, net, pts, w=None):
        if self.LAY is None:
            self.rebuild()
        L = self.LAY[layer]
        if w is None:
            try:
                LS.place(L, net, pts[0], [('pt', x, y) for x, y in pts[1:]], self.out)
            except RuntimeError as e:
                self.errs.append(f'{layer} {e}')
            return
        for a, c in zip(pts, pts[1:]):
            seg = LineString([a, c])
            w_ = []
            if not L.ok(seg, w, net, seg.buffer(w / 2).intersects(FBOX), w_):
                self.errs.append(f'{layer} {net} {w} mm stub {a}-{c} blocked: {w_}'); continue
            L.add(seg.buffer(w / 2, 12), net)
            self.out.append((net, a, c, w, L.layer))

    def lane(self, layer, net, start, steps):
        try:
            LS.place(self.LAY[layer], net, start, steps, self.out)
        except RuntimeError as e:
            self.errs.append(f'{layer} {e}')

    def save(self, dst):
        LS.write(self.b, self.out, self.NC)
        print(f'vias {self.nvia}, segments {len(self.out)}, removed {self.gone}')
        if self.errs:
            print('BLOCKED:'); [print('  ', e) for e in self.errs]
        self.b.Save(dst)
        return not self.errs
