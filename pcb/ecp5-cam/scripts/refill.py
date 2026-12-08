"""Refill every zone with the project's own rules (.kicad_pro + .kicad_dru next to the board), then save.

kicad-cli 9 has no --refill-zones for DRC. A plain ZONE_FILLER in a script fills with net-class clearances
only, because the board's DRC engine has not read the .kicad_dru yet; then the in-field 0.10 mm rule is
missing and the plane webs between BGA vias never fill. WriteDRCReport() initialises that engine with the
custom rules (a side effect we rely on), so it runs once first.
usage: /usr/bin/python3 scripts/refill.py board.kicad_pcb"""
import os
import sys
import tempfile

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
rep = os.path.join(tempfile.gettempdir(), 'refill_drc.rpt')
pcbnew.WriteDRCReport(b, rep, pcbnew.EDA_UNITS_MM, False)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1])
