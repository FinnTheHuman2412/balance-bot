# ecp5-cam status: 6-layer routing (autonomous run, updated 2026-12-23)

Branch `ecp5-cam-power`. Nothing exported and nothing ordered. The full records, with alternatives and costs, are in `requirements.md` under "6-layer migration" and "6-layer routing". This page summarises them. **Stopped before the pre-export review and the quiz, as instructed.**

## Review pictures (local, in `review/`; `*.png` is git-ignored)
| File | What it shows | Re-render |
|---|---|---|
| `review/sdram_6layer.png` | SDRAM bus between the field and U10: L1 red, L3 green, L6 blue; SDRAM_CLK highlighted (TP17 is the bottom pad on its L6 run) | `scripts/render_region.py ecp5-cam.kicad_pcb review/sdram_6layer.png 4 16 37 44 SDRAM_CLK` |
| `review/rest_east_6layer.png` | East side: Pmod A on L3 to J4 (highlighted) | `scripts/render_region.py … 40 6 72 42 PMODA_1,…` |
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

## Open: blocker B-REST-1 (time-box hit, 2 h)
The greedy router can't close the rest of the "rest" stage:

| Group | Nets | Best trial | Why |
|---|---|---|---|
| Pmod B | 8 | 5/8 (8 orders / cost variants) | Each line routes alone, so the problem is order. At J5 the bank-3 half (1, 2, 9, 3) has to interleave with the bank-2 half (7, 8, 10, 4) |
| LINK | 6 + 6 `_C` links | 7/12 | Lines detour round the R80–R85 column and wall each other off |
| North: LED0–3, BTN_USER, FTDI UART | 9 | 2/9 with 27–44 mm detours (not kept) | Crowded corridor north-east of the field |
| South: CFG, CCLK, INITN, DONE, PROGRAMN, FLASH_*, JTAG_*, TCK_*, EE_CLK / CS / DATA, PG_3V3, FT_PWRSAV_N | ~25 | 2/12 | The config fan-out ends at y 39.2 against U7's top pins and the FIFO bus |

- **These include Power / Clock opens.** The 10 opens are U6's +3V3 / GND / FLASH_CLK, CCLK, and the five CFG / flash pull-ups (R21, R23, R25, R29, R32). Those pull-ups are still parked off the board (x 94–104), so the "no Power / Clock open" gate stays red until the south group closes.
- **Proposed next step** (the method that closed the SDRAM):
  1. Draw Pmod B and LINK as fixed lanes with `lanesolve.py`, Pmod B's bank-3 half on L1 at J5.
  2. Plan the south group's channels between U7's pins and the FIFO bus by hand, then draw them.
  3. Place the parked pull-ups in what's left.
  4. Run the north group last, with a corridor hold.

## Still to do before export
1. Close B-REST-1 (above).
2. **Return vias still missing:** CCLK (with the south group); the 4 clock vias with no legal spot; 5 FIFO vias (listed in requirements.md).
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
