# ecp5-cam status: 6-layer routing (autonomous run, updated 2026-12-24, after the four approved changes; pre-export review started)

Branch `ecp5-cam-power`. Nothing exported and nothing ordered. The full records, with alternatives and costs, are in `requirements.md` under "6-layer migration" and "6-layer routing". This page summarises them. **The pre-export review has started (results below); nothing will be exported.**

## Review pictures (local, in `review/`; `*.png` is git-ignored)
| File | What it shows | Re-render |
|---|---|---|
| `review/sdram_6layer.png` | SDRAM bus between the field and U10: L1 red, L3 green, L6 blue; SDRAM_CLK highlighted (TP17 is the bottom pad on its L6 run) | `scripts/render_region.py ecp5-cam.kicad_pcb review/sdram_6layer.png 4 16 37 44 SDRAM_CLK` |
| `review/rest_east_6layer.png` | East side: Pmod A on L3 to J4 (highlighted) | `scripts/render_region.py … 40 6 72 42 PMODA_1,…` |
| `review/south_6layer.png` | South: flash lanes to U6, CCLK / R26 at the driver, CFG straps, INITN (highlighted) | `scripts/render_region.py ecp5-cam.kicad_pcb review/south_6layer.png 18 29 58 43 CCLK,FLASH_CLK,…,CFG_0,CFG_1,CFG_2,INITN` |
| `review/j5_trig_gpio.png` | J5 TRIG/GPIO silk legend (top silk + pads; text drawn as its box) | `silkview.py` (scratch helper) |
| `review/north_leds.png` | Charlieplexed LED row D7–D10, R86–R90 (top silk + pads) | `silkview.py` (scratch helper) |
| `review/floorplan_6layer.png` | Board outline and parts, BGA field, one arrow per bus | `scripts/render_escape6.py ecp5-cam.kicad_pcb review/floorplan_6layer.png` |
| `review/fanout_6layer.png` | The BGA field and band | `scripts/render_region.py ecp5-cam.kicad_pcb review/fanout_6layer.png 26 15 55 42` |
| `review/link_6layer.png` | LINK FPGA side: TX / RX south under U7 and between J1's legs, SCK / MOSI / MISO over FIFO_D1's wall; CS_N unrouted (highlighted) | `scripts/render_region.py ecp5-cam.kicad_pcb review/link_6layer.png 40 26 70 60 LINK_TX,LINK_RX,LINK_SCK,LINK_MOSI,LINK_MISO,LINK_CS_N` |
| `review/south_jtag_6layer.png` | South part 1: U7 dog-bones, EEPROM / FTDI control, JTAG cluster (highlighted) | `scripts/render_region.py ecp5-cam.kicad_pcb review/south_jtag_6layer.png 14 30 66 60 JTAG_TCK,…,FT_PWRSAV_N` |
| `review/fifo_l1l3l6.png`, `review/l4_power_6layer.png` | FIFO stage; L4 power | (unchanged from the last update) |

(Run every script with the python that has pcbnew + shapely + matplotlib.)

## Rev B items
- **USB JTAG (FT2232H channel A -> ECP5 TAP).** Rev A is J2-only. Removed for rev A: R40 / R41 / R42 / R99 (33R / 100R FTDI -> TCK_GATE_IN / TDI / TMS / TDO), R91 (0R DNP TCK_GATE bypass); U13's input (TCK_GATE_IN) tied to GND, and JP1 bridged so the gate stays closed. Rev B: restore those parts and nets (git 022a2e5 schematic), and make room by moving LINK TX/RX off L3 under U7 (they wall every L3 path east of the JTAG lanes); the x 54 FIFO_D0-D3 vias are gone now, which frees the R4x pocket.
- R35 (TDI 4.7k pull-up) removed: the ECP5's internal pull-up holds TDI.

