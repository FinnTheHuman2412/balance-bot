#!/bin/bash
# 6-layer rest stage, part a (requirements.md "6-layer routing, rest stage (part a)", D-6L-9a..c). Reproduces the
# committed part on the SDRAM-stage board (66bdd30).
# usage: scripts/stage_rest6a.sh PYTHON(pvenv) BOARD.kicad_pcb   (edits BOARD and io.kicad_sch in place; then gen_lpf.py)
set -e
P=$1; B=$2; D=$(dirname "$0"); R="$P $D/route_stage6.py"
# local nets (no BGA ball): LED anodes, DONE LED, EEPROM DO, regulator feedback
STRIP=0 $R $B $B rest LED0_A,LED1_A,LED2_A,LED3_A,LED_PWR,LED_DONE_A,LED_DONE_K,EE_DO,FB_1V1,FB_2V5,FB_3V3
# east balls in connector order (D-6L-9a)
$P $D/reassign.py $D/../io.kicad_sch 5 $B $D/../pinmap/bank2_pmod.map
$P $D/reassign.py $D/../io.kicad_sch 6 $B $D/../pinmap/bank3_link.map
# strip the old 4-layer fan-out of all 22 east nets (Pmod B and LINK are redone later, D-6L-9c)
ROUTE=0 $R $B $B rest PMODA_7,PMODA_1,PMODA_8,PMODA_2,PMODA_9,PMODA_3,PMODA_10,PMODA_4,PMODB_7,PMODB_1,PMODB_8,PMODB_2,PMODB_9,PMODB_3,PMODB_10,PMODB_4,LINK_SCK,LINK_MOSI,LINK_MISO,LINK_CS_N,LINK_TX,LINK_RX
# Pmod A on L3, layer change on field vias in the east ball-free strip (D-6L-9b); no vias just outside the field edge,
# none on the +1V1 L4 arm to C58 (y 27.6-30.4)
ESTRIP=1 NOVIA="50.3,18,56,40;46.4,27.6,50.6,30.4" LC=2,1,3 VIA=0.3 WIN=6 STRIP=0 $R $B $B rest \
  PMODA_7,PMODA_1,PMODA_8,PMODA_2,PMODA_9,PMODA_3,PMODA_10,PMODA_4
