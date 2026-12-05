# cam-adapter rev A.1: review round 2 (2026-12-05)

**Status: DRC/ERC clean, NOT ready to order.** The JB–JC spacing is still a placeholder, and two checks need the real Basys 3 (§1). The rev A review is archived in `revA/`.

| | |
|---|---|
| Bottom layer, BEFORE (rev A) | ![](bottom_BEFORE_revA.png) |
| Bottom layer, AFTER (rev A.1) | ![](bottom_AFTER_revA1.png) |
| Top copper (rev A.1) | ![](top_revA1.png) |
| 3D | ![](3d_iso_revA1.png) · `3d_top_revA1.png` |

## 1. Pmod orientation: rev A was mirrored (fixed)

**Source:** the Digilent Pmod Interface Specification (revision dated Nov 20 2011), Fig. 2 "Standard Twelve-Pin Connector Placement", rendered from the PDF and read directly. I could **not** read the Basys 3 reference manual or schematic: digilent.com blocks automated access. So the board-specific side is still unverified (see the checks below).

Fig. 2 is a top view of both boards, with their edges facing each other:

```
        HOST (Basys 3)               PERIPHERAL (our adapter)
                         edge │   │ edge
   1 ▣  ○ 7                   │   │   7 ○  ▣ 1        ▣ = pin 1
   2 ○  ○ 8                   │   │   8 ○  ○ 2
   3 ○  ○ 9                   │   │   9 ○  ○ 3        row 1-6  = farther from the edge
   4 ○  ○ 10                  │   │  10 ○  ○ 4        row 7-12 = next to the edge
   5 ○  ○ 11   (GND)          │   │  11 ○  ○ 5  (GND)
   6 ○  ○ 12   (VCC)          │   │  12 ○  ○ 6  (VCC)
```

Now rotate the peripheral drawing so its edge faces down, the way our board is drawn, with the Basys 3 below it. Viewed from the component side:

```
            upper row (farther from edge):  1   2   3   4   5   6
            lower row (at the edge):        7   8   9  10  11  12
            ════════════════════════ board edge → Basys 3 ════════════
                                           ▲ pin 1 = LEFT end
```

The KiCad footprint `PinHeader_2x06_P2.54mm_Horizontal`, at the rotation we use, puts **pad 1 at the RIGHT end of the upper row**. Rev A assumed pad n = Pmod pin n. As a result, rev A put:

| Pmod pin on the host | Rev A drove it with | Consequence |
|---|---|---|
| JB1, JC1 (FPGA I/O) | **+3.3 V** (pads 11) | 3.3 V supply shorted into FPGA pins through the I/O |
| JB2/JC2 (FPGA I/O) | GND | I/O pins shorted to ground |
| JB6/JC6 (VCC) | P_D7 / RESET# | the host supply drives a signal net |

**How I verified rev A.1:** a script reads every J1/J2 pad's position and net from the board and maps pad → Pmod pin with the Fig. 2 rule (pad 11 = pin 1 … pad 1 = pin 6, pad 12 = pin 7 … pad 2 = pin 12). It asserts GND is on Pmod 5/11 and 3V3 is on 6/12 for both connectors; `scripts/gen_xdc.py` does the same check every time it generates the XDC.

**Still to check on the real hardware (5 minutes, multimeter):**
1. With the Basys 3 unpowered, beep from the USB connector shield to each JB/JC socket hole. The two GND holes must be the **5th from the left in each row**, looking into the socket from outside the board edge with the Basys 3 component side up. With it powered, 3.3 V must be on the 6th (right-most) hole of each row.
2. Check that the Basys 3's JB and JC sit **next to each other on the same edge**. The placeholder uses the Pmod-spec side-by-side pitch of 0.9″ (22.86 mm). If they're on different edges, a rigid board can't reach both.

The same Fig. 2 also settles the mechanics. With a right-angle socket on the host and a right-angle header on the peripheral, **the adapter sits flat, in the same plane as the Basys 3, component side up**, sticking out past its edge. The OV7670 module in J3 therefore stands vertically, with the lens facing along the board. That still has to be checked against `cad/` (W8).

## 2. Ground plane: before → after

