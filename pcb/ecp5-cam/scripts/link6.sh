#!/bin/bash
# LINK group, FPGA side (see scripts/link6.py for the steps). usage: bash scripts/link6.sh PYTHON board.kicad_pcb
# PYTHON = the python with pcbnew + shapely. Run on the board after the north group (commit 3547883).
set -e
P=$1; B=$2; cd "$(dirname "$0")/.."
HOLD="51.0,29.0,60.0,46.0" STRIP=0 WIN=3 LC=1.5,1,1 VIA=0.5 $P scripts/route_stage6.py $B $B rest LINK_TX,LINK_RX
$P scripts/link6.py rx $B
$P scripts/link6.py pmoda $B
STRIP=0 WIN=3 LC=1.5,1,1 VIA=0.5 $P scripts/route_stage6.py $B $B rest LINK_SCK,LINK_MOSI,LINK_CS_N,LINK_MISO
