#!/usr/bin/env python3
"""Interference check: both shells against board.step and the assumed OV7670.

    python cad/check_interference.py      # exits 1 on any collision

What "pass" means:
  * no shell overlaps any part solid by more than VOL_TOL mm^3;
  * every part keeps >= MIN_CLR from both shells, except designed contacts:
    the bare PCB on the standoff tops (rear) and under the screw bosses (front);
  * the board edge keeps >= MIN_CLR from the walls;
  * assembly paths are free: the board drops in vertically, the lid comes
    straight down over board + module, the lens screws in along its axis.

Method: a k-d tree over surface samples of each shell finds every part that
comes within PREFILTER mm (sampling error < 0.5 mm); those, and any part whose
centre is inside shell material, are then measured on the exact B-rep with
OCC's BRepExtrema (distance) and a boolean common (overlap volume).
"""
from __future__ import annotations

import sys

import numpy as np
from scipy.spatial import cKDTree
from build123d import Box, Pos, Vector, Align

MIN_CLR = 0.25      # mm: the requested 0.25-0.30 band; lower = fail
VOL_TOL = 1e-3      # mm^3: below this an overlap is numerical noise
CONTACT_TOL = 1e-4  # mm
PREFILTER = 2.0     # mm: closer than this (approx) -> exact check
SAMPLE = 0.25       # mm: surface sample spacing


def samples(shape, spacing=SAMPLE):
    """Points on the surface of a build123d shape, about `spacing` apart."""
    verts, tris = shape.tessellate(0.05, 0.2)
    v = np.array([[p.X, p.Y, p.Z] for p in verts])
    t = np.array(tris)
    if len(t) == 0:
        return v
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    n = np.maximum(1, np.ceil(area / (spacing * spacing))).astype(int)
    idx = np.repeat(np.arange(len(t)), n)
    r1, r2 = np.random.default_rng(0).random((2, len(idx)))
    s = np.sqrt(r1)
    pts = (1 - s)[:, None] * a[idx] + (s * (1 - r2))[:, None] * b[idx] + (s * r2)[:, None] * c[idx]
    return np.vstack([v, pts])


class Shell:
    def __init__(self, name, part):
        self.name, self.part = name, part
        self.tree = cKDTree(samples(part))

    def approx(self, pts, shift=(0, 0, 0)):
        return float(self.tree.query(pts + np.asarray(shift), k=1)[0].min())

    def inside(self, solid, shift=(0, 0, 0)):
        c = solid.bounding_box().center() + Vector(*shift)
        return self.part.is_inside(c)


def overlap(a, b) -> float:
    try:
        return (a & b).volume
    except Exception:
        return float("nan")


def exact(shell, s):
    """(distance, overlap volume) on the exact geometry."""
    d = shell.distance_to(s)
    v = overlap(shell, s) if d < CONTACT_TOL else 0.0
    return d, v


