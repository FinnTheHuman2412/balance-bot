#!/usr/bin/env python3
"""Move the SDRAM fan-out fingers that run on L6 (B.Cu) to L3 (In2), same geometry (6-layer step 5b, D-6L-5b).

Why: requirements say the SDRAM bus runs over unbroken L2 GND. L6 references L5, so an L6 finger is a ~6 mm stretch
returning in the other GND plane, with an L2 <-> L5 hop at each end. The dog-bone vias are through vias, so the same
finger on L3 connects identically and references L2 (0.1 mm below L2: stripline, 0.10 mm track ~54 ohm).
Only SDRAM_* nets except the clocks (SDRAM_CLK / CLK_FB / CLK_FPGA keep their routed L1 / L6 copper), and only inside
the field + fan-out band. Refuses if L3 already has copper of another net within 0.1 mm of a moved segment.
usage: <pvenv python> scripts/fingers_to_l3.py board.kicad_pcb
"""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
T = lambda v: pcbnew.ToMM(v) - 100
ZONE = (27.5, 16.5, 52.5, 40.5)
CLK = {'SDRAM_CLK', 'SDRAM_CLK_FB', 'SDRAM_CLK_FPGA'}
inz = lambda p: ZONE[0] <= T(p.x) <= ZONE[2] and ZONE[1] <= T(p.y) <= ZONE[3]
mv = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == pcbnew.B_Cu
      and t.GetNetname().startswith('SDRAM_') and t.GetNetname() not in CLK and inz(t.GetStart()) and inz(t.GetEnd())]
l3 = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == pcbnew.In2_Cu]
for t in mv:
    for o in l3:
        if o.GetNetCode() != t.GetNetCode():
            sh = o.GetEffectiveShape(); d = sh.Collide(t.GetEffectiveShape(pcbnew.In2_Cu), pcbnew.FromMM(0.1))
            if d:
                sys.exit(f'{t.GetNetname()} would hit {o.GetNetname()} on L3')
for t in mv:
    t.SetLayer(pcbnew.In2_Cu)
b.Save(sys.argv[1])
print(f'moved {len(mv)} SDRAM finger segments L6 -> L3 ({len({t.GetNetname() for t in mv})} nets)')
