"""Shared copper raster for the ecp5-cam routing scripts (pdn.py, route.py).

Every copper item on a signal layer (L1 = F.Cu, L3 = In2.Cu, L6 = B.Cu; 6-layer board since 2026-12-22) is painted at its exact size into an int32 grid of net codes
(0 = free, -1 = keepout such as the board-edge margin), cell G = 0.05 mm, board-relative mm, origin O = (100, 100).
A query asks whether a new piece of copper of net N, grown by the clearance, touches any cell of another net.
Vias are also kept in a list, because via-to-via spacing is checked by hole-to-hole distance (house rule 0.5 mm).
Runs under pvenv (system python + scipy): pcbnew comes from the system site-packages.
"""
import math

import numpy as np
import pcbnew

OX = OY = 100.0
W, H = 80.0, 60.0
G = 0.05
WEB = 0.1                                     # via ring to any SMD pad (see Raster.smd)
EDGE = 0.5                                   # copper to board edge (pcb/CLAUDE.md house rule)
L1, L4 = pcbnew.F_Cu, pcbnew.B_Cu           # L4 = B.Cu: the 4-layer name of the bottom layer, L6 on 6 layers
L3 = pcbnew.In2_Cu                           # 6-layer L3.SIG (no SMD pads: only vias and PTH barrels cross it)
SIG = (L1, L3, L4)
mm, tomm = pcbnew.FromMM, pcbnew.ToMM


def P(x, y):
    return pcbnew.VECTOR2I(mm(float(OX + x)), mm(float(OY + y)))


