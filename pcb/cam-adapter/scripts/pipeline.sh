#!/bin/bash
# board must already be synced from schematic (unplaced)
set -e
S=$(cd $(dirname $0) && pwd); FR=${FR:-/tmp/cam-fr}; mkdir -p $FR; B=$1; PY=/usr/bin/python3
$PY $S/place_v4.py $B 2>&1 | grep -v leak
$PY $S/zones.py $B 2>&1 | grep -v leak
$PY $S/keepouts.py $B 2>&1 | grep -v leak
$PY -c "import pcbnew; b=pcbnew.LoadBoard('$B'); pcbnew.ExportSpecctraDSN(b,'$FR/run.dsn')" 2>&1 | grep -v leak || true
( cp $(dirname $B)/$(basename $B .kicad_pcb).kicad_pro $FR/run.kicad_pro; cd $FR && timeout 280 /usr/lib/jvm/java-25-openjdk-amd64/bin/java -jar ~/.kicad-mcp/freerouting.jar -de run.dsn+run.kicad_pro -dr $S/cost.rules -mt 1 -do run.ses -mp 60 --gui.enabled=false 2>&1 | grep -E "Auto-routing stage completed|KiCad project" | sed 's/.*final score/final score/' | cut -c1-80 )
$PY $S/import_ses.py $B $FR/run.ses $B 2>&1 | grep -v leak
$PY $S/finish_v4.py $B 2>&1 | grep -v leak
kicad-cli pcb drc --severity-all --schematic-parity -o $FR/drc.rpt $B >/dev/null
grep "^\[" $FR/drc.rpt | cut -d: -f1 | sort | uniq -c; grep -i "found" $FR/drc.rpt
