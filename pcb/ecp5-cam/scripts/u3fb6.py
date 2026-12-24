"""U3 (TLV62569, +2V5) feedback divider re-placed so PROGRAMN and EN each get their own escape (B-SOUTH-1, approved).

usage: pvenv/bin/python scripts/u3fb6.py src.kicad_pcb dst.kicad_pcb

Before: R8 (15k, +2V5 -> FB) and R9 (4.7k, FB -> GND) stood side by side north of U3 with their FB pads at different
ends, so the FB node needed two vias and a 3 mm L3 detour (22.6,45.5) -> (22.85,42.9) to reach U3 pin 1. The +2V5
sense line ran 0.5 mm wide along y 45.2, right across the only via spot north of U3. PROGRAMN (pin 6) therefore had
to leave through the gap under the package, the same gap EN (pin 5, PG_3V3) needs.

After (the divider turned round, one row per node):
  y 44.5  FB row:    R9.1 (22.3) - R8.2 (23.34) - C10.2 (24.67), 0.2 mm L1, plus a 1.4 mm L1 drop to U3 pin 1.
  y 43.6  +2V5 row:  sense line from the inductor's +2V5 pad -> C10.1 -> R8.1 (0.25 mm: it carries uA, not load).
  R9.2 (GND) gets its own GND via at (21.4, 43.8); R28's +3V3 via (22.02, 43.14) is dropped: R28.1 ties
  on L1 to R31.1 next door, which has its own +3V3 via (both are pull-ups, uA). No spot between R28 and R31 keeps a
  0.1 mm mask web.
Why this is better for the regulator, not only for routing: the FB node is now ~2.5 mm of L1 with no vias (was ~6 mm
with two vias and an L3 run), it sits on the far side of U3 from the SW pin and the inductor's SW pad, and the sense
line taps the inductor's OUTPUT pad (quiet DC), so SW edges have no long high-impedance node to couple into.

That frees (24.05, 45.35) for a PROGRAMN via (L1 pin 6 -> via -> the existing L6 diagonal to the FPGA). EN then
leaves inward exactly like U2's (pg6.py): 0.2 mm L1 between the pad columns -> via (24.15, 47.8) below the package
-> L3 west at y 47.15 to U2's PG_3V3 via (16.6, 47.65). PROGRAMN's L6 link to U2 is redrawn round the new via.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanekit import Kit  # noqa: E402

K = Kit(sys.argv[1])
# old FB node, sense line, R9 GND stub, PROGRAMN under-body escape
K.remove('FB_2V5', segs=[((24.35, 44.2), (23.9, 43.75)), ((23.0, 43.8), (22.4, 43.8)), ((23.9, 43.75), (23.55, 43.75)),
                         ((22.95, 45.85), (22.6, 45.5)), ((23.05, 43.1), (23.05, 43.3)), ((22.85, 42.9), (23.05, 43.1)),
                         ((22.6, 43.4), (22.85, 43.15)), ((22.85, 43.15), (22.85, 42.9)), ((22.6, 45.5), (22.6, 43.4))],
         vias=[(22.85, 42.9), (22.6, 45.5)])
K.remove('+2V5', segs=[((25.8, 45.2), (24.2, 45.2)), ((24.2, 45.2), (24.1, 45.1)), ((24.1, 45.1), (24.0, 45.1)),
                       ((24.0, 45.1), (23.8, 44.9)), ((23.8, 44.9), (23.7, 44.9)), ((23.7, 44.9), (23.6, 44.8)),
                       ((23.1, 44.8), (21.8, 44.8)), ((21.8, 44.8), (21.4, 44.4))])
K.remove('GND', segs=[((24.667, 43.41), (25.36, 43.01))], vias=[(25.36, 43.01)])
# R28's +3V3 via sat where R9's GND pad now goes
K.remove('+3V3', segs=[((21.245, 42.928), (22.018, 43.135))], vias=[(22.018, 43.135)])
K.remove('PROGRAMN', segs=[((24.4, 45.95), (24.25, 45.95)), ((24.25, 45.95), (24.05, 46.15)), ((24.05, 46.15), (24.05, 47.6)),
                           ((24.05, 47.6), (24.65, 47.0)), ((24.65, 47.0), (24.65, 45.05)), ((19.75, 47.45), (23.9, 47.45))],
         vias=[(24.05, 47.6)])
K.place('R8', 23.34, 44.1, 270)      # pad 1 (+2V5) north, pad 2 (FB) south
K.place('R9', 22.3, 43.94, 90)       # pad 1 (FB) south, pad 2 (GND) north; courtyard clear of L2 (y 44.91)
K.place('C10', 24.67, 44.1, 270)     # DNP feed-forward cap across R8: pad 1 (+2V5) north, pad 2 (FB) south
K.rebuild()
for r, n, want in (('R8', '1', '+2V5'), ('R8', '2', 'FB_2V5'), ('R9', '1', 'FB_2V5'), ('R9', '2', 'GND'), ('C10', '1', '+2V5'), ('C10', '2', 'FB_2V5')):
    print(r, n, want, K.pad(r, n))
# +2V5 power path inductor pad 2 -> via (25.3, 45.3) kept, shortened
K.run('L1', '+2V5', [(25.8, 45.2), (25.3, 45.25)], w=0.5)
# sense line from the inductor's output pad
K.run('L1', '+2V5', [(26.0, 44.0), (25.6, 43.6), K.pad('C10', '1'), K.pad('R8', '1')], w=0.25)
# FB node
K.run('L1', 'FB_2V5', [K.pad('R9', '1'), (22.46, 44.61), K.pad('R8', '2'), K.pad('C10', '2')], w=0.2)
K.run('L1', 'FB_2V5', [K.pad('U3', '1'), (23.3, 45.6), (23.34, 44.9), K.pad('R8', '2')], w=0.2)
# R9 GND
K.via('GND', 21.4, 43.8, field=False)
K.run('L1', 'GND', [K.pad('R9', '2'), (21.4, 43.8)], w=0.25)
K.run('L1', '+3V3', [K.pad('R28', '1'), (20.55, 43.5), K.pad('R31', '1')], w=0.4)   # shares R31.1's +3V3 via (19.87, 44.2)
# PROGRAMN: pin 6 -> via north of U3 -> L6 diagonal; link to U2 redrawn
K.via('PROGRAMN', 24.05, 45.35, field=False)
K.run('L1', 'PROGRAMN', [K.pad('U3', '6'), (24.4, 45.7), (24.05, 45.35)], w=0.2)
K.run('L6', 'PROGRAMN', [(24.05, 45.35), (24.35, 45.05), (24.65, 45.05)], w=0.2)
K.run('L6', 'PROGRAMN', [(19.75, 47.45), (23.0, 47.45), (23.3, 47.15), (23.3, 45.85), (23.8, 45.35), (24.05, 45.35)], w=0.2)
# EN (PG_3V3): inward under the package, as on U2
K.via('PG_3V3', 24.15, 47.8, field=False)
K.run('L1', 'PG_3V3', [K.pad('U3', '5'), (24.0, 46.5), (24.0, 47.4), (24.15, 47.8)], w=0.2)
K.run('L3', 'PG_3V3', [(24.15, 47.8), (23.5, 47.15), (17.1, 47.15), (16.6, 47.65)], w=0.2)
sys.exit(0 if K.save(sys.argv[2]) else 1)
