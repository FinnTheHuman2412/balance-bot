#!/bin/bash
# After scripts/final6a.sh: the four approved changes (2026-12-24) and the last 19 unconnected.
# usage: bash scripts/final6b.sh PYTHON board.kicad_pcb
set -e
P=$1; B=$2; cd "$(dirname "$0")/.."
# 1. U3 FB divider turned round (R8 / R9 / C10): PROGRAMN via north of U3, EN (PG_3V3) inward + L3 to U2
$P scripts/u3fb6.py $B $B
$P scripts/gndret6.py $B $B PROGRAMN,PG_3V3
