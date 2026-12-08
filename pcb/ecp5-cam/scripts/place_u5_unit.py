#!/usr/bin/env python3
"""Wire one placed bank unit of U5 (LFE5U-25F-6BG256C): a stub + global label on each
assigned ball, a no-connect flag on every other ball of that unit.

Pin positions are computed from the same rules as gen_ecp5_symbol.py, so the symbol and
this script must stay in step. Written because the KiCad MCP connect tools resolve pins of a
multi-unit symbol against unit 1 (see fix_u5_unit2.py for the Block 2 repair).

Usage:
  place_u5_unit.py <sheet.kicad_sch> <ecp5u25.csv> <unit 3..8> [--only] BALL=NET [BALL=NET ...]
Without --only: run once on a freshly placed unit (adds NC flags to every unassigned ball).
With --only: later change to an already-wired unit; for each listed ball, remove its NC flag
and add the stub + label, leaving every other ball untouched.
With --unassign BALL [BALL ...]: remove the stub + label from each listed ball and put an NC flag back.
"""
import importlib.util, os, re, sys, uuid

sch, csvp, unit_no = sys.argv[1], sys.argv[2], int(sys.argv[3])
only = '--only' in sys.argv[4:]
unassign = '--unassign' in sys.argv[4:]
args = [a for a in sys.argv[4:] if a not in ('--only', '--unassign')]
nets = {} if unassign else dict(a.split('=', 1) for a in args)
drop = set(args) if unassign else set()
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('gen', os.path.join(here, 'gen_ecp5_symbol.py'))
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)

BANKS = {3: '0', 4: '1', 5: '2', 6: '3', 7: '6', 8: '7'}
bank = BANKS[unit_no]
io = [p for p in g.load(csvp) if re.match(r'P[LRTB]\d', p['func'])]
bp = sorted([p for p in io if p['bank'] == bank],
            key=lambda p: (int(re.search(r'\d+', p['func']).group()), p['func']))
half = (len(bp) + 1) // 2
left, right = bp[:half], bp[half:]
unknown = (set(nets) | drop) - {p['ball'] for p in bp}
assert not unknown, f'balls not in bank {bank}: {sorted(unknown)}'

s = open(sch).read()
m = re.search(r'\(lib_id "ecp5-cam:LFE5U-25F-6BG256C"\)\s*\(at ([\d.]+) ([\d.]+) 0\)\s*\(unit %d\)' % unit_no, s)
assert m, f'U5 unit {unit_no} not found in {sch}'
X0, Y0 = float(m.group(1)), float(m.group(2))

n = max(len(left), len(right))
top = round(((n + 1) * 2.54 / 2) / 2.54) * 2.54
HW = 40.64 / 2 + 2.54          # pin tip offset from the symbol origin
r2 = lambda v: round(v, 2)
num = lambda v: re.escape(f'{v:g}') + (r'(?:\.0+)?' if float(v).is_integer() else '')   # file may hold 127 or 127.0
U = lambda: str(uuid.uuid4())
add = ''
for side, lst in (('L', left), ('R', right)):
    for i, p in enumerate(lst):
        y = r2(Y0 - (top - 2.54 * (i + 1)))
        px = r2(X0 - HW) if side == 'L' else r2(X0 + HW)
        net = nets.get(p['ball'])
        if p['ball'] in drop:
            ex = r2(px - 5.08) if side == 'L' else r2(px + 5.08)
            wpat = re.compile(r'\t\(wire\n\t\t\(pts\n\t\t\t\(xy %s %s\) \(xy %s %s\)\n\t\t\).*?\n\t\)\n' % tuple(num(v) for v in (px, y, ex, y)), re.S)
            lpat = re.compile(r'\t\(global_label "[^"]+"\n\t\t\(shape \w+\)\n\t\t\(at %s %s \d+\).*?\n\t\)\n' % (num(ex), num(y)), re.S)
            s, kw = wpat.subn('', s); s, kl = lpat.subn('', s)
            assert kw == 1 and kl == 1, f'ball {p["ball"]}: found {kw} stub(s), {kl} label(s)'
            add += f'\t(no_connect\n\t\t(at {px} {y})\n\t\t(uuid "{U()}")\n\t)\n'
            continue
        if net:
            if only:
                pat = re.compile(r'\t\(no_connect\n\t\t\(at %s %s\)\n\t\t\(uuid "[^"]+"\)\n\t\)\n' % (num(px), num(y)))
                s, k = pat.subn('', s)
                assert k == 1, f'no NC flag found at ball {p["ball"]} ({px}, {y})'
            ex = r2(px - 5.08) if side == 'L' else r2(px + 5.08)
            ang, just = (180, 'right') if side == 'L' else (0, 'left')
            add += (f'\t(wire\n\t\t(pts\n\t\t\t(xy {px} {y}) (xy {ex} {y})\n\t\t)\n'
                    f'\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
            add += (f'\t(global_label "{net}"\n\t\t(shape bidirectional)\n\t\t(at {ex} {y} {ang})\n'
                    f'\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n'
                    f'\t\t(uuid "{U()}")\n\t)\n')
        elif only or unassign:
            continue
        else:
            add += f'\t(no_connect\n\t\t(at {px} {y})\n\t\t(uuid "{U()}")\n\t)\n'
k = s.rfind('(sheet_instances')
k = s.rfind('\n', 0, k) + 1
s = s[:k] + add + s[k:]
open(sch, 'w').write(s)
print(f'U5 unit {unit_no} (bank {bank}): ' + (f'{len(drop)} balls unassigned' if unassign else f'{len(nets)} nets' + ('' if only else f', {len(bp) - len(nets)} NC')))
