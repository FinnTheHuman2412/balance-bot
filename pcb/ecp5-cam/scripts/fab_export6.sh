#!/bin/bash
# Rev A fab outputs for JLCPCB (run from pcb/ecp5-cam after the gates pass: DRC 0, parity 0, 0 unconnected).
# Gerbers L1-L6 + mask / paste / silk / edge, PTH / NPTH Excellon + maps, gerbers zip, JLC BOM (LCSC lines only) and CPL.
set -e
O=fab/ecp5-cam_revA; T=$(mktemp -d)
rm -rf $O/gerber; mkdir -p $O/gerber
kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts \
  --subtract-soldermask --use-drill-file-origin -o $O/gerber/ ecp5-cam.kicad_pcb
kicad-cli pcb export drill --format excellon --excellon-units mm --excellon-separate-th --generate-map --map-format gerberx2 \
  --drill-origin plot -o $O/gerber/ ecp5-cam.kicad_pcb
kicad-cli sch export bom --fields 'Reference,Value,Footprint,LCSC,${QUANTITY},${DNP}' --labels 'Ref,Value,Footprint,LCSC,Qty,DNP' \
  --group-by 'Value,Footprint,LCSC' --ref-range-delimiter '' --exclude-dnp -o $T/bom.csv ecp5-cam.kicad_sch
kicad-cli pcb export pos --format csv --units mm --side both --use-drill-file-origin -o $T/pos.csv ecp5-cam.kicad_pcb
python3 - "$T" "$O" <<'PY'
import csv, glob, os, sys, zipfile
T, O = sys.argv[1], sys.argv[2]
bom = [x for x in csv.DictReader(open(T + '/bom.csv')) if x['LCSC'].strip()]
refs = {r.strip() for x in bom for r in x['Ref'].split(',')}
with open(O + '/ecp5-cam_revA_BOM_JLC.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    for x in bom:
        w.writerow([x['Value'], x['Ref'], x['Footprint'].split(':')[-1], x['LCSC'].strip()])
pos = [p for p in csv.DictReader(open(T + '/pos.csv')) if p['Ref'] in refs]
with open(O + '/ecp5-cam_revA_CPL_JLC.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for p in pos:
        w.writerow([p['Ref'], p['PosX'] + 'mm', p['PosY'] + 'mm', 'Top' if p['Side'] == 'top' else 'Bottom', p['Rot']])
assert refs == {p['Ref'] for p in pos}, refs - {p['Ref'] for p in pos}
with zipfile.ZipFile(O + '/ecp5-cam_revA_gerbers.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for g in sorted(glob.glob(O + '/gerber/*')):
        z.write(g, os.path.basename(g))
print('BOM lines', len(bom), '| CPL rows', len(pos), '| zip files', len(glob.glob(O + '/gerber/*')))
PY
rm -rf $T
