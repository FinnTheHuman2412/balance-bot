"""Power corridors on L4 (stage 2, run from pdn.py BEFORE any stitching via is placed).

Why first: a pour is only as continuous as its narrowest gap, and every other net's via punches a ~1 mm hole in it.
Placed after the vias, the +5V / VBUS_F pours came out in pieces (J2 / JP1 pin columns, U7's decoupling vias,
J1's shield tabs). So the router first claims a strip of width W for each long pour, on L4, clear of everything
already there and of the signal areas below; the stitching vias placed afterwards have to go round it. The pour
is then the strip plus whatever band area is left (pdn3.py).
"""
import json

import numpy as np
from shapely import wkt
from shapely.geometry import LineString, box
from shapely.ops import unary_union

from rast import L1, L4

# Planned band areas (pdn3.py adds them to the corridors; here they only keep the corridors apart).
BANDS = {
    # east of U7 +5V is the D2 riser plus its corridor only: a band below the riser would wall off the one place
    # where the rails from U7's bottom row (+3V3_PLL / +3V3_PHY) can cross the corridor on L1
    '+5V': unary_union([box(56.9, 42.3, 58.9, 48.0),
                        box(7.5, 54.4, 31.5, 56.0),
                        box(6.5, 49.6, 7.6, 56.0), box(14.0, 49.6, 15.1, 56.0), box(21.5, 49.6, 22.6, 56.0),
                        box(22.5, 52.4, 27.5, 57.4)]),
    'VBUS_F': unary_union([box(59.6, 43.3, 66.3, 47.4), box(64.1, 43.3, 66.3, 59.5), box(55.0, 58.1, 66.3, 59.5)]),
    # west of J1 VBUS_F is its 0.8 mm corridor only: the extra band there took the one L4 lane out of the pocket
    # under U7's bottom row (FB4 -> +3V3_PLL, FB3 -> +3V3_PHY, C13 -> USB_SHIELD all leave that way)
    '+1V8_FT': box(40.9, 44.2, 50.1, 53.4),
}
# Signal areas no pour may enter (L4): FIFO strip + FIFO controls under U7's top edge, FIFO data corridor, BGA
# field, SDRAM side (U10 and its bus to banks 6/7).
NO_POUR = unary_union([box(28.2, 38.6, 55.0, 44.2), box(51.8, 28.6, 54.1, 45.0), box(29.4, 18.4, 50.6, 38.6),
                       box(0.0, 0.0, 30.0, 42.0)])
# (net, from, to, width). +5V needs the one passage past the J2 / JP1 pin columns that is not in the FIFO area
# (north of JP1, between J2 and JP1, under J2): ~2 mm, room for one pour. VBUS_F's pour stops east of JP1; its
# last stretch to D1.2 is an L1 track over the +5V pour (pdn.py).
PLAN = [('+5V', (57.9, 44.0), (24.0, 55.2), 1.0), ('VBUS_F', (62.5, 45.0), (38.6, 58.9), 0.8)]
# West of J1, VBUS_F hugs the board edge: the shortest line would cut diagonally through the pocket under U7's bottom
# row, which the +3V3_PLL / +3V3_PHY / USB_SHIELD tracks need.
EXTRA_AVOID = {'VBUS_F': box(30.0, 40.0, 54.5, 58.8),   # centreline >= 58.8: copper 58.4-59.2
               # +5V hugs U7's +1V8_FT pour along U7's bottom edge: the band below (U7's bottom-row decoupling caps
               # C97-C106 and their GND / +3V3 vias) stays free; left to itself A* sometimes ran the corridor there
               '+5V': box(38.5, 54.7, 51.0, 58.5)}


def poly_mask(R, geom):
    from PIL import Image, ImageDraw
    im = Image.new('1', (R.nx, R.ny), 0); d = ImageDraw.Draw(im)
    for g in (geom.geoms if geom.geom_type == 'MultiPolygon' else [geom]):
        d.polygon([(x / 0.05, y / 0.05) for x, y in g.exterior.coords], fill=1)
        for h in g.interiors:
            d.polygon([(x / 0.05, y / 0.05) for x, y in h.coords], fill=0)
    return np.array(im, bool)


def corridor(R, NR, netcode, a, z, W, avoid):
    dist, ok, _ = NR.maps(netcode, 0.2, W, {}, None, W, ())
    blocked = poly_mask(R, avoid)
    s = 2
    okg = {L1: np.zeros_like(ok[L1][::s, ::s]), L4: (ok[L4] & ~blocked)[::s, ::s].copy()}
    ia, ja = int(round(a[1] / 0.1)), int(round(a[0] / 0.1)); iz, jz = int(round(z[1] / 0.1)), int(round(z[0] / 0.1))
    okg[L4][ia, ja] = okg[L4][iz, jz] = True
    tgt = {L1: np.zeros_like(okg[L1]), L4: np.zeros_like(okg[L4])}; tgt[L4][iz, jz] = True
    path = NR.astar([(L4, ia, ja)], tgt, okg, np.zeros_like(okg[L1]), 99, {L1: 9, L4: 1})
    if path is None:
        import os, pickle, tempfile                # for diagnosis: the free-space map the search saw
        pickle.dump((okg[L4], blocked[::s, ::s]), open(os.path.join(tempfile.gettempdir(), 'corridor_fail.pkl'), 'wb'))
        raise SystemExit(f'no corridor {a} -> {z} at {W} mm')
    line = LineString([(j * 0.1, i * 0.1) for (_, i, j) in path]).simplify(0.05)
    return line, line.buffer(W / 2, cap_style=2, join_style=2)


def claim(R, NR, b, out_json):
    """Find the corridors, paint them into the raster as their net (so later vias avoid them), save them."""
    got = {}
    for net, a, z, W in PLAN:
        others = [BANDS[k].buffer(0.4) for k in BANDS if k != net] + [got[k].buffer(0.4) for k in got]
        extra = [EXTRA_AVOID[net]] if net in EXTRA_AVOID else []
        line, poly = corridor(R, NR, b.GetNetcodeFromNetname(net), a, z, W, unary_union(others + extra + [NO_POUR]))
        got[net] = poly
        m = poly_mask(R, poly)
        sub = R.occ[L4]; sub[m & (sub == 0)] = b.GetNetcodeFromNetname(net)
        print(f'corridor {net}: {line.length:.1f} mm at {W} mm')
    json.dump({k: v.wkt for k, v in got.items()}, open(out_json, 'w'))
    return got


def load(path):
    return {k: wkt.loads(v) for k, v in json.load(open(path)).items()}
