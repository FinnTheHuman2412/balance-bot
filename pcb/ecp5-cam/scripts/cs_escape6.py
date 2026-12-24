"""LINK_CS_N escape (B-LINK-2): ball M15 -> L1 -> 0.45 / 0.2 field via (45.6, 31.2), the centre of balls M15 / M16 /
N15 / N16 and the only legal via spot round M15 once PROGRAMN runs on L6 along y 30.8. The router can't find that
spot by itself (0.0 mm in every setting), so it is drawn here and route_stage6.py continues from the via.

usage: pvenv/bin/python scripts/cs_escape6.py src.kicad_pcb dst.kicad_pcb
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanekit import Kit  # noqa: E402

K = Kit(sys.argv[1])
K.rebuild()
K.run('L1', 'LINK_CS_N', [K.pad('U5', 'M15'), (45.6, 31.2)])
K.via('LINK_CS_N', 45.6, 31.2, field=True)
K.save(sys.argv[2])
