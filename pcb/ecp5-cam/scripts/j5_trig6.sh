#!/bin/bash
# J5 TRIG (PMODB_10, J5 pin 10) as a long route: your option (a), exception E-6L-7 (requirements.md).
# The other three J5 lines (PMODB_4 / 7 / 8) have no route at any length on the current board (time-boxed).
# Run after final6b.sh: bash scripts/j5_trig6.sh ecp5-cam.kicad_pcb
P=/tmp/claude-1000/s/035084072442/scratchpad/pvenv/bin/python; B=$1
STRIP=0 FVM=0.02 WIN=45 LC=1.5,1,1.2 VIA=0.3 $P scripts/route_stage6.py $B $B rest PMODB_10
$P scripts/gndret6.py $B $B PMODB_10
