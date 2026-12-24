"""Drop TP8 (INITN test point, NE corner), your decision 2026-12-24: probe INITN at R23 pad 2 instead.
Its 40 mm L1 / L3 / L6 leg sealed the JTAG finger cell; jtag6.py lifts that copper.
usage: python scripts/tp8_drop6.py src.kicad_pcb dst.kicad_pcb"""
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
b.Remove(b.FindFootprintByReference('TP8'))
b.Save(sys.argv[2])
