#!/usr/bin/python3
"""Dump footprint courtyard boxes, pads and sheet names (board-relative mm) for render_floorplan.py."""
import json, sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); T = pcbnew.ToMM; out = []
for f in b.GetFootprints():
    c = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    bb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False, False)
    pads = [[T(p.GetBoundingBox().GetLeft()) - 100, T(p.GetBoundingBox().GetTop()) - 100,
             T(p.GetBoundingBox().GetRight()) - 100, T(p.GetBoundingBox().GetBottom()) - 100] for p in f.Pads()]
    out.append(dict(ref=f.GetReference(), sheet=f.GetSheetname(), back=f.IsFlipped(), val=f.GetValue(),
                    box=[T(bb.GetLeft()) - 100, T(bb.GetTop()) - 100, T(bb.GetRight()) - 100, T(bb.GetBottom()) - 100], pads=pads))
json.dump(out, open(sys.argv[2], 'w'))
