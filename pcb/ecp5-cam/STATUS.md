# ecp5-cam status: 6-layer move and routing (autonomous run, 2026-12-22)

Branch `ecp5-cam-power`. Nothing exported and nothing ordered. The full records, with alternatives and costs, are in `requirements.md` under "6-layer migration" and "6-layer routing". This page summarises them.

## Review pictures (local, in `review/`; `*.png` is git-ignored)
| File | What it shows | Re-render |
|---|---|---|
| `review/floorplan_6layer.png` | Board outline and parts, BGA field, one arrow per bus coloured by status (green done, orange open, red blocked) | `scripts/render_escape6.py ecp5-cam.kicad_pcb review/floorplan_6layer.png` |
| `review/fanout_6layer.png` | The BGA field and band: L1 red, L3 green, L6 blue | `scripts/render_region.py ecp5-cam.kicad_pcb review/fanout_6layer.png 26 15 55 42` |
| `review/fifo_l1l3l6.png` | The FIFO stage (all 15 nets highlighted) | `scripts/render_region.py … 26 28 60 50 FIFO_D0,…` |
| `review/l4_power_6layer.png` | L4 power: +3V3 plane, +1V1 and +2V5 islands | `scripts/render_l4.py` |

(Run every script with the python that has pcbnew + shapely + matplotlib.)

## Done (each committed with DRC + gates)
| Commit | Step | Gates |
|---|---|---|
| `611171f` | 1: SDRAM pin-swap rule in CLAUDE.md; router field vias | — |
| `4577314` | 2: 6 layers, JLC06161H-3313E stackup (1.6504 mm), rules, net classes; terminations re-derived (R51 22R, R61 33R) | DRC 0, parity 0 |
| `f17b0c5` | 3: +2V5 trunk → L4 island; `zsolve.py` field solver | DRC 0, no Power opens |
| `ac7d52d` | 4: USB pair at 90 Ω (0.18 / 0.32 coupled), skew 0.000 mm; 5 clock return GND vias | DRC 0, USB OK |
| `89ee3b3` | 5a: router on 3 layers; bank-3 ball reassignment (22 balls, LPF only) | ERC unchanged, DRC 0, parity 0 |
| `cd6d69e` | FIFO stage: 15/15 nets on L1/L3/L6; +2V5 neck widened to 1.8 mm; 5 FIFO GND return vias | DRC 0, parity 0, 191 unconnected (all Default) |

Every gate run: DRC 0 errors, schematic parity 0, no unconnected Power / Clock / USB item, via-in-pad 0/0/0. ERC shows only the 2 pre-existing `unconnected_wire_endpoint` warnings.

## Decisions taken on my own (your instruction 3), each with alternatives in requirements.md
- **D-6L-3a / 3b:** only the +2V5 trunk east of x 39.2 moved into an L4 island. As islands, +2V8, +3V3_CAM and +2V5A opened 4 Power joins or sealed +3V3 pockets, so they stay on L6.
- **D-6L-4a / 4b, E-6L-1:**
  - USB at 0.18 mm coupled / 0.20 mm uncoupled, under the 0.2 mm house width for impedance only;
  - clock GND vias placed where legal. 4 spots couldn't be served; they're listed.
