#!/usr/bin/env python3
"""2-D field solver for trace impedance on the ecp5-cam stackup (JLC06161H-3313E), requirements.md §7 "6-layer migration".

How it works:
- A finite-difference Laplace solve of the cross-section, 2.5 µm grid by default, with face-averaged εr and the trace as a
  fixed-potential conductor. It gives the capacitance per metre with the dielectrics (C) and in air (Ca), and then
  Z0 = 1 / (c·√(C·Ca)). A pair is driven ±1 V (odd mode) and reports Zdiff = 2·Zodd.
- L1 / L6 are microstrip: trace on a prepreg over its GND plane, under a conformal solder mask (mask over the trace AND the
  bare laminate; modelling the mask as a flat sheet reads ~4 Ω high).
- L3 is an asymmetric stripline: 0.1 mm core to L2 GND below, 1.12 mm to the L4 plane above (taken as AC ground).

Boundaries: the side walls and the top of the air region are open (zero normal field). They sit >= 1 mm from the copper
(domain >= 2.4 mm wide, 0.9 mm of air), where moving them further changes Z by < 0.3 Ω; a 1.2 mm domain read ~1 Ω high.
Validation (`validate`): IndieRF's published JLC06161H-3313 L1 numbers (50.0 Ω / 90.0 Ω), see the printout for this
solver's values. Treat results as ±1–2 Ω. JLC's own impedance calculator is the
reference when ordering impedance control.

Usage (needs numpy + scipy; e.g. the session venv or `pip install numpy scipy`):
  python3 scripts/zsolve.py validate
  python3 scripts/zsolve.py z  L1 0.2            # single-ended Z0 of a 0.2 mm track on L1 (L6 is the same)
  python3 scripts/zsolve.py z  L1 0.17 0.2       # differential Z of a 0.17 mm pair with a 0.2 mm gap
  python3 scripts/zsolve.py w  L3 50             # width for 50 Ω single-ended on L3
  python3 scripts/zsolve.py w  L1 90 0.2         # width for 90 Ω differential at a 0.2 mm gap
Each solve takes ~5–30 s. Add --d 0.00125 for a finer grid (4× slower).
"""
import argparse

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla

C0 = 299792458.0
E0 = 8.854e-12

# JLC06161H-3313E (jlcpcb.com/impedance, confirmed in the quote tool 2026-12-22); mm
T_OUT, T_IN = 0.035, 0.0152                  # 1 oz outer, 0.5 oz inner copper
H_PP, ER_PP = 0.0994, 4.1                    # 3313 prepreg, L1-L2 and L5-L6
H_CORE, ER_CORE = 0.1, 4.6                   # core L2-L3 and L4-L5
H_L3L4, ER_L3L4 = 0.2104 + 0.7 + 0.2104, 4.52  # 7628 (4.4) + core (4.6) + 7628, thickness-weighted
MASK_T, ER_MASK = 0.0152, 3.8


def cap(eps, fixed, val):
    """Capacitance (F/m) of the conductors set in `fixed`/`val`, by energy: C·V² = ε0·Σ ε|∇φ|²."""
    ny, nx = eps.shape
    N = nx * ny
    idx = np.arange(N).reshape(ny, nx)
    J, I = np.mgrid[0:ny, 0:nx]
    free = ~fixed
    R, Cc, D = [], [], []
    bb = np.zeros(N)
    diag = np.zeros((ny, nx))
    for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        Jn, In = J + dj, I + di
        ok = (Jn >= 0) & (Jn < ny) & (In >= 0) & (In < nx)
        Jc, Ic = np.clip(Jn, 0, ny - 1), np.clip(In, 0, nx - 1)
        ef = np.where(ok, 0.5 * (eps + eps[Jc, Ic]), 0.0)      # face-averaged permittivity; open sides = Neumann
        diag += ef
        m = free & ok & free[Jc, Ic]
        R.append(idx[m]); Cc.append(idx[Jc, Ic][m]); D.append(-ef[m])
        mx = free & ok & fixed[Jc, Ic]
        np.add.at(bb, idx[mx], ef[mx] * val[Jc, Ic][mx])
    R.append(idx[free]); Cc.append(idx[free]); D.append(diag[free])
    A = sp.csr_matrix((np.concatenate(D), (np.concatenate(R), np.concatenate(Cc))), shape=(N, N))
    s = idx[free]
    phi = val.ravel().copy()
    phi[s] = sla.spsolve(A[s][:, s].tocsc(), bb[s])
    phi = phi.reshape(ny, nx)
    gx, gy = np.diff(phi, axis=1), np.diff(phi, axis=0)
    return E0 * (np.sum(0.5 * (eps[:, 1:] + eps[:, :-1]) * gx ** 2) + np.sum(0.5 * (eps[1:, :] + eps[:-1, :]) * gy ** 2))


