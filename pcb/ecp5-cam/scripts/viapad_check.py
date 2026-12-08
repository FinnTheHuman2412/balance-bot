"""Vias vs their own SMD pads. usage: python3 scripts/viapad_check.py board.kicad_pcb [-v]

  in-pad : the drill is inside the pad copper -> open via-in-pad, solder wicks down the barrel at reflow (house rule:
           not used, CLAUDE.md 4-layer table)
  touch  : the via's annular ring overlaps the pad, drill outside -> no solder-mask dam between them, so solder can
           still flow onto the ring and into the hole
  web<0.1: ring clear of the pad by < 0.1 mm -> JLC's 0.1 mm mask bridge can't fit; the dam is removed
"""
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
cnt = {'in-pad': [], 'touch': [], 'web<0.1': []}
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
            continue
        sh = p.GetEffectiveShape(pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu)   # PAD.HitTest(pt, acc) over-reports
        for v in vias:
            if v.GetNetCode() != p.GetNetCode():
                continue
            c = v.GetPosition(); r = v.GetWidth(pcbnew.F_Cu) // 2; dr = v.GetDrillValue() // 2
            if not (f.IsFlipped() and v.IsOnLayer(pcbnew.B_Cu) or not f.IsFlipped() and v.IsOnLayer(pcbnew.F_Cu)):
                continue
            tag = None
            if sh.Collide(c, dr):
                tag = 'in-pad'
            elif sh.Collide(c, r):
                tag = 'touch'
            elif sh.Collide(c, r + pcbnew.FromMM(0.09)):        # 0.01 tolerance: raster rounding
                tag = 'web<0.1'
            if tag:
                cnt[tag].append(f'{f.GetReference()}.{p.GetNumber()} {p.GetNetname()} @({c.x/1e6-100:.2f},{c.y/1e6-100:.2f})')
for k, v in cnt.items():
    print(f'{k:8s} {len(v)}')
    if '-v' in sys.argv:
        for s in v:
            print('   ', s)