- **D-6L-5a:** bank-3 balls reassigned (FPGA side and LPF only) so that the FIFO tips land in U7 pin order. Without it the FIFO routed 7/15; with it, 15/15.
- **D-6L-6a:** the FIFO vias were splitting the +2V5 island, so its neck was widened 1.0 → 1.8 mm and vias were allowed along its south edge only. That leaves ≥ 0.95 mm of copper: never necked.
- **D-6L-6b:** FIFO GND return vias. 5 served, 4 are dog-bones (the GND balls carry the return), 5 not served (slow control lines or the pull-up branch; listed).
- **Router, not Freerouting, for the remaining nets** (a deviation from the guide's routing step 3). Freerouting doesn't know the 0.10 mm BGA_FIELD rule: on 4 layers it flagged every finger and ran out of heap.
- **No FIFO length matching:** the D0–D7 skew is ≈ 0.1 ns against a 16.7 ns period.

## Open problems
1. **Camera, SDRAM and "rest" are not routed. One cause blocks all three: the 4-layer fan-out.**
   - Every outer ball leaves on a full-length L1 finger at 0.4 mm pitch, and parts or locked copper sit right at the finger tips:
     - **west:** C72, R25, R56, R51, R21 and their vias;
     - **north:** +2V8, CLK_25M, +1V1, the CLK_LANE / TOP_DROP areas, U12;
     - **east:** the perimeter decaps;
     - **south:** the FIFO branches.
   - No via fits near a tip, so a walled tip has no exit on any layer.
   - Trials: camera 11/26, SDRAM 7/38 (L1/L3) and 11/38 (L1/L3/L6), Pmod alone 4–5/16, CFG/flash/JTAG alone 3/17.
   - Each stage failed twice and was stopped under your rule, so nothing from them is on the board.
   - Single-net tests: 72 of 137 open nets fail even when routed alone, so the geometry blocks them, not the order. Routing alone: SDRAM 2/38, camera 14/26, CFG/flash/JTAG 10/18, LEDs 7/12, FTDI side 8/15, Pmod/LINK 24/28 (the table is in requirements.md).
2. **Proposal, needs your decision because it moves placed parts.** Full text in requirements.md, "camera, SDRAM and the rest".
   1. Fan-out redo for banks 2, 3, 6, 7 (and 8 where boxed in): outer ring on L1 with shortened, staggered fingers; rows 2+ dog-boned to L3, which is empty inside the field (one 0.10 mm track per channel).
   2. Open channels in the perimeter ring by moving decaps 1–2 mm (about +1 nH per mm, recorded per part). Move R25, R21 and C72 off the SDRAM corridor; R51 stays at its driver.
   3. Camera: put the +2V8 L1 run and the +2V8 L6 loop round J3 into L4, or move the 0R row ~1 mm north. Move U12 out of the SDRAM corridor.
   4. Route per area with channel reserves, so one stage can't wall off the next. Example: FIFO first blocked the CFG/flash/JTAG exit.
   - Ready for it:
     - the SDRAM ball maps `pinmap/bank6_addr.map` and `pinmap/bank7_dq.map`, which put each layer's tips in U10-pin order (marked PROPOSED, not applied);
     - `scripts/fingers_to_l3.py`, which moves the SDRAM L6 fingers to L3 so the bus references L2 as the spec asks.
3. **Return vias still missing:**
   - SDRAM_CLK and CCLK (deferred to the SDRAM stage);
   - 4 clock vias with no legal spot;
   - 5 FIFO vias.
   - All listed in requirements.md.
4. **Not started:** the pre-export review and the quiz (CLAUDE.md teaching rule 2). Both come after routing closes.

## Scripts added this run (in `scripts/`)
| Script | Purpose |
|---|---|
| `zsolve.py` | Impedance field solver |
| `power_l4.py` | Move power trunks into L4 islands |
| `widen_l4.py` | Widen an existing L4 island |
| `render_l4.py` | Render the L4 power layer |
| `usb6.py` | USB pair route at 90 Ω |
| `clk_gnd_vias.py` | Return GND vias (`--fifo` mode for the FIFO) |
| `reassign.py` | Within-bank ball reassignment (schematic labels + board re-net) |
| `route_fifo6.py` | FIFO stage route |
| `fingers_to_l3.py` | Move SDRAM L6 fingers to L3 |
| `render_region.py` | Render a board region by layer |
| `render_escape6.py` | Escape floorplan render |

`route.py` / `rast.py` now route on three layers, with these new options:
- `band_margin`;
- `turn_cost`;
- `via_block`;
- `band_dirs` (off by default).
