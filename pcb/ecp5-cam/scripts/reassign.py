#!/usr/bin/env python3
"""FPGA-side ball reassignment within a bank (pcb/CLAUDE.md "SDRAM pin swaps": FPGA-side balls may be reassigned within
the same bank and I/O standard; the other end of every net never changes). requirements.md §7, 6-layer step 5.

A mapping `OLD=NEW,...` means: the ball that carries net OLD now carries net NEW. It must be a permutation (every NEW
is some OLD), so the set of nets on the bank doesn't change, only which ball each one uses. It is applied at once:
  - schematic: the global label at each U5 pin of the given unit (directly on the pin end or one wire away) is renamed.
    Only labels on U5's pins change: the labels at the far ends (U7, J5, J6...) keep their names, so those ends are
    untouched;
  - board: U5's pads and their fan-out copper (the finger and its dog-bone via) take the new nets. Refuses if any of
    those nets has copper outside the BGA fan-out zone, so routed copper can't be re-netted by accident.
Then run gen_lpf.py (LPF from the schematic) and check ERC + DRC schematic parity.

usage: <pvenv python> scripts/reassign.py SHEET.kicad_sch UNIT board.kicad_pcb MAPFILE
"""
import re
import sys

import pcbnew

sheet, unit, board, mapfile = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
lines = [l.split('#')[0].strip() for l in open(mapfile)]           # '#' starts a comment
M = dict(kv.split('=') for kv in ','.join(lines).split(',') if kv.strip())
assert sorted(M) == sorted(M.values()), 'mapping is not a permutation'
M = {k: v for k, v in M.items() if k != v}

# ---------------------------------------------------------------- schematic
s = open(sheet).read()


def blocks(s, head):
    out, i = [], 0
    while True:
        i = s.find(head, i)
        if i < 0:
            return out
        d, seen = 0, False
        for k in range(i, len(s)):
            if s[k] == '(':
                d += 1; seen = True
            elif s[k] == ')':
                d -= 1
            if seen and d == 0:
                out.append((i, s[i:k + 1])); i = k + 1; break


lib = s[s.find('(lib_symbols'):]
m = re.search(r'\(symbol "LFE5U-25F-6BG256C_%d_1"' % unit, lib)
st, d = m.start(), 0
for k in range(st, len(lib)):
    d += {'(': 1, ')': -1}.get(lib[k], 0)
    if d == 0:
        body = lib[st:k + 1]; break
pins = [(float(x), float(y), n) for x, y, a, n in
        re.findall(r'\(pin \w+ \w+\s+\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\).*?\(number "([^"]+)"', body, re.S)]
labels = [(m.group(1), float(m.group(2)), float(m.group(3)), m.start(1)) for m in
          re.finditer(r'\(global_label "([^"]+)"\s+\(shape \w+\)\s+\(at ([-\d.]+) ([-\d.]+)', s)]
wires = [tuple(map(float, m.groups())) for m in
         re.finditer(r'\(wire\s+\(pts\s+\(xy ([-\d.]+) ([-\d.]+)\) \(xy ([-\d.]+) ([-\d.]+)\)', s)]
edits = []
for _, b in blocks(s, '\n\t(symbol\n'):
    r = re.search(r'\(property "Reference" "([^"]+)"', b)
    if not r or r.group(1) != 'U5' or int(re.search(r'\(unit (\d+)\)', b).group(1)) != unit:
        continue
    X, Y, A = map(float, re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)', b).groups())
    assert A == 0 and '(mirror' not in b
    for px, py, num in pins:
        x, y = X + px, Y - py
        cand = [(x, y)] + [(w[2], w[3]) for w in wires if abs(w[0] - x) < .01 and abs(w[1] - y) < .01] + \
               [(w[0], w[1]) for w in wires if abs(w[2] - x) < .01 and abs(w[3] - y) < .01]
        for name, lx, ly, off in labels:
            if name in M and any(abs(lx - cx) < .01 and abs(ly - cy) < .01 for cx, cy in cand):
                edits.append((off, name, M[name], num))
assert len({e[1] for e in edits}) == len(M), f'labels found for {len(edits)} of {len(M)} nets: ' \
    f'{sorted(set(M) - {e[1] for e in edits})}'
for off, old, new, num in sorted(edits, reverse=True):
    assert s[off:off + len(old)] == old
    s = s[:off] + new + s[off + len(old):]
open(sheet, 'w').write(s)
for off, old, new, num in sorted(edits, key=lambda e: e[3]):
    print(f'  U5.{num}: {old} -> {new}')

# ---------------------------------------------------------------- board
b = pcbnew.LoadBoard(board)
T = lambda v: pcbnew.ToMM(v) - 100
ZONE = (27.5, 16.5, 52.5, 40.5)      # field + fan-out band
items = []
for t in b.GetTracks():
    if t.GetNetname() in M:
        pts = [t.GetPosition()] if t.Type() == pcbnew.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
        for p in pts:
            if not (ZONE[0] <= T(p.x) <= ZONE[2] and ZONE[1] <= T(p.y) <= ZONE[3]):
                sys.exit(f'{t.GetNetname()} has copper at ({T(p.x):.2f}, {T(p.y):.2f}) outside the fan-out: route it after reassigning')
        items.append(t)
u5 = b.FindFootprintByReference('U5')
items += [p for p in u5.Pads() if p.GetNetname() in M]
nets = {n: b.FindNet(n) for n in M.values()}
new = [(it, M[it.GetNetname()]) for it in items]
for it, n in new:
    it.SetNet(nets[n])
b.Save(board)
print(f'board: re-netted {len(new)} items ({sum(1 for it, _ in new if isinstance(it, pcbnew.PAD))} U5 pads)')
