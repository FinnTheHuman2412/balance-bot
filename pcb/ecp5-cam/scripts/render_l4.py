#!/usr/bin/env python3
"""Render the L4.PWR fill (and every via) round the BGA: shows the power islands of the 6-layer move.
usage: <python with pcbnew + matplotlib> scripts/render_l4.py board.kicad_pcb out.png"""
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pcbnew
from matplotlib.patches import Circle, Polygon, Rectangle

b = pcbnew.LoadBoard(sys.argv[1]); T = pcbnew.ToMM
COL = {'+3V3': '#9fd', '+1V1': '#fc9', '+2V5': '#f88'}
fig, ax = plt.subplots(figsize=(14, 10))
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetLayer() != pcbnew.In3_Cu:
        continue
    fp = z.GetFilledPolysList(pcbnew.In3_Cu)
    for k in range(fp.OutlineCount()):
        o = fp.Outline(k)
        ax.add_patch(Polygon([(T(o.CPoint(i).x) - 100, T(o.CPoint(i).y) - 100) for i in range(o.PointCount())],
                             fc=COL.get(z.GetNetname(), '#ccf'), ec='k', lw=0.2))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        n = t.GetNetname()
        ax.add_patch(Circle((T(t.GetX()) - 100, T(t.GetY()) - 100), T(t.GetWidth(pcbnew.F_Cu)) / 2, lw=0,
                            fc='r' if n.startswith('+2V5') else 'b' if n == '+3V3' else 'orange' if n == '+1V1' else 'k'))
ax.add_patch(Rectangle((29.4, 18.4), 21.2, 20.2, fill=False, ec='g', lw=1.5, ls='--'))
ax.set_xlim(0, 80); ax.set_ylim(60, 0); ax.set_aspect('equal'); ax.grid(lw=0.2)
ax.set_title('L4.PWR fill: +3V3 (green), +1V1 comb (orange), +2V5 island (red), other islands (blue); BGA field dashed')
plt.savefig(sys.argv[2], dpi=70, bbox_inches='tight')
