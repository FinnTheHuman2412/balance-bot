# ecp5-cam status: 6-layer routing (autonomous run, updated 2026-12-23, after the south group)

Branch `ecp5-cam-power`. Nothing exported and nothing ordered. The full records, with alternatives and costs, are in `requirements.md` under "6-layer migration" and "6-layer routing". This page summarises them. **Stopped before the pre-export review and the quiz, as instructed.**

## Review pictures (local, in `review/`; `*.png` is git-ignored)
| File | What it shows | Re-render |
|---|---|---|
| `review/sdram_6layer.png` | SDRAM bus between the field and U10: L1 red, L3 green, L6 blue; SDRAM_CLK highlighted (TP17 is the bottom pad on its L6 run) | `scripts/render_region.py ecp5-cam.kicad_pcb review/sdram_6layer.png 4 16 37 44 SDRAM_CLK` |
| `review/rest_east_6layer.png` | East side: Pmod A on L3 to J4 (highlighted) | `scripts/render_region.py … 40 6 72 42 PMODA_1,…` |
| `review/south_6layer.png` | South: flash lanes to U6, CCLK / R26 at the driver, CFG straps, INITN (highlighted) | `scripts/render_region.py ecp5-cam.kicad_pcb review/south_6layer.png 18 29 58 43 CCLK,FLASH_CLK,…,CFG_0,CFG_1,CFG_2,INITN` |
| `review/floorplan_6layer.png` | Board outline and parts, BGA field, one arrow per bus | `scripts/render_escape6.py ecp5-cam.kicad_pcb review/floorplan_6layer.png` |
| `review/fanout_6layer.png` | The BGA field and band | `scripts/render_region.py ecp5-cam.kicad_pcb review/fanout_6layer.png 26 15 55 42` |
| `review/fifo_l1l3l6.png`, `review/l4_power_6layer.png` | FIFO stage; L4 power | (unchanged from the last update) |

(Run every script with the python that has pcbnew + shapely + matplotlib.)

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

## Open: what is left (45 nets, 76 unconnected items, all Default class)
| Group | Nets | State |
|---|---|---|
| South, rest (**B-SOUTH-1**, time-boxed) | DONE, PROGRAMN, JTAG_TCK / TDI / TDO / TMS, TCK_GATE_IN, TCK_OE_N, EE_CLK / CS / DATA, FT_PWRSAV_N, FT_RESET_N, FT_REF, PG_3V3 (+ INITN → TP8) | The router can't find exits from U7's 0.5 mm pins or U2 / U3's PG pins. Freerouting ran out of Java heap (5.5 min), as on 4 layers. Needs lanes, plus two reworks, see requirements.md |
| LINK | 6 + 6 `_C` | Not started. Analysis below: **needs your decision on Pmod B first** |
| Pmod B | 8 | Not started |
| North: LED0–3, BTN_USER, FTDI UART ×4 | 9 | Not started |

**Why LINK and Pmod B collide** (the measurements behind the question I'm asking you):
1. **One exit for both buses.** All 14 balls (LINK L14…N16, Pmod B K12…M16) sit in the field's east corner, rows F–N, columns 12–16. That corner is their only way out:
   - north of y 30 on L3 sit Pmod A's 8 lines;
   - L1 is crossed by Pmod A's two diagonals to its strip vias;
   - FIFO_D0–D3 hold y ≥ 31.75 on L1.
2. **Usable exits: about 7.**
   - L1: 2 lines (y 30.8 / 31.2, between Pmod A's vias and FIFO_D0);
   - L3: 3 lanes (y 30.8 / 31.2 / 31.6);
   - L6: 2 lines (a diagonal under the +2V5A trunk, then y 32.1 / 32.5).
3. **East of the field, a second fence.** To reach R80–R85 (x 65, y 47–58), LINK must cross a row of power vias at y ≈ 45 (GND 60.5, VBUS_F 62.5 / 63.5, +3V3 64.4). The gaps hold 3 + 2 = **5 lines**: one short of LINK's 6 even with Pmod B gone. One stitching via (GND (60.5, 44.89) or +3V3 (59.63, 46.14)) has to move.
4. **Pmod B on top of LINK doesn't fit.** Pmod B's 8 lines would also have to cross LINK's north–south path on its way to J5 (x 66.9–69.4, y 31–38.6). Those exits don't exist.

## Still to do before export
1. Close the open groups (above).
2. **Return vias still missing:** the 4 clock vias with no legal spot; 5 FIFO vias (listed in requirements.md). CCLK no longer needs one: it stays on L1 / L3.
3. Silk pass: the bus 0R row's reference fields overlap.
4. **Pre-export review + quiz (CLAUDE.md teaching rule 2):** not started, as instructed.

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
| `route_stage6.py` | Also `PADBOX=` (route only the pads in a box) |
