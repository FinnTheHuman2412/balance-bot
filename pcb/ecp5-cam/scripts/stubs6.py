"""Remove dangling copper left by earlier passes (pre-export review step 7, 2026-12-24).
DRC listed: 0.5 mm finger tails (DONE L6 39.6/38.65 = end of a dead 6 mm L6 branch, FIFO_D3 L1 50.65/33.2,
FIFO_D4 L6 44.0/38.65 = actually the joint, trimmed not removed), a 0.8 mm GND L1 stub
(52.52, 26.83), a VBUS_F via (46.6, 58.9) and TDO's old east via (57.7, 40.95) with its L1 stub from R99.2 (the FTDI
side is not routed). A dangling stub is a small antenna and a resonant stub on fast nets; it does nothing useful.
usage: python scripts/stubs6.py src.kicad_pcb dst.kicad_pcb"""
import math
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
T = lambda v: pcbnew.ToMM(v) - 100
TRK = [('FIFO_D3', 50.65, 33.2), ('GND', 52.52, 26.83)]
VIA = [('VBUS_F', 46.6, 58.9), ('JTAG_TDO', 57.7, 40.95), ('DONE', 40.0, 32.8)]
kill = []
for t in b.GetTracks():
    n = t.GetNetname()
    if isinstance(t, pcbnew.PCB_VIA):
        if any(n == a and math.hypot(T(t.GetX()) - x, T(t.GetY()) - y) < 0.02 for a, x, y in VIA):
            kill.append(t)
    else:
        mx, my = (T(t.GetStart().x) + T(t.GetEnd().x)) / 2, (T(t.GetStart().y) + T(t.GetEnd().y)) / 2
        ends = [(T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))]
        if any(n == a and min(math.hypot(px - x, py - y) for px, py in ends + [(mx, my)]) < 0.3 and t.GetLength() / 1e6 < 0.9
               for a, x, y in TRK):
            kill.append(t)
        if n == 'JTAG_TDO' and t.GetLayer() == pcbnew.F_Cu and any(math.hypot(px - 57.7, py - 40.95) < 0.02 for px, py in ends):
            kill.append(t)
P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x + 100), pcbnew.FromMM(y + 100))
near = lambda p, x, y: math.hypot(T(p.x) - x, T(p.y) - y) < 0.02
for t in b.GetTracks():
    if isinstance(t, pcbnew.PCB_VIA):
        continue
    n, s_, e_ = t.GetNetname(), t.GetStart(), t.GetEnd()
    # DONE: the whole L6 branch from via (40.0, 32.8) is dead (DONE leaves on L1 west); the via only bridged two L1 ends
    if n == 'DONE' and t.GetLayer() == pcbnew.B_Cu and (near(s_, 40.0, 32.8) or near(s_, 39.6, 33.2) or near(s_, 39.6, 38.65)):
        kill.append(t)
    # FIFO_D4: the 0.5 mm 'tail' (44.0, 38.65-39.15) is the joint to (44.05, 38.85)-(46.2, 38.85): trim it, snap that on
    if n == 'FIFO_D4' and near(s_, 44.0, 38.65) and near(e_, 44.0, 39.15):
        t.SetEnd(P(44.0, 38.85))
    if n == 'FIFO_D4' and near(s_, 44.05, 38.85):
        t.SetStart(P(44.0, 38.85))
for t in b.GetTracks():
    if t.GetNetname() == 'DONE' and t.GetLayer() == pcbnew.F_Cu and near(t.GetStart(), 39.8, 32.8):
        j = pcbnew.PCB_TRACK(b); j.SetLayer(pcbnew.F_Cu); j.SetWidth(t.GetWidth()); j.SetNet(t.GetNet())
        j.SetStart(P(40.0, 32.8)); j.SetEnd(P(39.8, 32.8)); b.Add(j); break
for t in kill:
    print('remove', t.GetNetname(), t.GetClass(), round(T(t.GetX()), 2), round(T(t.GetY()), 2))
    b.Remove(t)
b.Save(sys.argv[2])
