#!/usr/bin/env python3
"""J5 (Pmod B, now the 4-pin TRIG/GPIO port) silkscreen (requirements.md D-6L-12a). Idempotent.

- Title "TRIG/GPIO" vertical, beside J5's pins 1-3, the only free silk next to the socket.
- Pin legend in the strip between J4's and J5's housings (y 23.5-29.5): 1.0 mm high (house minimum),
  0.8 mm wide characters so two pins fit per row.
- J4's reference moves from that strip to above J4's housing, so the strip reads as J5's.
usage: python3 scripts/j5_silk.py board.kicad_pcb
"""
import sys

import pcbnew

mm = pcbnew.FromMM
TEXTS = [  # text, x, y, angle, char width
    ('TRIG/GPIO', 64.9, 33.8, 90, 1.0),
    ('10:TRIG 4:LED', 68.2, 24.8, 0, 0.8),
    ('7:MRK0 8:MRK1', 68.2, 26.25, 0, 0.8),
    ('1-3,9: n.c.', 68.2, 27.7, 0, 0.8),
]
b = pcbnew.LoadBoard(sys.argv[1])
trash = []                                  # keep removed wrappers alive (pcbnew SWIG trap)
for d in list(b.GetDrawings()):
    if d.GetClass() == 'PCB_TEXT' and d.GetLayer() == pcbnew.F_SilkS:
        trash.append(d); b.Remove(d)
for txt, x, y, ang, w in TEXTS:
    t = pcbnew.PCB_TEXT(b)
    t.SetText(txt); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(w), mm(1.0))); t.SetTextThickness(mm(0.15))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER if ang else pcbnew.GR_TEXT_H_ALIGN_LEFT)
    t.SetTextAngleDegrees(ang)
    t.SetPosition(pcbnew.VECTOR2I(mm(100 + x), mm(100 + y)))
    b.Add(t)
    r = t.GetBoundingBox()
    print(f'{txt!r:16} x {r.GetX()/1e6-100:.2f}..{(r.GetX()+r.GetWidth())/1e6-100:.2f}'
          f'  y {r.GetY()/1e6-100:.2f}..{(r.GetY()+r.GetHeight())/1e6-100:.2f}')
j4 = b.FindFootprintByReference('J4').Reference()
j4.SetTextAngleDegrees(0)
j4.SetPosition(pcbnew.VECTOR2I(mm(100 + 70.3), mm(100 + 7.35)))
b.Save(sys.argv[1])
