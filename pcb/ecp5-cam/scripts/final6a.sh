#!/bin/bash
# After scripts/south_rest6.sh: U9 VBUS clamp link, LINK_CS_N (B-LINK-2), R43 next to U7 pin 6.
# usage: bash scripts/final6a.sh PYTHON board.kicad_pcb
set -e
P=$1; B=$2; cd "$(dirname "$0")/.."
$P scripts/vbus_clamp6.py $B $B
$P scripts/cs_escape6.py $B $B
# CS_N: high L1 / L3 cost, cheap vias, wide window: the only route found (137 mm, round the north / east edge on L6)
STRIP=0 WIN=30 LC=4,4,1 VIA=0.1 $P scripts/route_stage6.py $B $B rest LINK_CS_N
$P scripts/gndret6.py $B $B LINK_CS_N
$P scripts/r43_6.py $B $B
# PG_3V3: U2's EN escape under the package, then U1 -> R5 and U1 -> U2 (U3 open, B-SOUTH-1)
$P scripts/pg6.py $B $B
STRIP=0 WIN=10 LC=1.5,1,1 VIA=0.5 $P scripts/route_stage6.py $B $B rest PG_3V3
$P scripts/gndret6.py $B $B PG_3V3
