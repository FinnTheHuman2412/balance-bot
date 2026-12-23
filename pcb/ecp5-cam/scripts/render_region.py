#!/usr/bin/env python3
"""Render copper in a board region: tracks by layer (L1 red, L3 green, L6 blue), vias, pads, the BGA field, and
highlighted nets. usage: <pvenv python> scripts/render_region.py board.kicad_pcb out.png x0 y0 x1 y1 [NET,NET...]"""
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pcbnew
from matplotlib.patches import Circle, Polygon, Rectangle

b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2]
x0, y0, x1, y1 = map(float, sys.argv[3:7])
HL = set(sys.argv[7].split(',')) if len(sys.argv) > 7 else set()
T = lambda v: pcbnew.ToMM(v) - 100
COL = {pcbnew.F_Cu: '#d22', pcbnew.In2_Cu: '#1a1', pcbnew.B_Cu: '#24d'}
import os
if os.environ.get('LAYERS'):   # e.g. LAYERS=F,In2 : draw only these track layers
    COL = {k: v for k, v in COL.items() if pcbnew.LayerName(k).split('.')[0] in os.environ['LAYERS'].split(',')}
fig, ax = plt.subplots(figsize=(max(6, (x1 - x0) * 0.55), max(5, (y1 - y0) * 0.55)))
for f in b.GetFootprints():
    for p in f.Pads():
        ps = pcbnew.SHAPE_POLY_SET()
        L = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        p.TransformShapeToPolygon(ps, L, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_INSIDE)
        for k in range(ps.OutlineCount()):
            o = ps.Outline(k)
            pts = [(T(o.CPoint(i).x), T(o.CPoint(i).y)) for i in range(o.PointCount())]
            hl = p.GetNetname() in HL
            ax.add_patch(Polygon(pts, fc='#fc0' if hl else ('#bbb' if L == pcbnew.F_Cu else '#bbe'), ec='k' if hl else 'none', lw=0.6, zorder=1))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        ax.add_patch(Circle((T(t.GetX()), T(t.GetY())), pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2,
                            fc='#fc0' if t.GetNetname() in HL else '#555', ec='k', lw=0.3, zorder=4))
    elif t.GetLayer() in COL:
        hl = t.GetNetname() in HL
        ax.plot([T(t.GetStart().x), T(t.GetEnd().x)], [T(t.GetStart().y), T(t.GetEnd().y)], color=COL[t.GetLayer()],
                lw=max(0.6, pcbnew.ToMM(t.GetWidth()) * 28) * (1.6 if hl else 1), alpha=0.95 if hl else 0.55,
                solid_capstyle='round', zorder=3 if t.GetLayer() == pcbnew.F_Cu else 2)
ax.add_patch(Rectangle((29.4, 18.4), 21.2, 20.2, fill=False, ec='g', lw=1, ls='--', zorder=5))
ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect('equal'); ax.grid(lw=0.2); import numpy as np; ax.set_xticks(np.arange(int(x0), x1, 1)); ax.set_yticks(np.arange(int(y0), y1, 1)); ax.tick_params(labelsize=6)
ax.set_title('L1 red, L3 green, L6 blue; highlighted: ' + ', '.join(sorted(HL))[:120], fontsize=8)
plt.savefig(out, dpi=90, bbox_inches='tight')
