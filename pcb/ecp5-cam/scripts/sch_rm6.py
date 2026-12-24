"""Remove resistors from the schematic with their pin stubs (2026-12-24, your decision: J2-only JTAG for rev A).
R35 (TDI 4.7k pull-up: the ECP5's internal pull-up holds TDI), R91 (0R DNP TCK_GATE bypass), R40 / R41 / R42 / R99
(FTDI channel-A -> JTAG series resistors; the FTDI side is unroutable on this layout, USB JTAG moves to rev B).
For each vertical Device:R the pins sit at y -/+ 3.81 mm; wires starting there are removed, and a label left alone at a
removed wire's far end goes too.
usage: python scripts/sch_rm6.py sheet.kicad_sch REF [REF ...]"""
import re
import sys

f, refs = sys.argv[1], sys.argv[2:]
s = open(f).read()


def tops(s):                                           # spans of the top-level blocks inside (kicad_sch ...)
    out, d, st = [], 0, None
    for j, c in enumerate(s):
        if c == '(':
            d += 1
            if d == 2:
                st = j
        elif c == ')':
            if d == 2:
                out.append((st, j + 1))
            d -= 1
    return out


def find(s, pred):
    return [(a, e) for a, e in tops(s) if pred(s[a:e])]


def cut(s, a, e):
    while a > 0 and s[a - 1] in ' \t':
        a -= 1
    if e < len(s) and s[e] == '\n':
        e += 1
    return s[:a] + s[e:]


num = lambda t: tuple(round(float(v), 2) for v in t.split())
for ref in refs:
    hit = find(s, lambda b: b.lstrip().startswith('(symbol') and '(property "Reference" "%s"' % ref in b)
    assert len(hit) == 1, (ref, len(hit))
    a, e = hit[0]
    blk = s[a:e]
    x, y, rot = map(float, re.search(r'\(at ([\d.]+) ([\d.]+) (\d+)\)', blk).groups())
    pins = [(x, y - 3.81), (x, y + 3.81)] if rot in (0, 180) else [(x - 3.81, y), (x + 3.81, y)]
    s = cut(s, a, e)
    print(ref, 'symbol at', x, y, rot, 'removed')
    for px, py in pins:
        P = (round(px, 2), round(py, 2))
        while True:
            w = find(s, lambda b: b.lstrip().startswith('(wire') and any(num(q) == P for q in re.findall(r'\(xy ([\d.]+ [\d.]+)\)', b)))
            if not w:
                break
            wa, we = w[0]
            far = [num(q) for q in re.findall(r'\(xy ([\d.]+ [\d.]+)\)', s[wa:we]) if num(q) != P][0]
            s = cut(s, wa, we)
            print('  wire', P, '->', far, 'removed')
            others = find(s, lambda b: b.lstrip().startswith('(wire') and any(num(q) == far for q in re.findall(r'\(xy ([\d.]+ [\d.]+)\)', b)))
            if not others:
                lab = find(s, lambda b: re.match(r'\s*\((global_label|label|hierarchical_label)', b) and
                           (m := re.search(r'\(at ([\d.]+ [\d.]+) \d+\)', b)) and num(m.group(1)) == far)
                for la, le in lab[:1]:
                    print('  label', re.search(r'"[^"]+"', s[la:le]).group(0), 'removed')
                    s = cut(s, la, le)
        lab = find(s, lambda b: re.match(r'\s*\((global_label|label|hierarchical_label)', b) and
                   (m := re.search(r'\(at ([\d.]+ [\d.]+) \d+\)', b)) and num(m.group(1)) == P)
        for la, le in lab[:1]:                         # label sitting right on the pin
            print('  label', re.search(r'"[^"]+"', s[la:le]).group(0), 'on pin removed')
            s = cut(s, la, le)
open(f, 'w').write(s)
