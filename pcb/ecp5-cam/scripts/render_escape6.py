#!/usr/bin/env python3
"""Escape floorplan render for review: board outline, part outlines (major refs labelled), the BGA field, and one
arrow per bus from its BGA side to its destination, coloured by routing status.

usage: <pvenv python> scripts/render_escape6.py board.kicad_pcb out.png
Edit BUSES below when a stage's status changes (requirements.md is the record; this is the picture of it).
"""
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pcbnew
from matplotlib.patches import FancyArrowPatch, Rectangle

b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2]
T = lambda v: pcbnew.ToMM(v) - 100
DONE, OPEN, BLOCKED = '#2a9d3a', '#e08a00', '#c0262d'
# (label, from (x, y), to (x, y), status, layer note)
BUSES = [
    ('FIFO 15 nets', (44.5, 38.8), (44.5, 42.0), DONE, 'L1 bus, L3/L6 branches'),
    ('FIFO D0-D3', (50.6, 37.0), (54.0, 42.8), DONE, 'L1'),
    ('USB D+/D-', (55.0, 48.5), (59.5, 52.0), DONE, '90R L1'),
    ('SDRAM near (DQ8-15, UDQM, CKE, A4-A12)', (29.4, 26.0), (21.5, 26.0), BLOCKED, 'L1: wall at x 27.3-28.6'),
    ('SDRAM far (DQ0-7, cmd, BA, A0-A3, A10)', (29.4, 31.0), (10.0, 31.0), BLOCKED, 'L3 under U10'),
    ('Camera D/HREF/VSYNC', (38.0, 18.4), (36.0, 16.6), BLOCKED, 'tips 1.2 mm from 0R row'),
    ('0R row -> J3', (36.0, 16.0), (38.0, 12.2), OPEN, ''),
    ('CAM PWDN/RESET', (35.0, 18.4), (26.5, 18.8), BLOCKED, 'U12 in SDRAM hold'),
    ('Pmod A (bank 2)', (50.6, 22.5), (62.0, 18.0), OPEN, 'L1/L3'),
    ('Pmod B / LINK', (50.6, 30.5), (62.0, 34.0), OPEN, 'L1/L3'),
    ('CFG / flash / JTAG', (39.0, 38.8), (30.0, 44.0), BLOCKED, 'SW escape, 3/17'),
    ('LEDs / button', (43.0, 18.4), (60.0, 8.0), OPEN, ''),
]
fig, ax = plt.subplots(figsize=(16, 12))
bb = b.GetBoardEdgesBoundingBox()
ax.add_patch(Rectangle((T(bb.GetLeft()), T(bb.GetTop())), pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()),
                       fill=False, lw=2, ec='k'))
MAJOR = {'U5', 'U7', 'U10', 'U6', 'J1', 'J2', 'J3', 'J4', 'J5', 'J6', 'U1', 'U2', 'U3', 'U4', 'U11', 'U12', 'U13', 'Y1',
         'Y2', 'SW1', 'SW2'}
for f in b.GetFootprints():
    r = f.GetReference()
    try:
        c = f.GetCourtyard(pcbnew.F_CrtYd) if f.GetLayer() == pcbnew.F_Cu else f.GetCourtyard(pcbnew.B_CrtYd)
        cb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    except Exception:
        cb = f.GetBoundingBox(False)
    x0, y0 = T(cb.GetLeft()), T(cb.GetTop()); w, h = pcbnew.ToMM(cb.GetWidth()), pcbnew.ToMM(cb.GetHeight())
    major = r in MAJOR
    ax.add_patch(Rectangle((x0, y0), w, h, fill=major, fc='#e8e8e8' if major else 'none', ec='#555' if major else '#bbb',
                           lw=1.0 if major else 0.4, zorder=1))
    if major:
        ax.text(x0 + w / 2, y0 + h / 2, r, ha='center', va='center', fontsize=11, weight='bold', zorder=2)
ax.add_patch(Rectangle((29.4, 18.4), 21.2, 20.2, fill=False, ec='g', ls='--', lw=1.5, zorder=3))
ax.text(40, 28.5, 'BGA field', color='g', ha='center', fontsize=10, zorder=3)
for lab, p0, p1, col, note in BUSES:
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=22, lw=3.2, color=col, zorder=5))
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    ax.text(mx, my - 0.6, lab + ('\n' + note if note else ''), fontsize=8.5, color=col, ha='center', va='bottom',
            weight='bold', zorder=6, bbox=dict(fc='white', ec='none', alpha=0.75, pad=0.5))
for col, txt in ((DONE, 'routed + committed'), (OPEN, 'not routed yet, no known blocker'),
                 (BLOCKED, 'not routed: blocker recorded (STATUS.md)')):
    ax.plot([], [], color=col, lw=4, label=txt)
ax.legend(loc='lower left', fontsize=10)
ax.set_xlim(T(bb.GetLeft()) - 1, T(bb.GetRight()) + 1); ax.set_ylim(T(bb.GetBottom()) + 1, T(bb.GetTop()) - 1)
ax.set_aspect('equal'); ax.set_title('ecp5-cam escape floorplan (6-layer), status ' + (sys.argv[3] if len(sys.argv) > 3 else ''))
plt.savefig(out, dpi=80, bbox_inches='tight')
