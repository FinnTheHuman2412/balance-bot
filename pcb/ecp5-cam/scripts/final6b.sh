#!/bin/bash
# After scripts/final6a.sh: the four approved changes (2026-12-24) and the last 19 unconnected.
# usage: bash scripts/final6b.sh PYTHON board.kicad_pcb
set -e
P=$1; B=$2; cd "$(dirname "$0")/.."
# 1. U3 FB divider turned round (R8 / R9 / C10): PROGRAMN via north of U3, EN (PG_3V3) inward + L3 to U2
$P scripts/u3fb6.py $B $B
$P scripts/gndret6.py $B $B PROGRAMN,PG_3V3
# 3. FT_PWRSAV_N: R50 onto the net's east branch; EE_CS out of U7 through a 1.1 mm notch in the +1V8_FT pour; R47 at U8
$P scripts/pwrsav6.py $B $B
$P scripts/ee_cs6.py $B $B
STRIP=0 WIN=12 LC=1.5,1,1 VIA=0.5 $P scripts/route_stage6.py $B $B rest EE_CS
$P scripts/r47_6.py $B $B
$P scripts/gndret6.py $B $B EE_CS
