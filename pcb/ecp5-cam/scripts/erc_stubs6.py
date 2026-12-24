"""Remove the empty cap slot in fpga_cfg.kicad_sch (ERC: 2x unconnected_wire_endpoint since 840d569):
global labels +3V3 at (400.05, 393.7) and GND at (400.05, 406.4) and their 2.54 mm wire stubs, with no part between them.
usage (from pcb/ecp5-cam): python3 scripts/erc_stubs6.py"""
import re
P = 'fpga_cfg.kicad_sch'
s = open(P).read()

def blocks(s):
    """top-level items inside the root (kicad_sch ...): (start, end) of each '\\n\\t(' block"""
    i = 0
    while True:
        st = s.find('\n\t(', i)
        if st < 0:
            return
        d, j = 0, st + 2
        while True:
            c = s[j]
            if c == '(':
                d += 1
            elif c == ')':
                d -= 1
                if d == 0:
                    break
            elif c == '"':
                j = s.index('"', j + 1)
                while s[j - 1] == '\\':
                    j = s.index('"', j + 1)
            j += 1
        yield st, j + 1
        i = j + 1

want = [
    (r'^\(global_label "\+3V3"', r'\(at 400\.05 393\.7 90\)'),
    (r'^\(global_label "GND"', r'\(at 400\.05 406\.4 270\)'),
    (r'^\(wire', r'\(xy 400\.05 396\.24\) \(xy 400\.05 393\.7\)'),
    (r'^\(wire', r'\(xy 400\.05 403\.86\) \(xy 400\.05 406\.4\)'),
]
cut = []
for st, en in blocks(s):
    b = s[st + 2:en]
    flat = re.sub(r'\s+', ' ', b)
    for k, (head, body) in enumerate(want):
        if re.match(head, b) and re.search(body, flat):
            cut.append((st, en, k))
assert sorted(k for *_, k in cut) == [0, 1, 2, 3], cut
for st, en, k in sorted(cut, reverse=True):
    s = s[:st] + s[en:]
open(P, 'w').write(s)
print('removed', len(cut))
