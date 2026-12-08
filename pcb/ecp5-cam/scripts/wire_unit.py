#!/usr/bin/env python3
"""Add a stub + global label (or a no-connect with NET=NC) to pins of ONE unit of a placed
multi-unit symbol, computing pin positions from the symbol copy embedded in the sheet.

Why: the KiCad MCP connect tools resolve a multi-unit reference against its first unit, so
pins of units B, C... get labels at unit A's coordinates (shorting nets). See memory note.

A pin that gets a net loses its no-connect flag.
Usage: wire_unit.py <sheet.kicad_sch> <REF> <unit> PIN=NET [PIN=NET ...]
Only unrotated, unmirrored instances are supported (asserted).
"""
import re, sys, uuid

sch, ref, unit = sys.argv[1], sys.argv[2], int(sys.argv[3])
nets = dict(a.split('=', 1) for a in sys.argv[4:])
s = open(sch).read()


def block_at(s, k):
    d = 0
    for j in range(k, len(s)):
        if s[j] == '(':
            d += 1
        elif s[j] == ')':
            d -= 1
            if d == 0:
                return s[k:j + 1]
    raise ValueError('unbalanced')


# the placed instance: a top-level (symbol (lib_id ...) ... (unit N) ... (reference "REF") (unit N))
inst = None
for m in re.finditer(r'\n[ \t]*(\(symbol\s*\(lib_id "([^"]+)"\))', s):
    b = block_at(s, m.start(1))
    if re.search(r'\(reference "%s"\)\s*\(unit %d\)' % (re.escape(ref), unit), b):
        inst = (m.group(2), b)
        break
assert inst, f'{ref} unit {unit} not placed in {sch}'
lib_id, b = inst
X, Y, rot = map(float, re.search(r'\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)', b).groups())
assert rot == 0 and '(mirror' not in b.split('(property')[0], 'rotated/mirrored instance not supported'

k = s.index('(lib_symbols')
lib = block_at(s, k)
k2 = lib.index(f'(symbol "{lib_id}"')
sym = block_at(lib, k2)
name = lib_id.split(':', 1)[1]
pins = {}
for m in re.finditer(r'\(symbol "%s_(\d+)_\d+"' % re.escape(name), sym):
    u = int(m.group(1))
    if u not in (0, unit):
        continue
    sub = block_at(sym, m.start())
    for pm in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\).*?\(number "([^"]+)"', sub, re.S):
        px, py, ang, num = float(pm.group(1)), float(pm.group(2)), int(float(pm.group(3))), pm.group(4)
        pins[num] = (round(X + px, 2), round(Y - py, 2), ang)
missing = set(nets) - set(pins)
assert not missing, f'pins not in unit {unit}: {sorted(missing)} (unit has {sorted(pins)})'

# outward direction from the pin tip (pin angle points from tip into the body)
OUT = {0: (-1, 0, 180, 'right'), 180: (1, 0, 0, 'left'), 90: (0, 1, 270, 'right'), 270: (0, -1, 90, 'left')}
U = lambda: str(uuid.uuid4())
add = ''
removed = 0
for num, net in nets.items():
    x, y, ang = pins[num]
    if net != 'NC':                      # a pin being wired loses its no-connect flag (if it had one)
        def _drop(m):                   # numeric compare: KiCad may store 104.13999999999999 for 104.14
            return '' if abs(float(m.group(1)) - x) < 0.01 and abs(float(m.group(2)) - y) < 0.01 else m.group(0)
        s, n0 = s, s.count('(no_connect')
        s = re.sub(r'\t\(no_connect\s*\(at ([-\d.]+) ([-\d.]+)\)\s*\(uuid "[^"]+"\)\s*\)\n', _drop, s)
        removed += n0 - s.count('(no_connect')
    if net == 'NC':
        add += f'\t(no_connect\n\t\t(at {x} {y})\n\t\t(uuid "{U()}")\n\t)\n'
        continue
    dx, dy, lang, just = OUT[ang]
    ex, ey = round(x + 2.54 * dx, 2), round(y + 2.54 * dy, 2)
    add += (f'\t(wire\n\t\t(pts\n\t\t\t(xy {x} {y}) (xy {ex} {ey})\n\t\t)\n'
            f'\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
    add += (f'\t(global_label "{net}"\n\t\t(shape bidirectional)\n\t\t(at {ex} {ey} {lang})\n'
            f'\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n'
            f'\t\t(uuid "{U()}")\n\t)\n')
k = s.rfind('(sheet_instances')
k = s.rfind('\n', 0, k) + 1
open(sch, 'w').write(s[:k] + add + s[k:])
print(f'{ref} unit {unit}: wired {len(nets)} pins, removed {removed} no-connect flags')
