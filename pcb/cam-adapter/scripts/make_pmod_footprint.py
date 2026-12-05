#!/usr/bin/env python3
"""Derive a Pmod-numbered right-angle 2x6 peripheral header from KiCad's PinHeader_2x06_P2.54mm_Horizontal.
Geometry is unchanged (origin = stock pad 1); only pad numbers, pad-1 shape and silk change, so that
pad n == Pmod pin n (Pmod spec Fig. 2: pin 1 = row farther from the edge, LEFT end seen from the component side)."""
import re, os
SRC = "/usr/share/kicad/footprints/Connector_PinHeader_2.54mm.pretty/PinHeader_2x06_P2.54mm_Horizontal.kicad_mod"
STOCK2PMOD = {11: 1, 9: 2, 7: 3, 5: 4, 3: 5, 1: 6, 12: 7, 10: 8, 8: 9, 6: 10, 4: 11, 2: 12}
s = open(SRC).read()
def blocks(tok):
    out, i = [], 0
    while True:
        m = re.compile(r"\(" + tok + r"\s").search(s, i)
        if not m: return out
        i = m.start()
        d = 0
        for j in range(i, len(s)):
            if s[j] == "(": d += 1
            elif s[j] == ")":
                d -= 1
                if d == 0: break
        out.append((i, j + 1)); i = j + 1
# drop every silkscreen graphic (stock pin-1 mark sits on stock pad 1 = Pmod pin 6, and the pin outlines hang off the board)
kill = []
for tok in ("fp_line", "fp_poly", "fp_rect", "fp_arc", "fp_circle"):
    for a, b in blocks(tok):
        if '(layer "F.SilkS")' in s[a:b]: kill.append((a, b))
for a, b in sorted(kill, reverse=True):
    a2 = s.rfind("\n", 0, a); s = s[:a2] + s[b:]
def fix_pad(m):
    old = int(m.group(1)); new = STOCK2PMOD[old]
    shape = "rect" if new == 1 else "circle"
    return f'(pad "{new}" thru_hole {shape}'
s = re.sub(r'\(pad "(\d+)" thru_hole (?:rect|circle|oval)', fix_pad, s)
s = s.replace('(footprint "PinHeader_2x06_P2.54mm_Horizontal"', '(footprint "Pmod_2x06_P2.54mm_Horizontal_Peripheral"', 1)
s = s.replace('(descr "Through hole angled pin header, 2x06, 2.54mm pitch, 6mm pin length, double rows")',
              '(descr "Pmod 2x6 peripheral, right-angle male, pads numbered in Pmod order (pin 1 square = upper row, left end from component side). Derived from PinHeader_2x06_P2.54mm_Horizontal.")', 1)
# new pin-1 marker: triangle pointing at Pmod pin 1 (stock pad 11 position 0,12.7), on the board side of the upper row
marker = '''	(fp_poly
		(pts (xy -2.3 12.15) (xy -2.3 13.25) (xy -1.35 12.7))
		(stroke (width 0.12) (type solid))
		(fill yes)
		(layer "F.SilkS")
		(uuid "6f0b5d6e-6d1a-4c55-9a0e-1b2f6c7d8e91")
	)
'''
s = s.replace("\t(pad ", marker + "\t(pad ", 1)
os.makedirs("cam-adapter.pretty", exist_ok=True)
open("cam-adapter.pretty/Pmod_2x06_P2.54mm_Horizontal_Peripheral.kicad_mod", "w").write(s)
print("silk items left:", len(re.findall(r'\(layer "F.SilkS"\)', s)) - 2, "| pads:", sorted(int(x) for x in re.findall(r'\(pad "(\d+)"', s)), "| rect pads:", re.findall(r'\(pad "(\d+)" thru_hole rect', s))