## Round 4 (your decisions 2026-12-24): R33, drops, J2-only -> 0 unconnected
- R33 to the bottom beside J2 (`r33_6.py`): GND pad on J2.2, TCK pad stubbed to TCK's own L6 run 1.4 mm away; FIFO_WR_N didn't need to move.
- R35, R91, R40-R42, R99 removed (`sch_rm6.py` schematic, `board_rm6.py` board + DRC-driven dangling passes: FIFO_D0-D3 tees, old R33 / R35 / R91 stubs). U13.2 -> GND (L1 link to its own pin 3).
- Gates: DRC 0 (7 warnings, silk), parity 0, ERC 2 old, viapad 0, **0 unconnected**. LPF unchanged.
- 3D check: rendered top / bottom (review/3d_*.png): no collisions; X1, SW1/SW2, J1 have no model in KiCad's library (courtyards DRC-clean).
- BOM / LCSC (snapshot 2026-12-05): 61 lines, 197 placements; 34 Basic, 8 Preferred, 19 unique Extended (setup fee each). All in stock at >= 2x the need for 5 boards; U5 ECP5 only 153: confirm live.
- **Fab outputs exported** to `fab/ecp5-cam_revA/` (Gerbers L1-L6 + mask / paste / silk / edge, PTH / NPTH drill, JLC BOM + CPL, ORDER_NOTES.md, gerbers zip). **Not ordered.** Decided: two-sided assembly (R43 can't move to the top: nearest top spot 5.9 mm from U7 pin 6; R33 stays bottom), JLC fits J2-J6 through-hole. At upload: Gerber viewer layer by layer, rotation + pin-1 checklists in ORDER_NOTES.md.

## NEXT (your decisions, 2026-12-24, round 3) — do in this order
1. Drop TP8 (INITN probe = R23 pad 2). Then apply `scripts/jtag6.py` (lifts INITN TP8 leg + TDO loop, draws the 4-lane L3 bundle).
**Progress (round 3):**
- 9acdf04: TP8 dropped; jtag6.py applied (ball <-> J2 for TCK / TDI / TMS / TDO, J2 pinout unchanged); JP1 -> SolderJumper-3 Open on the BOTTOM at (29.95, 51.65) with L6 stubs to existing TCK_OE_N / +3V3 / GND vias (JP1's old spot: middle pad trapped inside VBUS_F's L1 loop on top; on the bottom it cut the +5V L6 pour's only W-E strip). R93's GND via moved 0.24 mm. JP1 excluded from BOM.
- 8631241: TCK_OE_N <-> R92 (R92 rotated 180 deg, L1 to R93.1) -> the FPGA can close the TCK gate.
- 39feb1b: J5 4 / 7 / 8 NC (schematic no-connects, LPF, board nets, legend).
- Gates now: DRC 0, parity 0, ERC 2 old, viapad 0, **7 unconnected, all JTAG**: R33 TCK pull-down, R35 TDI pull, TCK_GATE_IN U13 <-> R91 (DNP bypass), and the FTDI side (R40 TCK_GATE_IN, R41 TDI, R42 TMS, R99 TDO). Router 0 for all west ones.
- f49535e: JP1 default BRIDGED 1-2 (Bridged12 footprint, schematic symbol mirrored: pin 1 +3V3, 2 TCK_OE_N, 3 GND) = TCK gate CLOSED by default. Reason: FTDI side unrouted -> U13's input floats; an open gate would put that noise on TCK. Matches your "normally closed".
- Step 4 FTDI side: **failed, J2-only kept.** L3 east of the JTAG lanes is cut by LINK TX/RX (continuous L3 at x 48.9 / 49.3); L1 is U7's top pin row + BGA fingers (no via spot west of LINK); L6 has one marginal path (y 44.1 between FT_DECAP vias, 0.2 mm) that then hits U7's right pin row; the x 54 FIFO via column passes one L3 lane (y 42.3). 4 nets x ~2 extra vias each through 0.0-0.2 mm gaps.
- R33 (TCK pull-down): bottom spot (31.9, 44.08) beside J2.2 found, but FIFO_WR_N's L6 run at y 45.6 cuts it from J2.3; nothing free south of it. Blocked script kept in scratch (r33_6_blocked.py). R35 (TDI 4.7k pull-up): only east spots, behind EE_CS's L6 diagonal; the ECP5's internal 75k pull-up covers TDI meanwhile. R91 (0R DNP bypass): U13.2 link unrouted, harmless while DNP.
- 8627b13: dangling copper removed (stubs6.py); FIFO_D4's 0.5 mm "tail" was a joint, trimmed instead.
- Gates: DRC 0 (6 silk warnings), parity 0, ERC 2 old, viapad 0, **7 unconnected**: R33, R35, R91, R40 / R41 / R42 / R99.
- Step 5 +2V5A bottom caps: **not done (kept as is).** Tried (scratch `v25a_caps6_blocked.py`): 0402s over ball via + GND via at L7 (38.4, 30.0) and G11 (42.0, 26.4). The real pads (0.62 mm) leave 0.035-0.065 mm where the 0.1 mm in-field L6 chain must pass; that chain is the only link between the two balls' feeds (removing it split +2V5A); G11's spot overlaps C144's courtyard. Needs an in-field +2V5A reroute; not worth a via-in-pad exception for a filtered aux rail with C59 / C60.
- Step 8 review (round 3): DRC 0 errors (6 silk warnings: 4 library-outline overlaps, 2 generic clip notes), parity 0, ERC 2 old, viapad 0 / 0 / 0, no dangling copper, courtyards clean, pin-1 / polarity silk present on every U / J / D / Y / X / SW / Q / F. **3D check blocked:** KiCad's 3D model library isn't installed in this WSL (`/usr/share/kicad/3dmodels` missing; `sudo apt install kicad-packages3d`); 27 parts (H, TP, FID, JP1) have no model by design. **Open: 7 unconnected** (R33, R35, R91, R40 / R41 / R42 / R99).
- Tooling: pvenv pcbnew breaks after FootprintLoad unless it runs BEFORE LoadBoard; also after b.Remove(footprint) then iterating. scratchpad/csv.py renamed (shadowed stdlib).

2. JP1 -> 3-pad SMD solder jumper, normally closed: pads 1-2 (GND, TCK_OE_N) bridged by a thin cuttable trace; place beside R93. Schematic + footprint + LCSC (none needed, no part).
3. J2: do NOT re-order if it's a standard pinout (check: 1 +3V3, 2 GND, 3 TCK, 4 TDI, 5 TDO, 6 TMS; match the cable). Route TDI round the x 36.4 via column instead (or nudge a +3V3 decap via 0.05 mm).
4. FTDI side: redraw FIFO_D1-D3 branches (vias at x 54.0) to open a 4-lane L6 crossing to R40-R42 / R99. **Time-box 1 h**; if it fails record and keep J2-only.
5. +2V5A bottom caps with filled via-in-pad: bottom already has SMT parts (C140-C148, R43) -> allowed by your rule; do it if a spot fits.
6. J5 pins 4 / 7 / 8: silk "NC", remove PMODB_4 / 7 / 8 from schematic net names + LPF (gen_lpf.py).
7. Clean the 9 dangling stubs (JTAG finger tails resolve with step 1; DONE / FIFO_D3 / FIFO_D4 / GND stub / VBUS_F via (46.6, 58.9)).
8. Finish the pre-export review (checklist below), report. Never export.

## Current work (2026-12-24, your decisions after the review start)
Your order: 1 JTAG, 2 J5 (c) else (a), 3 +2V5A, 4 +2V5 TP, 5 silk, then continue the review.

| Step | State |
|---|---|
| Quiz | logged (f86502a) |
| 1 JTAG | **time-boxed, board unchanged.** `scripts/jtag6.py` (committed, not applied) draws a DRC-clean 4-lane L3 bundle balls -> U7 interior; needs 3 decisions first (below) |
| 2 J5 | (c) no room anywhere for the 15 x 16 mm Pmod courtyard. (a): TRIG (PMODB_10) routed, 112 mm, 14 vias (9ce5143, E-6L-7). PMODB_4 / 7 / 8: no route at any length |
| 3 +2V5A | widened to 0.3 mm everywhere outside the BGA field (0ba915a). Inside the field 0.10 mm is forced by the 0.8 mm pitch; a bottom cap at the ball via needs via-in-pad (decision below) |
| 4 TP on +2V5 | TP21, bottom, on U3's L6 +2V5 trunk (0ba915a); TP4 renamed TP_2V5A |
| 5 silk | done (b9522af): 115 refs moved off pads / each other, 34 kept, 93 hidden (passives in the 0402 fields round U5 / U7 / U10, plus H1-H5 and D3 / D9), FID refs hidden, name block `balance-bot / ecp5-cam rev A / 2026-12` on bottom silk. Silk DRC warnings 364 -> 6 (4 overlapping library outlines, 2 generic clip notes). Check the moved labels by eye in KiCad: the furthest moves are up to 6 mm (key parts) |

**JTAG decisions needed (findings, details in requirements.md):**
- The ball fingers (TCK / TDI / TMS) end in a closed cell. Opening it means lifting INITN's 40 mm L3 / L6 leg to TP8 (NE corner). Move TP8 next to R23 (only a 1.0 mm pad fits, 3-4 mm L1 link) or drop it (probe R23.2).
- JP1 (TCK_GATE jumper) is sealed on all layers: VBUS_F 0.8 mm loop (L1), EE_CLK / EE_DATA (L3), +5V pour (L6). Proposal: replace it by a 3-pad SMD solder jumper beside R93.
- TDI has no window west through U7's left decap vias (x 36.4 column, 0.01 mm short); J2's pin order (TCK, TDI, TDO, TMS) also crosses the bundle order. Proposal: re-order J2's pins in the schematic (silk labels follow).
- East half (R40-R42 / R99): the FIFO_D1-D3 jog vias at x 54 wall the R4x pocket on every layer. Needs those three FIFO branches redrawn.
- Bring-up note: ball <-> J2 alone (external JTAG cable) is enough to program the board; the FTDI side can follow.

## Done (each committed with DRC + gates)
| Commit | Step | Gates |
|---|---|---|
| `611171f` … `89ee3b3` | 6-layer move: stackup, rules, terminations, +2V5 into L4, USB at 90 Ω, clock return vias, router on 3 layers | DRC 0, parity 0 |
| `cd6d69e` | FIFO stage, 15/15 | DRC 0, parity 0 |
| `0913f57` | Camera stage, 26/26 | DRC 0, parity 0 |
| `66bdd30` | **SDRAM stage: 38/38 + SDRAM_CLK, pull-ups, TP17, bank-6/7 decaps** | DRC 0, parity 0, viapad 0, ERC 2 old warnings |
| `eb4ab26` | **Rest stage part a (time-boxed):** 11 local nets, Pmod A 8/8 | DRC 0, parity 0, viapad 0, ERC 2 old warnings; 100 unconnected |
| `22004f6` | **South step 1:** flash U6 (+3V3, GND, CLK, CS, IO0–3), CCLK, pull-ups R25 / R26 / R28–R32 as fixed lanes | DRC 0, parity 0, viapad 0; 82 unconnected, **no Clock open left** |
| `6d23d1a` | **South step 2a:** CFG_0 / 1 / 2 straps, R20 / R21 / R22 | DRC 0, parity 0, viapad 0; 78 |
| `563a435` | **South step 2b:** INITN → R23 | DRC 0, parity 0, viapad 0; **76 unconnected, all Default class: no Power / Clock / USB open** |
| `be8d7cd` | **Pmod B → 4-pin TRIG/GPIO (D-6L-12a, your option 2):** bank-3 half freed, J5 silk legend "TRIG/GPIO", 10:TRIG 4:LED 7:MRK0 8:MRK1 | ERC 2 old warnings, DRC 0, parity 0; 72 |
| `cc8be55` | **LINK, connector side:** R80–R85 → J6 (6 short L1 runs) | DRC 0, parity 0, viapad 0; 66 |
| `ba977fc` | **North group (D-6L-13):** 4 LEDs charlieplexed on 3 lines, button shares BTN_USER; BTN_USER, LED1, BTN_SW routed | ERC 2 old warnings, DRC 0, parity 0, viapad 0; 60 |
| `3547883` | **FTDI UART removed (D-6L-14):** channel B isn't available in 245 sync FIFO (FTDI AN_130), so BDBUS0–3 are NC, TP18 / TP19 are gone, and commands go in-band over the FIFO. **LED0 routed** in the freed space: north group complete | ERC 2 old warnings, DRC 0, parity 0, viapad 0; 53 |
| `c494494`, `f83af31` | **LINK, FPGA side, 5/6:** TX, RX, SCK, MOSI, MISO; Pmod A layer changes moved north. CS_N open (**B-LINK-2**) | DRC 0, parity 0, viapad 0; 48 |
| `fd55770` | **South part 1:** U7 dog-bones; DONE, PROGRAMN, INITN, JTAG_TDO, EE_DATA, EE_CLK, FT_RESET_N; GND return vias (`gndret6.py`) | DRC 0, parity 0, viapad 0; 27 |
| `251b736` | **South: JTAG cluster** local links round J2 / U13 / R91–R93 | DRC 0, parity 0, viapad 0; 23 |
| `3e7698c` | **Your three approved changes:** U9 pin 5 (VBUS clamp) → 0.5 mm link to F1; LINK_CS_N routed (B-LINK-2 closed, 137 mm, E-6L-6); R43 at U7 pin 6 (bottom side). R40–R42 west move tried and not done (see below) | DRC 0, parity 0, viapad 0; 21 |
| `5b6f925` | **PG_3V3:** U1 → R5, U1 → U2 EN (escape under the SOT-563) | DRC 0, parity 0, viapad 0; 19 |
| `9ce5143` | **J5 TRIG** as a long route (E-6L-7) | DRC 0, parity 0, viapad 0; 14 |
| `0ba915a` | **+2V5A** 0.3 mm outside the field; **TP21** on +2V5 | DRC 0, parity 0, viapad 0, ERC 2 old; 14 |
| `b9522af` | **Silk pass** (`silk6.py`) | DRC 0, parity 0, viapad 0, warnings 15; 14 |
| `b592543` | **Approved change 2:** U3 FB divider turned round (R8 / R9 / C10): FB node 2.5 mm, no vias; PROGRAMN via north of U3; **PG_3V3 → U3 EN closed** | DRC 0, parity 0, viapad 0; 18 |
| `d26e53f`, `33be161` | **Approved change 3:** FT_PWRSAV_N closed (R50 to the net's east branch); **EE_CS closed** through a 1.1 mm notch in the +1V8_FT pour (no neck); R47 at U8 | DRC 0, parity 0, viapad 0; **15 unconnected, all Default** |

### SDRAM stage, in short (D-6L-8a…g)
- **U10 stays where it is.** The orientation study compared rotations, bottom side and a 3 mm move; the current placement has the fewest crossings (59 on one layer, 16 split over two layers; the others score 74–659 and 14–376). You approved keeping it.
- **The bus is drawn as fixed lanes** by `scripts/sdram_escape6.py` with `scripts/lanesolve.py`: a station plan per line, plus a scan for the first spot that clears DRC. The greedy router had sealed lanes instead.
  - Far group on L3 under the near pins; near group on L1 as nested L's.
  - DQ15 / DQ14 on L6, with GND return vias at both ends: camera vias block their L3 band.
- **SDRAM_CLK:** R51 → L6 → via under U10's body → L1 stub → pin 38, with a GND return via at each via. R51 / R56 moved 0.2 mm north, so the lower L1 lanes fit above U6.
- **Lengths** (`netlen.py`, ball → pin): CLK 23.46 mm, every line within **−9.11 … +8.66 mm** of it (rule ±10).
  - **Deviation from your instruction:** CLK is *not* meandered. With the lanes drawn, CLK sat in the middle of the spread, and a meander would have pushed the short lines out of the window.
  - Instead, DQ12 and DQ10 got small bumps, and the CLK stub was shortened by 0.8 mm.
- **Parts:**
  - R55 sits in an L1 pocket east of U10.
  - R53 is south of U10, on a 9 mm L6 DC stub from CKE's via.
  - C72 / C81 are south of U10, ~15 mm from the field, the nearest free top-side spot. **Cost:** a little plane spreading inductance (< 0.1 nH).
  - TP17 is a bare bottom pad on the L6 clock run.
- **Exception E-6L-3:** R55's +3V3 via sits between two L3 lanes at exactly 0.200 mm copper gap on each side.

### Rest stage part a, in short (D-6L-9a, 9b)
- **East balls re-ordered within banks 2 and 3** (FPGA side + LPF only, all LVCMOS33 GPIO), so the field exits come out in J4 / J5 / R80–R85 pin order.
- **Layer change on the east strip.** Pmod A changes layer on 0.45 / 0.2 field vias in the ball-free strip east of column 16, not on 0.6 mm vias at the edge, which would need 0.8 mm each. It runs on L3 to J4's THT pins.
- **+1V1 arm kept clear:** no vias on the +1V1 L4 arm to C58 (the first trial cut it).

### South group, in short (D-6L-10a…d, D-6L-11a…c; order per your instruction: south first)
- **Method: fixed lanes** (`south_flash6.py`, `south_cfg6.py`, `south_initn6.py`, helper `lanekit.py`).
  - The greedy router closed 3 of 9 flash nets, with a 26 mm detour.
  - The lanes run L3 → via under U6's body → short L1 stub to the pin. Layer changes are L1 ↔ L3 only, so no return vias are needed, and CCLK no longer touches L6.
- **R26 (CCLK 33 Ω) is now at the driver**, 5 mm of track from ball N9. It was 11 mm away, even though the earlier record said "at the driver".
- **Pull-ups:**
  - R25 / R29 stand below U5's courtyard; R32 sits over its own lane; R30 / R31 are swapped, so their L6 stubs don't cross.
  - R21 and R23 are no longer parked.
  - CFG straps: R22 turned 180°, R20 moved beside C64, R21 in the field-corner pocket.
- **A trap caught by the gates:** the first CFG trial put two vias in the +2V5 L4 trunk's 1.4 mm neck and split +2V5. `lanekit.py` now refuses any foreign via within 0.3 mm of the trunk.
- **Exceptions:**
  - E-6L-4: R30 / R31's L6 pull-up stubs have no GND via within 1 mm (they carry DC only).
  - E-6L-5: the CFG strap L3 → L6 vias have no GND via (static levels).

### North group, in short (D-6L-13; your "be creative instead of cutting")
- **Four LEDs on three FPGA lines:** LED0 (A10), LED1 (B10), BTN_USER (A9), each through 220R, drive the three nodes of a charlieplex (D7 / D8 between lines 0–1, D9 / D10 between lines 1–2). The table in requirements.md says which line pair lights which LED.
- **The button shares BTN_USER:** +3V3 → SW2 → R89 1k → BTN_USER, with R90 10k to GND. The FPGA reads it in a slot with all three lines tri-stated.
- **Balls A11 / B11 freed.** Schematic no-connect, LPF entries gone; btn_user gets DRIVE=8.
- **Why 220R:** two resistors per lit LED, 440 Ω → 3.4 mA, at 1/4 duty when scanned.
- **Cost:** firmware scanning; a faint D9 ghost while the button is held (fix in firmware).
- **Layout:** D8 / D10 turned 180°, so each node is one straight L1 line. The cathode GND vias are gone, R90 sits next to R89, and GND return vias are added at the L6 hops.
- **Routed:** BTN_USER (45 mm), LED1 (40 mm), BTN_SW (20 mm), and **LED0 (44 mm, B-NORTH-1 closed)** once the UART was gone.
  - LED0's route: L1 → L6 under the power loop → north at x 59.7 → R86, with GND return vias at both hops.

### FTDI UART removed (D-6L-14), in short
- **Why:** FTDI AN_130, from your answer. In 245 synchronous FIFO mode, channel A takes over all of the FT2232H's resources, so channel B can't be used.
- **What changed:**
  - FTDI_TXD / RXD / RTS_N / CTS_N, TP18 and TP19 are removed from the schematic and board.
  - U7 pins 38–41 (BDBUS0–3) and U5 A13 / A14 / B13 / B14 now have schematic no-connects.
  - The ftdi_* entries are out of the LPF (99 user I/O).
  - `scripts/uart_remove6.py` does the board side.
- **JTAG is not affected:** it uses channel A pins 16–19 (see below).

### LINK, FPGA side, in short (B-LINK-1 → 5/6; `scripts/link6.sh`)
- **TX / RX** run L1 → L3 down the field's east strip, under U7's east pins, and between J1's shell legs to R84 / R85. RX is a fixed lane on TX's inside, because the strip and the leg gap hold exactly those two lines.
- **SCK / MOSI / MISO** run L1 east at y 29.5–30.4 → L3 over FIFO_D1's wall → south-east through the via field → R80–R82.
- **Pmod A rework:** PMODA_10 / PMODA_4 change layer north of the LINK band. Each is 3–4 mm shorter.
- **Every layer change is L1 ↔ L3,** so the return stays on L2 and no GND via is needed.
- **CS_N is open (B-LINK-2).** The east corner holds 3 SPI lanes beside TX / RX.
  - Tried: 24 orders, re-pins to all 8 free bank-3 balls, and an L3 variant with MISO's end moved. Best result 3/4 every time.
  - **Closed in `3e7698c`** (your approval). U9 pin 5 is the USBLC6's **VBUS clamp**, not a sense pin as I had written (your correction): it carries the ESD clamp current.
    - It now has its own 0.5 mm link to F1 pad 2's via: L1 → via → L6, 6.6 mm. L1 all the way is impossible because the USB pair wraps the pin.
    - CS_N's only route is 137 mm, round the north / east edge on L6 (exception E-6L-6: no timing effect on a chip select; alternatives in requirements.md).

### Your three changes (2026-12-24), in short
- **U9 VBUS clamp link:** 0.5 mm, as short as the USB pair allows. Limit: one 0.2 mm-drill via under U9; a 0.6 mm via doesn't fit between its pins.
- **R43 (12k REF):** on the bottom side under U7's pin-6 corner, with its own GND via. The top side beside pin 6 is full, and the board already has bottom-side parts.
- **R40 / R41 / R42 / R99 west: not done.**
  - Only 3 0402 spots exist west of U7; C98–C106 keep the strip at the supply pins, as you asked.
  - All 6 assignments to those spots route 0 of 8: the pocket is boxed in by the field corner, J2 and U13.
  - **The FTDI JTAG driver pins (16–19) are at U7's north-east corner,** where the resistors already sit, 4–5 mm away. "Series R at the driver" is already true; moving them west would put them at the far end.

### The four approved changes (2026-12-24), in short (`scripts/final6b.sh`)
- **R8 / R9 (done):** the divider is turned round, one row per node. The FB node went from ≈ 6 mm with two vias and an L3 detour to ≈ 2.5 mm of L1 with none, on the side of U3 away from SW. PROGRAMN got its via north of U3, and EN took the gap under the package.
- **+1V8_FT crossing (done, differently):** EE_CS crosses U7's interior on L1 and leaves the pour through a 1.1 mm notch at its west edge, so nothing is necked. That made the second pin-64 via unnecessary, so it wasn't added. FT_PWRSAV_N didn't need a crossing at all: its 10k pull-down R50 now sits on the net's east branch. R47 (EECS pull-up) went to U8's CS / VCC pins. Both pull resistors work from any point of their net; their old spots were on the south-edge wall.
- **TX / RX shift (not made):** it can't open the JTAG path. The lines must cross TX / RX by a layer change wherever TX / RX run. The real walls are on L6: TDO's own east leg and FT_RESET_N's diagonal. The old "no via spot at R4x" was out of date too. New proposal below.
- **J5 re-pin (not done):** 14 free bank-2 balls and J15 were routed one by one, and a flood map covers the rest: none reaches J5. The bank-2 pocket is sealed by Pmod A (L3), LINK (L3) and the config lines (L6). The only route is ≈ 107 mm round the north. Options below.

### South group part 1, in short (`scripts/south_rest6.sh`, after `link6.sh`)
- **U7 dog-bones** (`south_u7pins6.py`). U7 is an LQFP at 0.5 mm pitch, so no via fits between its pins.
  - It has no exposed pad, so pins 59 / 61 / 62 / 63 dog-bone **inward**, to 0.45 / 0.2 vias under the package.
  - Pin 14 (FT_RESET_N) goes outward. For that, C96's +1V8_FT drop via moved 0.2 mm, with the same via and track widths, so the rail is not necked.
- **Routed:** DONE, PROGRAMN, INITN, JTAG_TDO, EE_DATA, EE_CLK, FT_RESET_N (the best of 18 orders), plus FT_PWRSAV_N partly and the JTAG cluster round J2 / U13.
- **`gndret6.py`** adds a GND via within 1.2 mm of every L1/L3 ↔ L6 via of the routed nets: 16 vias, ≥ 0.5 mm from the edge and ≥ 0.1 mm (mask dam) from every pad.
- **Exception:** 5 layer changes on DONE / PROGRAMN / FT_RESET_N have no GND via spot within 1.38–2.24 mm. These are static or one-shot lines with slow pull-up edges, so the cost is negligible; recorded in requirements.md.

## Open: what is left (15 unconnected items, all Default class; details and alternatives in requirements.md)
| Item | Blocker | Proposal (needs your OK) |
|---|---|---|
| **JTAG east** (TDI → R41, TMS → R42, TCK_GATE_IN → R40) | The one crossing band under TX / RX (L6, y 39.5–44) holds TDO's east leg and FIFO_D1 / D3 jogs; FT_RESET_N's L6 diagonal fences the R4x pads off from it | Fixed lanes for TDO / TDI / TMS / TCK_GATE_IN together: vias at x 56.46 by each R4x pad → L3 → L6 band at 0.4 mm pitch → L3 west. Redraw FT_RESET_N (slow reset line) round the pocket's south end |
| **JTAG cluster leftovers** (8 links round J2 / U13 / R91–R93 / JP1: TCK, TDI, TMS, TCK_GATE_IN, TCK_OE_N) | Router 0 / 5 even at zero margin: the cluster is packed | A fixed-lane redesign of the cluster (and nudging R91–R93 if needed) |
| **J5 TRIG/GPIO** (4) | No bank-2 ball reaches J5 directly (15 routed one by one, the rest by flood map); sealed by Pmod A, LINK and config-line runs | (a) accept ≈ 100–110 mm north-around routes (exception); (b) rip and redraw lower Pmod A + DONE / INITN / PROGRAMN runs for a corridor; (c) move the TRIG/GPIO header / pads to where bank 2 can reach (room not yet checked) |

**JTAG is the bring-up path:** the flash gets its first bitstream through it, so the JTAG items matter more than J5.

**The JTAG path doesn't use FT2232H channel B** (checked on the board netlist). TCK / TDI / TDO / TMS come from U7 pins 16–19 (channel A, FIFO_D0–D3) through R40 / R41 / R99 / R42. TCK is gated by U13, and U13's enable TCK_OE_N comes from the FPGA (FT_TCK_OFF, R92) or JP1. So sync-FIFO mode on channel A and JTAG (MPSSE, also channel A, selected at run time) share pins by design; that was decided earlier. The UART was the only thing that needed channel B, and it is removed (D-6L-14).

## Still to do before export
1. Close the open groups (above): JTAG first.
2. **Return vias still missing:** the 4 clock vias with no legal spot; 5 FIFO vias (listed in requirements.md); the 5 slow south vias (exception above). CCLK no longer needs one: it stays on L1 / L3.
3. Silk pass:
   - the bus 0R row's reference fields overlap;
   - C130 / TP20 / J5-ref overlaps;
   - the LED-row references after the D8 / D10 turn and the R90 move (`review/north_leds.png`);
   - a "power off before plugging Pmods" note at J4 / J5;
   - LED / button legend (which LED is which charlieplex pair).
4. **Pre-export review + quiz:** started 2026-12-24 (see "Pre-export review" below). It can't pass while items 1–3 are open.

## Pre-export review (started 2026-12-24; CLAUDE.md checklist)
✅ pass · ❌ fail · ⏳ not yet done · — not applicable. Nothing is exported in any case.

| Item | Result |
|---|---|
| ERC | ✅ 0 errors; the 2 known warnings are two 0.025 mm wire stubs (cosmetic) |
| Decoupling per pin + bulk per rail | ✅ per the decoupling tables in requirements.md (unchanged since the SDRAM stage) |
| Footprints / LCSC | ✅ every fitted part has an LCSC number; C4 / C7 / C10 are DNP by design; FID / H / TP aren't placed parts |
| Schematic ↔ board sync | ✅ parity 0 |
| House rules + net classes | ✅ loaded (6-layer section of CLAUDE.md) |
| Zones refilled, DRC 0, **0 unrouted** | ❌ DRC 0 errors, **14 unconnected** (JTAG 11, J5 3). 9 dangling stubs (0.5 mm finger tails of JTAG / DONE / FIFO_D3 / D4, a GND stub, a VBUS_F via) to clean once JTAG is routed |
| Courtyards | ✅ DRC courtyard check 0 |
| Outline / copper to edge | ✅ one closed rectangle; edge clearance enforced by DRC (0) |
| GND planes L2 / L5 solid | ✅ no tracks on L2 / L4 / L5; each GND plane fills as one piece, no holes in its main outline |
| Return vias at L1/L3 ↔ L6 changes | ⏳ the listed exceptions remain (4 clock, 5 FIFO, 5 slow south, PG by U1) |
| Decaps ≤ 2 mm with GND via | ✅ per the SDRAM / supply_vias stages |
| Power / clock width ≥ class | ⚠️ +2V5A fixed outside the field (0ba915a); the rest as before. As a literal rule: 438 Power and 30 Clock segments are narrower. Breakdown: 137 are BGA-field fan-out (0.1 mm by the field rule), 152 are pad stubs ≤ 1.5 mm at fine-pitch pins, 149 others. The others are low-current branches (pull-ups, camera rails at mA, VCORE jogs at 0.3–0.4 mm), **except +2V5A**: its decaps C59 / C60 reach balls G11 / L7 over 0.1 mm runs, ≈ 7 mm of them outside the field. DC drop is negligible, but ≈ 1 nH/mm sits between each decap and its ball. To fix: widen it where the field rule allows, and add a per-net current table that waives the rest |
| Motor / IMU zoning | — camera board, no motor or IMU |
| Hot loops | ✅ buck loops reviewed at placement (requirements.md, power section) |
| Thermal reliefs | ✅ zone defaults (spokes); no exposed thermal pads here |
| Mounting holes vs `cad/` | ✅ per placement record |
| Connectors at edges | ✅ |
| Test points | ✅ +2V5 now TP21 (bottom); TP4 = +2V5A. ⚠️ +1V8_FT and +3V3_CAM still have none (U7's internal 1V8 and a filtered camera rail; probe at their caps) |
| Fiducials | ✅ FID1–3 |
| Pin 1 / polarity | ⏳ silk pass |
| 3D check | ⏳ |
| Silkscreen: labels, board name / rev / date, no silk on pads, text ≥ 1.0 mm | ✅ with exception: 93 passive refs hidden (too dense for 1.0 mm text; parts stay on F.Fab / CPL). Name block on bottom. J5 legend still lists 4 / 7 / 8, which are unrouted |
| Outputs (Gerbers, drill, BOM / CPL, viewer) | — not produced: never export without an explicit go |
| Quiz | asked in the report of 2026-12-24; logged in `pcb/QUIZ_LOG.md` once answered |

## Scripts added or changed in this run (in `scripts/`)
| Script | Purpose |
|---|---|
| `sdram_prep6.py` | SDRAM stage prep: part moves, clock re-route, R51 / R56 shift, pull-up / decap / TP17 placement |
| `sdram_escape6.py` | SDRAM escape and fixed lanes (needs shapely) |
| `lanesolve.py` | Clearance-checked lane drawing: station steps, 45° jogs, length bumps |
| `supply_vias.py` | A via per supply pad, nearest legal spot |
| `stage_rest6a.sh` | Reproduces rest stage part a |
| `route_stage6.py` | New options: `NOVIA` (no-via boxes), `ESTRIP` (east-strip field vias) |
| `render_region.py` | `LAYERS=` filter, 1 mm ticks |
| `lanekit.py` | Shared fixed-lane kit: vias / lanes / stubs with clearance, hole and +2V5-trunk checks; nothing written for a failing item |
| `south_flash6.py`, `south_cfg6.py`, `south_initn6.py` | South steps 1, 2a, 2b (run in that order on the part-a board) |
| `j5_silk.py` | J5 TRIG/GPIO silk legend, J4 reference moved |
| `north_led6.py` | Charlieplex LED corner (re-net, D8 / D10 turn, R90 move, local L1 wiring); `--gnd` adds the L6-hop return vias after routing |
| `gen_lpf.py` | btn_user DRIVE=8 |
| `fr_subset.py` | Optional `XMX=` Java heap |
| `route_stage6.py` | Also `PADBOX=` (route only the pads in a box) |
| `uart_remove6.py` | D-6L-14: FTDI UART copper, TP18 / TP19 removed, U7 / U5 pads re-netted to unconnected |
| `link6.py`, `link6.sh` | LINK FPGA side (TX via HOLD, RX fixed lane, Pmod A rework, SPI) |
| `south_u7pins6.py` | U7 dog-bones + C96's +1V8_FT via move |
| `south_rest6.sh` | South part 1 + JTAG cluster (after `link6.sh`) |
| `gndret6.py` | GND return via next to every L1/L3 ↔ L6 signal via of the given nets (edge and mask-dam checks) |
| `vbus_clamp6.py`, `cs_escape6.py`, `r43_6.py`, `pg6.py`, `final6a.sh` | The three approved changes + CS_N + PG_3V3 (run `final6a.sh` after `south_rest6.sh`) |
| `prune6.py`, `jtag_west6.py` | Dangling-copper prune (T-junction and width aware); the R40–R42 west-move trial |
| `rast.py` | Opt-in `PASSZ=` lets the router cross named pours (experiment, not used by any committed step) |
| `u3fb6.py`, `pwrsav6.py`, `ee_cs6.py`, `r47_6.py`, `final6b.sh` | The four approved changes (run `final6b.sh` after `final6a.sh`) |

## Pre-order review fixes (2026-12-24, tag `rev-A` moved here)
- **Gateware: run `ft_clk` (FT2232H CLKOUT, 60 MHz, ball P11 = PR47C/LRC_GPLL0T_IN) through a PLL (EHXPLLL).** P11 is a dedicated PLL input, not a PCLK pin: used directly as a clock it reaches the clock tree through general routing (extra, variable delay). The PLL also lets you phase-shift the FIFO sampling clock to centre the 60 MHz data window.
- **FT2232H EEPROM:** already matches FTDI's reference circuit, no change: U8 DI direct to EEDATA, DO → R45 2.2k → EEDATA, R46 10k DO → +3V3, R47/R48 10k on CS/CLK. (The review's "missing pull-up" was a reviewer error: it looked at EE_DATA, the pull-up is on EE_DO.) Bring-up: program the blank 93LC56B with FT_Prog, channel A = 245 FIFO, before sync-FIFO mode works.
- **LPF:** `cam_sioc` / `cam_siod` now `OPENDRAIN=ON` (`gen_lpf.py`); R65/R66 2.2k pull up to +2V8 (U4), so the camera's SCCB pins never see 3.3 V.
- **J3 silk:** arrow + "CAM" (module stands up past the top edge, lens out) and "3V3" / "PWDN" at the pin-1 / pin-18 ends (`j3silk6.py`). ⏳ Still confirm with a real module that its 3V3 pin reaches the "3V3" end when it stands up (D24 item 2); if not, it must hang down instead: the end labels win.
- **ERC 0:** removed the empty cap slot in `fpga_cfg.kicad_sch` (two 2.54 mm wire stubs on +3V3 / GND labels, `erc_stubs6.py`).
- Gates: DRC 0 errors, parity 0, 0 unconnected, ERC 0, viapad 0/0/0. Fab files re-exported (`fab_export6.sh`).