class XS:
    """Cross-section on a grid: y = 0 is the reference GND plane. Paint dielectric slabs, boxes, conductors."""

    def __init__(s, H, Wd=1.2, d=0.0025, top_gnd=False):
        s.d, s.Wd = d, Wd
        s.nx, s.ny = int(round(Wd / d)) + 1, int(round(H / d)) + 1
        s.eps = np.ones((s.ny, s.nx))
        s.fixed = np.zeros((s.ny, s.nx), bool)
        s.val = np.zeros((s.ny, s.nx))
        s.fixed[0, :] = True
        if top_gnd:
            s.fixed[-1, :] = True
        s.tr = []

    def j(s, y): return int(round(y / s.d))
    def i(s, x): return int(round((x + s.Wd / 2) / s.d))
    def slab(s, y0, y1, e): s.eps[s.j(y0):s.j(y1) + 1, :] = e
    def box(s, x0, x1, y0, y1, e): s.eps[s.j(y0):s.j(y1) + 1, s.i(x0):s.i(x1) + 1] = e
    def trace(s, x0, x1, y0, y1, v): s.tr.append((x0, x1, y0, y1, v))

    def Z(s):
        f, v = s.fixed.copy(), s.val.copy()
        for (x0, x1, y0, y1, vv) in s.tr:
            f[s.j(y0):s.j(y1) + 1, s.i(x0):s.i(x1) + 1] = True
            v[s.j(y0):s.j(y1) + 1, s.i(x0):s.i(x1) + 1] = vv
        n = len(s.tr)
        C = cap(s.eps, f, v) / n
        Ca = cap(np.ones_like(s.eps), f, v) / n
        return (2 if n == 2 else 1) / (C0 * np.sqrt(C * Ca))   # pair: Zdiff = 2·Zodd


def _lines(ws, gap):
    return [(-ws / 2, ws / 2)] if gap is None else [(-gap / 2 - ws, -gap / 2), (gap / 2, gap / 2 + ws)]


def microstrip(h, er, t, ws, gap=None, mask=MASK_T, emask=ER_MASK, air=0.9, **k):
    """Outer-layer trace (or pair) at height h over GND, conformal mask over traces and laminate."""
    x = XS(h + t + mask + air, Wd=max(2.4, 2 * ws + (gap or 0) + 2.0), **k)
    x.slab(0, h, er)
    x.slab(h, h + mask, emask)
    for (a, b), v in zip(_lines(ws, gap), (1, -1)):
        x.box(a - mask, b + mask, h, h + t + mask, emask)
        x.trace(a, b, h, h + t, v)
    return x.Z()


def stripline(h1, e1, t, h2, e2, ws, gap=None, **k):
    """Asymmetric stripline: GND h1 below (dielectric e1), a plane h2 above the trace top (dielectric e2)."""
    x = XS(h1 + t + h2, Wd=max(2.4, 2 * ws + (gap or 0) + 2.0), top_gnd=True, **k)
    x.slab(0, h1 + t, e1)
    x.slab(h1 + t, h1 + t + h2, e2)
    for (a, b), v in zip(_lines(ws, gap), (1, -1)):
        x.trace(a, b, h1, h1 + t, v)
    return x.Z()


def z_layer(layer, w, gap=None, **k):
    """Z0 (or Zdiff with a gap) of width w on a 3313E signal layer: L1 / L6 microstrip, L3 stripline."""
    if layer in ('L1', 'L6'):
        return microstrip(H_PP, ER_PP, T_OUT, w, gap, **k)
    if layer == 'L3':
        return stripline(H_CORE, ER_CORE, T_IN, H_L3L4, ER_L3L4, w, gap, **k)
    raise SystemExit(f'layer {layer}: use L1, L3 or L6')


def width_for(layer, target, gap=None, lo=0.05, hi=0.5, tol=0.001, **k):
    """Bisection on width: Z falls monotonically as the trace widens."""
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if z_layer(layer, mid, gap, **k) > target else (lo, mid)
    return 0.5 * (lo + hi)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('mode', choices=('validate', 'z', 'w'))
    ap.add_argument('layer', nargs='?')
    ap.add_argument('value', nargs='?', type=float, help='z: width (mm); w: target impedance (ohm)')
    ap.add_argument('gap', nargs='?', type=float, help='pair gap (mm); omit for single-ended')
    ap.add_argument('--d', type=float, default=0.0025, help='grid step (mm)')
    a = ap.parse_args()
    if a.mode == 'validate':
        mil = 0.0254   # IndieRF JLC06161H-3313 L1: 3.5 mil prepreg, 1.6 mil copper, 0.6 mil mask
        h, t = 3.5 * mil, 1.6 * mil
        print('IndieRF JLC-3313 L1, published 50.0 / 90.0 ohm:',
              round(microstrip(h, 4.1, t, 5.42 * mil, mask=0.6 * mil, d=a.d), 1),
              round(microstrip(h, 4.1, t, 4.58 * mil, 5 * mil, mask=0.6 * mil, d=a.d), 1))
    elif a.mode == 'z':
        kind = 'Zdiff' if a.gap else 'Z0'
        print(f'{a.layer} w {a.value} mm' + (f' gap {a.gap} mm' if a.gap else '') +
              f': {kind} = {z_layer(a.layer, a.value, a.gap, d=a.d):.1f} ohm')
    else:
        w = width_for(a.layer, a.value, a.gap, d=a.d)
        print(f'{a.layer}: {a.value:g} ohm ' + (f'differential at gap {a.gap} mm' if a.gap else 'single-ended') + f' -> w = {w:.3f} mm')
