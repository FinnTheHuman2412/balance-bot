"""Colour-coded placement view for review: courtyards tinted by schematic sheet, pads, refs of the big parts.
Input: JSON from pcbnew (ref, sheet, box, pads). Needs pymupdf. Usage: render_floorplan.py fp.json out.png"""
import json, sys
import pymupdf
fp = json.load(open(sys.argv[1])); S = 10.0; M = 40          # 10 pt per mm
W, H = 80, 60
COL = {'Power': (1, .55, .2), 'FPGA power + config': (.3, .5, 1), 'USB (FT2232H)': (.2, .75, .35),
       'SDRAM': (.75, .35, .9), 'Camera': (.95, .3, .45), 'I/O': (.45, .45, .45)}
doc = pymupdf.open(); pg = doc.new_page(width=W * S + 2 * M, height=H * S + 2 * M + 40)
X = lambda v: M + v * S
pg.draw_rect(pymupdf.Rect(X(0), X(0), X(W), X(H)), color=(0, 0, 0), fill=(.97, .97, .93), width=1.2)
for o in fp:
    if o['back']:
        continue
    c = COL.get(o['sheet'], (.5, .5, .5)); x0, y0, x1, y1 = o['box']
    pg.draw_rect(pymupdf.Rect(X(x0), X(y0), X(x1), X(y1)), color=c, fill=c, fill_opacity=.18, width=.6)
    for p in o['pads']:
        pg.draw_rect(pymupdf.Rect(X(p[0]), X(p[1]), X(p[2]), X(p[3])), color=None, fill=(.72, .55, .2), width=0)
for o in fp:
    if o['back']:
        x0, y0, x1, y1 = o['box']
        pg.draw_rect(pymupdf.Rect(X(x0), X(y0), X(x1), X(y1)), color=(0, .6, .6), dashes='[2] 0', width=.6)
for o in fp:
    x0, y0, x1, y1 = o['box']; big = (x1 - x0) * (y1 - y0) > 18 or o['ref'][:2] in ('SW', 'TP')
    if o['back']:
        continue
    fs = 9 if big else 4.2
    r = o['ref']
    if r.startswith('TP'):
        r = o['val'].replace('TP_', '')
    pg.insert_text((X((x0 + x1) / 2) - len(r) * fs * .28, X((y0 + y1) / 2) + fs * .35), r, fontsize=fs, color=(0, 0, 0))
ly = X(H) + 22; lx = X(0)
for k, c in COL.items():
    pg.draw_rect(pymupdf.Rect(lx, ly - 8, lx + 10, ly + 2), color=c, fill=c, fill_opacity=.5)
    pg.insert_text((lx + 13, ly), k, fontsize=9); lx += 25 + len(k) * 5.2
pg.insert_text((lx + 5, ly), 'dashed = back side (DNP)', fontsize=9, color=(0, .5, .5))
pg.get_pixmap(dpi=170).save(sys.argv[2])
