#!/bin/bash
# South group remainder, part 1 (B-SOUTH-1): U7 dog-bones, then 7 config/FTDI nets, then GND return vias.
# usage: bash scripts/south_rest6.sh PYTHON board.kicad_pcb   (PYTHON = pcbnew + shapely). Run after scripts/link6.sh.
# The order is the best of 18 tried (6 fixed + 12 random): 7/8, only FT_PWRSAV_N stays partly open.
set -e
P=$1; B=$2; cd "$(dirname "$0")/.."
$P scripts/south_u7pins6.py $B $B
STRIP=0 WIN=8 LC=1.5,1,1 VIA=0.5 $P scripts/route_stage6.py $B $B rest \
    PROGRAMN,INITN,DONE,EE_DATA,FT_RESET_N,EE_CLK,JTAG_TDO,FT_PWRSAV_N
$P scripts/gndret6.py $B $B FT_RESET_N,EE_DATA,EE_CLK,INITN,DONE,PROGRAMN,JTAG_TDO,FT_PWRSAV_N
# JTAG cluster round J2 / U13 / R33-R36 / R91-R93: local links only. The eastward runs of TDI / TMS / TCK_GATE_IN to
# R40-R42 stay open (B-SOUTH-1): every order / cost tried fails at the LINK TX/RX + FIFO crossing.
STRIP=0 WIN=12 LC=1.5,1,1 VIA=0.5 $P scripts/route_stage6.py $B $B rest JTAG_TMS,JTAG_TDI,JTAG_TCK,TCK_GATE_IN,TCK_OE_N
$P scripts/gndret6.py $B $B JTAG_TMS,JTAG_TDI,JTAG_TCK,TCK_GATE_IN,TCK_OE_N
