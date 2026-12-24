"""Board side of sch_rm6.py (2026-12-24): delete R35, R91, R40, R41, R42, R99; U13 pin 2 (gate input) -> GND (it would
float with the FTDI side gone; the gate is held closed by JP1, so U13 never drives TCK in rev A); TCK_GATE_IN copper
deleted. Dead copper left behind (the FIFO_D0-D3 branches to the removed resistors, their x 54 vias) is removed in
DRC-driven passes: each pass deletes what DRC lists as track_dangling / via_dangling.
usage: python scripts/board_rm6.py src.kicad_pcb dst.kicad_pcb [drc.json]"""
import json
import math
import sys
import pcbnew
src, dst = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
T = lambda v: pcbnew.ToMM(v) - 100
if len(sys.argv) == 3:
    gone = [b.FindFootprintByReference(r) for r in ('R35', 'R91', 'R40', 'R41', 'R42', 'R99')]
    for t in list(b.GetTracks()):
        if t.GetNetname() == 'TCK_GATE_IN':
            b.Remove(t)
    p = b.FindFootprintByReference('U13').FindPadByNumber('2')
    p.SetNet(b.FindNet('GND')); print('U13.2 ->', p.GetNetname())
    g = pcbnew.PCB_TRACK(b); g.SetLayer(pcbnew.F_Cu); g.SetWidth(pcbnew.FromMM(0.3)); g.SetNet(p.GetNet())
    g.SetStart(p.GetPosition()); g.SetEnd(b.FindFootprintByReference('U13').FindPadByNumber('3').GetPosition()); b.Add(g)
    for f in gone:                                     # last: pcbnew's python breaks on calls after a footprint Remove
        print('removed', f.GetReference()); b.Remove(f)
else:                                                  # one dangling pass from a DRC report
    d = json.load(open(sys.argv[3]))
    spots = [(i['description'], i['pos']['x'] - 100, i['pos']['y'] - 100) for v in d['violations']
             if v['type'] in ('track_dangling', 'via_dangling') for i in v['items']]
    kill = []
    allt = list(b.GetTracks())
    for desc, x, y in spots:
        for t in allt:
            if '[%s]' % t.GetNetname() not in desc:
                continue
            if isinstance(t, pcbnew.PCB_VIA) != desc.startswith('Via'):
                continue
            pts = [(T(t.GetX()), T(t.GetY()))] if isinstance(t, pcbnew.PCB_VIA) else \
                  [(T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))]
            if any(math.hypot(px - x, py - y) < 0.02 for px, py in pts):
                if t not in kill:
                    print('  dangling removed', desc[:50]); kill.append(t)
                break
    for t in kill:
        b.Remove(t)
b.Save(dst)
