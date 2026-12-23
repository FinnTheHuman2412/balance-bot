"""North group, step 1 (D-6L-13): charlieplexed status LEDs + shared button line, board side.

usage: pvenv/bin/python scripts/north_led6.py src.kicad_pcb dst.kicad_pcb
       pvenv/bin/python scripts/north_led6.py --gnd board.kicad_pcb   (after route_stage6.py: GND return vias at the
       L6 hops of LED1 / BTN_USER, per the pcb/CLAUDE.md 6-layer rule)
       pvenv/bin/python scripts/north_led6.py --gnd0 board.kicad_pcb  (the same for LED0, routed after D-6L-14)

The schematic now drives 4 LEDs from 3 FPGA lines (LED0, LED1, BTN_USER through R86 / R87 / R88 = 220R):
    node LED0_A (R86.2): D7 anode, D8 cathode        D7  lights for LED0=H, LED1=L
    node LED1_A (R87.2): D8 anode, D7 cathode,       D8  lights for LED1=H, LED0=L
                         D10 anode, D9 cathode       D9  lights for BTN_USER=H, LED1=L
    node LED2_A (R88.2): D9 anode, D10 cathode       D10 lights for LED1=H, BTN_USER=L
BTN_USER also reads SW2: +3V3 -> SW2 -> BTN_SW -> R89 (1k) -> BTN_USER, R90 (10k) pulls it down. The FPGA reads it
in a slot with all three lines tri-stated.
Balls A11 / B11 (old LED2 / LED3) are freed.

This script:
  - re-nets the changed pads (as the schematic netlist says) and removes the copper of the old nets: the A11 / B11
    fan-out fingers, the LED cathodes' GND stubs and vias, and the old anode tracks;
  - rotates D8 and D10 by 180 deg, so each charlieplex node becomes one straight line along the LED row:
    LED0_A and LED2_A along the anode row (y 1.41), LED1_A along the cathode row (y 2.99);
  - moves R90 (the pull-down) from (52.0, 5.5) next to R89 / R88, so BTN_USER's three local pads are one cluster
    and the FPGA line has one target.
The FPGA lines themselves (LED0, LED1, BTN_USER, and BTN_SW to SW2) are routed after this, by route_stage6.py.
"""
import sys

import pcbnew

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lanekit import Kit, T  # noqa: E402

if sys.argv[1] == '--gnd0':
    # LED0 (after uart_remove6.py freed the A13-B14 fingers, D-6L-14): L1 -> L6 at (44.75, 18.35), L6 -> L1 at (59.7, 6.4)
    K = Kit(sys.argv[2])
    K.rebuild()
    for x, y in ((43.7, 18.05), (58.75, 6.45)):           # 1.09 / 0.95 mm from them (nearer spots web onto C59.2)
        K.via('GND', x, y, field=False)
    K.save(sys.argv[2])
    sys.exit()
if sys.argv[1] == '--gnd':
    K = Kit(sys.argv[2])
    K.rebuild()
    # (54.6, 10.6): 0.90 mm from LED1's L6->L3 via (54.65, 11.5); (56.7, 10.8): 0.95 mm from BTN_USER's (56.65, 11.75)
    # and 1.5 mm from its other end (55.45, 11.75), a 1.2 mm L6 hop. LED1's (55.0, 13.4) has GND 1.08 mm away already.
    for x, y in ((54.6, 10.6), (56.7, 10.8)):
        K.via('GND', x, y, field=False)
    K.save(sys.argv[2])
    sys.exit()
src, dst = sys.argv[1], sys.argv[2]
K = Kit(src)
b = K.b

# ---- 1. pad nets (= schematic netlist, D-6L-13)
RENET = {('D7', '1'): 'LED1_A', ('D8', '1'): 'LED0_A', ('D9', '1'): 'LED1_A', ('D10', '1'): 'LED2_A',
         ('D10', '2'): 'LED1_A', ('R88', '1'): 'BTN_USER', ('R89', '1'): 'BTN_SW', ('R89', '2'): 'BTN_USER',
         ('SW2', '2'): 'BTN_SW', ('U5', 'A11'): 'unconnected-(U5D-PT53A-PadA11)',
         ('U5', 'B11'): 'unconnected-(U5D-PT49A-PadB11)'}


def net(name):
    ni = b.FindNet(name)
    if ni is None:
        ni = pcbnew.NETINFO_ITEM(b, name)
        b.Add(ni)
    return ni


# ---- 2. copper of the old wiring (all of it listed, so a surprise fails the assert)
K.remove('LED2', segs=[((42.0, 22.0), (42.0, 18.35)), ((42.0, 18.35), (42.0, 17.85))])
K.remove('LED3', segs=[((42.0, 22.8), (42.4, 22.4)), ((42.4, 22.4), (42.4, 18.35)), ((42.4, 18.35), (42.4, 17.85))])
K.remove('LED1_A', segs=[((60.75, 3.9), (61.3, 4.45)), ((60.75, 2.25), (60.75, 3.9)), ((61.2, 1.8), (60.75, 2.25))])
K.remove('LED2_A', segs=[((64.6, 2.15), (64.2, 1.75)), ((67.15, 2.15), (64.6, 2.15))])
K.remove('LED3_A', segs=[((68.15, 2.4), (68.15, 1.75)), ((67.9, 1.5), (66.35, 1.5)), ((69.0, 3.25), (68.15, 2.4)),
                         ((68.15, 1.75), (67.9, 1.5))])
K.remove('GND', segs=[((x, 2.99), (x, 3.84)) for x in (59.4, 61.6, 63.8, 66.0)] + [((51.99, 5.03), (51.99, 4.33))],
         vias=[(x, 3.84) for x in (59.4, 61.6, 63.8, 66.0)] + [(51.99, 4.33)])

for f in b.GetFootprints():
    for p in f.Pads():
        k = (f.GetReference(), p.GetNumber())
        if k in RENET:
            p.SetNet(net(RENET[k]))

# ---- 3. parts
K.place('D8', 61.6, 2.2, 270)
K.place('D10', 66.0, 2.2, 270)
K.place('R90', 70.6, 4.04, 270)
K.rebuild()
for r, n in (('D8', '1'), ('D8', '2'), ('D10', '1'), ('D10', '2'), ('R90', '1'), ('R90', '2')):
    print(r, n, [round(v, 2) for v in K.pad(r, n)])

# ---- 4. local wiring (L1, 0.2 mm)
K.run('L1', 'LED0_A', [K.pad('D7', '2'), K.pad('D8', '1')])                      # anode row, x 59.4 -> 61.6
K.run('L1', 'LED2_A', [K.pad('D9', '2'), K.pad('D10', '1'), (66.7, 1.41), K.pad('R88', '2')])
K.run('L1', 'LED1_A', [K.pad('D7', '1'), K.pad('D8', '2'), K.pad('D9', '1'), K.pad('D10', '2')])   # cathode row
K.run('L1', 'LED1_A', [K.pad('D8', '2'), K.pad('R87', '2')])
K.run('L1', 'BTN_USER', [K.pad('R88', '1'), (67.9, 3.53), K.pad('R89', '2'), K.pad('R90', '1')])
gx, gy = K.pad('R90', '2')
K.via('GND', gx, gy + 0.85, field=False)
K.run('L1', 'GND', [(gx, gy), (gx, gy + 0.85)], w=0.3)
K.save(dst)