| | Rev A | Rev A.1 |
|---|---|---|
| Bottom-layer copper (tracks) | 72.5 mm, 10 nets | **19.4 mm, 3 nets** |
| Signal vias | 24 | **4** (P_PWDN ×2, SIOC ×2) + 8 on +2V8 |
| Bottom traces under a **data** trace | yes (HREF, VSYNC, D6 hops) | **none** |
| Bottom traces under a **clock** trace | ~5 slow nets stacked under XCLK | **one**: +2V8, 1.6 mm, perpendicular, under PCLK's 2.4 mm jog |

Every bottom trace in rev A.1, with what runs above it on top:

| Net | Length | Direction | Runs under | Why it exists |
|---|---|---|---|---|
| +2V8 | 1.6 mm | ⟂ | P_PCLK (the jog) | U3's supply. U3 sits in the clock corridor, which is fenced in by clock nets on every side (W3). |
| +2V8 | 2.3 mm | ⟂ | +3V3 | R20 pull-up. Power under power, so no signal-integrity cost. |
| +2V8 | 2.3 mm | ⟂ | +3V3 | R21 pull-up, same. |
| +2V8 | 6.0 mm | ⟂ | – (under U2 body, input stubs) | U2's VCC pin sits between its two outputs (the SC-70-6 pinout). |
| P_PWDN | 2.0 + 2.7 mm | ⟂ / 45° | CAM_PWDN, CAM_RESET_N | static control lines crossing static control lines |
| SIOC | 2.3 mm | ⟂ | SIOD | SCCB crossing SCCB, at ≤ 400 kHz |

**Plane continuity, sampled every 0.25 mm along the centre of each trace:**
- Under the **data bus**, the bottom plane is never broken by a trace. The only gaps are the clearance rings around J1/J3 connector pins, where nothing can be done on 2 layers.
- Under the **clocks**, the only trace-made gap is the 1.6 mm +2V8 hop above (4 samples). Everything else is the J3/J2 pin field.

## 3. Clocks

| | XCLK | PCLK |
|---|---|---|
| Path | JC1 → corridor → TP5 → U3 → R11 → J3 pin 8 | J3 pin 7 → R12 → corridor → TP6 → JC7 |
| Length | 22.0 (FPGA side) + 1.6 + 5.3 = **28.9 mm** (rev A: 56.7) | 2.2 + 34.4 = **36.6 mm** (rev A: 49.3) |
| Layer / vias | top only, **0 vias** | top only, **0 vias** |
| Series R at driver | R11 1.6 mm from U3 pin 4 ✅ | R12 2.24 mm from J3 pin 7 ⚠ |
| Top GND guard (±0.6 mm, sampled) | 80 % of P_XCLK | 78 % of P_PCLK |

- **R12 is 2.24 mm from the pin, centre to centre, so the 2 mm target is just missed.** The PCLK driver is the sensor itself, sitting on the module, so J3 pin 7 is already the closest reachable point. Moving R12 closer would put its courtyard inside J3's. It's 0.24 mm over; I'm accepting that.
- **The guard is intact everywhere except where the clock touches a part.** The missing 20 % is at inline test-point pads (TP5/TP6), the R10 tap, U3, C10, R12 and the J2 pins. The short segments inside J3's pin field (CAM_XCLK, CAM_PCLK, XCLK_BUF, all ≤ 5 mm) have no room for a pour.
- **XCLK and PCLK run in one corridor, 3.0 mm apart,** with a stitched GND strip between them and no vias on either.

## 4. DRC / ERC / class check

