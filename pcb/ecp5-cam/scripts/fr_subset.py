"""Freerouting on a subset of nets: export the board's DSN, strip every other net down to one pin, run Freerouting,
import the session back.

usage: [XMX=5g] pvenv/bin/python scripts/fr_subset.py board.kicad_pcb WORKDIR REGEX [passes] [timeout_s]
  board.kicad_pcb must sit next to its own .kicad_pro / .kicad_dru with the same base name (kicad-cli and pcbnew read
  the rules only from those), so copy board + .kicad_pro + .kicad_dru into WORKDIR under the project's name first.
  REGEX: Python regex on net names to route (e.g. '^SDRAM_(?!CLK)').

Why one pin: Freerouting has no "route only these nets" option. A net with one pin has nothing to connect, but its pads
and its existing copper (fan-out fingers, locked tracks, exported as fixed wiring) keep their net, so clearances stay
right. Nets matching REGEX keep all their pins.
Freerouting reads net-class widths / clearances from the .kicad_pro (-de run.dsn+run.kicad_pro), not the .kicad_dru
custom rules (BGA field, clock spacing...), so DRC after import is the check. L2 / L3 are typed 'power' in the DSN,
and Freerouting doesn't route signals on power layers.
The imported tracks are left unlocked: the stage script that called this decides what to keep and locks it.
"""
import os
import re
import shutil
import subprocess
import sys

import pcbnew

pcb, wd, rx = sys.argv[1], sys.argv[2], re.compile(sys.argv[3])
passes = sys.argv[4] if len(sys.argv) > 4 else '40'
tmo = int(sys.argv[5]) if len(sys.argv) > 5 else 900
JAVA = '/usr/lib/jvm/java-25-openjdk-amd64/bin/java'
JAR = os.path.expanduser('~/.kicad-mcp/freerouting.jar')
os.makedirs(wd, exist_ok=True)
b = pcbnew.LoadBoard(pcb)
dsn = os.path.join(wd, 'run.dsn')
assert pcbnew.ExportSpecctraDSN(b, dsn)
s = open(dsn).read()
i0 = s.index('(network')
out, k, kept, cut = [], i0, 0, 0
pat = re.compile(r'\(net ("[^"]*"|\S+)\s*\(pins([^)]*)\)', re.S)
pos = i0
res = [s[:i0]]
for m in pat.finditer(s, i0):
    name = m.group(1).strip('"')
    pins = m.group(2).split()
    res.append(s[pos:m.start()])
    if rx.search(name) or len(pins) <= 1:
        res.append(m.group(0)); kept += rx.search(name) is not None
    else:
        res.append(f'(net {m.group(1)}\n      (pins {pins[0]})'); cut += 1
    pos = m.end()
res.append(s[pos:])
open(dsn, 'w').write(''.join(res))
print(f'nets to route: {kept}, other nets cut to one pin: {cut}')
pro = os.path.splitext(pcb)[0] + '.kicad_pro'
shutil.copy(pro, os.path.join(wd, 'run.kicad_pro'))
ses = os.path.join(wd, 'run.ses')
if os.path.exists(ses):
    os.remove(ses)
heap = [f"-Xmx{os.environ['XMX']}"] if os.environ.get('XMX') else []   # env XMX=5g: the default heap (1/4 of RAM) ran out on the 6-layer board
cmd = [JAVA] + heap + ['-jar', JAR, '-de', 'run.dsn+run.kicad_pro', '-do', 'run.ses', '-mp', passes, '-mt', '1', '--gui.enabled=false']
try:
    r = subprocess.run(cmd, cwd=wd, capture_output=True, text=True, timeout=tmo)
    log = r.stdout + r.stderr
except subprocess.TimeoutExpired as e:
    log = (e.stdout or b'').decode() if isinstance(e.stdout, bytes) else (e.stdout or '')
open(os.path.join(wd, 'fr.log'), 'w').write(log)
for line in log.splitlines():
    if any(k in line for k in ('completed', 'unrouted', 'ERROR', 'Exception')):
        print('  fr:', line[-140:])
if not os.path.exists(ses):
    raise SystemExit('no session written')
print('import', pcbnew.ImportSpecctraSES(b, ses))
b.Save(pcb)