def name_solids(board, cfg):
    """Board solids carry model names only; map each to its refdes by courtyard."""
    parts = [p for p in cfg["parts"] if not p["dnp"]]
    bbb = cfg["board"]["bbox"]
    named = []
    for s in board.solids():
        bb = s.bounding_box()
        if (abs(bb.min.X - bbb[0]) < 0.05 and abs(bb.max.X - bbb[2]) < 0.05
                and abs(bb.min.Y - bbb[1]) < 0.05 and bb.max.Z < cfg["board"]["thickness"] + 0.05):
            continue                      # bare board: replaced by a full-thickness box below
        cx, cy = (bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2
        best = None
        for p in parts:
            c = p["courtyard"]
            if c[0] - 0.3 <= cx <= c[2] + 0.3 and c[1] - 0.3 <= cy <= c[3] + 0.3:
                area = (c[2] - c[0]) * (c[3] - c[1])
                if best is None or area < best[0]:
                    best = (area, p["ref"])
        named.append((best[1] if best else s.label or "?", s))
    return named


def pcb_box(cfg):
    """KiCad exports the board body without copper/mask (1.516 mm); the real
    board is 1.6 mm, and that is what the bosses clamp on."""
    x0, y0, x1, y1 = cfg["board"]["bbox"]
    return Pos(x0, y0, 0) * Box(x1 - x0, y1 - y0, cfg["board"]["thickness"],
                                align=(Align.MIN, Align.MIN, Align.MIN))


def classify(d, v, name, allow_contact):
    if d < CONTACT_TOL:
        if v > VOL_TOL or v != v:
            return False, f"COLLISION {v:.3f} mm^3"
        if name in allow_contact:
            return True, "contact (by design)"
        return False, "TOUCHING"
    if d < MIN_CLR:
        return False, f"TOO CLOSE (< {MIN_CLR})"
    return True, "ok"


def run(res) -> bool:
    cfg, g = res["cfg"], res["g"]
    print("interference check:", flush=True)
    shells = [Shell("rear_shell", res["rear_shell"]), Shell("front_shell", res["front_shell"])]
    obst = name_solids(res["board"], cfg)
    obst.append(("PCB", pcb_box(cfg)))
    obst.append(("OV7670 module (assumed)", res["module"]))
    lens = ("M12 lens (assumed)", res["lens"])
    pts = {id(s): samples(s) for _, s in obst + [lens]}
    all_ok = True
    worst = {}

    def check(shell, name, s, allow=(), shift=(0, 0, 0)):
        """Returns (ok, distance, status). Exact only when the prefilter says close."""
        a = shell.approx(pts[id(s)], shift)
        if a > PREFILTER and not shell.inside(s, shift):
            return True, a, "ok"
        moved = Pos(*shift) * s if any(shift) else s
        d, v = exact(shell.part, moved)
        ok, st = classify(d, v, name, allow)
        return ok, d, st

    # 1. final position
    n_exact = 0
    for sh in shells:
        items = obst + ([lens] if sh.name == "front_shell" else [])
        for name, s in items:
            ok, d, st = check(sh, name, s, allow={"PCB"})
            n_exact += d <= PREFILTER
            if not ok:
                print(f"  FAIL {sh.name:11s} vs {name:24s} {d:6.3f} mm  {st}")
                all_ok = False
            if name not in worst or d < worst[name][0]:
                worst[name] = (d, sh.name, st)

    # 2. board edge vs walls: the PCB shifted sideways by (edge - MIN_CLR)
    #    must still not overlap any wall (contact with standoff/boss faces is fine)
    bb = cfg["board"]["bbox"]
    edge = min(g.cx1 - bb[2], bb[0] - g.cx0, g.cy1 - bb[3], bb[1] - g.cy0)
    pcb = pcb_box(cfg)
    step = edge - MIN_CLR + 0.001
    for sh in shells:
        for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
            v = overlap(sh.part, Pos(dx, dy, 0) * pcb)
            if v > VOL_TOL:
                print(f"  FAIL board edge clearance < {MIN_CLR} toward ({dx:+.2f},{dy:+.2f}) on {sh.name}")
                all_ok = False
    print(f"  board edge -> wall clearance: {edge:.3f} mm (all four edges, >= {MIN_CLR} verified)")

    # 3. assembly paths (shift = obstacle position relative to the shell)
    path_ok = True
    front, rear = shells[1], shells[0]
    for dz in (0.5, 1, 3, 8, 15, 30):         # lid coming down: obstacles are dz lower
        for name, s in obst:
            ok, d, st = check(front, name, s, shift=(0, 0, -dz))
            if not ok and "COLLISION" in st:
                print(f"  FAIL lid path: {name} hit with the lid {dz} mm above its seat")
                path_ok = False
    for dz in (0.5, 1, 3, 8):                  # board + module dropping onto the base
        for name, s in obst:
            ok, d, st = check(rear, name, s, shift=(0, 0, dz))
            if not ok and "COLLISION" in st:
                print(f"  FAIL board path: {name} hits the base {dz} mm above its seat")
                path_ok = False
    for dy in (1, 3, 6, 12):                   # lens screwed in from the front
        ok, d, st = check(front, lens[0], lens[1], shift=(0, dy, 0))
        if not ok:
            print(f"  FAIL lens path: lens {dy} mm out: {st}")
            path_ok = False
    print(f"  assembly paths (lid down, board down, lens in): {'free' if path_ok else 'BLOCKED'}")
    all_ok &= path_ok

    # 4. report
    print(f"  closest parts (min over both shells; {n_exact} pairs measured exactly):")
    rows = sorted(worst.items(), key=lambda kv: kv[1][0])
    shown = 0
    for n, (d, sname, st) in rows:
        if st == "contact (by design)":
            continue
        print(f"    {n:26s} {d:6.3f} mm  ({sname}) {st}")
        shown += 1
        if shown >= 12:
            break
    keys = ["J1", "J2", "JP1", "J3", "J4", "J5", "J6", "SW1", "SW2", "U5"] + [l["ref"] for l in cfg["leds"]]
    print("  connectors / user parts:")
    for k in keys:
        if k in worst:
            d, sname, st = worst[k]
            tag = ">" if d > PREFILTER else " "
            print(f"    {k:5s} {tag}{d:6.3f} mm  ({sname}) {st}")
    print(f"  RESULT: {'PASS' if all_ok else 'FAIL'}", flush=True)
    return all_ok


if __name__ == "__main__":
    import build_enclosure
    sys.exit(0 if run(build_enclosure.build()) else 1)
