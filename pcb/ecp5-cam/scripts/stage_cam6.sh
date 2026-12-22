#!/bin/bash
# 6-layer camera stage (requirements.md "6-layer routing, camera stage", D-6L-7a..e). Reproduces the stage on a board
# that has the bank-0 map applied (scripts/reassign.py camera.kicad_sch 3 BOARD pinmap/bank0_cam.map, then gen_lpf.py).
# usage: scripts/stage_cam6.sh PYTHON(pvenv) BOARD.kicad_pcb   (edits BOARD in place)
set -e
P=$1; B=$2; D=$(dirname "$0")
# order matters (greedy router): the two short U12 -> J3 lines first, so the FPGA-side lines can't put a via on their
# exit; then the FPGA side with D6 first (its target sits between D5's and D7's L3 lines) and the rest west to east, the
# outermost line first; then the J3 side, row-1 pins (straight) before row-2 pins (which go round them); SCCB last.
$P $D/route_stage6.py $B $B cam CAM_RESET_N,CAM_PWDN
LC=2,1,3 VIA=0.3 $P $D/route_stage6.py $B $B cam \
  CAM_D6_F,CAM_D0_F,CAM_D1_F,CAM_D2_F,CAM_D3_F,CAM_D4_F,CAM_D5_F,CAM_D7_F,CAM_VSYNC_F,CAM_HREF_F,CAM_PWDN_F,CAM_RESET_N_F
# VSYNC / HREF (J3 side) cross J3's PCLK / XCLK pin column (one track per layer per pin gap, 0.3 mm Clock spacing to
# the clock pins), so they go before the D lines, with L6 nearly as cheap as L1 / L3 (D-6L-7e).
LC=1,1.2,1.3 $P $D/route_stage6.py $B $B cam CAM_VSYNC,CAM_HREF
$P $D/route_stage6.py $B $B cam CAM_D1,CAM_D3,CAM_D5,CAM_D7,CAM_D0,CAM_D2,CAM_D4,CAM_D6
# SCCB last; SIOD (A8) and SIOC (B9) each sit between two fingers 0.8 mm apart: a field via there clears each by exactly
# 0.125 mm on the grid, which only the tight field-via margin accepts
FVM=0.02 $P $D/route_stage6.py $B $B cam CAM_SIOD
FVM=0.02 $P $D/route_stage6.py $B $B cam CAM_SIOC