class Raster:
    def __init__(self, board):
        self.b = board
        self.nx, self.ny = int(W / G) + 1, int(H / G) + 1
        self.occ = {L: np.zeros((self.ny, self.nx), np.int32) for L in SIG}
        self.vias = []                        # (x, y, r_copper, r_drill, netcode)
        self.holes = []                       # THT / NPTH holes (x, y, r_drill)
        # SMD pad copper of every net. A via ring must stay WEB mm clear of it, its own pad included: a via in or
        # against an SMD pad has no solder-mask dam, so at reflow the solder runs down the barrel (starved joint,
        # tombstoned 0402). WEB = JLC's minimum mask bridge for green mask.
        self.smd = {L: np.zeros((self.ny, self.nx), bool) for L in SIG}
        e = int(round(EDGE / G))
        for m in self.occ.values():
            m[:e, :] = -1; m[-e:, :] = -1; m[:, :e] = -1; m[:, -e:] = -1
        for f in board.GetFootprints():
            for p in f.Pads():
                self.add_pad(p)
        for t in board.GetTracks():
            if t.GetClass() == 'PCB_VIA':
                q = t.GetPosition()
                self.add_via(tomm(q.x) - OX, tomm(q.y) - OY, tomm(t.GetWidth(L1)) / 2, tomm(t.GetDrillValue()) / 2,
                             t.GetNetCode(), board_item=False)
            elif t.GetLayer() in self.occ:
                a, c = t.GetStart(), t.GetEnd()
                self.paint_seg(t.GetLayer(), tomm(a.x) - OX, tomm(a.y) - OY, tomm(c.x) - OX, tomm(c.y) - OY,
                               tomm(t.GetWidth()) / 2, t.GetNetCode())

    def add_zones(self):
        """Paint the filled copper of every signal-layer zone with its net (pours are obstacles to other nets, and part of
        their own net's connectivity)."""
        from PIL import Image, ImageDraw
        import os
        passz = set(filter(None, os.environ.get('PASSZ', '').split(',')))   # opt-in: pours the router may cross
        for z in self.b.Zones():
            if z.GetIsRuleArea() or z.GetNetname() in passz:
                continue
            for L in SIG:
                if not z.IsOnLayer(L):
                    continue
                ps = z.GetFilledPolysList(L)
                im = Image.new('1', (self.nx, self.ny), 0); d = ImageDraw.Draw(im)
                for i in range(ps.OutlineCount()):
                    o = ps.Outline(i)
                    d.polygon([((tomm(o.CPoint(k).x) - OX) / G, (tomm(o.CPoint(k).y) - OY) / G) for k in range(o.PointCount())], fill=1)
                    for h in range(ps.HoleCount(i)):
                        hh = ps.Hole(i, h)
                        d.polygon([((tomm(hh.CPoint(k).x) - OX) / G, (tomm(hh.CPoint(k).y) - OY) / G) for k in range(hh.PointCount())], fill=0)
                m = np.array(im, bool)
                sub = self.occ[L]; sub[m & (sub == 0)] = z.GetNetCode()

    # ------------------------------------------------------------ painting
    def ij(self, x, y):
        return int(round(y / G)), int(round(x / G))

    def _win(self, x0, y0, x1, y1):
        i0, j0 = self.ij(x0, y0); i1, j1 = self.ij(x1, y1)
        i0, j0 = max(i0, 0), max(j0, 0)                # window fully off-board -> empty, never inverted
        return i0, max(i0, min(i1 + 1, self.ny)), j0, max(j0, min(j1 + 1, self.nx))

    def _grid(self, i0, i1, j0, j1):
        Y, X = np.mgrid[i0:i1, j0:j1]
        return X * G, Y * G

    def seg_mask(self, x0, y0, x1, y1, r):
        i0, i1, j0, j1 = self._win(min(x0, x1) - r, min(y0, y1) - r, max(x0, x1) + r, max(y0, y1) + r)
        X, Y = self._grid(i0, i1, j0, j1)
        dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1) if L2 > 0 else 0
        d = np.hypot(X - (x0 + t * dx), Y - (y0 + t * dy))
        return (i0, i1, j0, j1), d <= r

    def rect_mask(self, x0, y0, x1, y1, r=0.0):
        i0, i1, j0, j1 = self._win(x0 - r, y0 - r, x1 + r, y1 + r)
        X, Y = self._grid(i0, i1, j0, j1)
        dx = np.maximum(np.maximum(x0 - X, X - x1), 0); dy = np.maximum(np.maximum(y0 - Y, Y - y1), 0)
        return (i0, i1, j0, j1), np.hypot(dx, dy) <= r + 1e-9

    def paint(self, layer, win_mask, net):
        (i0, i1, j0, j1), m = win_mask
        if i1 <= i0 or j1 <= j0:
            return
        sub = self.occ[layer][i0:i1, j0:j1]
        sub[m & (sub != -1)] = net if net else 999999      # netless copper (NC pads) still blocks everyone

    def paint_seg(self, layer, x0, y0, x1, y1, r, net):
        self.paint(layer, self.seg_mask(x0, y0, x1, y1, r), net)

    def pad_mask(self, p, layer):
        """The pad's real copper (circle, oval, rounded rect...) as a window mask. Until 2026-12-16 every pad was
        painted as its bounding box: on a round pad the router then ended tracks in the box corner, outside the
        copper, and five clock joins (J3.7, J3.8, TP10, TP11, Y1.3) were left open without DRC errors."""
        from PIL import Image, ImageDraw
        bb = p.GetBoundingBox()
        x0, y0, x1, y1 = tomm(bb.GetLeft()) - OX, tomm(bb.GetTop()) - OY, tomm(bb.GetRight()) - OX, tomm(bb.GetBottom()) - OY
        i0, i1, j0, j1 = self._win(x0, y0, x1, y1)
        if i1 <= i0 or j1 <= j0:
            return (i0, i1, j0, j1), np.zeros((0, 0), bool)
        ps = pcbnew.SHAPE_POLY_SET()
        p.TransformShapeToPolygon(ps, layer, 0, mm(0.002), pcbnew.ERROR_INSIDE)
        im = Image.new('1', (j1 - j0, i1 - i0), 0); d = ImageDraw.Draw(im)
        for k in range(ps.OutlineCount()):
            o = ps.Outline(k)
            d.polygon([((tomm(o.CPoint(n).x) - OX) / G - j0, (tomm(o.CPoint(n).y) - OY) / G - i0)
                       for n in range(o.PointCount())], fill=1, outline=1)
        return (i0, i1, j0, j1), np.array(im, bool)

    def add_pad(self, p):
        layers = [L for L in SIG if p.IsOnLayer(L)]
        for L in layers:
            (i0, i1, j0, j1), m = wm = self.pad_mask(p, L)
            if m.size == 0:
                continue
            self.paint(L, wm, p.GetNetCode())
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                self.smd[L][i0:i1, j0:j1] |= m
        if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            q = p.GetPosition(); ds = p.GetDrillSize()
            self.holes.append((tomm(q.x) - OX, tomm(q.y) - OY, tomm(max(ds.x, ds.y)) / 2))

    def add_via(self, x, y, r, rd, net, board_item=True):
        for L in SIG:                         # a through via: copper on every signal layer
            self.paint_seg(L, x, y, x, y, r, net)
        self.vias.append((x, y, r, rd, net))
        if board_item:
            v = pcbnew.PCB_VIA(self.b); v.SetPosition(P(x, y)); v.SetWidth(mm(float(2 * r))); v.SetDrill(mm(float(2 * rd)))
            v.SetNetCode(net); self.b.Add(v)

    def add_track(self, layer, pts, w, net):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.b); t.SetStart(P(x0, y0)); t.SetEnd(P(x1, y1)); t.SetWidth(mm(float(w)))
            t.SetLayer(layer); t.SetNetCode(net); self.b.Add(t)
            self.paint_seg(layer, x0, y0, x1, y1, w / 2, net)

    # ------------------------------------------------------------ queries
    def free_mask(self, layer, win_mask, net):
        (i0, i1, j0, j1), m = win_mask
        if i1 <= i0 or j1 <= j0:
            return False
        if i0 == 0 or j0 == 0 or i1 == self.ny or j1 == self.nx:
            return False
        sub = self.occ[layer][i0:i1, j0:j1]
        bad = m & (sub != 0) & (sub != net)
        return not bad.any()

    def seg_free(self, layer, x0, y0, x1, y1, w, net, clr):
        return self.free_mask(layer, self.seg_mask(x0, y0, x1, y1, w / 2 + clr), net)

    def via_free(self, x, y, r, rd, net, clr, hole_gap=0.5):
        for L in SIG:
            if not self.seg_free(L, x, y, x, y, 2 * r, net, clr):
                return False
            (i0, i1, j0, j1), m = self.seg_mask(x, y, x, y, r + WEB + 0.03)   # +0.03: 0.05 mm raster rounding
            if (self.smd[L][i0:i1, j0:j1] & m).any():
                return False
        for (vx, vy, vr, vrd, vn) in self.vias:
            d = math.hypot(vx - x, vy - y)
            if d < rd + vrd + hole_gap:
                return False
            if vn != net and d < r + vr + clr:
                return False
        for (hx, hy, hr) in self.holes:
            if math.hypot(hx - x, hy - y) < rd + hr + hole_gap:
                return False
        return True


