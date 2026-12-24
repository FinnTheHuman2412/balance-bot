"""U9 (USBLC6-2SC6) pin 5 VBUS clamp: direct 0.5 mm link to VBUS_F at F1 (your correction to B-LINK-2).

usage: pvenv/bin/python scripts/vbus_clamp6.py src.kicad_pcb dst.kicad_pcb

USBLC6 pin 5 is the VBUS clamp rail of the TVS array: during an ESD strike on D+/D-/VBUS it carries the clamp current
(amps for nanoseconds). It hung off a 0.25 mm L1 stub and a 0.25 mm L6 stub that ended at the edge of the L6 VBUS_F
pour, so its path depended on that pour staying in one piece. Now:
  - L1: pin 5 -> the 0.45 / 0.2 via under U9's body, 0.5 mm, leaving on the pad's centre line (y 48.25) so it
    clears pin 4 (USB_DN);
  - L6: 0.5 mm, via (57.28, 48.57) -> (58.35, 48.57) -> diagonal (61.45, 45.47) -> F1 pad 2's via (62.5, 45.0), the
    connector side of the fuse output. The diagonal (x + y = 106.92) keeps 0.7 mm from CC1's via and 0.83 mm from the
    +3V3 via (59.63, 46.14). 6.6 mm in all.
Why not L1 all the way: the USB pair wraps round pin 5 on L1 (D+ leaves pin 6 and turns down x 59.75, D- leaves pin 4
and turns down x 59.25), and the pair must not be broken.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanekit import Kit  # noqa: E402

K = Kit(sys.argv[1])
K.remove('VBUS_F', segs=[((57.74, 48.4), (57.28, 48.57)), ((57.28, 48.57), (58.75, 48.57)),
                         ((58.75, 48.57), (59.65, 47.67)), ((59.65, 47.67), (60.0, 47.0))])
K.rebuild()
K.run('L1', 'VBUS_F', [(57.9, 48.25), (57.28, 48.57)], w=0.5)
K.run('L6', 'VBUS_F', [(57.28, 48.57), (58.35, 48.57), (61.45, 45.47), (62.5, 45.0)], w=0.5)
K.save(sys.argv[2])
