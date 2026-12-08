#!/usr/bin/env python3
"""Generate the LFE5U-25F-6BG256C multi-unit symbol from Lattice's ECP5U-25 pinout CSV.

Source: Lattice "ECP5U-25 Pinout" CSV (latticesemi.com view_document?document_id=50485, Rev 2.0, 2021-09-17).
Usage:  gen_ecp5_symbol.py <ecp5u25.csv> <library.kicad_sym>
The symbol is (re)written into the given library; other symbols in it are kept.

Units: 1 = power (VCC, VCCAUX, VCCIOx, GND), 2 = config/JTAG + bank 8 I/O,
       3..8 = I/O banks 0, 1, 2, 3, 6, 7.  Every ball is a visible pin (no hidden/stacked
       power pins), so each supply ball can be given its own decoupling cap on the sheet.
"""
import csv, re, sys, collections

NAME = "LFE5U-25F-6BG256C"
FP = "ecp5-cam:Lattice_caBGA-256_14x14mm_P0.8mm_NSMD0.36"
PITCH = 2.54

def load(path):
    rows = list(csv.reader(open(path, newline='')))
    h = next(i for i, r in enumerate(rows) if r and r[0].strip() == 'PAD')
    hdr = [x.strip() for x in rows[h]]
    ix = hdr.index('CABGA256')
    out = []
    for r in rows[h + 1:]:
        if len(r) < len(hdr): continue
        ball = r[ix].strip()
        if ball in ('', '-'): continue
        out.append(dict(func=r[1].strip(), bank=r[2].strip(), dual=r[3].strip(), ball=ball))
    balls = [p['ball'] for p in out]
    assert len(balls) == 256 and len(set(balls)) == 256, (len(balls), len(set(balls)))
    return out

def ballkey(b):
    m = re.match(r'([A-Z]+)(\d+)', b); return (m.group(1), int(m.group(2)))

def pin(name, num, ptype, x, y, ang):
    return f'''			(pin {ptype} line
				(at {x:.2f} {y:.2f} {ang})
				(length 2.54)
				(name "{name}"
					(effects
						(font
							(size 1.27 1.27)
						)
					)
				)
				(number "{num}"
					(effects
						(font
							(size 1.27 1.27)
						)
					)
				)
			)
'''

def unit(unit_no, left, right, width):
    """left/right: lists of (name, ball, type) top to bottom."""
    n = max(len(left), len(right))
    top = (n + 1) * PITCH / 2
    top = round(top / PITCH) * PITCH
    bot = top - (n + 1) * PITCH
    hw = width / 2
    s = f'\t\t(symbol "{NAME}_{unit_no}_1"\n'
    s += f'''			(rectangle
				(start {-hw:.2f} {top:.2f})
				(end {hw:.2f} {bot:.2f})
				(stroke
					(width 0.254)
					(type default)
				)
				(fill
					(type background)
				)
			)
'''
    for i, (nm, b, t) in enumerate(left):
        s += pin(nm, b, t, -hw - 2.54, top - PITCH * (i + 1), 0)
    for i, (nm, b, t) in enumerate(right):
        s += pin(nm, b, t, hw + 2.54, top - PITCH * (i + 1), 180)
    return s + '\t\t)\n'

def prop(k, v, y, hide=True):
    h = '\n\t\t\t\t(hide yes)' if hide else ''
    return f'''		(property "{k}" "{v}"
			(at 0 {y:.2f} 0)
			(effects
				(font
					(size 1.27 1.27)
				){h}
			)
		)
'''

def build(pins):
    by = collections.defaultdict(list)
    for p in pins: by[p['func']].append(p['ball'])
    io = [p for p in pins if re.match(r'P[LRTB]\d', p['func'])]
    units = []
    # unit 1: power
    left = []
    for f in ['VCC', 'VCCAUX'] + [f'VCCIO{i}' for i in range(9)]:
        for b in sorted(by.get(f, []), key=ballkey):
            left.append((f, b, 'power_in'))
    right = [('GND', b, 'power_in') for b in sorted(by['GND'], key=ballkey)]
    units.append(unit(1, left, right, 15.24))
    # unit 2: config + bank 8
    ded = ['PROGRAMN', 'INITN', 'DONE', 'CCLK', 'CFG_0', 'CFG_1', 'CFG_2', 'TCK', 'TMS', 'TDI', 'TDO']
    types = dict(PROGRAMN='input', INITN='bidirectional', DONE='bidirectional', CCLK='bidirectional',
                 CFG_0='input', CFG_1='input', CFG_2='input', TCK='input', TMS='input', TDI='input', TDO='output')
    left = [(f, by[f][0], types[f]) for f in ded]
    b8 = sorted([p for p in io if p['bank'] == '8'], key=lambda p: p['func'])
    right = [(p['func'] + ('/' + p['dual'] if p['dual'] not in ('', '-') else ''), p['ball'], 'bidirectional') for p in b8]
    units.append(unit(2, left, right, 45.72))
    # units 3..8: banks
    for u, bank in enumerate(['0', '1', '2', '3', '6', '7'], start=3):
        bp = sorted([p for p in io if p['bank'] == bank],
                    key=lambda p: (int(re.search(r'\d+', p['func']).group()), p['func']))
        pl = [(p['func'] + ('/' + p['dual'] if p['dual'] not in ('', '-') else ''), p['ball'], 'bidirectional') for p in bp]
        half = (len(pl) + 1) // 2
        units.append(unit(u, pl[:half], pl[half:], 40.64))
    head = f'''	(symbol "{NAME}"
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
'''
    head += prop('Reference', 'U', 2.54 + 60, hide=False)
    head += prop('Value', NAME, 60, hide=False)
    head += prop('Footprint', FP, 0)
    head += prop('Datasheet', 'https://www.latticesemi.com/view_document?document_id=50461', 0)
    head += prop('Description', 'Lattice ECP5 25k LUT FPGA, caBGA-256 0.8 mm, 197 I/O. Generated from ECP5U-25 pinout CSV (doc 50485 rev 2.0) by scripts/gen_ecp5_symbol.py. Unit 1 power, 2 config+bank8, 3-8 banks 0,1,2,3,6,7', 0)
    head += prop('ki_keywords', 'FPGA Lattice ECP5', 0)
    return head + ''.join(units) + '\t)\n', len(io)

def main():
    pins = load(sys.argv[1])
    sym, nio = build(pins)
    lib = sys.argv[2]
    s = open(lib).read()
    m = re.search(r'\n\t\(symbol "' + re.escape(NAME) + r'"\n', s)
    if m:  # remove old copy
        k = m.start() + 1; d = 0
        for j in range(k, len(s)):
            d += s[j] == '('; d -= s[j] == ')'
            if d == 0: break
        s = s[:m.start()] + s[j + 1:]
    k = s.rstrip().rfind(')')
    s = s[:k] + sym + ')\n'
    open(lib, 'w').write(s)
    print(f'{NAME}: 256 balls, {nio} I/O, written to {lib}')

if __name__ == '__main__':
    main()