def stitch_pad(R, f, p, clr=0.2, inside=None, via_r=0.3, via_rd=0.15, reserve_ok=False):
    """Own via for pad p: short dog-bone, pointing away from the part body where it can. inside(x, y) -> bool limits
    where the via may go (e.g. within a pour). Returns (x, y) or None."""
    layer = L4 if f.IsFlipped() else L1
    q = p.GetPosition(); px, py = tomm(q.x) - OX, tomm(q.y) - OY
    c = f.GetPosition(); cx, cy = tomm(c.x) - OX, tomm(c.y) - OY
    sx, sy = tomm(p.GetSize().x), tomm(p.GetSize().y)
    w = min(0.5, sx, sy)
    net = p.GetNetCode()
    ox, oy = px - cx, py - cy; n = math.hypot(ox, oy) or 1.0; ox, oy = ox / n, oy / n
    cands = []
    for k in range(24):
        a = 2 * math.pi * k / 24; ux, uy = math.cos(a), math.sin(a)
        for d in [0.5 + 0.05 * i for i in range(40)]:   # to 2.45 mm: big pads need the via past their own edge
            cands.append((d - 0.6 * (ux * ox + uy * oy), d, px + ux * d, py + uy * d))
    for _, d, vx, vy in sorted(cands):
        if inside is not None and not inside(vx, vy):
            continue
        if not R.via_free(vx, vy, via_r, via_rd, net, clr + 0.05):
            continue
        if not R.seg_free(layer, px, py, vx, vy, w, net, clr - 0.01):
            continue
        R.add_track(layer, [(px, py), (vx, vy)], w, net)
        R.add_via(vx, vy, via_r, via_rd, net)
        return (vx, vy)
    return None