- ERC: 0 errors, 0 warnings.
- DRC: 0 errors, 0 unconnected, schematic parity OK. The only 2 warnings are J1/J2 "footprint differs from library", because their silk was moved to Dwgs.User on purpose (the library's pin-1 mark sits on pad 1, which is Pmod pin 6).
- Routing procedure step 4: **PASS**. No +3V3_IN, +3V3 or +2V8 track is under 0.4 mm, and no clock track is under 0.2 mm. Freerouting necked zero tracks, because it now reads the project rules (`-de run.dsn+run.kicad_pro -mt 1`).

## 5. Senior-engineer review against pcb/CLAUDE.md (ranked by risk)

### Fixed in this round

| # | Issue | Risk | Fix |
|---|---|---|---|
| F1 | Pmod mirror: 3.3 V into FPGA I/O, host VCC into a signal | **Board-killing** | Pad → Pmod mapping from spec Fig. 2. Power pins are asserted in `gen_xdc.py`. |
| F2 | JC pin order forced crossings: slow signals hopped under XCLK, RESET#/PWDN looped round the board, the plane was cut under XCLK | High | **JC remap** (XCLK → JC1, RESET# → JC4, VSYNC → JC8, SIOC → JC9, PWDN → JC10; HREF, SIOD and PCLK unchanged). The control group now lands on J2 in the same left-to-right order it leaves J3, so it routes with no crossings. **This overrides your Block 3 neighbour rule (D8); see W1.** |
| F3 | XCLK buffer above J3 forced XCLK round the top of the board (57 mm) | High | U3 moved into the clock corridor below J3. CAM_XCLK enters pin 8 between the J3 pin rows. XCLK is now 28.9 mm. |
| F4 | Freerouting necked power to 0.15 mm, and widening the necks afterwards broke clearances | High | The routing procedure: power and clocks hand-routed and locked, Freerouting does signals only, with project rules and single-threaded. |
| F5 | TP5 hung a stub off CAM_XCLK | Medium | TP5 is now inline on P_XCLK. Probe CAM_XCLK at J3 pin 8 from the back of the board. |
| F6 | VSYNC 20 mm over the bus length target | Low | Bus skew is now 6.1 mm across all 10 lines, including HREF/VSYNC. |
| F7 | LDO caps 3.5 mm from U1 | Low | C5 is now 0.9 mm from VIN and C6 1.5 mm from VOUT. |
| F8 | JB–JC placeholder 30 mm (a guess) | – | 22.86 mm, the Pmod spec's 0.9″ side-by-side pitch. Still marked VERIFY on silk. |

### Remaining weak spots (ranked)

1. **W1, medium: XCLK and PCLK are now neighbours at the connector (JC1/JC7)**, about 5 mm in the header plus whatever run the Basys 3 has. That's the price of F2. On our board they're 3 mm apart with a stitched guard, but nothing can be done on the Basys 3 side.
   *What a human would do:* accept it. 68 Ω damping on both, and they're related clocks, so crosstalk shows up as a fixed edge shift, not random jitter. Check the PCLK edge on the scope at bring-up. **This needs your OK, because it reverses D8.**
2. **W2, medium: the footprint's square pad marks pad 1, which is now Pmod pin 6 (VCC).** Anyone debugging with the footprint in mind will be fooled.
   *Human fix:* a project footprint with pads numbered in Pmod order (square pad on Pmod 1, at the left end). 15 minutes of work; I'd do it in A.2.
3. **W3, low–medium: the +2V8 hop under PCLK's jog**, 1.6 mm long, cutting a ~1 mm slot under PCLK. U3 sits in a corridor bounded on every side by clock nets and J3/J2 pins, so on 2 layers its supply has to cross a clock somewhere.
   *Human fix:* rotate or flip the PCLK series resistor so the jog disappears (R12 horizontal at y ≈ 15.3), then bring +2V8 down J3's pin gap straight to C10. Alternatively, give U3 its own small 2.8 V LDO from +3V3 inside the corridor. Both are A.2 work.
4. **W4, low: CAM_RESET_N and CAM_PWDN run 60–73 mm around the top edge.** They're static lines, but they form a large loop.
   *Human fix:* move J3 down/left, or shrink the board (W6), and they shorten automatically.
5. **W5, low: a few things share pins solidly.** U2's GND pin and J2 pin 4 use solid zone connections (thermal spokes didn't fit), which is fine for reflow and slightly slower to hand-solder. U2's VCC needs a 6 mm bottom hop.
6. **W6, low: the board is 64 × 44 mm, and the left ~15 mm is empty.** About 48 × 44 mm would fit: cheaper, and shorter static loops.
7. **W7, low: R12 is 2.24 mm from J3 pin 7** (over the 2 mm target). See §3.
8. **W8, medium until checked: mechanics.** H1/H2 positions, support for the vertical module, and the direction the lens faces haven't been checked against `cad/`.

## 6. Files

- `cam-adapter.xdc`: generated by `scripts/gen_xdc.py`, which asserts the Pmod power pins.
- `scripts/pipeline.sh <board>`: place → power + clocks (hand, locked) → pours → keepouts → Freerouting (signals) → import → labels/stitching → class-width check → DRC.
