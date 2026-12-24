# Board 2: ecp5-cam (ECP5 FPGA + OV7670, 6-layer board since 2026-12-22, was 4-layer): requirements

Status: **Phase 2, layout.** Decisions D-BASE to D-LINK are made (§4, 2026-12-06). Blocks 1–6 ✅ approved (schematic complete, ERC 0/0, PDF `review/schematic_revA.pdf`). Schematic review done (§6), quiz logged. **Phase 2 (layout): placement approved, L-2 applied, routing in progress (§7).** ⏳ marks a fact that still has to be checked against a live source.

Contents: [1. Reference designs](#1-reference-designs) · [2. Requirements](#2-requirements) · [3. Cost](#3-jlcpcb-cost-2-3-and-5-boards) · [4. Decisions](#4-decisions) · [5. Schematic blocks](#5-schematic-blocks) · [Sources](#sources)

---

## 1. Reference designs

### 1.1 Comparison

| | **OrangeCrab r0.2.1** | **ULX3S (v3.x)** |
|---|---|---|
| Hardware licence | **CERN OHL v1.2** (gateware/software MIT). OSHWA-certified AU000015 | **"Modified MIT"**: MIT-style, plus the EMARD / RADIONA / FER logos must stay unmodified and visible on top silk |
| KiCad files | Yes, KiCad 5 format (`EESchema … Version 4`). Opens in KiCad 9 after conversion | Yes, KiCad 5 (started in KiCad 4) |
| FPGA | LFE5U-25F-**8MG285C** (or 85F) | LFE5U-85F-**6BG381C** (12/25/45/85F alternates) |
| Package / pitch | **csfBGA285, 0.5 mm pitch**, 10 × 10 mm, 118 I/O on the 25F | **caBGA381, 0.8 mm pitch**, 17 × 17 mm, 197 I/O on the 25F |
| Power in | USB-C VBUS or a 1-cell LiPo (BQ24232 charger) | 5 V from micro-USB US1 |
| Core 1.1 V | TLV62569 buck | TLV62569 buck |
| VCCAUX 2.5 V | NCP115 **LDO** from 3.3 V | TLV62569 buck |
| 3.3 V | (regulator not confirmed, schematic fetch was truncated) | TLV62569 buck, 2 A |
| DDR / RAM | 1.35 V DDR3L (TLV62569), 128/512 MB, x16 | 3.3 V **SDRAM** 16-bit, 32 MB (MT48LC16M16 or W9812G6KH etc.) |
| Config flash | W25Q128JV QSPI (WSON-8). The first 4 Mbit holds a bootloader | IS25LP128F QSPI (alt. W25Q128JVSIQ) |
| Clock | 48 MHz, 2520 oscillator | 25 MHz oscillator + external differential input |
| USB | **Directly to FPGA pins** (full speed, soft-core USB). No USB chip | **FT231X** USB-UART on US1, which also bit-bangs JTAG (slow). US2 goes direct to the FPGA for USB cores and DFU |
| JTAG | 0.1″ breakout pads | Through the FT231X, plus a 6-pin header J4 |
| Size | 22.9 × 50.8 mm (Feather), castellated | 94 × 51 mm |
| Layer count | not found in sources | not found in sources |

### 1.2 What matters for a JLCPCB 4-layer build

**Ball pitch decides it.** JLC's 4-layer limits are 0.09 mm trace/space, 0.15 mm drill / 0.25 mm via, and a 0.25 mm minimum BGA pad. Their own BGA guide works the 0.5 mm-pitch case and calls a trace between two 0.25 mm pads **"not manufacturable"**, because it needs 0.27 mm of gap and only 0.25 mm exists. At 0.5 mm you need via-in-pad (resin-filled and capped), which JLC lists as free only on **6–20 layer** boards. Its price on 4-layer is ⏳ not published.

At **0.8 mm pitch** a plain "dog-bone" fan-out works. Here is the arithmetic, so you can check it:

- A via in the centre of four balls is 0.8 × √2 / 2 = **0.566 mm** from each ball centre. With a 0.40 mm ball pad (r = 0.20) and a 0.2/0.45 mm via (r = 0.225), the copper gap is 0.566 − 0.20 − 0.225 = **0.14 mm**. JLC's minimum is 0.09–0.10 mm. ✅
- Between two adjacent pads there's 0.8 − 0.40 = 0.40 mm of gap. One 0.10 mm trace with 0.15 mm clearance on each side fits exactly. ✅
- ⏳ The 0.40 mm pad is a typical NSMD value for 0.8 mm pitch. Confirm it against Lattice's package drawing for the exact part.

### 1.3 Recommendation: base on ULX3S's architecture, draw our own schematic

1. **Package: copy ULX3S's choice, 0.8 mm caBGA.** Use the **LFE5U-25F-6BG256C** (caBGA256, 14 × 14 mm, 197 I/O, the same I/O count as BG381 on the 25F) unless you want 85F headroom. *Why:* this is the only package family JLC can fan out on 4 layers without paid via-in-pad. It's also the most forgiving BGA for a first build, and 197 I/O is far more than this board needs (~80).
2. **Power: copy the shared topology** (TLV62569 bucks, used by *both* designs). That's two independent designs agreeing, which is good evidence.
3. **SDRAM instead of DDR3L, like ULX3S.** *Why:* a VGA frame in RGB565 is 640 × 480 × 2 = **614 kB**, and even QVGA is 154 kB. The ECP5-25F has only **126 kB** of block RAM (1008 kbit), so any full-frame buffer needs external RAM. SDRAM runs at 3.3 V LVCMOS, needs no length-matched DQS groups or VTT termination, and is a far gentler first memory layout than DDR3L.
4. **Don't fork either design's files.** Use both as *reading material*, and draw the schematic fresh from the Lattice hardware checklist (FPGA-TN-02038).
   - *Why (licence):* deriving from ULX3S would oblige us to keep its logos on our silk. Deriving from OrangeCrab puts this board under CERN OHL v1.2's share-alike terms. Both are fine for personal use, but a fresh schematic carries neither obligation. Circuit *topology* (buck → rail) isn't what those licences protect; copied files and artwork are.
   - *Why (tooling):* both are KiCad 5 projects, so importing them means a format conversion, and our MCP workflow writes KiCad-10 schematics that already need a downgrade script. Mixing that in is a second source of breakage.
   - *Why (teaching):* you learn the board by drawing it.
5. **What to borrow from OrangeCrab:** the compact power section, the flash layout (bootloader region + user bitstream), and its small-board placement discipline.

---

## 2. Requirements

### 2.1 Purpose and scope

A single 4-layer board that carries an ECP5 FPGA, its power, configuration and programming, and the OV7670 camera interface from **cam-adapter rev A.2**. On the bench it replaces the Basys 3 + cam-adapter stack. Later it becomes the vision FPGA on the robot.

Out of scope for rev A: motor drivers, IMU and the battery input. Those stay on the balance-bot main board, and this board links to it through expansion headers (R-EXP).

### 2.2 Source facts (ECP5 datasheet FPGA-DS-02012 v3.4, checklist FPGA-TN-02038 v2.1)

| Fact | Value | Source |
|---|---|---|
| VCC (core), ECP5 | 1.045–1.155 V (1.1 V ±5 %) | DS Table 3.2 |
| VCCAUX | 2.375–2.625 V. Ramp ≤ 30 mV/µs between 0 and 3 V | DS Table 3.2, note 4 |
| VCCIO | 1.14–3.465 V per bank | DS Table 3.2 |
| Absolute max: VCCIO and any I/O pin | 3.63 V | DS Table 3.1 |
| Ramp rate, all supplies | 0.01–10 V/ms, monotonic | DS Table 3.3 |
| LVCMOS33 / LVCMOS25 bank VCCIO | 3.135–3.465 V / 2.375–2.625 V. **No 2.8 V standard** | DS Table 3.11 |
| Input above VCCIO | **Left/right banks:** low-impedance clamp, 18 mA typ at VCCIO + 0.5 V. **Top/bottom banks:** ±1 mA up to VIH(max) | DS §3.6, Table 3.5 |
| Power-up order (SPI master boot) | VCCIO8 must be above the flash's VIH **before** VCC or VCCAUX reaches POR. Otherwise hold PROGRAMN or INITN low until it is | DS §3.5 |
| VCC decoupling | 3 × 10 µF + 100 nF per pin | TN-02038 Table 3.1 |
| VCCAUX | **120 Ω @100 MHz ferrite** + 10 µF + 100 nF per pin | TN-02038 Table 3.1 |
| VCCIO[0–8] | 10 µF + 100 nF per pin. Unused bank: 1 µF. Busy bank: 22 µF | TN-02038 Table 3.1 |
| JTAG | TDI, TMS, TDO 4.7 k pull-up to VCCIO8. **TCK 4.7 k pull-down** | TN-02038 Table 6.1 |
| Config pins | PROGRAMN, INITN 4.7 k up. CSSPIN 4.7–10 k up (at the flash). MCLK 22–80 Ω series at the driver. CFG[2:0] 1–10 k to set the mode (MSPI = 010) | TN-02038 Tables 6.2/6.3 |

### 2.3 Requirements

**Board and process**
- **R1: 4-layer, JLCPCB standard FR-4, 1.6 mm, ENIG.** Stackup: L1 signal / L2 **solid GND** / L3 power / L4 signal.
  *Why 4 layers:* a 0.8 mm BGA's inner rings can only escape through vias to inner/back layers, and a solid GND plane directly under L1 gives every fast signal (PCLK, XCLK, SDRAM clock) a return path one dielectric away. *Why ENIG:* HASL leaves domed, uneven pads, and a BGA needs every pad flat or some balls won't touch the paste.
- **R2: 4-layer house rules must be added to `pcb/CLAUDE.md` before layout.** The guide only covers 2-layer (teaching rule 4: it's incomplete for this case, not wrong). Proposed: 0.2 mm trace/space generally, **0.10/0.10 mm inside the BGA field only** (JLC multilayer min 0.09). Vias 0.3/0.6 generally, **0.2/0.45 in the BGA field**. ⏳ Re-verify against the capabilities page at export.
- R3: Size **80 × 60 mm** (approved 2026-12-07; was ≤ 60 × 60, see §7), with 2–4 × M3 holes on a grid to be agreed with `cad/`.

**FPGA**
- R4: **LFE5U-25F-6BG256C** (caBGA256, 0.8 mm). ⏳ LCSC/JLC stock unconfirmed, see §3.
- R5: Every VCC, VCCAUX and VCCIO pin decoupled per §2.2. Per D-SIDE, the caps go on the **top side at the BGA perimeter** under the five conditions in §4, with unpopulated back-side fallback pads under the BGA.
  *Why:* the ball's via is the only way out, so a cap on the opposite side has the shortest possible loop (≈ board thickness), shorter than anything on top could reach around the ball field.

**Power** (input → rails)
- R6: Input is **5 V from USB-C** (bench) **or from a 5 V pin on the expansion header** (robot), combined by an ideal diode or Schottky OR so the two can't back-feed each other. Add a polyfuse and TVS on USB VBUS.
- R7: Rails:
  | Rail | Regulator | Load | Why this way |
  |---|---|---|---|
  | +3V3 | TLV62569 buck, 2 A | VCCIO banks, flash, SDRAM, USB chip, oscillator, camera module | Biggest load. A buck stays cool where an LDO from 5 V would burn ~1.7 V × I |
  | +1V1 | TLV62569 buck | VCC core | Core current is hundreds of mA. An LDO from 3.3 V would waste 2/3 of the power |
  | +2V5 | ~~LDO from +3V3~~ → **TLV62569P buck** (as ULX3S), then a 120 Ω ferrite to VCCAUX | VCCAUX only | Changed in Block 1: the VCCAUX ramp limit (R9) is easy to break with a fast LDO, while this buck's soft-start is specified. Reusing the same part also saves a ~$3 extended-part fee. Details in §5 |
  | +2V8 | LDO from +3V3 | Camera-side buffers and SCCB pull-ups (as cam-adapter) | Same job as on rev A.2 |
- R8: **Sequencing: +3V3 first. +1V1 and +2V5 are enabled by +3V3 power-good** (or an RC on EN).
  *Why:* §2.2 says VCCIO8 (the flash's 3.3 V bank) must be up before core/aux reach POR, or the FPGA tries to read the flash while the flash still sees its pins as low. Chaining the enables meets the rule in hardware instead of relying on luck.
- R9: VCCAUX soft-start keeps the ramp ≤ 30 mV/µs (2.5 V over ≥ 83 µs). ✅ Met by the buck's 900 µs soft-start (§5).
- R10: VCCIO assignment: all banks 3.3 V except as decided in D-CAM (§4).

**Configuration and programming**
- R11: **QSPI flash, 128 Mbit** (W25Q128JVSIQ in **SOIC-8**, not WSON), boot mode **MSPI (CFG = 010)**.
  *Why SOIC:* its leads are visible, so JLC doesn't need to X-ray it and you can rework it with an iron. WSON has a hidden pad.
- R12: Config pin pull-ups/downs per TN-02038 (§2.2), with MCLK's series resistor at the FPGA.
- R13: **USB-C → USB-to-JTAG + UART bridge** (D-USB, §4). Default: **FT2232H**, channel A = MPSSE JTAG (supported by openFPGALoader), channel B = UART to the FPGA.
- R14: **JTAG also on a header** (2 × 5, 1.27 mm, or 1 × 6 0.1″ with VCCIO8 + GND), as the checklist recommends.
  *Why:* if the USB bridge has a fault, this is how you still talk to the FPGA.
- R15: PROGRAMN push-button (reload from flash) and a **DONE LED**.

**Clock**
- R16: **25 MHz, 3.3 V CMOS oscillator** into a dedicated clock-input pin (**C8 = PCLKT1_0**, bank 1, see decision B2-1). Decouple it per the checklist §10.
  *Why 25 MHz:* the ECP5 PLL makes the 24 MHz XCLK (and an SDRAM clock) from it, and it matches ULX3S, so its example gateware and constraints can be reused.

**RAM (optional, fitted by default)**
- R17: **16-bit SDR SDRAM, 32 MB, 3.3 V, TSOP-II-54** (W9825G6KH-6 class, ⏳ JLC stock). All on one 3.3 V bank. Address/control as a group, DQ as a group, the SDRAM clock routed point-to-point with a series resistor at the FPGA. Lengths matched within ~10 mm (the same argument as the camera bus: at ≤ 133 MHz, matching is about timing margin, not impedance).
- R18: Can be left unfitted (DNP) without breaking anything else. *Why:* if JLC stock or cost is a problem, rev A still works for streaming without a frame buffer.

**Camera interface (reused from cam-adapter rev A.2)**
- R19: **18-pin (2 × 9) OV7670 breakout header**, the same as rev A.2 (D1, D6). The module powers itself from +3V3.
- R20: **Level shifting as rev A.2 D4 (option C)**, unless D-CAM changes it: FPGA→camera (XCLK, RESET#, PWDN) through 74LVC buffers at 2.8 V. Camera→FPGA direct into a **3.3 V** bank (camera VOH ≥ 0.9 × 2.8 = 2.52 V > LVCMOS33 VIH 2.0 V). SCCB pull-ups **2.2 kΩ to 2V8** (D9), DNP-able.
- R21: **Held off during configuration** (D10): pull-down on RESET#, pull-up on PWDN, before the buffer.
- R22: **XCLK and PCLK: series R at the driver** (68 Ω to start, D7). XCLK and PCLK never neighbours (D19), each routed short on L1 over the unbroken L2 GND, with a GND guard.
- R23: **PCLK on a clock-capable input** (**A7 = PCLKT0_0**, bank 0, see the Block 2 bank plan). D[7:0], HREF and VSYNC on the same bank, length-matched within 10 mm, with 0 Ω placeholders (D8).
- R24: **Camera on a top or bottom bank** (not left/right).
  *Why:* if a camera pin ever sees voltage before its bank's VCCIO is up, top/bottom banks limit leakage to ±1 mA, while left/right banks clamp hard (§2.2). That's cheap insurance even with the 3.3 V default.
- R25: The camera faces away from the board's connectors, and the module is mechanically supported (lesson D24).

**Expansion and user I/O**
- R26: **2 × Pmod-compatible 2 × 6 headers** (3.3 V), plus a **robot link header with SPI (SCK, MOSI, MISO, CS), UART (TX, RX), +5V_EXT in and GND** (D-LINK). +5V_EXT enters through D2 in the power block.
  *Why Pmod:* the cam-adapter and Basys 3 already speak it, so the existing XDC knowledge and peripherals carry over.
- R27: **LEDs:** power (+3V3), DONE, and 4 user LEDs. 1 user button. All LEDs ≤ 2 mA (high-efficiency parts, 1 k-ish resistors). *Why:* indicators don't need to be bright, and every mA on +3V3 is heat in the buck.

**Test points** (CLAUDE.md "Test points")
- R28: TP on **+5V_IN, +3V3, +1V1, +2V5, +2V8**. **GND × 3** (power corner, BGA, camera). **XCLK** (sensor side), **PCLK**, **SIOC, SIOD, VSYNC**, **SDRAM CLK**, **UART TX/RX**, **DONE, INITN**.
  *Why DONE/INITN:* when a board doesn't configure, those two pins tell you whether the flash read failed (INITN low) or the bitstream never finished (DONE low), and that's the first branch of every ECP5 bring-up flow.

**Assembly and documentation**
- R29: JLC **Economic** PCBA, **top side only** (D-SIDE; back-side pads stay empty). 3 fiducials, an LCSC number on every part, and leaded or visible-joint packages wherever a choice exists (only the BGA is X-rayed).
- R30: Silk: every connector and pin named, pin-1/polarity marks, `ecp5-cam rev A`, date, `balance-bot`.

---

## 3. JLCPCB cost: 2, 3 and 5 boards

**What's confirmed** (fetched 2026-12-06):
- JLC's PCBA price page (updated 2026-10-22) and capabilities page.
- Part prices from the local JLC parts database (snapshot 2026-12-05): ECP5-25F **C1521614, $15.29, 153 in stock**. FT2232HL **C27882, $11.83**. W9825G6KH-6 **C62246, $5.63**. W25Q128JVSIQ **C97521, $2.57 (basic)**. TLV62569PDRLR **C398364, $0.16**.

**Not confirmed:**
- The bare 4-layer PCB price.
- That JLC's bare-PCB minimum is 5 pieces. I believe it is, and that you can assemble just 2 or 3 of them (Economic PCBA allows "2–50 pcs"), but I found no page that says so.

Assumptions: ~60 × 60 mm, 4-layer, ENIG, **Economic PCBA, top side only** (D-SIDE). You hand-solder the through-hole headers.

| Item | Basis | 2 boards | 3 boards | 5 boards |
|---|---|---:|---:|---:|
| Bare PCB (5 made regardless ⏳) | no published price | 15–45 | 15–45 | 15–45 |
| Setup (Economic) | $8.18 | 8.18 | 8.18 | 8.18 |
| Stencil (Economic) | $1.53 | 1.53 | 1.53 | 1.53 |
| Extended-part feeder loading | ~16 unique extended × $3.07 | 49.12 | 49.12 | 49.12 |
| X-ray (one BGA per board) | $1.64 each | 3.28 | 4.92 | 8.20 |
| SMT joints | ~700/board × $0.0016 | 2.24 | 3.36 | 5.60 |
| Parts | ≈ $40/board (FPGA 15.29, FT2232HL 11.83, SDRAM 5.63, flash 2.57, rest ≈ 4.7) + ≈ $3 attrition | 83 | 123 | 203 |
| Shipping (DHL/FedEx, typical) | | 15–30 | 15–30 | 15–30 |
| **Total** | | **≈ $177–222** | **≈ $220–265** | **≈ $305–350** |
| **Per board** | | **≈ $89–111** | **≈ $73–88** | **≈ $61–70** |

Import duty/VAT is extra. **The fixed costs (≈ $75–105 for setup, feeders, PCB and shipping) don't change with quantity**, so 3 boards cost only ~$43 more than 2, and the third is your spare if you damage one during bring-up. **My recommendation: 3.**

Changes since the Phase 0 estimate: the FT2232HL is $11.83, not ~$6. The ECP5 is cheaper at LCSC ($15.29) than at DigiKey ($21.78). Net effect ≈ +$0.

**Update 2026-12-22: 6 layers.** Your quote in JLC's tool: **JLC06161H-3313E, 6 layers, 80 × 60 mm, 5 pcs, 1.6 mm (JLC states 1.6504 mm finished), 1 / 0.5 oz, ENIG, ±10 % impedance control: $49.10 bare PCB, + ~$26 shipping.**
- This replaces the "Bare PCB 15–45" row above. The 4-layer row was never quoted; at the top of that range the move costs ≈ $4–34 per order (≈ $1–7 per board of 5), plus the shipping, which is now quoted, not typical.
- Why we paid it: the 4-layer BGA escape didn't close (§7, Stage 3: SDRAM 28 of 38 nets, FIFO 4–10 nets stranded in every order). A second signal layer next to GND, plus power moving off the signal layers, is the fix; see "6-layer migration" in §7.
- Board size: the quote is for the real outline (80 × 60), not the 60 × 60 estimate above.

**⏳ Before ordering:** 153 ECP5s in stock is a snapshot. Check stock on the day, because if it falls short JLC's global sourcing adds days and fees.

---

## 4. Decisions

### ✅ Made (2026-12-06)

- **D-BASE:** ULX3S architecture, fresh schematic (§1.3).
- **D-FPGA:** LFE5U-25F-6BG256C (LCSC C1521614).
- **D-USB:** FT2232H (LQFP-64, C27882). Channel A MPSSE JTAG, channel B UART.
- **D-CAM:** camera bank at 3.3 V + 2.8 V buffers, exactly as rev A.2 (R20).
- **D-RAM:** SDRAM fitted.
- **D-SIDE:** caps on the **top side**, conditional on being electrically acceptable (analysis below, verdict: acceptable with five conditions).
- **D-LINK:** robot header with SPI + UART + 5 V in (R26).

### D-SIDE analysis: top-side BGA decoupling for a 25F at our speeds

**What the caps are for.** The FPGA's supply current changes in steps (logic toggling, bursts of I/O). A capacitor only supplies those steps as fast as the inductance between it and the ball lets current flow (V = L·di/dt). So what decides top vs bottom is the **loop inductance** from the cap to the ball.

**Budget for VCC (core).** The rail must stay within 1.045–1.155 V. Block 1's divider tolerance already uses up to ±33 mV of that (worst case 1.068–1.132 V, see §5), which leaves **≈ 20 mV for ripple and transients**. Assume a 0.2 A load step (⏳ to be refined with the Lattice power estimator once there's gateware). Then the PDN must stay below **Z_target = 0.02 V / 0.2 A = 0.1 Ω**.

**The two placements, estimated:**

| | Back side, under the balls | Top side, at the BGA perimeter |
|---|---|---|
| Path | ball → via (1.6 mm) → cap | ball → via → L3 plane → via → cap, 3–6 mm away |
| Loop inductance (estimate) | ≈ 1.2 nH (0402 ESL 0.4 + via 0.6 + pads) | ≈ 2.5 nH (0402 0.4 + two vias 1.2 + plane spreading ≈ 0.8 across a ~1 mm L2–L3 gap ⏳) |
| Frequency where the loop alone exceeds 0.1 Ω: f = Z / (2π·L) | **≈ 13 MHz** | **≈ 6 MHz** |

**What that means.** Neither placement holds 0.1 Ω above ~10 MHz. Above that, the FPGA's own package and on-die capacitance carry the fast edges in *both* cases (a 1 ns I/O edge is ~350 MHz content that no board cap reaches). The board caps' job is the band from ~100 kHz to a few MHz: camera line rate (31 kHz), SDRAM bursts and block-level activity changes. Both placements cover that band, and back-side caps only push the hand-over up by about 2×.

**Verdict: top-side is acceptable for a 25F at our speeds,** under these five conditions:
1. **Each cap has its own via pair** at its pads, going straight to L2 (GND) and L3 (rail). No sharing vias, and no trace between pad and via longer than ~0.5 mm. *Why:* in this estimate the vias already make up half the loop, so a shared via or a trace adds directly to the inductance that matters.
2. **Caps within 3 mm of the BGA edge, sorted by rail**, as close as possible to the balls they serve (VCC caps nearest the core-ball cluster).
3. **The 1V1 plane on L3 covers the whole core-ball area as one solid region**, not a trace-fed island. *Why:* the plane between the cap's via and the ball's via is part of the loop. A neck in it is extra inductance.
4. **The SDRAM bus uses `SLEWRATE=SLOW` and drive ≤ 8 mA, with the SDRAM clock ≤ 100 MHz.** *Why:* simultaneously switching outputs are the biggest di/dt this board has. Slowing the edges reduces it at the source, which beats adding capacitance.
5. **Back-side 0402 footprints left unpopulated under the BGA as a fallback** (8–10 pads). JLC only charges for double-sided assembly when the bottom has *placed* parts, so empty footprints cost nothing. If the bench test fails, you hand-solder caps there.
   - Bench test: scope TP_1V1 with a "power virus" bitstream (all flip-flops toggling at 100 MHz). Pass: ripple within ±20 mV.

**Pricing check for the alternative (confirmed on the JLC price page, 2026-12-06):** Economic PCBA is **"single sided placement"** only. Back-side caps therefore force Standard PCBA:

| Fee | Economic, top only | Standard, double-sided |
|---|---:|---:|
| Setup | $8.18 | $51.12 |
| Stencil | $1.53 | $16.42 |
| Feeder loading | $3.07 × extended parts (~16) = $49 | $1.53 × **all** unique parts (~30) = $46 |
| Handling fee | — | ≥ $14.93 (the page's wording is ambiguous) |
| **Difference** | | **≈ +$65 per order** (+$33/board for 2, +$22/board for 3) |

So the top side saves ~$65 per order, and the fallback pads keep the back-side option open.

---

## 5. Schematic blocks

| Block | Content | Status |
|---|---|---|
| 1 | Power: USB-C input, protection, 3 bucks, 2V8 LDO, VCCAUX ferrite, sequencing, power LED, rail test points | ✅ approved 2026-12-06 (`power.kicad_sch`) |
| 2 | FPGA power pins + decoupling, config flash, JTAG header, config pins, oscillator | ✅ approved 2026-12-06 (`fpga_cfg.kicad_sch`) |
| 3 | USB: FT2232H, 12 MHz crystal, EEPROM, USB ESD | ✅ approved 2026-12-06 (`usb.kicad_sch`). **Rev B (sync FIFO + TCK gate) ⏳ awaiting approval 2026-12-07** |
| 4 | SDRAM | ✅ approved 2026-12-06 (`sdram.kicad_sch`) |
| 5 | Camera (rev A.2 interface) | ✅ approved 2026-12-07 (`camera.kicad_sch`) |
| 6 | I/O: Pmods, robot link, LEDs, button, mounting, fiducials | ✅ approved 2026-12-07 (`io.kicad_sch`) |

### Block 1: power (✅ approved)

Parts: TLV62569PDRLR ×3 (C398364), 2.2 µH 1008 molded inductor ×3 (CKST252012, C3002551, 2.7 A sat), SS34 ×2 (C8678, basic), SMF5.0A TVS (C19077497), 1.1 A polyfuse 1206 (C269119), HRO TYPE-C-31-M-12 (C165948), XC6206P282MR (C347374), BLM18PG121SN1D (C14709, basic). Passives are all basic parts.

**Input path: J1 → F1 → D3 → D1 → +5V, and robot +5V_EXT → D2 → +5V.**
- **CC1 and CC2 each get their own 5.1 kΩ to GND (R1, R2).** *Why:* that's how a USB-C source knows a sink is attached. A source puts no 5 V on VBUS until it sees Rd on a CC pin. One shared resistor on both CC pins looks like a fault to some chargers and cables.
- **Fuse first, then the TVS.** *Why:* if VBUS ever sits above the TVS clamp (a bad charger), the TVS conducts hard, and the fuse in front of it trips instead of the TVS burning up.
- **Two Schottky diodes OR USB and the robot's 5 V.** *Why:* whichever source is higher feeds the board, and neither can push current back into the other (into your PC's USB port, or into the robot's 5 V rail). Cost: ~0.45 V drop at 0.7 A, ≈ 0.3 W. That's acceptable because the bucks run down to 2.5 V in.
- Current budget at +5V: ≈ 0.55 A (3V3 ≈ 0.7 A, 1V1 ≈ 0.4 A, 2V5 ≈ 0.1 A, at ~85 % efficiency). That's above a USB 2.0 port's guaranteed 500 mA. A powered hub, a USB-C charger or the robot supply is fine. ⏳ Re-check once the gateware power estimate exists.

**Three TLV62569P bucks, all fed from +5V.**
- **Why the "P" (SOT-563) version:** it has a **power-good (PG) open-drain output**. The SOT-23 version doesn't. KiCad's library symbol for the SOT-563 is the non-P part (pin 6 = NC), so I made a project symbol with pin 6 = PG (`ecp5-cam.kicad_sym`, pinout from TI SLVSDG1C, Pin Functions table).
- **Output voltages** (VFB = 0.6 V ±2 %, 1 % resistors; worst cases computed with both tolerances at their limits):
  | Rail | R_top / R_bottom | Nominal | Worst case | Spec | Margin |
  |---|---|---:|---|---|---|
  | +3V3 | 15k / 3.3k | 3.327 V | 3.208–3.450 V | 3.135–3.465 (LVCMOS33 VCCIO) | ✅ 15 mV at the top |
  | +1V1 | 15k / 18k | 1.100 V | 1.068–1.132 V | 1.045–1.155 (ECP5 VCC) | ✅ 23 mV each side, the ripple budget in §4 |
  | +2V5 | 15k / 4.7k | 2.515 V | 2.427–2.605 V | 2.375–2.625 (VCCAUX) | ✅ |
  *Why 15k on top everywhere:* it's the same value used three times, so one feeder. A 3.3k–18k bottom resistor puts 0.03–0.18 mA through the divider, which is well under TI's 200 kΩ maximum for R2 (it keeps FB immune to noise).
- **Feed-forward caps C4/C7/C10 are DNP footprints (100 pF).** TI recommends 6.8 pF for R2 = 100k. Our divider is ~10× lower impedance, so the equivalent is ~10× more C. *Why DNP:* the loop is stable without it. It's a knob for speeding up the transient response if the bench test shows sag.
- **Inductor and output caps:** 2.2 µH per TI Table 4. The 3V3 and 2V5 rails get 22 µF (a checked combination). **1V1 gets 10 µF, the only checked combination below 1.2 V.**
  - ⚠ **Trap to know about:** the FPGA block will add 3 × 10 µF + ~10 × 100 nF to +1V1, far from the buck. That's outside TI's tested matrix ("further combinations should be checked"). ULX3S and OrangeCrab both run this exact situation and work. The distance and trace inductance partly decouple those caps from the loop.
  - Plan: a load-step test at bring-up, and C7 is there to tune if it rings.
- **Inductor choice:** 1008 molded, 2.7 A saturation / 84 mΩ. *Why:* worst-case peak current is ~1 A on 3V3 plus ½ ripple ≈ 1.3 A, so 2.7 A sat is 2× margin. "Molded" means the winding is shielded, so less magnetic field sprays from the noisiest node on the board.

**Power-up order (R8, R9), done in hardware:**
1. +5V arrives → U1 (3V3) enabled directly (EN tied to VIN; TI: "do not leave floating").
2. U1's PG releases (Hi-Z) at 95 % of 3.3 V → R5 pulls PG_3V3 high → **enables U2 (1V1) and U3 (2V5)**. This meets the datasheet rule that VCCIO8 (the flash bank) is valid before VCC/VCCAUX reach POR.
3. U2's and U3's PG pins are **wired together onto PROGRAMN** (pulled up by R10, 4.7k to 3V3, the checklist value). Until *both* core rails are at 95 %, PROGRAMN is held low. This is the datasheet's own fallback ("keep PROGRAMN or INITN low during power-up"), so the sequencing has two independent mechanisms.
4. **VCCAUX ramp ≤ 30 mV/µs:** the TLV62569 soft-start is 900 µs (DRL package), so 2.5 V / 900 µs ≈ **2.8 mV/µs**, 10× inside the limit. That's the reason 2V5 became a buck. A typical small LDO with 10 µF out reaches 2.5 V in tens of µs, i.e. faster than the limit, and its datasheet usually doesn't guarantee the start-up time.
5. PG on a brown-out: if 3V3 sags below 90 %, PG_3V3 pulls low, U2/U3 shut down, and PROGRAMN goes low. The FPGA resets cleanly instead of running on corrupt supplies.

**Other parts on the sheet:**
- **U4, XC6206P282MR (2V8):** same part as cam-adapter U1, for the camera buffers and SCCB pull-ups (a few mA). 1 µF in/out per its datasheet.
- **FB1:** 120 Ω @ 100 MHz, 2 A, 50 mΩ ferrite from +2V5 to **+2V5A** (VCCAUX), per Lattice TN-02038 Table 3.1. *Why this bead:* the checklist asks for 120–240 Ω beads with ESR 25–100 mΩ on non-PLL rails, and ESR × current must stay < 1 % of the rail (50 mΩ × 0.1 A = 5 mV = 0.2 % ✅). **Layout: FB1 sits at the FPGA**, with the 10 µF + 100 nF on the VCCAUX side in Block 2.
- **Power LED** D4 on +3V3 via 1k (≈ 1.3 mA). **Test points** TP1 +5V, TP2 +3V3, TP3 +1V1, TP4 +2V5A, TP5 +2V8, TP6 GND, TP7 PROGRAMN (the "why won't it boot" probe).

**ERC:** 0 errors, 1 warning: `+5V_EXT` dangling, because its header is in Block 6. Netlist checked pin by pin (D3 cathode on VBUS_F, PG chain U1.6 → U2.5/U3.5, U2.6/U3.6 → PROGRAMN).

**Block 1 decisions (2026-12-06, ✅ approved):**
- **B1-1: SS34 Schottky diodes kept** for the USB / +5V_EXT OR.
- **B1-2: USB shield → R12 1 MΩ ∥ C13 4.7 nF 50 V to GND** (net USB_SHIELD).
  *Why:* the 1 MΩ bleeds static charge off the cable shield. The 4.7 nF gives fast ESD and RF a low-impedance path to GND. Together they stop a DC ground-loop current from flowing through the shield when the robot and the PC are at different ground potentials.
- **B1-3: feedback resistors confirmed 1 %.** R3/R6/R8 15k (C25756), R4 3.3k (C25890), R7 18k (C25762), R9 4.7k (C25900) are all UNI-ROYAL 0402WGF, **±1 %, ±100 ppm/°C**.
  - The 15 mV worst-case margin on 3.3 V assumes every tolerance at its extreme in the same direction. A root-sum-square stack (VFB 2 %, resistor ratio ≈ 1.2 %) gives ≈ 3.40 V, i.e. ~60 mV of margin.
  - **One honest caveat:** TI specifies VFB = 0.588–0.612 V **at TJ = 25 °C only**. The over-temperature limit isn't in the electrical table. The 100 ppm/°C resistors track each other because they're the same type, so the ratio drifts much less than 0.6 %.
  - **Bring-up check:** measure TP_3V3. If it reads above 3.40 V, change R4 to 3.32k (an E96 value, extended part), which centres the rail at 3.31 V.

### Block 2: FPGA power + config (✅ approved)

Sheet `fpga_cfg.kicad_sch`: U5 units A (power) and B (config + bank 8), flash, JTAG, oscillator, DONE LED, PROGRAMN button.

**FPGA symbol and footprint (new project library parts):**
- `ecp5-cam:LFE5U-25F-6BG256C` is **generated** by `scripts/gen_ecp5_symbol.py` from Lattice's ECP5U-25 pinout CSV (doc 50485, rev 2.0).
  - The script asserts 256 unique balls, finds 197 I/O, and **diffs the ball names against the footprint (match: A1–T16, skipping I/O/Q/S)**.
  - *Why generate it:* KiCad has no ECP5-25 BG256 symbol, and typing 256 pins by hand is how a board ends up with one swapped ball you never find.
  - Units: A power, B config + bank 8, C–H banks 0, 1, 2, 3, 6, 7.
  - Every supply ball is a visible pin, so the "one 100 nF per ball" rule can be checked on the sheet.
- `ecp5-cam:Lattice_caBGA-256_14x14mm_P0.8mm_NSMD0.36`: the KiCad 0.8 mm BGA-256 footprint with the land changed **0.32 → 0.36 mm**, which is Lattice's recommendation (FPGA-TN-02024 v5.7, Table 3.2: 0.8 mm caBGA-256 NSMD land 0.360 mm).
  - Lattice actually prefers SMD pads that match the package's own SMD pads (0.400 mm mask opening). I chose NSMD because a mask-defined pad needs copper bigger than 0.4 mm, which leaves too little room for a trace between balls at JLC's 0.09–0.10 mm minimum.
  - With 0.36 mm lands: dog-bone via 0.2/0.45 to land = **0.16 mm**, and gap between lands 0.44 mm = one 0.10 trace + 0.17 mm each side. Both comfortably above JLC's limits.
  - Mask margin 0.05 mm (a footprint-level exception to the house "0 expansion" rule). *Why:* NSMD means the mask opening must be *larger* than the copper, or the pad becomes mask-defined. The web between openings is still 0.34 mm.
  - Recorded per teaching rule 3.

**Ball counts (from the CSV):** VCC ×6, VCCAUX ×2, VCCIO0/1/2/3/6/7 ×2 each, VCCIO8 ×1, GND ×27. **The BG256 package has no bank 4/5 balls.**

**Decoupling** (TN-02038 Table 3.1; capacitor rules from §3.5: X5R/X7R, voltage rating ≥ 1.8 × rail, 0402 for 100 nF, 0603 for 10 µF):

| Rail | Per ball | Bulk | Parts |
|---|---|---|---|
| +1V1 VCC | 6 × 100 nF | 3 × 10 µF | C50–C58 |
| +2V5A VCCAUX (after FB1) | 2 × 100 nF | 1 × 10 µF | C59–C61 |
| +3V3 VCCIO banks 0/1/2/3/8 | 9 × 100 nF | 5 × 10 µF (one per bank) | C62–C79 |
| +3V3 VCCIO banks 6/7 (SDRAM) | 4 × 100 nF | **2 × 22 µF** | C80, C81 |

**Why 22 µF on banks 6/7:** the checklist says "banks with lots of outputs" get 22 µF, and the SDRAM bus is exactly that. **Why 0603 10 µF (10 V) and not 0402 (6.3 V):** a 0402 10 µF at 3.3 V keeps well under half its rated capacitance (DC-bias derating), and the checklist itself lists 0603 as preferred for 10 µF. The top-side placement conditions from D-SIDE (§4) apply to all of these.

**Configuration (TN-02039 §6.1, TN-02038 Tables 6.1–6.3):**
- **Boot mode MSPI, CFG[2:0] = 010.** CFG_1 has a 10k pull-up (R21). CFG_0 and CFG_2 have **1k pull-downs** (R20, R22).
  *Why 1k:* the CFG pins have internal weak pull-ups, so a "0" has to win against them with margin.
- **Flash U6 W25Q128JVSIQ** (SOIC-8, basic C97521) wired for quad read: MOSI/IO0 = T8, MISO/IO1 = T7, IO2 = M7, IO3 = N7, CSSPIN = N8.
  - IO0–IO3 have 10k pull-ups and CS has a 4.7k pull-up, as the sysCONFIG table notes specify.
  - *Why pull IO2/IO3 up:* they're /WP and /HOLD on the flash. In single-SPI boot the FPGA doesn't drive them, and if one floats low the flash ignores commands or write-protects itself.
- **MCLK:** R26 33 Ω series at the FPGA (TX side, within the checklist's 22–80 Ω range) and R25 1k pull-up (checklist 510 Ω–1 kΩ).
  - The pull-up holds the line in a known state while the pin is an input during power-up. 1k is the weaker end of the range (3.3 mA when low).
- **INITN** R23 4.7k up + TP8. **DONE** R24 4.7k up + TP9. PROGRAMN pull-up R10 is in Block 1.
- **DONE LED:** D5 is driven through **Q1 2N7002**, not straight from the DONE pin.
  *Why:* DONE is an open-drain status pin that other devices (and the FPGA itself) read. An LED + resistor hanging off it would clamp it near the LED's forward voltage (~2 V). That's right at LVCMOS33's VIH of 2.0 V, so the FPGA might never see its own DONE go high. The MOSFET gate loads it with only µA leakage.
  - LED is yellow (C89811, preferred part). There's no basic green 0603 in the JLC snapshot.
- **SW1 PROGRAMN button** (TS-1187A, basic C318884) to GND. It shares the net with the PG pins from Block 1. That's safe because they're all open-drain.
- **Unused bank-8 pins** (T6, R6, R7, P7, R8, P8, M8, M9) are marked no-connect. They're usable as user I/O later.
  - M9 is WRITEN: per the sysCONFIG guide, pulling it low makes MSPI send a 0xFF reset to the flash first. Leaving it unconnected keeps the default.

**JTAG:**
- J2 is a 1 × 6 header, 2.54 mm: 3V3, GND, TCK, TDI, TDO, TMS (ULX3S order).
- Pull-ups: TCK **pull-down** 4.7k (R33). TMS/TDI/TDO pull-ups 4.7k (R34–R36), per Table 6.1.
  *Why TCK down:* a floating TCK picks up noise. Each edge would clock the JTAG state machine at random, and a pull-down holds it still.
- The FT2232H in Block 3 drives the same nets. Its series resistors go at the FTDI end, and its pins sit high-impedance until MPSSE is opened, so an external probe on J2 doesn't fight it. ⏳ To confirm in Block 3 against the FT2232H datasheet.

**Clock:**
- **X1: 25 MHz 3.3 V CMOS oscillator** OT322525MJBA4SL (3225, C669088). It's filtered per checklist Figure 10.1: **FB2 600 Ω ferrite + C41 1 µF + C42 100 nF** at its supply.
- R37 33 Ω series at the oscillator output (the driver end).
- Net `CLK_25M` goes to ~~M1 = PCLKT6_0 (bank 6)~~ **C8 = PCLKT1_0 (bank 1)**, changed at approval (B2-1) so banks 6/7 stay SDRAM-only.
  - *Why a PCLKT pin:* the checklist says "for single-ended I/Os, use only PCLKT pins as primary CLK pads". The GPLL_IN pins are for differential/PLL-direct use.
  - *Why the ferrite:* oscillator jitter tracks its supply noise, and this is the reference every PLL output inherits.
- ✅ X1 pin 1 is tri-state control, active high (high or floating = enabled). Verified, see B2-4.

**Bank plan** (decided here so the next blocks have fixed targets; all VCCIO = 3.3 V per D-CAM):

| Bank | Side | I/O | Use | Why |
|---|---|---|---|---|
| 0 | top | 24 | **Camera** (16 signals), PCLK on **A7 = PCLKT0_0** | Top banks tolerate inputs above VCCIO before power-up (R24). It has a PCLKT pin |
| 1 | top | 32 | FT2232H UART, **25 MHz clock in on C8 (PCLKT1_0)**, 4 user LEDs, user button, spare | Near the USB corner. Keeps the clock off the SDRAM banks |
| 2, 3 | right | 64 | Pmod ×2 (16), robot link SPI + UART (6), spare | Edge connectors |
| 6, 7 | left | 64 | **SDRAM only** (39 signals) | The lower-left PLL (LLC GPLL) sits next to the SDRAM, so its clock output is short |
| 8 | bottom | 13 | Config flash only | Dedicated |

**ERC (whole project):** 0 errors. The warnings are all expected for now:
- `+5V_EXT` and `CLK_25M` are dangling (their other ends are in Blocks 6 and 4).
- U5 units C–H aren't placed yet (Blocks 3–6).
- Netlist checked pin by pin: all 6 VCC, 2 VCCAUX, 13 VCCIO and 27 GND balls are on their rails, and every config/flash/JTAG net matches the tables above.

**Tool note:** the KiCad MCP tool ignored `unit = 2` and placed a second copy of the power unit. I removed the copy's stray stubs (they touched no other net) and rebuilt unit B with `scripts/fix_u5_unit2.py`, which computes pin positions from the generator. The same method will place units C–H.

**Block 2 decisions (2026-12-06, ✅ approved):**
- **B2-1: bank plan accepted, with your four conditions checked:**
  - Camera bank at 3.3 V: VCCIO0 (F6, F7) is on +3V3 ✅.
  - PCLK on a dedicated clock input: A7 = PCLKT0_0, the true side of the pair ✅.
  - SDRAM on its own banks: banks 6 and 7 carry **only** SDRAM. *This is the one change:* the 25 MHz oscillator moved from M1 (bank 6) to **C8 = PCLKT1_0** (bank 1, true side). With the clock on bank 6, the SDRAM banks wouldn't have been SDRAM-only. Any PCLKT pin reaches both PLLs over the primary clock network, so nothing is lost.
  - Oscillator on a clock input: C8 is a PCLKT pin ✅.
- **B2-2: yellow DONE LED** kept.
- **B2-3: JTAG header is 1 × 6 0.1″.**
- **B2-4: oscillator enable verified.** X1 (YXC OT322525MJBA4SL, YSO110TR family datasheet, p. 1–2): pin 1 = "Tri-state". Enable = high or floating (≥ 70 % VDD), disable = low (≤ 30 % VDD). Tied to +3V3_OSC, so it's always enabled ✅.

### Block 3: USB, FT2232H (✅ approved)

Sheet `usb.kicad_sch`: U7 FT2232HL, 12 MHz crystal, 93LC56B EEPROM, USB ESD, U5 unit D (bank 1). It follows FTDI's bus-powered reference, DS_FT2232H v2.3 (FT_000061) Figure 6.1, and Tables 3.2–3.4.

**Part choice:** FT2232HL (LQFP-64, C27882, extended part).
- *Why LQFP and not QFN:* the leads are visible, so you can inspect, rework and probe them without X-ray.
- Stock was 446 in the DB snapshot. Enough for 3 boards, but check before ordering. C1521564 (TRAY) is the same die.

**Channel use:**

| FT2232H | Mode | Pins → net | Why |
|---|---|---|---|
| Channel A | MPSSE JTAG | ADBUS0 TCK, 1 TDI, 2 TDO, 3 TMS → JTAG_* | MPSSE puts JTAG on exactly these pins. openFPGALoader works with the chip's default VID/PID 0403:6010 |
| Channel B | UART (VCP) | BDBUS0 TXD → FTDI_TXD, 1 RXD ← FTDI_RXD, 2 RTS#, 3 CTS# | Console to the FPGA. RTS/CTS cost two spare bank-1 pins and allow flow control later |
| BCBUS7 | PWRSAV# | VBUS_F → 4.7k → pin → 10k → GND | See self-powered note |
| all others | — | no-connect | — |

**Clock:** Y1 12 MHz 3225 crystal (C9002, basic, CL 20 pF) with C90/C91 ~~27 pF~~ **30 pF** (changed in B3-3).
- *Why 30 pF* (was 27 pF, see B3-3): load caps ≈ 2 × (CL − Cstray) = 2 × (20 − ~5) ≈ 30 pF. FTDI shows 27 pF but says to follow the crystal maker's CL. 30 pF is a preferred part (C1570).

**Power** (per Table 3.2 and Figure 6.1):
- VCCIO ×4 and VREGIN are on +3V3, with 100 nF each (C100–C104) plus 4.7 µF bulk (C105).
- **VREGOUT (pin 49) → VCORE ×3 is a local net `+1V8_FT`.** It has the required ≥ 3.3 µF (C96 4.7 µF; ~3.5 µF left at 1.8 V bias) plus 100 nF per VCORE pin.
  - *Why the internal regulator:* it saves an LDO. The datasheet's alternative (an external 1.8 V LDO) only matters when you need lower power.
- **VPHY and VPLL each have their own LC filter:** FB3/FB4 600 Ω ferrite plus 4.7 µF + 100 nF, with a PWR_FLAG on each.
  - *Why:* the datasheet recommends it for both pins. The PHY and its 480 MHz PLL are the most noise-sensitive parts of the chip. Separate filters keep PLL jitter out of the PHY and the reverse.
- REF: R43 **12k 1 %** to GND. It sets the PHY's current reference, which sets the HS signal amplitude, so it has to be 1 %.
- TEST to GND. RESET# pulled up to +3V3 with R44 1k (FTDI's figure value; no external reset is needed).

**EEPROM U8 93LC56BT-I/OT** (SOT-23-6, C190271):
- *Why 93LC56**B**:* FTDI requires a 16-bit-wide part. The B suffix is fixed ×16, so it has no ORG pin to strap.
- Wiring per Table 3.4: EECS→CS, EECLK→CLK, EEDATA→DI directly and →DO through R45 2.2k. 10k pull-ups on CS, CLK and DO (R46–R48).
  - *Why the 2.2k:* DI and DO share one FTDI pin. The resistor stops the EEPROM's DO from fighting the FTDI when both drive at once.
- Without the EEPROM the chip still works (dual UART, MPSSE available). With it, you can set product strings, make channel B a VCP, and enable PWRSAV#. A blank part is programmed over USB with FT_PROG.

**JTAG sharing with J2:** R40–R42 33 Ω are placed at the FTDI end of TCK/TDI/TMS. TDO goes straight in, because it's an FTDI input.
- Datasheet note: pins "default to tri-stated inputs with an internal 75 kΩ pull-up" until a host opens MPSSE. An external probe on J2 therefore sees only 75 kΩ loads, and nothing fights it.
- The 75k pull-up on TCK against R33 4.7k pull-down still gives 0.19 V, a solid low.
- **Rule:** don't run openFPGALoader over USB while an external probe is driving J2. If both drive, the 33 Ω only slows the fight. It doesn't prevent it.

**USB ESD:** U9 USBLC6-2SC6 (C7519) on USB_DP/USB_DN, with its VBUS reference on VBUS_F.
- *Why:* the FT2232H's PHY pins are the only pins the datasheet says are **not** 5 V tolerant. They face the cable, so they get the clamp.
- Layout: place U9 between J1 and U7 within ~5 mm of J1. Route D+/D− as a 90 Ω differential pair *through* U9's pads (flow-through pinout), with no stubs.

**Self-powered case (robot):** when the board runs from +5V_EXT with the USB cable plugged into a powered-off PC, the FT2232H would still pull up D+ and back-feed the host.
- **PWRSAV#** (BCBUS7) senses VBUS through R49 4.7k / R50 10k: 5 V → 3.4 V. That's safe, because the FT2232H I/O are 5 V tolerant (datasheet §5).
- With VBUS gone, the pin reads low and the chip holds itself in suspend.
- It's an EEPROM option, and FTDI's text suggests the same 4.7k/10k values. Without the option enabled it's just an unused input.

**FPGA side, U5 unit D (bank 1),** placed with `scripts/place_u5_unit.py` (new; computes pin positions from the symbol generator):

| Ball | Net | Ball | Net |
|---|---|---|---|
| C8 (PCLKT1_0) | CLK_25M | A13 | FTDI_TXD (into FPGA) |
| B13 | FTDI_RXD (out of FPGA) | A14 | FTDI_RTS_N |
| B14 | FTDI_CTS_N | A9 | BTN_USER (Block 6) |
| A10, B10, A11, B11 | LED0–LED3 (Block 6) | others (22) | no-connect, free for later |

- B8 (PCLKC1_0, the complement of the clock pin) is left unconnected, so no fast signal runs next to the clock ball.
- Net names are from the FTDI's point of view (FTDI_TXD = FTDI transmits), because that's how the datasheet names them and the PC tools report them.

**ERC (whole project):** 0 errors, 8 warnings, all expected:
- `+5V_EXT`, `LED0–3` and `BTN_USER` are dangling until Block 6.
- U5 units C, E, F, G, H (banks 0, 2, 3, 6, 7) aren't placed yet.
- Netlist checked: all JTAG nets have 4 nodes (U5, J2, pull resistor, FTDI series R); USB_DP/DN are on J1 ×2, U7 and U9 ×2; and CLK_25M runs R37 → U5.C8.

**Block 3 decisions (2026-12-06, ✅ approved):**
- **B3-1: EEPROM U8 fitted.**
- **B3-2: RTS/CTS to the FPGA kept.**
- **B3-3: rechecked against DS_FT2232H v2.6** (FT_000061, 2019-05-27; copy hosted by UCM, since ftdichip.com refuses automated fetches). Block 3 was drawn from v2.3.
  - **Revision history, v2.3 → v2.6:**
    - 2.4 added the "Default EEPROM Configuration" table (7.1).
    - 2.5 clarified that the default applies with no EEPROM or a blank one.
    - 2.6 redrew the package figures 8.1–8.3 and removed table 8.1.
  - **Checked text-for-text, identical in both versions:**
    - the 64-pin pin list;
    - the MPSSE mapping (ADBUS0–3 = TCK/TDI/TDO/TMS) and channel-B UART pins 38–41;
    - Table 3.2 power notes: VREGOUT 3.3 µF, LC filter recommended on VPLL and VPHY;
    - REF 12k 1 %, TEST to GND, RESET# tie to VCCIO;
    - PWRSAV# text and the 4.7k/10k divider;
    - EEPROM wiring (2.2k, 10k) and the 16-bit requirement;
    - "I/O pins are +5 V tolerant except the USB PHY pins";
    - Figure 6.1 values (re-read from the v2.6 page).
  - **Differences that matter for us:**
    1. **Fig 8.2, LQFP-64:** redrawn. It now gives body 10.00, tips 12.00, pitch 0.50 BSC, lead width 0.17–0.27, JEDEC MS-026 BCD. Our footprint `LQFP-64_10x10mm_P0.5mm` is built to MS-026, so it matches. No change.
    2. **Table 7.1, blank-EEPROM defaults:** VID/PID 0403:6010, "Dual RS232-HS", **both channels UART with the VCP driver loaded**, bus-powered, 500 mA.
       - **Consequence:** on Windows, channel A comes up as a COM port, and openFPGALoader needs the D2XX/WinUSB driver on it. On Linux, libftdi detaches the kernel driver itself.
       - **Bring-up EEPROM settings (FT_PROG):** channel A = 245 FIFO/D2XX with no VCP, so MPSSE tools see it directly; channel B = UART + VCP; self-powered = yes; "suspend on DBUS7 low" = yes (that's PWRSAV#, §6.2 notes); max bus current = 500 mA.
    3. **§6.2 note (wording only):** MPROG → FT_PROG. The note also states that PWRSAV# on BCBUS7 "assumes MPSSE mode is not selected" **on channel B**. We use channel B as a UART, so this is satisfied. ~~**Rule for later:** if channel B is ever switched to MPSSE or FIFO, PWRSAV# must be disabled in the EEPROM first.~~ *Corrected in rev B:* the datasheet only excludes **MPSSE** on channel B (BCBUS7 is a GPIO there). 245 FIFO on channel B doesn't use BCBUS7, so PWRSAV# stays enabled. See Block 3 rev B.
  - **Found while re-reading (in both versions, missed in Block 3), now fixed:**
    - §6.3 specifies the crystal as **12 MHz ± 0.003 % (±30 ppm)** and says to choose the load caps from the crystal maker's CL.
    - Y1 (C9002) is CL = 20 pF, ±10 ppm tolerance, ±20 ppm over temperature: ±30 ppm in total, exactly FTDI's limit. That leaves no room for pulling.
    - With 27 pF and ~5 pF stray, the crystal sees ≈ 18.5 pF. That pulls it fast by several ppm.
    - **C90/C91 changed 27 pF → 30 pF (C1570, preferred part, no fee):** 30/2 + 5 ≈ 20 pF, right on CL.
    - Bring-up check: if the USB link is marginal, measure the 12 MHz with a counter (a high-impedance probe on OSCO only).

### Block 3 rev B: synchronous FIFO + gated TCK (⏳ awaiting approval, 2026-12-07)

**Why:** sustained USB throughput is a primary thesis metric. Channel B's UART tops out at about 1–1.5 MB/s, and FT245 async FIFO at about 8 MB/s. The worst-case camera stream, VGA RGB565 at 30 fps, is 640 × 480 × 2 × 30 = **18.4 MB/s**. FT245 **synchronous** FIFO is rated "up to 40 Mbytes/Sec" (DS_FT2232H v2.6, features list), so it covers that with about 2× margin.

**Datasheet facts this design rests on** (DS_FT2232H v2.6):
- §3.1.4.2: sync FIFO is on **channel A only**. "In this mode the 'B' channel is not available as all resources have been switched onto channel A." Data moves on the rising edge of the 60 MHz CLKOUT.
- §4.4 notes: "Asynchronous FIFO mode must be selected on **both** channels before selecting the Synchronous FIFO mode" (that means the EEPROM), then `FT_SetBitMode(0x40)`. **Consequence:** in the FIFO EEPROM profile, channel B isn't a UART, so there is no FTDI console.
- Table 3.6: pin map, ADBUS0–7 = D0–D7, ACBUS0 RXF#, 1 TXE#, 2 RD#, 3 WR#, 4 SIWU (tie to VCCIO if unused), 5 CLKOUT, 6 OE#. OE# must go low ≥ 1 clock before RD#.
- Table 4.1 timing: t1 = 16.67 ns; read data valid ≤ 7.15 ns after CLKOUT (t5); write data, RD#, OE# setup ≥ 8 ns (t7, t9, t12); hold 0 ns.
- Table 3.7 (async FIFO) has **no CLKOUT**. CLKOUT exists only in sync-FIFO mode, so "CLKOUT is toggling" means "sync FIFO is active". The gate logic below relies on that. ⏳ Bench-confirm that ACBUS5 is quiet in MPSSE and async modes.

**Pins.** ADBUS0–3 are both FIFO D0–D3 and the MPSSE JTAG lines (TCK, TDI, TDO, TMS), so one USB cable still programs the board.

| Net | FT2232H pin | FPGA ball | Why this ball |
|---|---|---|---|
| FIFO_CLK (via R94 33 Ω) | 32 CLKOUT | **P11 = LRC_GPLL0T_IN** | Dedicated PLL input, true side. Feeds **only** the PLL (see exception E-B3-1). It sits at the left of the bank-3 group, the same end as pin 32 on U7, so the clock doesn't cross the bus |
| — | — | **P12 = LRC_GPLL0C_IN: unused** | Complement of the PLL input pair. Left unused: tri-stated with pull-down after configuration (FPGA-DS-02012 pin description), so it's static |
| OE#, SIWU, WR#, RD#, TXE#, RXF# | 33, 30, 29, 28, 27, 26 | N11, M12, R12, N12, P13, R13 | Bottom-exiting balls, ordered left→right like the pins on U7's top edge (OE# and CLK at the left end) |
| D7…D0 | 24…21, 19…16 | N14, M14, M13, L14, L13, L12, K13, K12 | Right-exiting balls, bottom→top, matching D7→D0 along U7's top edge and round its right corner |
| FT_TCK_OFF | — | **M15 = PCLKC3_0** | Static (it changes only when the PLL locks or unlocks). It's the complement of LINK_SCK's PCLKT3_0 pair, so LINK_SCK keeps a static neighbour |

**Swap pass (2026-12-07):** the order is set so that going round U7's FIFO edge and going round the BGA boundary visit the nets in the same sequence. That is the condition for routing them on one layer without crossings. K15/K16 are free again. ⏳ To check in the fan-out:
- Exact exit positions within a column are chosen by `bga.py`.
- **Known crossing set:** the Pmod B / robot-link balls in the bottom-right corner (rows N–T, columns 13–16, about 11 nets) sit **between** the two FIFO groups on the BGA boundary. They must leave on L4 under the FIFO fan. They are slow (link at 100 Ω series, Pmod GPIO), so that's acceptable, but it adds vias.

**TCK gate (U13 74LVC1G125, C12518).** In sync-FIFO mode, ADBUS0–3 carry data. Without a gate, data on TCK and TMS would walk the ECP5 TAP at random. The TAP could reach Shift-DR and drive TDO against D2, or load a refresh instruction and reconfigure the FPGA mid-transfer.
- **What drives the gate:** OE# is active low, on net TCK_OE_N. R93 2.2 kΩ pulls it to GND. FPGA ball M15 (`ft_tck_off`) drives it through R92 470 Ω.
- **Default at power-up: gate OPEN.** While the FPGA is blank or configuring, M15 is tri-stated with an internal pull-**down** (FPGA-DS-02012: "pins not used in configuration are tri-stated with an internal pull-down"), which agrees with R93 holding OE# low. So USB JTAG always works on a blank or bricked board.
  - ⏳ Check against the ECP5 sysIO DC table: the weak pull-up current into 2.2 kΩ must stay below the 74LVC VIL of 0.8 V. That needs ≤ 360 µA.
- **In operation:** the gateware drives M15 high (gate closed) **only while the FIFO PLL is locked**, i.e. while CLKOUT runs (CLKOUT exists only in sync-FIFO mode). FIFO_CLK may feed nothing but the PLL (Table B.1), so the PLL's LOCK output is the detector. When CLKOUT stops, LOCK drops and the gate reopens. When the host leaves FIFO mode and opens MPSSE, CLKOUT stops and the gate reopens by itself. If the gateware is broken, press PROGRAMN, power-cycle or set the jumper.
- **Closed means U13's output is Hi-Z.** R33's 4.7 kΩ pull-down then holds TCK low and the TAP doesn't move.
- **Resistor values:**
  - R92 470 Ω and R93 2.2 kΩ give 2.7 V at OE# when M15 drives high (VIH 2.0 V).
  - **Pull-up worst case, confirmed:** FPGA-DS-02012 v3.4 Table 3.7 gives I_PU max 150 µA (0 ≤ VIN ≤ 0.7 VCCIO). 150 µA × 2.2 kΩ = 0.33 V < 0.8 V (74LVC VIL at 3.3 V). In practice the pin has a pull-down during configuration, and LPF `PULLMODE=DOWN` in user mode.
  - A jumper shunt to a rail costs ≤ 7 mA, within DRIVE=8.
- **JP1 (1×3, C2937625):**
  - no shunt = AUTO (the FPGA decides);
  - **1–2 = gate forced OPEN**, i.e. gating disabled (rev-A behaviour, no respin);
  - **2–3 = gate forced CLOSED**, used with an external probe on **J2**, so U13 can't fight the probe.
- **R91 0 Ω DNP:** bypasses U13 if the part is left off. Never fit both.
- **J2** stays as the fallback JTAG header. With JP1 at 2–3, the FT2232H's channel-A pins are inputs (R95/R97 keep RD#/OE# high), so the probe sees only R41/R42 33 Ω and the 75 kΩ internal pull-ups.

**Other parts:**
- **R99 100 Ω** between FIFO_D2 and JTAG_TDO. It limits current if the TAP were ever left in a shift state during FIFO traffic, and it isolates the TDO trace to J2 (a stub) from the 60 MHz bus.
- **R95–R98 10 kΩ** pull-ups on RD#, WR#, OE# and SIWU. The datasheet says RD#/WR# "should be pulled high". With them, the FT2232H never drives the data bus while the FPGA is unconfigured.
- **R94 33 Ω** at the CLKOUT driver (CLAUDE.md: series resistor at the driver end of each clock). FIFO_CLKOUT and FIFO_CLK are in the Clock net class.
- **C150 100 nF** decouples U13.

**EEPROM profiles (FT_PROG, switchable over USB, no hardware change):**
1. **FIFO (default):** A = 245 FIFO, B = 245 FIFO, self-powered, suspend on DBUS7 low. Gives sync FIFO plus MPSSE JTAG; no FTDI console. The console runs over the FIFO, or the robot-link UART.
2. **Console (debug):** A = 245 FIFO, B = UART + VCP. Gives MPSSE JTAG plus the UART on A13/B13/A14/B14; no sync FIFO.

The channel-B UART wiring stays, because profile 2 uses it. In profile 1 those four balls must be inputs in the gateware.

**PWRSAV# (per §6.2, Fig 6.3):** the circuit already matches the datasheet: R49 4.7 kΩ from VBUS_F and R50 10 kΩ to GND into BCBUS7, EEPROM self-powered + "suspend on DBUS7 low". The §6.2 caveat ("assumes MPSSE mode is not selected") applies to **channel B**, which is never MPSSE here. My rev-A rule that also banned FIFO on B was stricter than the datasheet, and is corrected above. The datasheet doesn't say whether PWRSAV# still acts once channel B's resources move to channel A in sync mode.
- **Fallback, R100 0 Ω DNP:** connects FT_RESET_N to the PWRSAV# divider. With **R44 removed** and R100 fitted, a powered-off host (VBUS = 0) holds the FT2232H in reset, so its D+ pull-up stays off.
- ⏳ **Bench test:** board on +5V_EXT, USB plugged into a powered-off PC, profile 1 with FIFO open. D+ must stay below 0.3 V. If it doesn't, fit R100 and remove R44.

**Exception E-B3-1: FIFO clock on a GPLL input, not a PCLKT pin.**
- **Rule:** CLAUDE.md, Camera boards → Clock routing: an incoming clock "must land on a dedicated clock-input pin… Lattice ECP5 PCLKT". Lattice FPGA-TN-02200 Appendix B: "Use only PCLKT pins as primary clock pads for single-ended I/O".
- **Deviation:** FIFO_CLK (60 MHz, single-ended) lands on **P11 = LRC_GPLL0T_IN** and drives the lower-right PLL's CLKI directly. It doesn't use the primary clock network.
- **Why:**
  1. The only free true-side PCLKT outside the SDRAM banks was K16, on the far side of the FIFO group from CLKOUT's pin. Using it would make the clock cross all 14 FIFO lines (about 18–26 mm, with vias).
  2. Lattice itself recommends a dedicated PLL input when the clock goes to a PLL only (TN-02200 Table B.1: "Clock Input to PLL Only → PLL Input Pin. Uses a Dedicated PLL Input"; §18.2.1: "a dedicated low skew input… These are the recommended inputs for a PLL").
  3. The I/O timing needs the PLL anyway (tCOPLL 4.1 ns vs tCO 6.8 ns).
- **Cost:**
  - The FIFO clock **can't** clock logic directly; everything runs from the PLL output, including the TCK-gate detector (LOCK).
  - This uses one of the 25F's two PLLs (the lower-right one). The lower-left PLL stays free for the 25 MHz system clock.
  - The datasheet's I/O timing figures are characterised only for "Dedicated **Primary Clock** Input with PLL" (⏳ below).
  - The routing rule is still met: CLKOUT is about 8–10 mm long, on L1, series R94 at the driver, and P12 next to it unused.
- **⏳ Pending:** GPLL_IN-path I/O timing (see the next item). Bench-check: FIFO read/write with a PRBS pattern at 60 MHz.

**sysCLOCK guide check (FPGA-TN-02200 v1.4, September 2025), the three questions:**
1. *Can a single-ended T-side GPLL_IN drive CLKI directly?* **Yes for the direct path, by the guide's text.** §18.3.1: "The CLKI signal can come from a dedicated PLL input pin or from internal routing. The dedicated dual-purpose I/O pin provides a low skew input path and is the recommended source." Table B.1 lists "Clock Input to PLL Only → PLL Input Pin". The guide does **not** say "single-ended" explicitly for GPLL pins. The pin naming (T = true, C = complement, FPGA-DS-02012) and the PCLKT analogy imply that single-ended uses the T pin. ⏳ Confirm when the PLL is generated (Diamond Clarity, or nextpnr placing EHXPLLL at the LRC site from P11).
2. *Which feedback mode compensates the input path?* **None fully.** FEEDBK_PATH = CLKOP/CLKOS* (the default is CLKOP) removes the **clock-tree** injection delay (§7.3, §18.3.2). §18.2.1: a primary-clock-routed input "incurs more clock input injection delay, which is not natively compensated for using feedback, than a dedicated PLL input". So the pin-to-PFD delay is *small but uncompensated*. Only **UserClock** feedback (an external feedback pin) aligns to the board. Plan: FEEDBK_PATH = CLKOP, plus a static PLL phase trim if the bench shows a hold or setup problem.
3. *Do tCOPLL / tSUPLL / tHPLL apply to this path?* **Not as written.** FPGA-DS-02012 v3.4 (p. 67) titles them "General I/O Pin Parameters Using Dedicated **Primary Clock Input** with PLL". The GPLL_IN path has less injection delay than that case. That makes the internal clock slightly **earlier**: clock-to-out a little better, input **hold** a little worse. That's another reason for the input-delay registers below. ⏳ No published figure. Use the margins below and verify on the bench.

**Timing budget (DS_FT2232H Table 4.1 vs FPGA-DS-02012 v3.4 p. 67, speed grade −6; 0.5 ns board/skew allowance each way):**

| Path | Available | ECP5 needs | Margin |
|---|---|---|---|
| FPGA → FT, clock-to-out (data, RD#, WR#, OE#, SIWU) | ≤ 16.67 − 8 − 0.5 = **8.17 ns** | tCOPLL 4.1 ns (tCO 6.8 without PLL) | **+4.1 ns** |
| FT → FPGA setup (data, RXF#, TXE#) | 16.67 − 7.15 − 0.5 = **9.0 ns** | tSU_DELPLL 1.95 ns | +7.0 ns |
| FT → FPGA hold | 1.0 − 0.5 = **0.5 ns** | tHPLL **0.98 ns** without delay ✗; tH_DELPLL **0 ns** with delay ✓ | −0.48 / +0.5 ns |

**Gateware requirement G-B3-1 (also in the LPF header):**
- FIFO inputs (fifo_d[7:0], fifo_rxf_n, fifo_txe_n) **must** be captured in the IOLOGIC input register **with the input delay**: `DELAYG` with `DEL_MODE="SCLK_ZEROHOLD"` → `IFS1P3BX`, or an FF tagged `(* syn_useioff *)` behind the DELAYG. The FT2232H holds data only 1.0 ns after CLKOUT; the plain input register needs 0.98 ns (with PLL) or 3.3 ns (without), and the delayed one needs 0.
- FIFO outputs **must** use IOLOGIC output registers (`(* syn_useioff *)` or OFS1P3BX).
- **nextpnr support (source: YosysHQ/nextpnr `ecp5/pack.cc`, `arch.cc`, master, last change to `lpf.cc` 2026-09-18):**
  - DELAYF/DELAYG are packed into IOLOGIC, and `DEL_MODE="SCLK_ZEROHOLD"` maps to a fixed delay value.
  - FFs with `syn_useioff` are packed into IOLOGIC (an error if that fails).
  - IOLOGIC features need a LOCATEd pin.
  - DELAY and DDR need left/right-bank IOLOGIC; top/bottom SIOLOGIC allows only IREG/OREG/IDDRX1/ODDRX1. **Bank 3 is a right bank, so it's OK.** That's another reason not to put FIFO pins on bank 8 (bottom).
  - **But** nextpnr's IOLOGIC timing is a placeholder (setup 0.1 ns, clk→Q 0.5 ns), pad paths are `TMG_IGNORE`, and the LPF parser silently drops `INPUT_SETUP`/`CLOCK_TO_OUT`. **So nextpnr does not verify this budget.** The LPF carries the constraints in Diamond syntax for documentation (and for Diamond); the check here is the table above, plus the bench.

**Layout impact:** 16 more BGA escapes in the bottom-right corner. The fan-out (`scripts/bga.py`) must be regenerated. CLKOUT is about 11 mm from pin 32 to P11 (see §7, "Placement rev B"). U7 moved 7 mm right, approved 2026-12-07. ⏳ Placement awaiting sign-off.

### Block 4: SDRAM (✅ approved, B4-3 fix applied after approval)

Sheet `sdram.kicad_sch`: U10 W9825G6KH-6 plus U5 units G (bank 6) and H (bank 7).

**Part:** W9825G6KH-6 (Winbond, 256 Mbit = 32 MB, ×16, TSOP-II-54, C62246, extended part, 6508 in stock).
- It's the same chip ULX3S uses, so its gateware (e.g. LiteX SDRAM settings) applies directly.
- The "-6" grade is rated 166 MHz CL3. We run ≤ 100 MHz (D-SIDE condition), which leaves plenty of timing margin.
- It's a commercial-temperature part, 0–70 °C. The industrial "-6I" (C97572) is a drop-in if the robot ever has to work below 0 °C.
- Symbol: KiCad `MT48LC16M16A2TG`. Its JEDEC pinout was checked pin by pin against the Winbond datasheet (rev A03, §4 Pin Configuration) and is identical, NC on pin 40 included.

**Power:** VDD ×3 and VDDQ ×4 all on +3V3, with **one 100 nF per supply pin (C110–C116) and C117 10 µF 0603**.
- *Why one cap per pin:* each pin pair (VDD/VSS, VDDQ/VSSQ) is a separate current loop. VDDQ feeds the 16 output drivers, which all switch together on a read.
- *Why the same rail as VCCIO6/7:* the datasheet says no input may exceed VDD + 0.3 V during power-up. With one rail for both chips, that can't happen.

**Power-up pull-ups:** R52 CS#, R53 CKE, R54 LDQM, R55 UDQM, each ~~10k~~ **4.7k** (B4-3) to +3V3.
- *Why:* datasheet §7.1 says "it is required that the DQM and CKE pins be held high during the initial pause", with inputs in the NOP state. For the ~100 ms that the FPGA is still configuring, its pins aren't driving.
  - CS# high = Command Inhibit: the SDRAM ignores everything.
  - DQM high keeps its outputs off the bus.
  - The gateware controller then does the real 200 µs pause, precharge, mode-register and refresh sequence.
- ~~10k~~ 4.7k: strong enough to win against the FPGA's 150 µA config-time pull-down (B4-3), weak enough that the FPGA overrides it with 0.7 mA.

**Clock:** FPGA ball L2 → **R51 ~~33~~ 22 Ω (at the FPGA; re-derived for the 6-layer ≈ 46 Ω line, §7 "6-layer migration")** → SDRAM_CLK → U10 pin 38.
- *Why a series R on CLK only:* CLK is the one line where a reflection causes a double edge, and SDRAM samples on every edge.
- *Why the FPGA end:* the driver's ~15–20 Ω output impedance plus 33 Ω roughly matches a ~50 Ω trace (source termination).
- The other lines are sampled once per cycle after they settle, so at ≤ 100 MHz with traces < 40 mm they need no termination. That follows the D-SIDE conditions (SLEWRATE=SLOW, ≤ 8 mA).
- If an eye scope shows ringing, R51 is the knob. It can go to 0 Ω or up to 47 Ω with no other change.

**Pin assignment** (banks 6/7 are SDRAM-only, per B2-1):

| Bank | Signals | Balls |
|---|---|---|
| 7 (upper left) | Byte lane 0: DQ0–7 + LDQM | B1 C1 D1 E1 F1 B2 C2 E2 F2 (LDQM) |
| 7 | Byte lane 1: DQ8–15 + UDQM | C3 D3 E3 F3 G1 G2 G3 H2 H3 (UDQM) |
| 7 | WE#, CAS#, RAS#, CS# | J2, J3, K2, K3 |
| 6 (lower left) | CLK (via R51), CKE, BA0, BA1 | L2, L1, M1, M2 |
| 6 | A0–A12 | P1 P2 R1 R2 T2 T3 R3 P3 N3 M3 N1 (A10) L3 (A11) M4 (A12) |

- *Why this shape:* all 39 signals sit in the outer three ball columns (1–3), plus one ball (M4) in column 4.
  - Columns 1–2 escape on the top layer between balls.
  - Column 3 needs one dog-bone via to L4, which the 4-layer rules allow.
- Each byte lane and its DQM are kept together in one cluster, so the 8 data lines and their mask have similar lengths.
- Data and command go on bank 7; address and clock on bank 6. That places the SDRAM beside the left edge of the BGA, between the rows of the two banks.
- **Allowed pin swaps at layout:**
  - DQ bits may be swapped **within** a byte lane. Data is just bits, so the FPGA's .lpf constraints change and nothing else does.
  - **Address, BA and command lines may NOT be swapped,** because the mode-register write sends a specific bit pattern on A0–A12.
- Left free: PCLKT7_0/1 (J1, K1) and PCLKT6_0/1 (M1 is used as BA0; L1 is used as CKE).
  - J1/K1 stay unused. If the SDRAM read timing ever needs a feedback clock, a trace from SDRAM_CLK back to a PCLKT pin is the standard fix, and these balls are kept for it.
  - The other 23 balls are no-connect and free.

**Layout notes for Block 4:**
- U10 goes to the left of U5. ~~with pins 1–27 facing the BGA~~ **Corrected at layout (§7): rotation 0, pins 28–54 facing the BGA** (90 vs 580 ratsnest crossings).
- Match all SDRAM traces to ± 10 mm of SDRAM_CLK. At 100 MHz that's ±65 ps, against ~1.5 ns of setup/hold margin.
- Keep the whole bus over the unbroken L2 GND plane.
- C110–C116 go at the TSOP pins on the top side.

**ERC (whole project):** 0 errors, 8 warnings, all expected:
- `+5V_EXT`, `LED0–3` and `BTN_USER` are dangling until Block 6.
- U5 units C, E, F (banks 0, 2, 3) aren't placed yet.
- Netlist checked: 40 SDRAM nets (39 signals + SDRAM_CLK_FPGA), none with a single node. CS#, CKE and DQM each have FPGA + SDRAM + pull-up.

**Block 4 decisions (2026-12-06, ✅ approved):**
- **B4-1: commercial W9825G6KH-6 kept.**
  - JLC DB snapshot (2026-12-05), qty 1: -6 C62246 $5.63, -6I C97572 $9.32. The difference is **$3.69**, above your ~$1 threshold.
- **B4-2: R56 0 Ω DNP** from SDRAM_CLK (the SDRAM side of R51, pin 38) to new net SDRAM_CLK_FB on **J1 (PCLKT7_1)**. K1 stays free.
  - *Why from the SDRAM side:* the feedback should show the clock as the SDRAM sees it, after R51 and the trace delay. That's what read-capture timing has to line up with.
  - Layout: R56 goes right at U10 pin 38, so the unfitted pad leaves a stub < 2 mm on the clock net. Fitting it adds a second load on SDRAM_CLK, so re-check ringing at TP if you do.
- **B4-3 (found while researching Block 5): SDRAM pull-ups R52–R55 changed 10k → 4.7k (C25900).**
  - ECP5 datasheet (DS-02012, Pin Information): "During configuration the user-programmable I/O are tri-stated with an **internal pull-down** resistor enabled". Checklist Table 9.1 gives the pull-down as **30–150 µA** (a current source).
  - Against 150 µA, a 10k pull-up only reaches 3.3 − 1.5 = **1.8 V**. That's below the SDRAM's VIH of 2.0 V, so CKE/DQM would *not* be guaranteed high, which is what §7.1 requires.
  - 4.7k gives 3.3 − 0.71 = 2.6 V (2.43 V at VCCIO −5 %), ≥ 0.4 V above VIH. Cost to the FPGA when it drives low: 0.7 mA per pin.
  - **Lesson for the remaining blocks:** every pull-up on an ECP5 user I/O must hold against 150 µA. In Block 5 this changed R64 (below).

### Block 5: camera (✅ approved, with B5-1)

Sheet `camera.kicad_sch`: J3 OV7670 module socket, U11/U12 2.8 V buffers, U5 unit C (bank 0). It's a copy of cam-adapter rev A.2 (D4, D7–D10, D19) with the Pmod connectors replaced by direct FPGA balls. Net names: `CAM_x` = sensor side, `CAM_x_F` = FPGA side.

**Your four conditions (B2-1) on the final pinout:** camera bank 0 VCCIO = +3V3 ✅; PCLK on **A7 = PCLKT0_0** (true side) ✅. The SDRAM and oscillator conditions were met in Blocks 3/4.

**Circuit, same as rev A.2:**

| Function | Parts | Rev A.2 ref | Why (short; full reasoning in cam-adapter D-list) |
|---|---|---|---|
| Module socket | J3 2 × 9 2.54 mm female, THT (C22373914, extended) | J3 | Same 18-pin breakout (D1/D6). Pinout: 1 3V3, 2 GND, 3 SIOC, 4 SIOD, 5 VSYNC, 6 HREF, 7 PCLK, 8 XCLK, 9–16 D7…D0, 17 RESET#, 18 PWDN |
| Module 3.3 V | FB5 600 Ω + C120 10 µF 0805 + C121 100 nF → `+3V3_CAM` | FB1, C3, C4 | Keeps the module's analog supply out of the FPGA's switching noise (D5) |
| FPGA→camera at 2.8 V | U11 74LVC1G34 (XCLK), U12 74LVC2G34 (A: PWDN, B: RESET#) on +2V8, C122/C123 100 nF | U3, U2 | Camera I/O is 2.8 V. A 3.3 V push-pull output into it would exceed DOVDD (D4, option C) |
| Clock series R | R60 68 Ω after U11 (XCLK), R61 ~~68~~ **33 Ω** at J3 (PCLK; 6-layer re-derivation, §7) | R11, R12 | At the *driver* end of each clock (D7). Tune after scoping |
| XCLK idle | R62 100k pull-down on CAM_XCLK_F | R10 | Defined buffer input while the FPGA isn't driving |
| Camera held off during config (D10) | R63 2.2k pull-down on RESET#_F, **R64 2.2k** pull-up on PWDN_F to **+3V3** (B5-1) | R30, R31 | See R64 note below |
| SCCB | R65/R66 2.2k to +2V8 on SIOC/SIOD, direct to FPGA | R20, R21 | Open-drain bus. The FPGA only pulls low, so the bus never sees 3.3 V (D9). The 2.8 V high level reads as "1" on the 3.3 V bank (VIH 2.0 V) |
| Data/sync | R70–R79 0 Ω on D0–D7, HREF, VSYNC | R40–R49 | Bench knob against SSN/crosstalk (D8). Camera→FPGA is direct (2.8 V ≥ VIH) |
| Test points | TP10 CAM_XCLK (sensor side, per R28), TP11 PCLK, TP12 SIOC, TP13 SIOD, TP14 VSYNC, TP15 GND | TP3–TP9 | R28 |

**Two changes from rev A.2, both found by re-deriving its numbers for ECP5:**
1. **R64 PWDN pull-up 10k → 2.2k.**
   - On the Basys 3, the FPGA side didn't fight this pull-up. On ECP5 the 30–150 µA config-time pull-down does: 2.8 V − 150 µA × 10k = **1.3 V**, below the 74LVC2G34's VIH of 2.0 V (2.7–3.6 V supply row). The camera would have powered up during configuration, which breaks D10.
   - With 2.2k: 2.8 − 0.33 = **2.47 V** ✅.
   - R63 (RESET# pull-down) now agrees with the FPGA's own pull-down, so it stays 2.2k. The D10 worst case is still met.
2. ~~**New R67 4.7k bleeder on +2V8.**~~ **Superseded by B5-1:** R64 goes to +3V3 instead, so there's no back-feed and R67 is removed.
   - When the FPGA drives PWDN_F high (3.3 V), (3.3 − 2.8) / 2.2k ≈ **0.23 mA flows backwards into +2V8** through R64.
   - U4 (XC6206) can only source current. At rest nothing else draws from +2V8: the buffers draw µA, and the SCCB pull-ups only draw while the bus is low. So the rail would creep up toward 3 V and over-drive the camera's 2.8 V SCCB pins.
   - On cam-adapter this was hidden by its 2.8 V power LED (~0.5 mA). 4.7k draws 0.6 mA (1.7 mW), more than 2× the worst back-feed.

**Bank 0 pin map** (24 balls; the grid is rows A–E × columns 2–8):

| Ball | Net | Ball | Net | Ball | Net |
|---|---|---|---|---|---|
| **A7** (PCLKT0_0) | PCLK | A2 | **XCLK** | A3 | RESET# |
| A6 | VSYNC | B3 | PWDN | A4 | SIOC |
| B6 | HREF | B4 | SIOD | A5, B5, C5, C6 | D0, D1, D2, D3 |
| A8 (PCLKC0_0), B7 | no-connect | C7, D5, D6, D7 | D4, D5, D6, D7 | C4, D4, E4–E7 | no-connect (spare) |

- **XCLK and PCLK are 5 ball pitches (4 mm) apart** (A2 ↔ A7), the BGA form of D19's "never neighbours". RESET# (A3) and PWDN/SIOC (B3/A4) sit between XCLK and the data.
- **PCLK's neighbours** (A6, A8, B6, B7, B8):
  - A8 is its own complement (PCLKC0_0) and B7 is unused. Both stay unconnected, so nothing toggles next to the clock ball.
  - A6/B6 carry VSYNC/HREF, which change once per frame/line, not per pixel.
  - B8 is in bank 1 and also unconnected (Block 3).
- All 16 signals are in rows A–D. Rows A/B escape on L1 between balls; C/D need one via each.
- **Allowed swaps at layout:** D0–D7 may be swapped freely, like D11 on rev A.2. The pixel byte is reassembled in gateware via the .lpf. PCLK/XCLK must not move.

**Layout notes for Block 5:**
- J3 on the top edge, above bank 0, with the camera facing away from the board's connectors and the module supported (R25, lesson D24).
- XCLK and PCLK on L1 over unbroken L2 GND, with a GND guard between them and +2V8 (D25).
- D0–D7, HREF and VSYNC matched to PCLK ± 10 mm.

**ERC (whole project):** 0 errors, 8 warnings, all expected:
- `+5V_EXT`, `LED0–3` and `BTN_USER` are dangling until Block 6.
- U5 units E, F (banks 2, 3) aren't placed yet.
- Netlist checked net by net:
  - every CAM_x has J3 + its series part;
  - every CAM_x_F has its series part + its U5 ball;
  - RESET# and PWDN go through separate U12 units;
  - +2V8 = U4, U11, U12, R64–R67, TP5, C12, C122, C123.

**Tool note:** U12 (74LVC2G34) is a 3-unit symbol, and the MCP tool wired all its pins against unit A. That shorted RESET# with PWDN, and ERC caught it. I deleted those stubs and placed units B/C with the new `scripts/wire_unit.py`, which computes pin positions from the symbol embedded in the sheet.

**Block 5 decisions (2026-12-07, ✅ approved with your change):**
- **B5-1: PWDN pull-up R64 2.2k now goes to +3V3 (not +2V8), and R67 is removed.**
  - The FPGA side of R64 never exceeds 3.3 V, so no current can flow back into +2V8. With no back-feed there's nothing for a bleeder to absorb.
  - Datasheet check, Nexperia **74LVC2G34 rev 13 (2023-08-22)** and **74LVC1G34 rev 10 (2023-08-18)**:
    - Features list: "Overvoltage tolerant inputs to 5.5 V", "IOFF provides partial Power-down mode operation".
    - Table 6 (recommended operating conditions): **VI = 0 to 5.5 V**, specified independently of VCC. Only VO is limited to VCC.
    - Table 5 (limiting values): VI −0.5 to +6.5 V.
    - Table 7: at VCC = 2.7–3.6 V, **VIH min 2.0 V, VIL max 0.8 V**. U4 (XC6206P282) gives 2.8 V ± 2 % = 2.74–2.86 V, so this row applies.
  - **PWDN during configuration:** the FPGA pin sinks up to 150 µA (config-time pull-down). +3V3 worst-case low is 3.21 V (B1-3), and 3.21 − 150 µA × 2.2k = **2.88 V ≥ 2.0 V** ✅ with 0.88 V of margin. So the camera stays powered down while the FPGA configures (D10).
  - **PWDN in use:** the FPGA drives 3.3 V or 0 V into an input specified to 5.5 V ✅. Driving low costs 3.3 V / 2.2k = 1.5 mA, from +3V3.
  - **RESET#, same check:** R63 2.2k pull-down and the FPGA's own config-time pull-down agree, so the input sits at 0 V ≤ 0.8 V ✅ and the camera is held in reset. When the FPGA drives RESET# high (3.3 V) into an input specified to 5.5 V ✅, it costs 1.5 mA into R63.
  - **Power-up order:** +2V8 comes from +3V3 through U4, so for a moment the buffer inputs can be at 3.3 V while their VCC is still 0 V. Table 6 allows VI up to 5.5 V at any VCC. IOFF disables the outputs while VCC = 0, so the camera pins aren't back-driven ✅.
  - XCLK input (U11): R62 100k pull-down, the same direction as the FPGA pull-down. The FPGA drives 3.3 V into it ✅.
  - +2V8 now only feeds U11/U12 VCC and the SCCB pull-ups. The XC6206 is stable at zero load, so no minimum load is needed.
- **B5-2: J3 stays a THT socket** (C22373914).

### Block 6: I/O (✅ approved)

Sheet `io.kicad_sch`: J4/J5 Pmods, J6 robot link, user LEDs and button, mounting holes, fiducials, remaining test points. U5 units E (bank 2) and F (bank 3).

**Pmod connectors J4 (Pmod A, bank 2) and J5 (Pmod B, bank 3):**
- 2 × 6 right-angle female socket, 8.5 mm (C2897426), the standard host part per the Pmod spec. Pmod pins 6/12 = +3V3, 5/11 = GND. One 100 nF per connector (C130/C131).
- **New footprint `ecp5-cam:Pmod_Host_2x06_P2.54mm_Horizontal`, pad n = Pmod pin n.**
  - *Why:* KiCad's stock socket numbers its pads odd/even across the rows, but the Pmod spec numbers 1–6 along one row and 7–12 along the other. It also mirrors host and peripheral. Rev A of cam-adapter got this wrong (D14: 3.3 V on an I/O pin).
  - Derivation, from Digilent Pmod Interface Spec doc 510-002, Fig. 2: on the host, pins 1–6 form the row **farther** from the board edge. Seen from the top with the edge to the right, pin 1 is at the top.
  - The stock footprint's mating face points to −X, its far row is x = 0, and stock pad 1 is at y = 0. Rotating the spec drawing 180° to match gives **Pmod k = stock pad 13 − 2k, Pmod 6 + k = stock pad 14 − 2k**, so Pmod 1 = stock pad 11 and Pmod 6 (VCC) = stock pad 1. That's the same mapping that cam-adapter D14 verified for the mating peripheral.
  - Pin 1 is the square pad. ⏳ At layout, check the 3D view: pad 1 must sit in the upper row, at the end that is on the left when you look into the socket.
- **Pin assignment: each Pmod column pair (k, k + 6) is a true/complement pair (PIO A/B)**, which the datasheet says supports true LVDS output on left/right banks.
  - *Why:* it costs nothing now, and a differential Pmod (e.g. an HDMI/LVDS adapter) would work without a respin.
  - Pmod pin 1 on both connectors is a **PCLKT** ball (J16 = PCLKT2_1, L16 = PCLKT3_1), so an external clock can enter from either Pmod.

| Pmod A (bank 2) | 1/7 | 2/8 | 3/9 | 4/10 |
|---|---|---|---|---|
| Balls (true/comp) | J16/J15 (PR23A/B) | F16/G15 (PR14A/B) | D16/E15 (PR8A/B) | C16/C15 (PR5A/B) |
| **Pmod B (bank 3)** | L16/L15 (PR26A/B) | N16/P15 (PR32A/B) | P16/R16 (PR35A/B) | N13/P14 (PR38A/B) |

- No series resistors on the Pmod I/O (default). The Pmod spec puts protection on the peripheral side, and a resistor would slow SPI/LVDS Pmods. See open point 2.

**Robot link J6** (2 × 5 2.54 mm pin header, C492422; R26/D-LINK):

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | +5V_EXT (in) | 2 | GND |
| 3 | SCK | 4 | GND |
| 5 | MOSI | 6 | MISO |
| 7 | CS# | 8 | GND |
| 9 | TX (FPGA out) | 10 | RX (FPGA in) |

- *Why 2 × 5 with GND at 2/4/8:* SCK sits between two GNDs. On a ribbon cable that gives the clock its own return path and shields it from MOSI/MISO.
- **R80–R85 100 Ω in series on all six signals,** at the connector.
  - *Why:* this is the only connector that goes to a different board, on a cable, often plugged in while powered.
  - The resistors limit current into the ECP5's clamp diodes. Right banks clamp to VCCIO, per R24. If the robot side is ever 5 V logic, that's (5 − 3.3 − 0.6) / 100 ≈ 11 mA instead of an unlimited current.
  - They also damp cable ringing. With ~50 pF of cable, RC = 5 ns, which is fine for SPI up to ~10 MHz.
  - ✅ **The robot MCU is a Raspberry Pi 5, 3.3 V logic** (B6-1). 100 Ω is a fuse against a mistake, not a level shifter.
- SCK goes to **G16 = GR_PCLK2_1** (a clock-routing-capable ball). If the FPGA is the SPI *slave*, SCK is an incoming clock and should go into the clock network.
- **D6 SMF5.0A TVS on +5V_EXT** (C19077497, the same as D3 on VBUS). External 5 V from the robot's supply can carry motor transients. D2 in Block 1 blocks reverse polarity, and D6 clamps spikes. Plus TP20 and a PWR_FLAG.

**LEDs and button** (bank 1 balls from Block 3):
- LED0–3 (A10, B10, A11, B11) → R86–R89 1k → D7–D10 red 0603 (C2286, basic) → GND. Active high: (3.3 − 2.0) / 1k ≈ **1.3 mA** (R27 ≤ 2 mA).
  - During configuration, the FPGA's internal pull-down keeps them dark.
- SW2 (TS-1187A, C318884) from +3V3 to BTN_USER (A9), with R90 10k pull-down. Active high, debounced in gateware.
  - *Why an external pull-down when the FPGA has one:* the internal "resistor" is a 30–150 µA current source that's only on by default. The 10k makes the idle level independent of the bitstream's PULLMODE.

**Mechanical:** H1–H4 M3 plated holes on GND, FID1–3 1 mm fiducials (R29).

**Test points:** this block adds TP16 GND (BGA), TP17 SDRAM_CLK, TP18 UART TXD, TP19 UART RXD and TP20 +5V_EXT. Everything R28 asks for is now on the schematic:
- power: TP1–TP5;
- GND ×3: TP6, TP15, TP16;
- camera: TP10–TP14;
- SDRAM CLK, UART, DONE/INITN: TP17–TP19, TP8, TP9.

**Whole schematic (Blocks 1–6):**
- **ERC: 0 errors, 0 warnings.** Every global label now has its partner, and all 8 U5 units are placed.
- Netlist checked for Block 6: every PMOD/LINK net has 2 nodes (U5 ball + connector or series R); LEDs, button, +5V_EXT and TPs as listed.
- 223 components. **Every fitted part has an LCSC number.** I added C492405 to J2, which was missing it since Block 2. C4/C7/C10 are DNP by design.
- **Extended parts: 18** (the §3 quote assumed ~16): +2 × $3.07 ≈ **+$6 per order**. The THT parts (J2–J6) are covered by the hand-solder line already in the quote.

**Block 6 decisions (2026-12-07, ✅ approved):**
- **B6-1: robot MCU = Raspberry Pi 5, 3.3 V logic** (closes the ⏳). R80–R85 100 Ω stay as mistake protection. **Silk at J6: "3.3 V logic only".**
- **B6-2: no series resistors on the Pmod I/O.** **Silk at J4/J5: "power off before plugging Pmods".**
  - *What that costs (teaching rule 3):* a Pmod hot-plugged with its pins misaligned, or charged by ESD, hits the FPGA balls directly. The silk note shifts that protection to procedure.
- Both silk notes are on the schematic (io sheet) as text, and listed in the layout requirements below.
- Review fix: **D6 footprint D_SMF → D_SOD-123F.** The LCSC part (SMF5.0A, C19077497) is SOD-123FL, the same as D3. Found by the footprint-vs-LCSC-package check.

## 6. Schematic review (pre-export checklist, schematic part; 2026-12-07)

The layout, electrical, mechanical, silkscreen and output items run at Gerber export, after layout.

| Item | Result |
|---|---|
| ERC clean | ✅ **0 errors, 0 warnings** (kicad-cli 9, whole hierarchy, 7 sheets) |
| Decoupling per pin + bulk per rail | ✅ Each IC was checked in its block: U5 21 supply balls / 21 × 100 nF + bulk on each rail; U7 4 VCCIO + 3 VCORE + VREGIN + LC-filtered VPHY/VPLL; U10 7/7; U6, U8, X1, U11/U12, U4 (C11/C12), bucks per TI matrix; module +3V3_CAM |
| Net names / single-pin nets | ✅ 307 nets, **none with a single node** apart from KiCad's explicit no-connects. One PWR_FLAG per externally fed or filtered rail |
| Footprint matches package, LCSC number | ✅ Every footprint resolves (stock libs + `ecp5-cam.pretty`). Footprint vs LCSC package compared part by part: **1 mismatch (D6) fixed**. Every fitted part has an LCSC number; C4/C7/C10 are DNP by design |
| ⏳ to check at layout | X1 uses KiCad's Abracon ASE 3225 footprint (same pin order: 1 OE, 2 GND, 3 OUT, 4 VDD). Compare its pads with YXC's 3225 land pattern. Check the Pmod footprint orientation in 3D. Re-check Pmod spec Fig. 2 against v1.3.1 |

**Layout requirements gathered from the blocks** (the input for Phase 2):
- **Stackup and placement:**
  - stackup and BGA rules per `pcb/CLAUDE.md` 4-layer section;
  - top-side BGA decoupling under the D-SIDE conditions;
  - SDRAM to the left of U5 (orientation corrected in §7: pins 28–54 face it);
  - J3 on the top edge above bank 0 (Block 5);
  - J4/J5 on the right edge, 22.86 mm (0.9″) apart (Pmod spec). **Rev B: 21.50 mm, see §7 "Placement rev B"**;
  - J1 USB with U9 ESD ≤ 5 mm away (Block 3).
- **Clocks:**
  - R51 at the FPGA end, with R56 (DNP) and TP17 right at U10 pin 38;
  - XCLK/PCLK on L1 over solid GND with guards (D19/D25);
  - USB D+/D− as a 90 Ω differential pair through U9.
- **Length matching:** SDRAM bus to CLK ± 10 mm; camera data to PCLK ± 10 mm.
- **Silk:** "3.3 V logic only" at J6; "power off before plugging Pmods" at J4/J5; pin labels on every connector; board name/rev/date.


## 7. Phase 2: layout

**Setup done (2026-12-07):**
- **Board:** `ecp5-cam.kicad_pcb` created from the schematic. 223 footprints, 307 nets, every pad assigned. The empty 2-layer placeholder from `create_project` was overwritten; it held no footprints and no copper.
- **Copper:** 4 layers. In1 = **L2.GND**, In2 = **L3.PWR**, both typed as planes.
- **Stackup:** JLC standard 1.6 mm 4-layer (JLC04161H-7628), ENIG:
  - 35 µm outer copper / 0.2104 mm 7628 prepreg (εr 4.4) / 15.2 µm inner copper / 1.065 mm core / mirror image.
  - ⏳ Read the exact thicknesses from the JLC order page before any impedance number is relied on (CLAUDE.md).
- **Net classes:**

  | Class | Track / clearance | Nets | Why |
  |---|---|---|---|
  | Default | 0.2 / 0.2 mm, via 0.3/0.6 | everything else | House rule |
  | **Power** | 0.5 / 0.2 mm | VBUS, VBUS_F, +5V, +5V_EXT, +3V3, +1V1, +2V5(A), +2V8, +3V3_CAM/OSC/PHY/PLL, +1V8_FT, GND, USB_SHIELD | The 5 V path is fused at 1.1 A, and the house table gives ≥ 0.4 mm at 1 A. 0.5 mm leaves margin. Inside the BGA and at fine-pitch pins the track necks down only where it enters the pad. L3 carries the rails as planes, not traces |
  | **Clock** | 0.2 / **0.3** mm | CLK_25M, SDRAM_CLK(_FPGA/_FB), CAM_XCLK(_F/_BUF), CAM_PCLK(_F), FT_OSCI/O, CCLK/FLASH_CLK | Clock spacing rule, plus GND guards at routing |
  | **USB** | diff pair 0.2 / gap 0.15 mm (placeholder) | USB_DP, USB_DN | ⏳ To be computed for 90 Ω once the JLC stackup is confirmed. The run J1 → U9 → U7 is short (< 20 mm), so geometry matters less than keeping the pair together over L2 |
- **BGA rule area:** board minimums are set to the BGA-field values (0.10 track/space, 0.2/0.45 via). `ecp5-cam.kicad_dru` enforces the general 0.2 mm and 0.3/0.6 via rules everywhere **outside** a rule area named `BGA_FIELD`, which gets drawn round U5 at placement.
  - *Why it's built this way:* KiCad's board minimums are global. The only way to allow 0.10 mm in one region alone is to set the floor low and raise it everywhere else with custom rules.
- DRC loads the rules without errors. The current violations are just the unplaced footprints stacked at the origin.

**Floorplan proposal (for your review, before any part is placed):**

*Fit check against R3 (≤ 60 × 60 mm):* the courtyard areas of all 223 footprints add up to **≈ 2800 mm²**. The big ones: U10 310, U5 259, J4/J5 244 each, U7 182, J3 148, 4 holes 49 each.
- Single-sided assembly (D-SIDE) puts everything on one face. A BGA board that still has to route cleanly is realistic at ~55–60 % courtyard density.
- **60 × 60 mm = 3600 mm² would be 78 %.** That's too dense to keep decoupling within 3 mm of the BGA and leave room for clock guards.
- **80 × 60 mm = 4800 mm² → 58 %** ✅ (proposed). 75 × 60 = 62 % is the tightest option I'd attempt.
- Cost: the bare-PCB price is still unconfirmed (§3, $15–45 for 5 pieces), and the step from 60 × 60 to 80 × 60 should sit inside that range.

```
        top edge = camera side (sensor faces away from the board, R25)
  0 ┌─H1──────────────────[ J3 OV7670 socket ]──────────────────H2─┐
    │ [J2 JTAG]            bank 0 ↓ (U11/U12, R60–R79)      X1 25M │
    │ ┌──────┐          ┌───────────────────┐   LED0–3 SW2         │ ┌─────┐
    │ │ U10  │  ←6/7→   │   U5 ECP5 BGA     │ ←1 (UART,clk)        │ │ J4  │ Pmod A (bank 2)
    │ │SDRAM │  (left)  │  caps at the      │   2/3 →              │ └─────┘
    │ │ vert.│          │  perimeter, top   │                      │ ┌─────┐
    │ └──────┘          └───────────────────┘                      │ │ J5  │ Pmod B (bank 3)
    │ U1–U3 bucks, U4    bank 8 ↓ U6 flash     U7 FT2232H  Y1 U8   │ └─────┘
    │ F1 D1–D3           (JTAG/config)         (JTAG = bank 8!)    │
 60 └─H3──[J1 USB-C]─U9───────────────────────────────[J6 link]──H4─┘
    0                                                              80 mm
```

**Why each part goes where it does:**
- **J3 on top, above bank 0:** the camera bus is 16 short lines with no crossings. The sensor faces away from the other connectors (R25). ⏳ The module mounting/support (D24) needs the module's pin-1 row and lens direction.
- **U10 left of U5, vertical (orientation corrected below: pins 28–54 face the BGA):** banks 6/7 are on the BGA's left side, so all 39 SDRAM lines are < 25 mm and only cross to L4 where the far pin row demands it (Block 4).
- **J4/J5 on the right edge, centres 22.86 mm apart** (Pmod spec 0.9″; **21.50 mm since rev B**, see below), A above B: banks 2 (upper right) and 3 (lower right) face them directly.
- **USB, power and FTDI along the bottom edge:**
  - 5 V enters at J1, so the bucks sit beside it and their hot loops stay short and away from the BGA.
  - U7 sits below the BGA because its JTAG pins go to **bank 8's dedicated JTAG balls, which are on the BGA's bottom rows** (T10/T11/R11/M10).
  - UART runs up to bank 1 over ~25 mm, which is fine for a slow signal.
  - U9 sits ≤ 5 mm from J1.
- **X1 at the top right, near C8 (bank 1, PCLKT1_0):** keeps the 25 MHz trace short.
- **Mounting holes:** 4 × M3 at the corners, centres 4 mm from each edge, with 7 mm keepouts. `cad/` has no chassis yet, so these are placeholders. Once the chassis exists, it must match them (or vice versa).

**Proposed small schematic change (L-1):** move the **robot-link pins from bank 2 to bank 3** so they're next to J6 at the bottom-right corner:
- LINK_SCK → **M16 (PCLKT3_0**, clock-capable, keeps the slave-clock option);
- MOSI/MISO/CS#/TX/RX → T15, T14, R15, R14, T13, all outer-ring balls.
- *Why:* otherwise six lines cross the whole right half of the board, past both Pmods. Bank 3 has 24 free balls.

**Floorplan decisions (your answers, 2026-12-07):**
- **Size 80 × 60 mm** ✅ (R3 updated from ≤ 60 × 60: the density argument is above).
- **L-1 applied:** the robot link moved to bank 3. LINK_SCK is on **M16 (PCLKT3_0)**; MOSI/MISO/CS#/TX/RX are on T15/T14/R15/R14/T13. Bank-2 balls G16/H15/B16/B15/E16/F15 went back to NC. ERC 0/0.
- **Corner M3 holes** ✅ as placeholders: (4,4), (76,4), (4,56), (76,56), 7 mm keepouts, locked.
- **D24 (camera mechanics):** J3 sits at the top edge with the lens facing outward.
  - J3 changed to a **right-angle** 2×9 socket: `PinSocket_2x09_P2.54mm_Horizontal`, LCSC **C2897429** (PM254-2-09-W-8.5, extended; the vertical C22373914 was extended too, so the count doesn't change).
  - *Why right-angle:* the module's pins leave its back face, perpendicular to its PCB. In a vertical socket the module lies flat and the lens points up. In a right-angle socket whose opening faces the edge, the module stands upright just beyond the edge and the lens looks outward, like a forward eye.
  - **H5** (M3, plated, GND) added at (20, 5) for an L-bracket or standoff that supports the module's upper mounting hole. Without it, the 18 pins carry every bump and cable tug.
  - ⏳ **Before ordering, check against the real module:**
    1. that its header is straight, not already right-angle;
    2. which socket row pin 1 lands in, which decides whether the module stands up or hangs down;
    3. its hole position, to put H5 exactly under it.

**Placement (2026-12-07), done by `scripts/place.py`; view in `review/placement_revA.png`:**
- **Order:** holes, fiducials, then anchors, then the BGA decoupling ring, then the camera and clock parts, then every other passive at the free spot nearest the pad it serves.
- **Result:** 234/234 placed, 0 courtyard overlaps. Copper DRC is clean: 0 clearance errors. What remains is 499 unrouted connections (expected) and silkscreen overlaps, which get cleaned up before export.
- **U5 at the centre (40, 28)** with a top-side decoupling ring (D-SIDE):
  - 21 × 100 nF in radial slots 2.3 mm outside the body edge. That's within 3 mm (condition 2), and each cap has room for its own via pair (condition 1).
  - 6 × 1V1 caps sit on the bottom and top rows nearest the core balls.
  - Bulk caps: one 10 µF per VCCIO bank on that bank's side, 22 µF × 2 at the SDRAM-bank corners, and 1V1/2V5A bulk below.
- **C140–C149 (new, DNP, back side under U5):** this is D-SIDE condition 5, which the schematic review missed. It's 10 × 0402 100 nF (6 on 1V1, 4 on 3V3) on the bottom side, **not fitted**, so they cost nothing. Their exact spots get set at fan-out, where they have to land between the dog-bone vias.
- **SDRAM orientation corrected:** U10 sits at rotation 0, with **pins 28–54 facing the BGA**, not pins 1–27 as Block 4 said.
  - *Why:* bank 7 (DQ) is above bank 6 (address) on the BGA's left side. Only rotation 0 keeps both pin columns in the same top-to-bottom order.
  - Crossing count of the straight-line ratsnest: **90 at rotation 0 vs 580 at 180**.
  - The far column (pins 1–27, DQ0–7, command) wraps to the BGA on L4. That's the cost either way.
- **Camera band (y 15–20):**
  - The 0R placeholders R70–R79 sit under J3 in pin order, two per J3 column.
  - R61 (PCLK) sits under pin 7, so it's at the sensor end (the driver).
  - R60 (XCLK) sits under pin 8 at U11's output; U11 is the next part right. U12 (RESET/PWDN) is at J3's left end.
  - U4 (2.8 V LDO) is beside the band, because the camera is its only load.
- **Clocks:**
  - X1 is at (54, 19), with R37 at its output.
  - R51 (SDRAM CLK, 33R) is 2.5 mm outside ball L2. The DNP R56 sits by ball J1, and TP17 is next to R51.
  - R26 (CCLK) is at the FPGA end.
- **USB:**
  - J1 is at the bottom edge with U9 above it, ≤ 5 mm from its data pins.
  - U7 is at rotation 180: its USB pins face J1, and its JTAG corner faces bank 8's JTAG balls 6 mm above.
  - Y1 sits at U7's crystal pins; U8 sits below U7 at its EEPROM pins.
- **Power:**
  - Three buck cells in a row at the bottom-left. Each has the IC, the inductor at SW, Cin at VIN/GND and Cout after the inductor, so each hot loop is < 5 mm.
  - D1, C1 and the rail TPs sit along the bottom edge.
  - F1/D3 are by J1, so the TVS is at the connector.
- **Top-right:** the LED row is on the top edge (D4 PWR, D5 DONE, D7–D10 user) with each resistor under its LED. SW2 (user) and SW1 (PROGRAMN) are below, and the INITN/DONE TPs are beside them.
- **Right edge:** J4/J5, with the area between U5 and the Pmods left open for the bank-2/3 escape routing.

#### Placement rev B (2026-12-07): sync FIFO. ⏳ Awaiting sign-off

Approved: U7 7 mm right, J1 right, J6 to the right edge, Pmods up. `scripts/place.py` re-run: 247/247 footprints placed, 0 courtyard overlaps.

**Moves and the reason for each:**

| Part | Rev A → rev B | Why |
|---|---|---|
| U7 FT2232H | (38.5, 47) → **(45.5, 48)**, rot 180 | Its 15 FIFO pins now sit under the bank-3 exits. At 38.5 they were about 6 mm left of their balls, with only 1.7 mm of height to fan across (impossible at 0.2/0.2). The extra 1 mm down makes a 1.45 mm strip for R94 |
| J1 USB-C | x 53 → **59**, bottom edge | Clears U7. Leaves a 1.4 mm gap for OSCI/OSCO to run down to Y1 |
| J6 robot link | (60.5, 45.5) → **(67.85, 47.5)**, right edge | Freed by J1's move. 3.8 mm from H4, so outside its keepout. The cable still leaves vertically |
| J5 Pmod B | y 46.21 → **43.65** | Makes room for J6 below it |
| J4 Pmod A | y 23.35 → **22.15** | As far up as H2's courtyard allows |
| J2 JTAG 1×6 | left edge (2.5, 11.5) → **(32.8, 41.9)**, below-left of the BGA | U7's move freed this column. The JTAG balls are about 25–30 mm from J2 instead of about 50 mm (see below) |
| U13 TCK gate | — → **(36.7, 43.55)**, between J2 and U7 | Its fast, unterminated output runs only 12 mm to T10 and 9 mm to J2. The long run is TCK_GATE_IN, which is source-terminated by R40 (33 Ω) at the FT2232H |
| U8 EEPROM | below U7 → bottom-left, about 20 mm away | It was squeezed out by U7's decoupling. Slow lines (EEPROM read at reset), so the length is harmless |

**Exceptions to `pcb/CLAUDE.md` (rule 3: cost recorded):**
- **Pmod centre spacing 21.50 mm, not 22.86 mm (0.9″).**
  - Cost: two Pmod modules side by side must each be under about 21.3 mm wide. Digilent's 12-pin modules are about 20.3 mm (0.8″), so they still fit, with about 1 mm between them.
  - ⏳ Check any wider module before relying on it.
- **J2 is not on a board edge.**
  - Why: it's a bench-only debug header, and the probe cable leaves vertically (1×6, 2.54 mm), so no edge access is needed. The JTAG run gets about 20 mm shorter.
  - Cost: the cable lies across the board while probing.
- **R80–R85 sit in the 1.4 mm column between J1 and J6** (R85 is on the far side of J6), still at the connector.
- **FT2232H pins 20 and 31 (VCCIO) have no cap within 2 mm.**
  - Why: they sit inside the FIFO edge, whose 1.45 mm strip carries the 15 FIFO lines at the 0.5 mm pin pitch.
  - Fix: each gets a via inward, under the package, straight to the L3 +3V3 plane. The nearest 100 nF caps are C102/C103/C104 on the same plane, so the loop goes through the L2/L3 plane pair.
  - Every other U7 power pin now has its own 100 nF cap ≤ 2 mm away (C93/C95/C96 right, C98/C102 left, C97/C99/C103/C104 bottom). In rev A most of them were 2–9 mm away.

**Keepouts that `place.py` now reserves (no parts) for the routing:**
- **FIFO strip:** y 39.8–41.25 between the BGA reserve and U7. Only R94 (CLKOUT 33 Ω) sits in it, with pad 1 directly above pin 32.
- **FIFO data corridor:** x 51.8–54.1, y 28.6–45.0. D7…D0 run from the BGA's right side down to U7's top-right corner.
  - ⏳ `bga.py` must respect it on the fan-out rerun. Its bulk-cap targets C76/C79 (x 51) currently fall inside it.
- **Crystal gap:** x 52.4–53.5, y 50.7–54.95 between U7 and J1. OSCI/OSCO run down it to Y1 (rotated 90°, under U7's bottom-right).

**Branch point: FIFO D0–D3 / JTAG (R40, R41, R42 33 Ω; R99 100 Ω):**
- **Where:** a column at x 55 (y 40.8–44.4), just right of the D0…D3 corridor at U7's top-right corner.
- **FIFO-side stubs (tee → resistor pad):**
  - D0: about 1.1 mm on L1.
  - D1/D2/D3: about 2–3 mm each, including two vias. Their tees have to pass under D0 (and each other) on L4, because the resistors sit outside the bus.
  - At 60 MHz with about 2 ns edges, the critical stub length is about 50 mm, so these stubs don't matter.
- **JTAG side (behind the resistors), Manhattan estimates, daisy-chained resistor → FPGA ball → J2 → pull-up:**

| Net | Resistor → ball | Ball → J2 | Resistor → J2 | Rev A (J2 on the left edge) |
|---|---|---|---|---|
| TDI (R41) | 23.8 | 25.5 | 29.3 | 12.9 / 53.6 / 66.5 |
| TMS (R42) | 21.8 | 29.8 | 35.6 | 13.7 / 49.3 / 63.0 |
| TDO (R99) | 24.6 | 29.7 | 34.2 | (not placed) |
| TCK: R40 → U13 input | 25.4 (TCK_GATE_IN) | — | — | — |
| TCK: U13 output → T10 / J2 | 12.0 / 9.4 | — | — | — |

- The resistors are now further from the balls (≈ 22–25 mm vs 13 mm), because they sit at the branch point instead of at the FT pins. The ball-to-J2 run has halved.
- The pull-ups R33–R36 ended up just below J2, at the far end of each daisy chain. That's an end-of-line load, not a stub.
- **Not done:** no other position gave shorter JTAG runs without blocking the FIFO corridor.

**CLKOUT (FIFO_CLKOUT → R94 → FIFO_CLK → P11):** about 11 mm.
- Pin 32 → R94: 1.8 mm, straight up.
- R94 → P11: about 9.4 mm, of which about 6 mm is inside the BGA field (P11 is 3 rows in from the bottom edge).
- Rev A: about 24 mm to K16, crossing all 14 FIFO lines.

**Tooling traps found (and fixed):**
1. `ecp5-cam.kicad_dru` had numbers without units (`(min 0.2)`). KiCad's rule parser rejects that, and **kicad-cli then ignores the whole file without a warning**. Only `pcbnew.WriteDRCReport` printed the parse error.
   - Fix: every value now has units (`0.2mm`).
   - Two rules were added and checked to load:
     - pad-to-pad gaps inside U1–U3 may be ≥ 0.12 mm, because the SOT-563's 0.15 mm gap comes from the package;
     - clock spacing doesn't apply pad-to-pad, because the FT2232H's OSCI/OSCO pins are 0.5 mm apart in the package.
2. Re-creating the board from the schematic (MCP `create_board_from_schematic`) **reset `ecp5-cam.kicad_pro`**: the net classes and minimums were silently lost. They're now reapplied by `scripts/project_rules.py`, and the 4-layer stackup by `scripts/board_setup.py`. Run both after any re-sync.

**Proposed for your review (L-2): re-order the camera balls to match J3's pin order.**
- **Today:** J3 runs RESET/PWDN … D0–D7 … PCLK/XCLK, VSYNC/HREF, SIOC/SIOD from left to right. The bank-0 balls run nearly the other way (XCLK A2, RESET/PWDN col 3, SIOC/SIOD col 4, then data). The 16 lines would cross each other **52 times** in the 5 mm between J3 and the BGA, which forces vias on a bus CLAUDE.md wants via-free.
- **Proposal:**
  - RESET A2, PWDN A3;
  - D0–D7 on A4 B4 A5 B5 C5 C6 A6 B6;
  - **PCLK stays on A7 (PCLKT0_0)**, XCLK on B7;
  - VSYNC A8, HREF B8;
  - SIOC B9, SIOD C9.
- **Result:** **6 crossings** instead of 52, and 182 mm of total length instead of 198.
- A8 is bank 0. B8/B9/C9 are bank 1, also 3.3 V, so the levels don't change. All of these balls are free today.
- Cost: one schematic edit on two U5 units, then re-place the camera band.

**L-2 applied (2026-12-07), with your change and one correction:**

| Signal | Ball | | Signal | Ball |
|---|---|---|---|---|
| RESET | A2 | | **PCLK** | **A7 (PCLKT0_0)** |
| PWDN | A3 | | SIOD | **B7** (your change) |
| D0 / D1 / D2 | A4 / B4 / C4 | | VSYNC | A8 |
| D3 / D4 / D5 | A5 / B5 / C5 | | HREF | B8 (bank 1) |
| D6 / D7 | C6 / C7 | | SIOC | B9 (bank 1) |
| | | | **XCLK** | **C10** (bank 1; you asked for C9, see below) |

- **PCLK's neighbours** (A7 has five: A6, A8, B6, B7, B8):
  - A8 VSYNC (frame rate), B8 HREF (line rate, 31 kHz), B7 SIOD (≤ 400 kHz, idle while streaming);
  - **A6 and B6 left empty** (static). The data lines that would have sat there moved to row C.
  - Your C9 variant still had **D6 on A6 and D7 on B6**, which toggle every PCLK cycle, right beside it.
- **XCLK on C10, not C9:** C9 is directly beside **C8 = CLK_25M**, the board's master-clock input, and a 24 MHz output next to a 25 MHz input couples straight into the PLL reference.
  - C10's neighbours: B9 SIOC, B10/B11 LEDs, and C9/C11/D9–D11 unused. No clocks.
- **Ratsnest:**

  | Map | Crossings | Length |
  |---|---:|---:|
  | old | 52 | 198 mm |
  | L-2 as proposed | 6 | 182 mm |
  | your C9 variant | 11 | 183 mm |
  | **final** | **15** | **185 mm** |

  The extra crossings over L-2 come from SIOD sitting left of VSYNC/HREF, which is the price of a slow neighbour for PCLK.
- `scripts/place_u5_unit.py` bug fixed along the way: it couldn't find stubs at whole-number coordinates (`127` vs `127.0`). It failed loudly with an assert, and nothing had been written.
- **LPF:** `ecp5-cam.lpf` is generated by `scripts/gen_lpf.py` from the schematic netlist (93 user I/O; dedicated JTAG/config pins left out).
  - SDRAM gets `SLEWRATE=SLOW DRIVE=8` (D-SIDE condition 4). There are `FREQUENCY` constraints for clk25 and cam_pclk.
  - Re-run the script after any pin change.
  - ⏳ Not yet checked by nextpnr (no ECP5 toolchain installed); yosys alone can't check pin constraints.


#### Routing stage 1, power (2026-12-08, ✅ done, locked)

Scripts, run in this order on the fan-out board (`bga.py` via `bga_retry.sh`): `pdn.py` (L2 GND, L3 3V3 + 1V1 planes, power corridors, stitching vias) → `pdn3.py` (L4 pours) → `refill.py` → `pdn2.py` (rails that stay tracks) → `refill.py` → `pdn3.py --stitch` (GND vias along the pour edges) → `refill.py` → `pdn4.py` (last stranded pads, J1 tab ends, lock all power copper) → `refill.py`. Before `pdn.py`, `fix_c13_c149.py` applies the two placement changes below, then `usb.py` the USB-stage moves and the locked USB pair (next section). Checks after each run: kicad-cli DRC and `viapad_check.py`.

**Approved plan (your call, 2026-12-08):** planes and pours wherever they can reach, tracks only where they can't. L3 stays one +3V3 plane plus a +1V1 comb under the core. L4 carries pours for +5V, VBUS_F and +1V8_FT. Tracks are used only for VBUS, +5V_EXT, +2V5, +2V5A, +2V8, +3V3_OSC / _CAM / _PHY / _PLL and USB_SHIELD.

**Exceptions to `pcb/CLAUDE.md` (rule 3: cost recorded):**
- **E-PDN-1: the +1V1 region on L3 is a comb, not a solid region.**
  - Why: the caBGA256 interleaves VCC (1V1) and VCCIO (3V3) balls, and the perimeter caps alternate too. Every 3V3 via inside a 1V1 region would cut a hole in it, so 1V1 runs as a spine with bars to its six balls and fingers to each cap.
  - Cost: more inductance than a solid region. Mitigated by the six back-side 1V1 caps (C140–C145, DNP option) sitting on the comb itself.
- **E-PDN-2: L4 power pours (+5V, VBUS_F, +1V8_FT) where the guide wants a GND pour.**
  - Why: as 0.8 mm tracks, +5V and VBUS_F had to detour 134–146 mm round the board. As pours they take the direct path along the bottom edge.
  - They stay clear of the BGA field, the FIFO strip and corridor, and the SDRAM side (`corridors.NO_POUR`). They don't cross an L3 split, and GND vias every ~2.5 mm along every pour edge tie the later L1/L4 GND pours to L2.
  - Cost: less L4 GND. Each pour's guaranteed width is set by a router-found corridor: +5V 1.0 mm, VBUS_F 0.8 mm (≥ 0.4 mm needed at the 1.1 A fuse rating). Elsewhere the pours are wider.
  - VBUS_F's pour ends east of JP1, because the passage past J2/JP1 only fits one pour. Its last stretch to D1.2 is a 0.8 mm L1 track.
- **E-PDN-3: VCCAUX (+2V5A) escapes G11 and L7 on L4 at 0.10 mm, inside the BGA field.**
  - Why: both balls are boxed in by 1V1/3V3 vias, so no plane region can reach them.
  - Cost: about 4 mm of 0.10 mm track per ball, carrying tens of mA, within the BGA-field rule.
  - C59 sits 1.4 mm from G11's exit and C60 0.6 mm from L7's exit, so each escape is decoupled at its end. C61 sits beside FB1.2.
- ~~E-PDN-4: narrow pocket rails~~ **withdrawn 2026-12-08.** After C13 moved (below), +3V3_PLL, +3V3_PHY and USB_SHIELD all route at the full 0.5 mm Power width.
- **E-PDN-5: 0.45/0.2 mm vias allowed round the FT2232H (rule area `FT_DECAP`, dru rule "FT2232H decoupling vias").**
  - Used only for a decoupling cap that fits neither a 0.6 mm via nor a share of a neighbour's via: C95.2, C96.2, C103.1, C105.2.
  - Cost: none in price (0.2 mm drill + 0.45 mm pad is standard at JLC). The annular ring is 0.125 mm, which carries far more than a 100 nF cap needs.

**Cap moves made in `pdn.py` (VCCAUX decoupling at the escapes, as you asked):** C56 → (46.5, 17.5), C57 → (61.25, 27.0) rot 90, C59 → (43.2, 17.2), C60 → (37.8, 38.8) rot 90, C61 → (56.67, 31.45) rot 90, TP4 → (61.83, 24.1). Each move deletes only that part's own copper.

**dru changes:**
- Zone-to-item clearance inside the BGA field is 0.10 mm, so the planes keep their webs between fan-out vias.
- The clock 3×-spacing rule no longer applies to decoupled power rails, except the buck switch nodes `SW_*`. Why: a rail tied to the planes through its caps is AC ground, like GND. Needed because U7's pin 31 VCCIO sits 0.5 mm from pin 32 CLKOUT.

**Defect found and fixed: vias in their own SMD pads.**
- What: 122 vias had their drill inside their own pad (e.g. C3.1, U10's GND/3V3 pins). The fan-out (`bga.py`) also had 22 cap vias touching their pad, 14 with < 0.1 mm web, and one back cap sitting on a ball via.
- Why it matters: an open via in or against an SMD pad has no solder-mask dam, so at reflow the solder runs down the barrel. The result is a starved joint, or a tombstoned 0402.
- Cause: the via searches measured 0.5 mm from the pad *centre*, not its edge, and only checked other nets' copper.
- Fix: every via placer now keeps the via ring ≥ 0.1 mm from every SMD pad, own net included (0.1 mm = JLC's minimum mask bridge for green). `scripts/viapad_check.py` checks it; now 0 in-pad / 0 touching / 0 under 0.1 mm.
- Consequences:
  - bga.py nudged 10 caps by 0.1–0.3 mm.
  - Seven caps share a neighbour's via through a short track: R36.1, C13.2, FB4.1, C102.2, C90.2, C106.2, C98.2.
  - Four caps had no via: C99.2, C104.1, C59.2, C60.2. All four are now connected (`pdn4.py`, see the end of this section).
  - Back cap C149 (+3V3, DNP) no longer fits under the BGA. Dropped (your call, below).

**Your decisions (2026-12-08) and what they did:**
- **C13 moved beside R12 / J1's left shield tab, 0603 → 0402** (spot superseded in the USB stage below: it became the USB pair's lane; the 0402 footprint stays) (`fix_c13_c149.py`; schematic: footprint `C_0402_1005Metric`, LCSC C1538, JLC Basic, same 4.7 nF 50 V X7R).
  - Why 0402: there is no 0603 spot near J1. The only free gap next to R12 (between R12 and U9) is 1.03 mm wide, and an 0402 fits it vertically.
  - Why there: C13 is the shield's HF bypass. Its loop is now about 2 mm (R12 → C13 → J1 tab) instead of 7 mm across the pocket.
- **+3V3_PHY at full width:** 0.5 mm. So is everything else that leaves the pocket, so E-PDN-4 is withdrawn.
- **C149 dropped** from fpga_cfg.kicad_sch and from the board. The other eight back caps (C140–C148, all DNP) stay. ERC: 0 errors.

**How the pocket now routes.** Order matters, and `pdn2.py` fixes it:
1. VBUS goes first (J1 → fuse, 7 mm).
2. +3V3_PLL takes the outer L4 lane along the board edge.
3. +3V3_PHY takes the inner one.
4. USB_SHIELD goes last. Its lane is held free while 2 and 3 route: a via beside C13, L4 west between the +5V corridor and the VBUS_F arm, then straight into J1's left tab.
5. L1 under J1's metal shell is kept for the shield's own tab-to-tab link.
- `pdn.py` keeps stitching vias out of that lane (`NO_STITCH`). C93.2 now uses a 0.45 mm FT_DECAP via (E-PDN-5) instead.
- Every other order strands one of the four. I tried all six orders of PLL / PHY / USB_SHIELD.

**Review item, ✅ resolved in the USB stage (FB4 moved next to C94 / C95, +3V3_PLL now ~6 mm):** +3V3_PLL was **61 mm** long. FB4 sits in the pocket at the bottom-left of U7, but its loads (U7 pin 9, C95) are on U7's right side. The only path left goes round J1 and back over the top.
- Electrically harmless: VPLL draws a few mA, 61 mm of 0.5 mm copper is about 60 mΩ (< 1 mV), and C95 at the pin does the filtering after the ferrite.
- But it takes routing space east of J1 and passes close to the shield.
- **Moving FB4 next to C95 (its +3V3 input can drop to the L3 plane anywhere) would shrink this to about 3 mm.** Worth doing if you agree. It doesn't block the next stages.

**Closing the last opens (`pdn4.py`):** for each plane / pour pad with no via on its copper, A* to the nearest same-net copper that has one, at 0.4 mm.
- Joined this way: R12.2, U12.2, U9.2, C13.2, U7.51, C99.2 (GND); R47.1, C104.1 (+3V3); R49.1 (VBUS_F). Each takes 0.1–1.3 mm of track and no new via.
- Placed by hand where A* is fenced in:
  - **U7.12 + C96.1 (+1V8_FT):** via just above C96. It sits 0.35 mm inside the tail of the FIFO corridor's L1 reserve, which is past U7's last FIFO pin (y 44.25), so the bus never uses that spot. Then L4 diagonally to the pour's corner below U7's GND vias.
  - **C59.2 (GND):** 0.2 mm between the FTDI_TXD / FTDI_RTS_N fan-out stubs to a 0.45/0.2 via just inside BGA_FIELD.
  - **C60.2 (GND), weak, recorded per rule 3:** no via fits within 2 mm, so it runs 0.15 mm, 4.2 mm, up the free lane to the GND via of ball T5. That's about 4 nH, so C60 misses the "≤ 2 mm to its GND via" target. VCCAUX is still decoupled by C59, C61 and its bulk cap. C60 mainly covers L7's escape.
- J1's four shield tabs are plated slots. A track ending in the corner of the slot's box missed the oval copper, so 5 such ends were extended onto the slot's centre line. (KiCad 9 can't mark duplicate pad numbers as internally connected; that needs KiCad 10.)
- All 1283 power tracks / vias are **locked**.

**State now (power stage done):** DRC **0 errors**, `viapad_check` 0 / 0 / 0, **no power or GND net unconnected**. The 248 unconnected items left are 171 signal nets, for the clock, SDRAM and Freerouting stages.


#### Routing stage 2a, USB 2.0 HS pair + USB-corner placement (2026-12-08, ✅ done, locked)

**What you asked:** open the USB lane (re-place R100, R12, C13, FB4, C91, TP10/TP11, then U9, R1, R2, C92), rerun power, route D+/D− first as a 90 Ω pair matched within 0.1 mm, no vias, continuous GND under it.

**Pipeline now:** fan-out board → `fix_c13_c149.py` → **`usb.py`** (moves + the pair, locked) → the power scripts in the order above → `fix_xtal.py` (crystal swap). The pair is drawn **before** power, so every power track and via routes round it. Check: `usb_check.py` after a refill.

**Impedance (why 0.30 / 0.20 mm):**
- Stackup from the board file: L1 → L2 GND over **0.2104 mm 7628 prepreg, Dk 4.4**, 1 oz copper, ~15 µm solder mask (Dk 3.8). That's JLC's standard 4-layer 1.6 mm stack.
- I solved it numerically (`scripts/zdiff.py`): a 2-D finite-difference Laplace solve of the cross-section, odd mode, with and without the dielectric. Sanity check: a 0.3477 mm single trace gives 50.7 Ω.
- **0.30 mm tracks, 0.20 mm gap → 90.5 Ω differential** (ε_eff 2.9, so 5.7 ps/mm).
  - The same geometry without solder mask would be 103 Ω. The mask is part of the dielectric, so it has to be in the model.
- The 0.50 mm pitch equals the USB-C contact pitch, so the pair leaves J1 already at its final geometry.
- **The neck.** The tracks narrow to 0.20 mm for the last 0.8 mm into U7's pins. At 0.30 mm they would sit 0.19 mm from pins 6 and 9 (0.5 mm pitch). The neck raises Z for < 1 mm, far shorter than the ~88 mm a 500 ps edge occupies on this board.
- The `USB` net class now carries 0.30 / 0.20 (was 0.20 / 0.15).
- ⏳ Same caveat as the guide: confirm the prepreg on the JLC order page. If you order impedance control (±10 %), quote 90 Ω differential on L1, referenced to L2.

**Topology:**
- **U9 is a flow-through part.** D+ runs from pad 6 to pad 1 along the top row, D− from pad 4 to pad 3 along the bottom row. That's why it had to sit on the westward run, with D+ (U7 pin 8, the upper one) on its top row.
- **No stub on the through path.** The ESD clamp sits *on* the line, not on a branch.
- **U9's GND and VBUS_F pins** drop through two 0.45 mm vias in its body, between the rows (drills 0.53 mm apart), so neither needs a track across the pair.
  - VBUS_F's L4 pour stops at the +5V corridor, so that via has a 0.25 mm L4 link into the pour, parallel to CC1.
- **The through path** uses J1 A7 (D−) + B6 (D+), coupled, on L1 over L2. **No vias.**
  - D+ 13.360 mm, D− 13.360 mm, **skew 0.000 mm**, measured on the routed copper by `usb_check.py`.
  - D+ is 2.4 mm longer because it goes round to U9's far row. A U on D− west of U9 makes that up. Its legs are 0.85 mm apart (0.55 mm gap ≈ 2× width), so the U doesn't couple into itself.

**Exception E-USB-1 (guide rule 4, and against your "no vias"): one crossing at J1.**
- **Why there's no alternative.** USB-C's two contact rows interleave D−/D+/D−/D+ (B7 A6 A7 B6), because the plug fits either way up. Joining the rows forces one net across the other. Under J1 the VBUS link fills the space between the pad row and the shell.
- **What I did.** B7 joins D− on L1, over A6. A6 joins D+ through two 0.45 mm vias and 1.6 mm of L4.
- **Rule area `USB_FAN`** (`.kicad_dru`): 0.45/0.2 vias and 0.15 mm clearance, the same values the BGA field uses (JLC minimum 0.09 mm). Only with those does the crossing via fit between the 0.5 mm-pitch lines.
- **Cost.** With the plug the other way up (A6 / B7) the signal takes the joins: D+ 15.30 mm, D− 14.41 mm.
  - That's **0.89 mm ≈ 5 ps of skew**, plus two vias on D+. USB 2.0 HS budgets about 100 ps of intra-pair skew.
  - The unused row's join is a ≤ 3 mm stub (≈ 17 ps), invisible to edges of ≥ 500 ps.

**GND reference (checked on the filled L2 copper, `usb_check.py`):**
- **Directly under the through path:** L2 is solid. The only exceptions are slivers of ≤ 0.007 mm², where the crossing via's antipad grazes the D− lines in the join area.
- **Under the A-row join tracks:** the only gap is D+'s own via antipad, which every via has.
- **Beside the pair:** three non-GND antipads take a bite out of the 0.6 mm (≈ 3h) return-current spread: CC1's upper via, U9's in-body VBUS_F via and FB4's +3V3 via.
  - At their nearest edge the return current is down to about 30 % of its peak, so the effect is a few-% impedance blip over < 1 mm. Accepted.

**Placement moves (each approved 2026-12-08), and why each landed where it did:**
- **U9** → (57.1, 48.25), rot 0. See topology above.
- **R1 / R2** (CC1/CC2 Rd) → (60.5, 46.2) / (60.6, 49.0), rot 90, east of the D+ line.
  - Between U9 and J1 their courtyards leave only 0.69 mm, too little for an 0402.
  - CC2 runs straight up from B5.
  - A5 (CC1) is boxed in by the pair, so CC1 drops to L4 through 2 vias and runs under the pair. That's harmless: CC is a DC detection line (no USB-PD), and L2 GND sits between it and the pair.
- **FB4** → (58.1, 45.4). +3V3_PLL is now FB4 → C94 → C95 → pin 9, about 6 mm instead of 61 mm.
  - C94.1 → C95.1 is a hand-placed 0.4 mm lane between C96 and C95.
  - That lane is where C95.2 / C96.2 used to share a GND via, so each now has its own 0.45 mm FT_DECAP via (E-PDN-5): east of C95.2, north of C96.2.
- **C92** (PHY 4.7 µF bulk) → (44.0, 56.8), beside FB3's output.
  - With FB3 it forms the LC filter, which is where a bulk cap belongs. C93 (100 nF) stays on the pin.
  - Its old spot is under U9's courtyard.
- **C91** (OSCI load cap) → (49.03, 56.94), next to Y1.3. A load cap is part of the crystal's tank, so the closer the better. This also ends OSCI's 15 mm L4 detour.
- **R100** (0R DNP strap) → (64.31, 40.66), beside R44 on FT_RESET_N, out of U7's USB pins.
- **TP10 / TP11** (XCLK / PCLK_F) → **bottom side**, 1.2 mm from a via at R60.2 / R61.2.
  - No 1.5 mm pad fits on top: J3's courtyard (the camera module overhangs it), the 0R row and the BGA field leave no room.
  - A test point is bare copper with nothing to assemble, so the bottom costs nothing. Probe from below.
  - Stub: ~2 mm plus one via (~0.5 pF), instead of 30–35 mm.
  - The search keeps the bottom pads and vias off the power stage's via spots and off C56 / C59.
- **C13 / R12** (shield RC) → (47.88, 57.37) / (46.86, 56.62), in the pocket west of Y1.
  - ⚠ **This partly undoes your earlier decision (C13 beside J1's tab).** That spot is now the D− meander.
  - Between U7's courtyard, J1's courtyard (0.5 mm above its pads) and the crystal gap there is no free 0402 spot near any shield tab. A scan of x 30–80, y 40–60 found free spots only in this pocket and at the far right edge.
  - Cost: C13's path to the shield is now about 17 mm of 0.5 mm USB_SHIELD track (L1, plus 6.5 mm on L4 and 2 vias).
    - Over a plane 0.21 mm away that's about 0.24 nH/mm, so ~5 nH in total.
    - With 4.7 nF that puts the self-resonance near 30 MHz. Above that, the track's inductance rather than the cap sets the shield-to-GND impedance.
  - Option if EMC testing ever shows shield noise: a second shield cap on the bottom side, under a tab. It would need double-sided assembly.

**State (power + USB + crystal swap):** DRC **0 errors**, schematic parity **0**, `viapad_check` 0 / 0 / 0, **no power, GND or USB net open**.
- The 236 unconnected items are signal nets, for the clock, SDRAM and Freerouting stages.
- Locked: 1277 power + 65 USB tracks / vias.

#### Routing stage 2b, clocks (2026-12-08, ✅ done, locked)

**What you asked:** after USB, route the clocks directly (`pcb/CLAUDE.md` routing step 2: shortest path, L1 over L2, series resistor at the driver, GND guard), then SDRAM, then the autorouter.

**Pipeline now:** fan-out board → `fix_c13_c149.py` → **`lanes.py`** (R61 north) → `usb.py` → the power scripts (stage 1 order) → `fix_xtal.py` → `refill.py` → **`clk_prep.py`** (R37 turn, A15 re-pin) → **`clocks.py`** → `refill.py`. Every power script now calls `reserves.power_reserve()` first, so power routes round the clock lane and the FIFO escape band (below). Checks: kicad-cli DRC (with schematic parity) and `viapad_check.py`.

**Result: all 16 Clock-class nets routed and locked (336 tracks / vias).**

| Net | L1 mm | L4 mm | Vias | Note |
|---|---:|---:|---:|---|
| FT_OSCI | 5.6 | 0 | 0 | crystal, via-free |
| FT_OSCO | 7.1 | 0 | 0 | crystal, through C90.1 in the crystal gap |
| OSC_OUT | 1.1 | 0 | 0 | X1 → R37 |
| CLK_25M | 14.8 | 0 | 0 | R37 → ball C8, in CLK_LANE |
| CAM_PCLK / _F | 1.7 / 1.2 | 0 / 0.5 | 0 / 2 | _F: dog-bone + field |
| CAM_XCLK_F | 16.4 | 8.9 | 3 | ball A15 → U11, branch to R62 |
| CAM_XCLK_BUF | 25.7 | 4.7 | 2 | U11 → R60 (⚠ review item below) |
| CAM_XCLK | 10.2 | 7.7 | 2 | R60 → J3 |
| SDRAM_CLK_FPGA / SDRAM_CLK / _FB | 1.2 / 3.0 / 1.7 | 0 / 6.9 / 0 | 0 / 4 / 0 | |
| FIFO_CLKOUT / FIFO_CLK | 0.7 / 2.2 | 0 | 0 | |
| CCLK / FLASH_CLK | 18.5 / 6.7 | 14.6 / 2.1 | 4 / 2 | config only |

Why L4 at all: the router charges 3× per mm on L4 and 4 mm per via, so a clock only leaves L1 where L1 has no path. L1's return current flows in solid L2 right under it. L4's returns in L3, which is split between rails, and every via is a break in the return path.

**Clock-to-signal spacing: 0.3 mm, enforced by the router now (`route.py` `clr_sig`).**
- The dru's "Clock spacing" wants 0.3 mm (1.5× the general gap) between a clock and any other *signal*. Power and GND get 0.2 mm, because a rail decoupled to the planes is AC ground and has no victim to disturb.
- Before this stage the router used 0.2 mm everywhere and left the 0.3 mm to DRC, which found 64 violations. Now the router keeps 0.3 mm from signal copper itself. For each piece of a net it tries, in order:
  1. 0.3 mm everywhere;
  2. 0.3 mm except within 1.2 mm of the net's own pads and in a 1 mm band round the BGA field (fan-out finger ends at 0.8 mm pitch leave no room for 0.3 mm);
  3. 0.2 mm everywhere.
  It takes (2) over (1) when (2) is clearly cheaper (< 0.8× the cost); otherwise the strict route wins. Without that, FT_OSCO's 0.3 mm route went 74 mm round the board with 4 vias, instead of 7 mm down the crystal gap. Every escape is logged. In this run five pieces escaped, all at a BGA ball or a tight 0402 row (CAM_PCLK_F, SDRAM_CLK_FPGA, SDRAM_CLK_FB, CCLK, and FT_OSCO's piece at C90). None needed (3).
- Vias don't get the pin-escape waiver: a via beside a neighbour's pad is not a pin escape.
- The via-site check now allows 0.04 mm for raster rounding (was 0.03): an off-grid via can be misjudged by up to half a cell diagonal (0.035 mm), and one SDRAM_CLK via landed 0.1991 mm from a +3V3 via.

**Exceptions to `pcb/CLAUDE.md` (rule 3: cost recorded):**
- **E-CLK-2: the 25 MHz clock lane.** `CLK_25M` runs from R37 (at the oscillator, east) to ball C8 (top row) through `CLK_LANE` (`reserves.py`: L1, y 16.36–17.00, x 39.6–54.0, plus a riser to C8's finger end). It's the strip between the camera 0R row and the BGA's finger ends.
  - **Opening it took four approved moves:** C59 0.1 mm south to (43.2, 17.3); R61 0.4 mm north (`lanes.py`, its TP11 via moves with it); and two decoupling drops moved out of the strip. The +2V5A drop (`pdn2.py`, hand-placed at (41.3, 17.33)) and the +1V1 drop at C56.1 (`pdn.py`'s stitch fallback, (44.9, 17.28)) now use 0.45/0.2 mm vias inside rule area `TOP_DROP`. The 0.85 mm left between the lane and the finger ends is too narrow for a 0.6 mm via plus its clearance (dru rule "Top-edge drop vias").
  - **Second part:** the lane is 0.64 mm wide (0.2 mm track + 0.2 mm each side). The full 0.3 mm spacing would need 0.84 mm, which means moving the 0R row again. So CLK_25M keeps 0.2 mm to its neighbours only for segments wholly inside the lane (rule areas `CLK_LANE`, 0.6 mm longer at each end, and `CLK_LANE_RISER`; dru rule "25 MHz clock in CLK_LANE"). Elsewhere it keeps 0.3 mm.
  - **Cost:** about 14 mm of the FPGA's master clock run 0.2 mm from the camera data 0R pads (CAM_D*, 24 MHz max) and the top fan-out fingers. The L1 GND pour can't reach in between, so there's no guard there. The L2 plane 0.21 mm below still carries the return. CLK_25M feeds the PLLs, which filter jitter above their loop bandwidth, so coupled edges from slower data matter less here than on a camera clock.
- **E-CLK-3: a clock's own chain at 0.2 mm** (dru rule "Clock to its own chain"; `clocks.py` `CHAINS`). The chains: FT_OSCI–FT_OSCO, OSC_OUT–CLK_25M, CAM_PCLK–CAM_PCLK_F, CAM_XCLK_F–CAM_XCLK_BUF–CAM_XCLK, SDRAM_CLK_FPGA–SDRAM_CLK–SDRAM_CLK_FB, CCLK–FLASH_CLK, FIFO_CLKOUT–FIFO_CLK.
  - Why: the 0.3 mm rule protects *other* signals from a clock's edges. Between the two ends of a series resistor, or a buffer's input and output, the "victim" carries the same edge a few ps later. Coupling between them changes nothing.
  - Cost: none electrically. It's needed because every series resistor puts both nets 0.5 mm apart on its own pads.
- **E-CLK-4: two escapes, each 0.03 mm short of 0.3 mm, each limited to one pair of nets** (dru rules "CCLK past R56", "SDRAM_CLK escape past CKE", 0.25 mm).
  - CCLK passes R56.2 (SDRAM_CLK_FB) in the config-resistor cluster west of the BGA. The two never run at the same time: CCLK only toggles while the FPGA loads its bitstream, and SDRAM_CLK_FB only once the design is up and clocking the SDRAM.
  - SDRAM_CLK leaves U10 pin 38 past pin 37 (CKE). That's the TSOP-II's 0.8 mm pitch. CKE is quasi-static (held high in normal operation) and is sampled on CLK's rising edge, so a coupled edge lands when CKE is already settled.

**Placement and pin changes (each approved 2026-12-08):**
- **R37 rotated 180°** (`clk_prep.py`). OSC_OUT had looped round R37 and boxed CLK_25M in. Turned, X1 → R37 is 1.1 mm and R37's output faces the lane.
- **CAM_XCLK_F re-pinned A12 → A15** (`usb.kicad_sch`, `ecp5-cam.lpf`; ERC 0). A12 had no L1 escape past C59, and its only path went over the +3V3 / +1V1 split on L3. A15 escapes on L1 through a corridor east of the finger ends. XCLK is an output, so any bank-1 pin does; it needs no clock-capable pin.
- **C90 into the crystal gap, ⚠ instead of the option you approved (rotating Y1 90°, C90 in line).** Rotating Y1 doesn't fit: at 0/180° its courtyard is 4.3 mm wide, which runs into J1's courtyard on one side and leaves no room for C91 beside C13/R12 on the other.
  - What I did (`fix_xtal.py`): C90 → (53.05, 53.7), rotated 90°, pin 1 (OSCO) facing Y1. FT_OSCO now runs down the gap through C90.1 to Y1.1. Both crystal lines are L1, via-free, 5.6 / 7.1 mm. The track adds ~0.3 pF, well inside the load-cap tolerance.
  - C90.2's GND via is a 0.45/0.2 mm via (FT_DECAP, E-PDN-5) at (53.0, 52.35), directly above the pad. A 0.6 mm via would have to sit at x ≥ 53.0, where J1's copper leaves no room, and it would close the 0.66 mm OSCO needs past U7's pin tips.
  - **This moved a power drop:** +3V3_PHY's L1 → L4 drop sat where C90 now is (its via would have overlapped C90.1). It now drops at (53.65, 51.3), above C90's GND via, and runs L4 down x 53.72 into the old diagonal. Widths unchanged: 0.3 mm on L1, 0.5 mm on L4.
- **The +2V5 trunk moved south of the FIFO escape band.** `ESC_BAND` (L1 + L4, x 39–45, y 38.6–41.5) is kept free for the bank-3 escapes to U7's top pins, which the trunk was blocking at 11 finger ends. The trunk now runs 48.1, 38.6 → 44.9, 41.8 on L4 (43.5 mm in total).

**Rule areas added:** `TOP_DROP`, `CLK_LANE`, `CLK_LANE_RISER`. They label regions for the dru and forbid nothing.

**Unused mechanism, kept:** `clocks.py` `ESC` can turn a BGA escape into a 0.45 mm via outside the field (delete the finger, drop to L4). Re-pinning A15 made it unnecessary. It's kept in case SDRAM needs it.

**Also fixed along the way:**
- The buck switch-node stubs (SW_3V3 / SW_1V1 / SW_2V5, from placement) were the only unlocked power copper. `pdn4.py` locks them now.
- `fix_xtal.py` now stops with an error if no GND via spot exists. Before, it carried on and never saved the board.

**⚠ Review item: R60 is at the wrong end of CAM_XCLK_BUF.**
- The guide puts the series resistor at the driver. Here U11 (74LVC1G34 XCLK buffer, at (53.3, 23.0)) drives the line, but R60 sits by the camera header at (43.4, 16.0). The line between them is 30 mm (25.7 L1 + 4.7 L4, 2 vias).
- A 1–2 ns LVC edge "sees" a line as a transmission line beyond roughly 25–50 mm, so this is near the limit. With R60 at the far end the source isn't damped, and any ringing reaches R60 before R60 can do anything about it.
- **Options:**
  - (a) move R60 next to U11.4;
  - (b) move U11 to the header, so its input (CAM_XCLK_F) becomes the long line, driven by the FPGA. ⚠ Correction: this assumed a series resistor at the ball, but R62 is the 100 kΩ input pull-down; CAM_XCLK_F has no series resistor;
  - (c) leave it, and add a scope check of XCLK at the camera to bring-up.
- (b) is electrically the cleanest: the FPGA output is slew-controllable, and U11 then drives only ~4 mm. Needs your call: it's a placement move. **Outcome: see "Status after the clock stage" below.**

**State (power + USB + clocks):** DRC **0 errors**, schematic parity **0**, `viapad_check` 0 / 0 / 0. No clock track is under 0.2 mm outside the BGA field: the only 0.1 mm clock segments are field escapes, ending at most 0.2 mm past the field edge.
- 220 unconnected items left, all of them signal nets for the SDRAM and Freerouting stages.
- Locked: 1227 power + 336 clock tracks / vias. The USB pair is unchanged (`usb_check.py`: skew 0.000 mm, the same ≤ 0.007 mm² L2 slivers as stage 2a).

#### Status after the clock stage (2026-12-08)

**Done and committed (942b0a9):** power (stage 1), USB pair (2a), all 16 clock nets (2b), all locked. DRC 0 errors, schematic parity 0, ERC 0, `viapad_check` 0 / 0 / 0, USB skew 0.000 mm.

**Left:**
1. ~~XCLK source termination~~ **decided 2026-12-08: keep the committed layout**, with slow FPGA edges and a bring-up check (below).
2. Stage 3: SDRAM (length-matched to SDRAM_CLK, DRC).
3. Stage 4: Freerouting for the remaining signals (`-de board.dsn+board.kicad_pro -mt 1`, keepouts for edges and fiducials), then the L1/L4 GND pours, DRC, and the width check.
4. The pre-export review, with a stop before export.
5. 220 unconnected items: all signal nets.

**Compromises carried (each recorded above, with its cost):** E-PDN-1…5, E-USB-1, E-CLK-2…4. Also: C13's shield path is ~17 mm (~5 nH); C60's GND path is 4.2 mm; C90 sits in the crystal gap instead of Y1 being rotated; CAM_XCLK_F was re-pinned to A15; CAM_XCLK_BUF is 30 mm with R60 at the receiver end (below).

**The XCLK attempt (2026-12-08, not adopted).**
- **Option (b), U11 to the header, doesn't fit.** A courtyard + copper scan of the top side found the nearest legal SC-70-5 spot 19 mm from R60. J3's courtyard covers x 27–51, y 0–15 (the camera module overhangs it), and the 0R row, the clock lane and the BGA's top-edge caps fill the rest. The nearest 0402 spot to ball A15 is 6.2 mm away, and it's R60's own spot in the 0R row. No spot within 2 mm of A15 exists on the top side.
- **Approved fallback, "R101 33R at the nearest spot, U11 stays, R60 next to U11.4" (stashed: `git stash list`, "XCLK option 2 attempt"): it doesn't route.**
  - Schematic: A15 → CAM_XCLK_F → R101 → CAM_XCLK_IN → U11.2 + R62, ERC 0.
  - Layout: R101 at R60's old spot, R60 at (60.5, 18.5), the only free 0402 spot near U11.
  - The trouble: R101's spot is north of CLK_LANE, while A15 and U11 are south of it. CAM_XCLK_IN has to cross the lane and then thread the U11 corner, which R60's new link needs too. I tried 3 routing orders × 2 R101 orientations; none connects all four nets. Where CAM_XCLK_IN does connect, it's 44 mm at 0.2 mm spacing the whole way, worse than today.
- **Committed with this decision:**
  - `cam_xclk` SLEWRATE=SLOW DRIVE=4 (`gen_lpf.py` → `ecp5-cam.lpf`). This slows the FPGA's edge into the 25 mm CAM_XCLK_F line, which has no series resistor.
  - `project_rules.py` now carries the USB class at 0.30 / 0.20 mm. Before, rerunning it would have silently reverted the stage-2a impedance setting.
- **Electrical picture for the decision.** A line acts as lumped (no reflections worth terminating) while its delay is under about 1/6 of the edge's rise time.
  - At ~6 ps/mm, a 1 ns edge gives ~28 mm; FPGA SLOW slew (~2–3 ns) gives > 50 mm.
  - So, with slow slew, CAM_XCLK_F (25 mm) is safely lumped. CAM_XCLK_BUF + CAM_XCLK (~40 mm in all, with LVC1G34 edges of ~1–2 ns) is borderline.
- **Your decision (2026-12-08):** keep the committed XCLK layout (U11 and R60 where they are, no R101). The stash was dropped.
- **Bring-up check, XCLK:** scope XCLK **at the camera pin** (J3 pin 8, or TP10 underneath). Use a short ground spring, not the 15 cm ground lead, which rings by itself at ~100 MHz.
  - Look for overshoot or ringing beyond ~10 % of 2.8 V, or a double edge near the threshold.
  - If it rings, raise R60. It's 68 Ω now; try 100 Ω next. Both are 0402 swaps on the same pads.
  - If instead the edges come out slow (rise > ~5 ns, or a rounded, triangular 24 MHz wave), step down to 33 Ω.
  - Why raising it helps even at the "wrong" end: at the far end, R60 doesn't terminate the line. It forms a low-pass with the camera pin's input capacitance (~5–10 pF), and that softens what the pin sees: 68 Ω × 10 pF ≈ 0.7 ns, 100 Ω ≈ 1 ns. Ringing on the line itself stays, but the camera pin is the one point that matters.

#### Correction (2026-12-16): six clock joins were open

Found before the SDRAM stage, in the DRC's *unconnected* list, which the clock stage had read as "signal nets only".
- **What:** six clock joins never touched copper: CAM_PCLK → J3.7, CAM_XCLK → J3.8, CAM_XCLK through TP10, CAM_PCLK_F through TP11, FT_OSCI → Y1.3, SDRAM_CLK through TP17. TP10, TP11 and TP17 sit *in* their clock's path (the track runs through the test-point pad, so there's no stub), which means each of these left the clock itself open, not just a test point.
- **Cause:** `rast.py` painted every pad as its bounding box. On a round pad (header pins, 1.5 mm test points) the router then ended tracks in the box corner, up to 0.27 mm outside the copper circle. On Y1.3 a track ended exactly tangent to the pad (0 mm overlap), which the raster's 3×3 labelling counts as joined and KiCad doesn't.
- **Why DRC said "0 errors":** an open join isn't a DRC *error*, it's an *unconnected item*. The stage summaries counted errors and then assumed the unconnected list held only unrouted signal nets. **Gate added:** after each stage, list the unconnected items per net class; anything in Power, Clock or USB is a failure.
- **Fix:**
  - `rast.py` paints each pad's real copper polygon;
  - `route.py` aims at target cells ≥ 0.1 mm inside the copper;
  - `fix_joins.py` extended the six dangling ends (plus a thin corner overlap at R56.1) into their pads, locked like the tracks they extend.
  - DRC: 0 errors, parity 0, 214 unconnected (was 220), none in Power / Clock / USB. `viapad_check` 0 / 0 / 0, USB skew 0.000 mm.
  - Re-running the earlier stage scripts from scratch now behaves slightly differently: round pads block less copper than their bounding boxes did. The board in git is the reference.

#### Stage 3, SDRAM (2026-12-16): ⏳ blocked, needs your decision

**Length budget (`scripts/netlen.py`, path length ball → SDRAM pin, each L1↔L4 via counted as 1.5 mm of barrel):**
- SDRAM_CLK = 7.32 (ball L2 → R51) + 1.02 (R51) + 16.16 (R51 → U10.38: L1 → L4 → L1 through TP17 → L4 → L1, four vias) = **24.5 mm**. Window for ±10 mm: **14.5–34.5 mm**.
- That's wide enough: far-column nets (under U10 on L4) come out at about 28–33 mm, near-column nets at about 15–20 mm; the four shortest near ones may need a small meander.

**Why it doesn't route as placed (probe: `review/sdram_escape_stage3.png`, SDRAM fingers in green):**
- The bank 6/7 fan-out ends 35 SDRAM lines at x 28.85, ~25 on L1 and 10 on L4, at **0.4 mm pitch with no room for a via** between them. The far column's 19 nets have to reach L4 somewhere; at 0.4 pitch they can only do that once the bus has spread out.
- 0.5–1.5 mm west of the finger ends there's a **wall of parts and locked copper**: C72 (bank-7 100 nF, placed by `bga.py`'s spiral fallback) with its two vias, right in front of 8 fingers; R64, C81 + vias; R25 (CCLK pull-up) and the CCLK via; R56, R51 and the SDRAM_CLK chain's vias; R21; a +3V3 via.
- Routed **one at a time, alone on the board**, 19 of the 35 nets have no path at all. With the wall parts removed (scratch copy) every net routes alone, but routed together the greedy router still strands 15–18, and Freerouting (SDRAM nets only, other nets cut to one pin, `scripts/fr_subset.py`) strands 33 of 78 connections. It also sees 2602 "violations" before it starts, because it doesn't know the 0.10 mm field rule, and it then runs out of Java heap.
- Capacity itself is fine: every vertical cut between the field and U10 has room for 40–50 tracks on L4 and 11–34 on L1. The problem is the **escape**: which line changes layer where, in what order.
- L3 under U10 and the whole corridor is solid +3V3. The only +1V1 split nearby is the arm leaving the BGA's bottom-left corner (x 30–32, y 33–39), clear of the L4 path.
- The field's ball-free strip (x 29.4–33.6, between the field edge and ball column 1) holds only SDRAM fingers plus a few GND/+3V3 field vias near its corners.

**Options** (each changes locked copper, so none is started):
- **(1) Re-plan the escape — recommended.**
  - a) Re-route the SDRAM nets' own fingers in the field's ball-free strip. Far-column nets drop to L4 there (one 0.45/0.2 in-field via each, the field rule). Near-column nets that are on L4 come up to L1. At the field edge, L1 then carries the near column + clock and L4 the far column. This touches only SDRAM nets' own locked copper.
  - b) Clear an L1 corridor between the field and U10's near pins: move C72, R64, C81, R25, R21, R23, R29, R32, R53, R55; redo their dog-bone vias and the CCLK / INITN / CFG_1 / FLASH_IO0/3 routes.
  - c) Re-place R51 / TP17 / R56 in line with the clock's lane and re-route SDRAM_CLK as one of the bus's L1 lines.
  - Result: near column all L1 over solid L2 GND with **no vias** (the guide's rule for SDRAM); far column on L4 over the +3V3 plane with 2 vias each, the cost Block 4 already accepted for that pin row.
- **(2) All-L4 bus:** only (a), with every SDRAM line dropping to L4 in the strip and coming up beside its pin inside U10's body. Under the wall, L4 has only vias, so almost nothing else moves, and SDRAM_CLK stays as routed. Cost: against the guide ("keep SDRAM on L1 over L2"); every line gets 2 vias and returns through L3 +3V3, so every via needs a GND–3V3 cap nearby for the return current to jump planes.
- **(3) Only clear the wall (b + c), keep the fingers.** Least change to the fan-out, but unproven: on the cleared copy both routers still failed, because 25 L1 fingers at 0.4 pitch still have to sort themselves out and find via room outside the field.

---

#### 6-layer migration, step 2 (2026-12-22): stackup, rules, terminations

**Your decision (2026-12-22):** move to 6 layers, L1 sig / L2 GND / L3 sig / L4 power / L5 GND / L6 sig, stackup **JLC06161H-3313E** (confirmed in JLC's quote tool, §3). Plan approved with your additions (stops after step 2 and after step 5). Guide: pcb/CLAUDE.md "JLCPCB 6-layer boards".

**Done in step 2 (`scripts/board_setup.py`, idempotent):**
- 6 copper layers named L2.GND / L3.SIG / L4.PWR / L5.GND, and the full 3313E dielectric stack (0.0994 / 0.1 / 1.12 / 0.1 / 0.0994 mm, εr 4.1 / 4.6 / 4.4+4.6 / 4.6 / 4.1), board thickness 1.6504 mm.
- Planes: +3V3 and +1V1 moved In2 → **In3 (L4.PWR)** unchanged in shape; a new **L5 GND** plane on In4 (same outline as L2). Every through via already reaches both, so no copper was added: the GND stitching vias now tie L2 and L5 together everywhere (DRC's `via_dangling` dropped from 34 to 1 for that reason).
- The B.Cu pours (+5V, VBUS_F, +1V8_FT) are renamed `L6_*` (B.Cu is L6 now); the stage scripts `pdn.py`, `pdn3.py`, `place.py` build the 6-layer version if re-run.
- All six copper rule areas (BGA_FIELD, CLK_LANE, CLK_LANE_RISER, FT_DECAP, TOP_DROP, USB_FAN) now cover all six layers, so the field and lane rules hold on L3 and L5 too.
- `project_rules.py`: USB class **0.17 / 0.20 mm** (90 Ω differential on L1). Re-running it also restored the `CAM_XCLK_IN` Clock pattern, which the script had and the committed `.kicad_pro` had lost.
- `refill.py` now fills twice. **Why:** the .kicad_dru's `B.intersectsArea('BGA_FIELD')` tests a zone by its *fill*. A plane with no fill yet "misses" the field, so the first fill used the general 0.2 mm instead of the Clock class's 0.3 mm round clock vias, and DRC then flagged 43 clock vias in L4/L5. After the second fill: 0.

**Line impedance, then and now** (2-D field solve, `zsolve` in the session scratchpad; validated against IndieRF's JLC-3313 L1 to ±1 Ω):

| Track | 4-layer L1 (7628 0.2104) | 6-layer L1 / L6 (3313 0.0994) | 6-layer L3 |
|---|---:|---:|---:|
| 0.20 mm (house, clocks) | 69.9 Ω | **45.9 Ω** | 39.4 Ω |
| 0.10 mm (BGA field) | 87.9 Ω | 62.6 Ω | 54.2 Ω |
| 50 Ω single-ended | — | 0.167 mm | 0.122 mm |
| 90 Ω diff | 0.30 / 0.20 (stage 2a) | **0.166 / 0.20** | 0.119 / 0.20 |

**Exception E-6L-1: USB under the 0.2 mm house width** (as first set: 0.17 mm; the final geometry is in step 4). For 90 Ω on a 0.0994 mm prepreg, that's the width physics gives; the 0.20 mm gap keeps the house spacing. Cost: ±20 % etch tolerance matters more on a thinner trace (±0.034 mm ≈ ±4 Ω); within JLC's ±10 % impedance tolerance. **The routed USB pair is still the 4-layer 0.30 / 0.20 geometry (≈ 63 Ω differential now): it's re-routed in step 4.**

**Series terminations re-derived (your addition).** Rule (CLAUDE.md, 6-layer section): the smallest standard value with **R_s ≥ Z0 − R_driver,min**, so the line is never under-damped at the driver's strongest corner. Z0 = 46 Ω (0.2 mm on L1/L6). Driver impedances are bounded from the datasheet output spec (R ≤ ΔV / I at the VOL/VOH test point), with the strong corner taken as about half the bound. ⏳ Each estimate should be confirmed against the part's IBIS model; every value below is an 0402 swap on the same pads.

| R | Net, driver | R_driver (bound / strong) | Length | Rule gives | Was → **now** |
|---|---|---|---|---|---|
| R51 | SDRAM_CLK, ECP5 LVCMOS33 DRIVE=8 SLOW | ≤ 50 (0.4 V / 8 mA) / ≈ 25 | 24.5 mm | ≥ 21 | 33 → **22 Ω** (C25092, basic) |
| R37 | CLK_25M, X1 CMOS oscillator | ⏳ ≈ 40 / ≈ 15–20 | 15.9 mm | ≥ 26–31 | **33 Ω, kept** |
| R61 | CAM_PCLK, OV7670 output (COM2 drive 1×–4×) | ⏳ ≈ 60 / ≈ 20 at 4× | 3.4 mm + module | ≥ 26 | 68 → **33 Ω** (C25105) |
| R94 | FIFO_CLKOUT, FT2232H (EEPROM drive 4–16 mA) | ⏳ ≥ 25 at 16 mA | 11 mm | ≥ 21 at 16 mA; none at 4 mA | **33 Ω, kept** (see below) |
| R40–R42 | TCK/TDI/TMS, FT2232H MPSSE | as R94 | 22–36 mm | as R94 | **33 Ω, kept** |
| R99 | FIFO_D2 ↔ JTAG_TDO | — | — | isolation, not a termination | **100 Ω, kept** |
| R60 | CAM_XCLK, at the camera (receiver) end | — | 30 + 18 mm | not a source termination: RC with the camera pin | **68 Ω, kept** |
| (R101) | CAM_XCLK_F, ECP5 DRIVE=4 SLOW | ≤ 100 / ≈ 50 | 25 mm | ≥ 0 → none | **not fitted** |

- **Why most values hold or drop:** a lower Z0 needs less series R. On the 4-layer board (70 Ω) the same rule gives 45 Ω for R51, so 33 was slightly *under* there; at 46 Ω it is over, and 22 is the match.
- **R61 68 → 33:** 68 was set against a ~70 Ω line. At 46 Ω, 68 + 20…60 Ω is 1.9–2.8× over-damped; 33 meets the rule at the 4× drive corner. PCLK at 24 MHz would have tolerated 68, so this is the consistent value rather than a fix.
- **R94, R40–R42 stay 33:** the FT2232H drive is an EEPROM setting we haven't fixed. At 16 mA the rule gives 22; at 8 mA 33 is about matched; at the 4 mA default no resistor is needed and 33 only slows the edge. 33 is the safe value across all four settings. ⏳ Bring-up: if the EEPROM is set to 16 mA for the 60 MHz FIFO, change R94 to 22 Ω.
- **R101 isn't needed, and the move makes that better:** with DRIVE=4 the FPGA's own output impedance (≈ 50 Ω strong corner) already meets Z0 46 Ω, so it is its own source termination.
- **U11 → CAM_XCLK_BUF (no source resistor possible, 2026-12-08 decision):** a ~20 Ω LVC driver into the line reflects Γ = (20 − 46)/(20 + 46) ≈ −0.4, against ≈ −0.56 at 70 Ω. Less ringing than before; the bring-up XCLK scope check stays as written.
- The SDRAM bus, FIFO bus and camera bus have no series resistors and need none: DRIVE=8 SLOW / lumped lines (< 40 mm against ≥ 1.5 ns edges), unchanged by the stackup.

**State after step 2:** DRC **0 errors** (512 → 479 warnings: 33 fewer `via_dangling`), schematic parity **0**, ERC 2 warnings (`unconnected_wire_endpoint`, the same two as the committed schematic), `viapad_check` 0 / 0 / 0, `usb_check` unchanged from the committed board (skew 0.000 mm; the same five L2 slivers at the J1 vias), **214 unconnected, all Default class** (none in Power / Clock / USB).

**Not done yet (steps 3–6 of the plan):** +2V5 / +1V8_FT into L4 islands (step 3), USB re-route at 0.17 / 0.20 + GND vias at clock layer changes (step 4), the ball reassignment and fan-out redo with the floorplan PNG (step 5, then a stop for your review), then routing.

#### 6-layer migration, step 3 (2026-12-22): power trunks into L4

You were away (14:00–19:00), with standing instructions: pick the option that best follows pcb/CLAUDE.md, record it with the alternatives, and continue. Decisions below are made on that basis.

**Done (`scripts/power_l4.py`; render with `scripts/render_l4.py` → `review/l4_power_6layer.png`, local only: `*.png` is git-ignored):** the **+2V5 trunk east of x 39.2** (13.9 mm of 0.5 mm L6 track, including the NE diagonal across the FIFO D0–D3 path and the run under the field's south-east corner) is now an **L4 island**.
- The island is 1.0 mm wide along y 40.4 and 1.6 mm wide up x 52.5, ending at the FB1 via. +2V5 is VCCAUX (~50 mA), well within 1 mm of 0.5 oz inner copper.
- L6 keeps the short west run (regulator corner → x 39.2, beside J2/U13). A new locked 0.6/0.3 via at (39.2, 41.8) drops it to L4.
- *Why an island instead of a track:* nothing references L4 for its return (L3 sees L2 GND at 0.1 mm and L4 at 1.12 mm), so cutting L4 costs no signal its return path. A zone also flows round any via placed later, while a track blocks the site.

**Decision D-6L-3a: how the +2V5 island runs.** Tried, in order:
1. **Buffer the old track path into a 2 mm strip.** It sealed a +3V3 pocket between the strip and the +1V1 comb (1 Power open) and wrapped round J2.1 (starved thermal).
2. **A path of its own from the regulator via.** This still crossed the mouth of the +3V3 tongue between the comb arms at x 31–34. The middle arm's tip leaves ~0.15 mm, under the 0.25 mm minimum fill width.
3. **(chosen) Split the trunk at x 39.2, east of the comb arms.** The cost is 11 mm of +2V5 track left on L6 west of x 39.2, where only J2/U13 and the config pull-ups sit.

Both rejected versions also showed DRC's clock-to-plane clearance mismatch for islands touching the field. The island now stays ≥ 0.3 mm outside BGA_FIELD.

**Decision D-6L-3b: rails left on L6, with why.**
- **+2V8 and +3V3_CAM (north, camera corner):** tried as L4 islands. They enclosed +3V3 vias between them, cutting those off the +3V3 plane (4 Power opens), and the two islands split +3V3_CAM. They stay as L6 tracks. The camera bus escapes north on L1/L3, so on L6 they cost only via sites. *Alternative not taken:* re-path them as islands with planned +3V3 channels; possible, but no routing need justifies it yet.
- **+2V5A (FB1 → balls G11/L7, C59–C61, TP4):** its trunk joins 0.1 mm stubs inside the BGA field, where L4 is the +1V1 comb. An island there would cut the core supply. It stays on L6.
- **+1V8_FT, +5V, VBUS_F pours and +3V3_PHY / +5V_EXT tracks:** these are in the south power strip, under U7 and at J5/J6. They're clear of the BGA escape, so they stay on L6 (least change).

**Gates:** DRC 0 errors, parity 0, 214 unconnected (all Default, none Power/Clock/USB), `viapad_check` 0/0/0, `usb_check` unchanged (skew 0.000 mm).

#### 6-layer migration, step 4 (2026-12-22): USB pair at 90 Ω; clock return vias

**Solver refinement first.** `scripts/zsolve.py` (now in the repo) puts its open boundaries ≥ 1 mm from the copper. The scratch version used a 1.2 mm-wide domain, which read ~1 Ω high. The table in step 2 moves slightly: L1 0.2 mm 45.0 Ω, 0.1 mm 61.7 Ω; 50 Ω / 90 Ω (0.2 gap) at 0.162 mm on L1 and 0.117 mm on L3; L3 0.2 mm 39.0 Ω. Validation: 50.1 / 89.4 Ω against IndieRF's 50.0 / 90.0. pcb/CLAUDE.md carries the new table. The step-2 termination values don't change (Z0 45 vs 46 Ω).

**USB pair (`scripts/usb6.py`), decision D-6L-4a: re-size, don't re-route.**
- The 4-layer pair (0.30 / 0.20) reads **65 Ω** differential on this stackup.
- Its centrelines are fixed by two 0.50 mm pitches, J1's contacts and U7's pins. Through U9's flow-through rows the lines are 1.9 mm apart, so they're uncoupled there.
- So, with every centreline unchanged:
  - coupled runs at 0.5 mm pitch (U7 → x 54.2; J1 → y 49.55): **0.18 mm, 0.32 gap = 89.9 Ω**;
  - uncoupled runs: **0.20 mm = 45 Ω** each, so 2 × 45 = 90 Ω;
  - J1's other-orientation stubs and the 1.6 mm L6 crossing stay 0.20 mm.
- Lengths are unchanged: `usb_check` skew 0.000 mm (through path), 0.890 mm (other orientation, ~5 ps), as before.
- *Alternative not taken:* a re-route at 0.162 / 0.20. That needs a 0.36 mm pitch, so the pair would have to neck and jog at J1 and at U7's pins anyway, and it gains < 1 Ω.
- **E-6L-1 (updated):** 0.18 mm, under the 0.2 mm house width, only on the coupled USB runs. `.kicad_dru` rule "USB pair width" allows it for the USB class only. Net class USB: track 0.20, diff pair 0.18 / 0.32. Cost: etch tolerance (±20 % of width ≈ ±4 Ω), inside JLC's ±10 % impedance tolerance.

**Clock return vias (`scripts/clk_gnd_vias.py`), D-6L-4b.** The guide rule is a GND via within ~1 mm of every clock via between L1 and L6, so the return current can hop L2 ↔ L5. Of 19 clock vias, 4 already had one.
- **Added (5, 0.6 / 0.3, locked, 0.9 mm away):** CAM_PCLK_F ×2, CAM_XCLK at (50.9, 11.6), CAM_XCLK_BUF at (54.55, 21.7), FLASH_CLK at (27.5, 40.3).
- **Deferred to the SDRAM stage (6): every SDRAM_CLK via and CCLK at (27.9, 34.1) / (25.8, 27.7)**, all in the SDRAM corridor between U10 and the field. Step 5 redoes that fan-out and the SDRAM stage may move the SDRAM_CLK chain (R51/TP17/R56). Locking vias there now would put obstacles exactly where the 4-layer escape failed.
- **No legal spot within 1.6 mm (5):** CAM_XCLK at (43.74, 15.3), between the 0R row and J3; CAM_XCLK_F at (53.3, 21.1) and (51.9, 22.0), round U11; CCLK at (34.3, 39.7) and FLASH_CLK at (29.2, 41.3), between the field's south-west corner and J2.
  - Their nearest GND vias are 1.4–3.5 mm away, so the return detours by about that much.
  - *Cost:* the extra loop is a few mm² on edges of ≥ 1 ns (CAM_XCLK_F has SLOW slew; CCLK and FLASH_CLK run only at configuration).
  - *Alternative not taken:* moving locked parts (the 0R row, U11, J2) to make room, which the guide ranks above this.
  - Re-run `clk_gnd_vias.py` after the routing stages: a pour stitch may land closer.
- **In the BGA field (1):** CCLK at (40.0, 32.0). Its return uses the field's GND ball vias (2.5 mm). Accepted.

**Gates:** DRC 0 errors, parity 0, 214 unconnected (Default only), `viapad_check` 0/0/0, USB skew 0.000 mm.

#### 6-layer migration, step 5a (2026-12-22): 3-layer router; bank-3 ball reassignment

**Router (`route.py`, `rast.py`): three signal layers.** The router now routes on L1, L3 (In2) and L6 (B.Cu). A layer change is a through via that needs room on all three. L3 is the layer that matters: it has no SMD pads, so a line can pass under a part's pins or another bus's fingers.
- Three settings came out of the FIFO trials:
  - `band_margin`: the −0.001 mm raster margin applies only in the fan-out band, where 0.4 mm-pitch finger tips need it; 0.04 elsewhere;
  - `turn_cost` 0.05 mm per change of direction: removes the 0.05 mm staircase jogs that came within 0.17–0.19 mm of a neighbour;
  - `hot`: Clock-class nets at 0.3 mm from signal routes, per the dru's "Clock spacing".
- Tried and not adopted: straight-only exits in the band (`band_dirs`), which cost 3 of 15 FIFO nets.

**Decision D-6L-5a: bank-3 reassignment (`scripts/reassign.py`, `pinmap/bank3.map`).**
- It's within bank 3 and LVCMOS33, on the FPGA side and the LPF only; U7, J5 and J6 keep every pin. FIFO_CLK (P11, PLL input) and LINK_SCK (M16) keep their balls.
- **22 balls change.** South L1 tips → WR, RD, TXE, RXF, D7, D6, D5, which lands them in U7's top-pin order. South L6 tips → OE, SIWU, FT_TCK_OFF, D4. East bottom rows → D0–D3, east upper rows → Pmod B 1/2/3/9 and LINK.
- *Why:* with the old map, the east and south edges interleaved buses leaving in opposite directions (FIFO south, LINK and Pmod B east). In a 6-layer trial on a scratch copy, the FIFO routed **7 of 15** in that order and 11–13 with move-to-front. With the reassignment and the router settings above, **15 of 15 with 0 DRC errors in one pass.**
- *Alternatives:* (a) no reassignment, routing the crossings on L3 (tried: best 13/15, cycling); (b) Freerouting (stranded nets on 4 layers; it can't read the 0.10 mm field rule).
- LPF: 22 `LOCATE` lines move. IOBUF settings follow the port, so they don't change.
- Gates: ERC unchanged (the 2 pre-existing wire-end warnings), DRC 0 errors, parity 0, 214 unconnected (Default only).

**Fan-out:** no copper changed for bank 3. The existing fingers carry the new nets, and the L3 freedom beyond the tips does the rest.

#### 6-layer routing, FIFO stage (2026-12-22)

**Result.** 15 of 15 FIFO nets are routed (U5 → U7, plus the pull-up / series branches), using `scripts/route_fifo6.py` (command in its docstring).
- Layers: L1 for the bus (7 south tips straight into U7's top pins; D0–D3 down the east side), with L3 and L6 for branches.
- Gates: DRC 0 errors, parity 0; 191 unconnected, all Default; `viapad_check` 0/0/0; USB unchanged (skew 0.000 mm).
- **Lengths** D0–D7: 9–25 mm. Skew ≈ 16 mm ≈ 0.1 ns against a 16.7 ns period (60 MHz 245 sync FIFO), so no length matching. *Why not:* matching costs serpentine area in the tightest corridor on the board, to buy ~0.1 ns of a 16 ns budget.

**Decision D-6L-6a: widen the L4 +2V5 trunk to 1.8 mm, and keep FIFO vias on its south edge only.**
- **Problem.** The first FIFO route split the +2V5 island: a gate FAIL, with (39.2, 41.8) cut off from (54.5, 33.0).
  - The trunk's east run (y 40.4) was 1.0 mm wide, and a through via's 1.0 mm antipad on L4 severs it.
  - A plane flows round a via, but not round one sitting in its neck.
- **Fix.**
  - `scripts/widen_l4.py` widens the run to half-width 0.9 (`power_l4.PATHS` updated to match). Island area 29.7 → 41.9 mm².
  - The router gained `NetRouter.via_block`: via centres may not sit in the trunk, except in a 0.35 mm strip along its south (U7) edge.
- **Cost.** Vias then come from one side only, leaving ≥ 0.9 + 0.55 − 0.5 = **0.95 mm** of copper everywhere along the neck: "never necked" held at about half the trunk width.
  - The south strip is the only via site between the trunk and U7's pads: centre y ≤ 41.55 − 0.3 − 0.1 = 41.15. FIFO_SIWU needs it to climb from its L6 tip to U7 pin 30.
- **Alternatives.**
  - Block the whole trunk + 0.5 mm: 13/15 routed, because it walls U7 off from L6.
  - Block the trunk only (both edges open): two opposite vias could leave 0.2 mm.
  - Move the trunk north: it's already 0.6 mm from the field's +0.3 mm keep-out.

**Decision D-6L-6b: GND return vias for the FIFO (`clk_gnd_vias.py --fifo`).**
- The FT2232H clocks the bus at 60 MHz, so the 6-layer rule applies: an L1/L3 ↔ L6 via gets a GND via within ~1 mm.
- 14 FIFO vias join L6:
  - **5 served**, centre-to-centre 0.8–1.7 mm: D1, D3, D4 (46.2, 38.85), WR_N (43.15, 43.5), FT_TCK_OFF (34.2, 44.55).
  - **4 are BGA dog-bones** inside the field, where the GND ball vias carry the return.
  - **5 not served** (no legal spot within 2.0 mm). The return detours to the nearest GND via, 1.6–3.6 mm away:
    - OE_N (40.85, 41.5) and SIWU (42.6, 41.05) are in the trunk / U7 strip;
    - FT_TCK_OFF (34.45, 42.6) and (40.25, 42.1);
    - WR_N (28.15, 45.6) among the J2 / U13 parts.
  - *Accepted because:* OE_N, SIWU and FT_TCK_OFF are static or slow control lines (output-enable, send-immediate, a JTAG-off strap), not edges that toggle every cycle. WR_N's unserved via is on its pull-up branch, not the U5 → U7 path. Re-check after the remaining stages, when copper may move.

**Router changes** (`route.py`):
- `via_block`.
- `turn_cost` 0.05 mm per change of direction. Without it the 0.05 mm-grid staircases came within 0.17–0.19 mm of a neighbour at 0.4 mm-pitch finger tips (DRC 34–114 errors in the trials).
- `band_margin`.

#### 6-layer routing: camera, SDRAM and the rest (2026-12-22): ⏳ blocked, one common cause

All trials ran on scratch copies; nothing below is applied to the board. Under the autonomous-run rule ("a stage that fails twice: record what blocked it and move on"), each of these three stages stopped here.

| Stage | Tries (best result) | Where it stops |
|---|---|---|
| Camera (26 connections) | 3 (11/26; move-to-front got worse: 10, 8) | the band between the north finger tips (y 17.85–18.1) and the 0R row (y 16.4) |
| SDRAM (38 nets, new ball map) | 2 (7/38 on L1/L3; 11/38 with L6 allowed) | the "wall" in front of the west tips |
| Rest (73 nets) | 4 (20/73 in a first pass; Pmod alone 4–5/16; CFG/flash/JTAG alone 3/17) | east tips face the perimeter decaps; south tips face the FIFO / ESC_BAND copper |

**Common cause: the 4-layer fan-out.** `bga.py` (4-layer era) runs every outer-ring ball out as a full-length **L1 finger at 0.4 mm pitch**, ending 0.55 mm outside the field. Parts and locked copper sit right at those tips. A 0.2 mm track leaving one tip clears its neighbours by 0.30 mm, and that needs the band margin. A via can't go anywhere near a tip:
- **in the strip:** a 0.45 mm field via beside a 0.1 mm neighbour finger needs 0.365 mm to its copper and has 0.35;
- **outside:** the 0.6 mm via needs about 1 mm between two neighbours.

So, wherever a tip faces a part, the net has no exit on any layer. **72 of the 137 open nets fail even when routed alone** (holds off, all three layers, in-field L3 allowed; 65 route alone):

| Group | Route alone | Fail alone |
|---|---|---|
| SDRAM (current ball map) | 2 / 38 | all but 2 |
| Camera | 14 / 26 | D4, D4_F, D6, D7_F, HREF, HREF_F, VSYNC_F, PWDN, PWDN_F, RESET_N, RESET_N_F, SIOC |
| CFG / flash / JTAG | 10 / 18 | CFG_1, FLASH_IO0, FLASH_IO3, INITN, JTAG_TDI, JTAG_TMS, TCK_GATE_IN, TCK_OE_N |
| LEDs / button | 7 / 12 | BTN_USER, LED0–LED3 |
| FTDI side (EE, FT_*, FB, PG) | 8 / 15 | EE_CS, FTDI_RTS_N, FTDI_RXD, FTDI_TXD, FT_REF, FT_RESET_N, PG_3V3 |
| Pmod / LINK | 24 / 28 | PMODA_3, PMODA_4, PMODA_10, PMODB_1 |

The Pmod / LINK side is mostly an ordering problem: most nets route alone and fail only in a group. Everywhere else, the geometry blocks the route.

**The walls, as measured:**
- **West (SDRAM), x 27.3–28.6:**
  - parts: C72 (+3V3 decap) with vias +3V3 (28.27, 24.99), GND (28.27, 22.63) and GND (27.36, 24.56); R25 (CCLK); R56 (SDRAM_CLK / CLK_FB); R51 (SDRAM_CLK series R, at the driver by design); R21 (CFG_1);
  - vias: +3V3 (27.74, 33.24), CCLK (27.9, 34.1), SDRAM_CLK (28.1, 29.8).
- **North (camera):**
  - +2V8 on L1 (0.3 mm) at y ≈ 16.8 in the west;
  - CLK_25M (y 16.65) and +1V1 (0.5 mm, y 17.3) in the east;
  - a locked +2V8 L6 loop round J3 (x 28 → y 9.4 → x 53);
  - U12 (the PWDN / RESET buffer) at x 25.9–27.2, inside the SDRAM corridor;
  - the CLK_LANE and TOP_DROP rule areas in front of the LED / button tips.
- **East:** the bank 2/3 decoupling caps at x ≈ 51.8–52.4, in front of the Pmod / LINK tips.
- **South:** the FIFO stage's branches (U7 → R92 / R95–R98) run west at y 40–43.5 on all three layers, across the CFG / flash / JTAG exit. The FIFO stage was routed first, as agreed. With the FIFO main bus only (no branches), CFG / flash / JTAG still route only 3/17, so the branches aren't the whole cause.

**Prepared but not applied (SDRAM):**
- `pinmap/bank6_addr.map` and `pinmap/bank7_dq.map`: a within-bank map that orders each layer's tips in U10-pin order. Near group (DQ8–15, UDQM, CKE, A4–A12) on the northern L1 tips. Far group (DQ0–7, LDQM, cmd, BA, A0–A3, A10) on the L3 tips and the southern L1 tips. A1–A3 on the three balls already fanned south (they wrap round U10's south end).
- `scripts/fingers_to_l3.py`: moves the 22 SDRAM finger segments now on L6 to L3, so the bus references L2 as the spec asks (DRC 0 on a scratch copy).
- Both wait for the fan-out decision below.

**Proposal, for your decision (it moves placed parts, so not taken autonomously):**
1. **Fan-out redo** for banks 2, 3, 6, 7 (and 8 where the config balls are boxed):
   - keep L1 fingers only for the outer ring;
   - shorten and stagger them so that every second tip has via room;
   - take rows 2+ down a dog-bone to **L3**, which is empty inside the field apart from vias: one 0.10 mm track per channel between 0.45 mm vias at 0.8 mm pitch;
   - L3 passes under every perimeter part, so the walls stop mattering for those nets.
2. **Clear channels in the perimeter ring** where L1 fingers must pass:
   - move the decaps in front of them by 1–2 mm, at about +1 nH per extra mm of loop (each move recorded with its cost);
   - for the SDRAM side, move R25, R21 and C72 off the corridor (R51 stays at the driver).
3. **Camera:**
   - move the +2V8 L1 run and the L6 loop round J3 onto L4 (an island like +2V5, now that the field-edge rule is known), or move the 0R row north by about 1 mm;
   - move U12 out of the SDRAM corridor.
4. Then route per area with the 3-layer router, using channel reserves (one area at a time, so a stage can't wall off the next, as happened between FIFO and CFG).

---

## Sources

- OrangeCrab hardware repo, README, LICENCE-CERN-OHL, r0.2.1 POWER.sch / FPGA.sch: https://github.com/orangecrab-fpga/orangecrab-hardware · docs: https://orangecrab-fpga.github.io/orangecrab-hardware/docs/r0.2.1/
- ULX3S repo, README, LICENSE.md, doc/MANUAL.md, power.sch, 1-click-bom.tsv: https://github.com/emard/ulx3s
- Lattice ECP5 product page (packages, pitch, I/O counts): https://www.latticesemi.com/Products/FPGAandCPLD/ECP5
- ECP5 Family Data Sheet FPGA-DS-02012 v3.4: https://www.latticesemi.com/view_document?document_id=50461
- ECP5 Hardware Checklist FPGA-TN-02038 v2.1: https://www.latticesemi.com/view_document?document_id=50482
- ECP5 sysCONFIG User Guide FPGA-TN-02039: https://www.latticesemi.com/view_document?document_id=50462
- JLCPCB PCB capabilities: https://jlcpcb.com/capabilities/pcb-capabilities
- JLCPCB PCBA capabilities: https://jlcpcb.com/capabilities/pcb-assembly-capabilities
- JLCPCB PCBA price (updated Oct 22 2026): https://jlcpcb.com/help/article/pcb-assembly-price
- JLCPCB BGA design guidelines (updated Sep 09 2026): https://jlcpcb.com/help/article/BGA-Design-Guidelines---PCB-Layout-Recommendations-for-BGA-packages
- JLCPCB FR-4 price adjustment (Aug 2026, no per-board prices given): https://jlcpcb.com/news/jlcpcb-fr4-pcb-price-adjustment-august2026
- DigiKey LFE5U-25F-6BG256C pricing: https://www.digikey.com/en/products/detail/lattice-semiconductor-corporation/LFE5U-25F-6BG256C/9553918
- Camera interface: `pcb/cam-adapter/requirements.md` decisions D1–D27 (rev A.2).
- FTDI DS_FT2232H **v2.6** (FT_000061, 2019-05-27), copy hosted by UCM: https://www.fdi.ucm.es/profesor/mendias/das/docs/DS_FT2232H-1621240.pdf. Block 3 was first drawn from v2.3 (Farnell: https://www.farnell.com/datasheets/2066050.pdf). ftdichip.com returns 403 to automated fetches.
- YXC YSO110TR oscillator datasheet (X1 OT322525MJBA4SL, LCSC C669088, pin 1 tri-state): JLC/LCSC datasheet link for C669088.
- Winbond W9825G6KH datasheet rev A03 (2016-06-01), LCSC C62246 datasheet link: §4 pin configuration, §7.1 power-up.
- Nexperia 74LVC2G34 product data sheet rev 13 (2023-08-22) and 74LVC1G34 rev 10 (2023-08-18), LCSC C426709 / C455045 datasheet links: input tolerance and VIH/VIL (B5-1).
- Digilent Pmod Interface Specification, doc 510-002 (rev. 2011-11-20), Fig. 2, copy at https://cdn.hackaday.io/files/21333912711072/Digilent-Pmod_%20Interface_Specification.pdf. The current version is 1.3.1 (2020), which the Digilent site refuses to automated fetches. ⏳ Re-check Fig. 2 against 1.3.1.
- ECP5 config-time I/O state: DS-02012 v3.4 Pin Information ("tri-stated with an internal pull-down resistor enabled") and TN-02038 Table 9.1 (30–150 µA).

#### 6-layer routing, camera stage (2026-12-22, after the fan-out redo was approved)
**Result:** all 26 camera nets routed (FPGA → 0R row → J3, PWDN / RESET via U12, SCCB to J3 + pull-ups + TPs). Gates: DRC 0 errors, schematic parity 0, 158 unconnected (all Default: SDRAM and the rest), no Power / Clock / USB opens, via-in-pad 0/0/0. ERC: the 2 old `unconnected_wire_endpoint` warnings only. Reproduce: the prep scripts below, then `scripts/stage_cam6.sh <pvenv python> ecp5-cam.kicad_pcb`.

**Method (`scripts/route_stage6.py`, the "fan-out redo"):** a stage strips its own nets' old 4-layer fan-out inside the BGA zone and routes each net from the ball, at 0.10 / 0.10 mm inside BGA_FIELD on L1 / L3 (L6 at a higher cost) and 0.2 / 0.2 outside, with new 0.45 / 0.2 field vias only on the diagonal dog-bone sites (never in a pad). For the camera the old fan-out inside the ball array is kept (it already escaped every camera ball on L1) and cut at y 21.6, just north of ball row A; only the part beyond, which ran into the walls, is redone, plus field vias in the ball-free strip north of row A. Extra router options added for this: search window, field-edge width split (0.10 → 0.20 mm where a run leaves the field), field track / via raster margins, `ONLY` / `LC` / `VBAND` / `MARGIN` / `FVM` / `FTM` per call.

**Decision D-6L-7a: the bus 0R placeholders re-placed in bus order (`scripts/place_cam0r.py`).**
- Before: R70–R79 sat in schematic order (D5's 0R at x 27.4, D4 / D6 / D7 at x 45–51, HREF / VSYNC beyond the CLK_25M lane at x 52–53). Both the J3 pins and the balls are in bus order, so every scrambled 0R forced a crossing; the first trial routed 13/26.
- After: one row of vertical 0402s, pad 1 (J3 side) north, y 16.15, pitch 1.04 mm (0402 courtyard 1.03), x 29.30 … 38.66, order D0 … D7, VSYNC, HREF. Bounded by J3's courtyard, C80's GND via and the PCLK_F via.
- Alternatives: keep the order and route with vias (13/26 and 15/26 in two trials); two rows of horizontal 0402s (no room under J3's courtyard).
- Cost: none electrical (0R placeholders, same nets). Silk of the row overlaps (reference fields): pre-export silk pass.

**Decision D-6L-7b: CAM_PCLK_F's middle moved from L6 to L3 (`scripts/pclk_l3.py`).**
- Before: ball A7 → L1 → via (39.5, 16.9) → L6 → via → L1 → R61, with a GND return via at (38.63, 16.67) for the L2 → L5 hop. The via pair sat where the last 0R has to go (0.23 mm < 0.3 mm Clock spacing).
- After: ball A7 → 0.55 mm L1 stub → field via (38.8, 21.45) → L3 (6.9 mm) → via (41.58, 15.28) → L1 → R61. TP11 keeps its 1.15 mm L6 stub (a stub at 24 MHz is negligible).
- Why it's better, not just possible: L1 and L3 both reference L2, so the clock's return current never changes plane and no GND via is needed (the old route hopped L2 → L5 → L2). L1 north of the BGA is left to the camera bus, which PCLK would otherwise have crossed (its ball sits between D7 and VSYNC / HREF). L2 shields the L3 clock from the L1 bus above it.
- Cost: one more field via; a clock route changed after the clock stage (recorded here; CLAUDE.md routing step 2 still holds: short, over unbroken GND, series R at the driver).

**Decision D-6L-7c: bank-0 camera balls permuted (`pinmap/bank0_cam.map`, FPGA side + LPF only).**
- The old fan-out leaves the ball array in the order RESET, D2, PWDN, D1, D0, D5, D3, D4, …: crossings against the target order (U12 PWDN / RESET, then D0 … D7, VSYNC, HREF, then SIOD east). Nine bank-0 balls now carry new nets so the exit order matches: A2 PWDN_F, C4 RESET_N_F, A3 D0_F, A4 D2_F, C5 D3_F, A5 D4_F, B5 D5_F, B7 VSYNC_F, A8 SIOD.
- Unchanged: A7 (PCLK_F, PCLKT0_0, clock pin), and the bank-1 balls B8 (HREF_F), B9 (SIOC), A15 (XCLK_F): the guide allows moves within a bank only.
- All are LVCMOS camera inputs / GPIO in bank 0 (same VCCIO), sampled on PCLK: any user I/O in the bank serves. `gen_lpf.py` diff: 9 LOCATE lines.

**Decision D-6L-7d: R66 (SCCB pull-up) gets its own +2V8 via (`scripts/fix_sccb_pullups.py`).**
- An L1 +2V8 track wrapped round R65's SIOC pad on two sides, and R90's GND via sat 0.56 mm away on the third (a 0.2 mm track needs 0.6): CAM_SIOC could not reach its pull-up. The wrap is gone; R66.1 → 0.45 mm stub → via → L6 0.5 mm → the existing +2V8 via at R65. Current ~1.3 mA; width kept at 0.5 mm (never necked).

**Decision D-6L-7e: J3-side VSYNC / HREF before the D lines, L6 allowed.**
- J3 has two pin rows with the clock pair (PCLK / XCLK) in the middle column; each pin gap holds one track per layer, at 0.3 mm Clock spacing from the clock pins. Routing the two lines that cross the clock column first, with L6 nearly as cheap as L1 / L3, routes all ten; the other orders left HREF or VSYNC walled off. In the final route the whole camera bus stays on L1 / L3 (no L6 copper at all), so no camera line needs a GND return via.

**Exception E-6L-2: camera bus length spread 10.1 mm (requirement R23: within 10 mm).**
- Totals ball → J3 (incl. 1 mm per 0R): D0 15.3, D1 14.1, D2 15.5, D3 12.0, D4 15.6, D5 11.6, D6 16.0, D7 12.9, HREF 21.7, VSYNC 21.1 mm; PCLK 12.8 mm. HREF and VSYNC are long because they go round J3's clock pins.
- Cost: 0.1 mm ≈ 0.6 ps of extra skew against a ~8 ns hold / 15 ns setup budget; the via-barrel model in `netlen.py` is itself uncertain by more than 0.1 mm. A dogleg on D5 was tried and crosses D4's J3 link; not worth a reroute.

**Process note:** a parallel scratch run once routed without the 0.3 mm Clock spacing. `b.Save()` writes a `.kicad_pro` next to a scratch board, and in that run it was a default one, so every net read as class Default. Every scratch board now gets the real `.kicad_pro` copied next to it, and every result is checked against the real project's DRC before it is applied.

**Deviation from the approved proposal: U12 (camera PWDN / RESET level buffer) stays where it is.** The proposal moved it north-west to clear the SDRAM corridor; the camera routes reach it where it is, and the SDRAM plan now runs the corridor on L3 under it (L3 sees only U12's pads through vias, which the router avoids), so moving it would cost camera re-routing for no SDRAM gain. Revisit only if the SDRAM stage cannot close under it.

#### 6-layer routing, SDRAM stage (2026-12-23)
**Result:** all 38 SDRAM lines plus CLK, the four pull-ups (R52–R55), TP17 and the bank-6/7 decaps C72 / C81 are connected. Gates: DRC 0 errors, schematic parity 0, via-in-pad 0/0/0, ERC the 2 old `unconnected_wire_endpoint` warnings. 126 unconnected, of which 10 are Power / Clock. All 10 belong to the rest stage, not to the SDRAM: U6's flash nets (FLASH_CLK, +3V3 / GND at U6), CCLK, and the five CFG / flash pull-ups (R21, R23, R25, R29, R32), still parked off-board. The prep removed their old 4-layer copper because it ran through the SDRAM corridor.

**Reproduce** (from the committed camera board): `sdram_prep6.py` → `supply_vias.py … C115,C116,C40,R53,C72,C81` → `route_stage6.py … sdram <38 nets>` with `ROUTE=0` (strips the old SDRAM fan-out) → `reassign.py sdram.kicad_sch 7 board pinmap/bank6_a1a2.map` → `sdram_escape6.py` (needs shapely: `lanesolve.py`) → `gen_lpf.py`.

**Length budget (`netlen.py`, ball → SDRAM pin; CLK = ball → R51 + 1 mm + R51 → pin 38):** SDRAM_CLK **23.46 mm**. The lines span 14.35 (A12) to 32.12 mm (DQ1), i.e. **−9.11 … +8.66 mm**, all inside ±10 mm. Per-net table: `sdram_escape6.py` run log / re-run `netlen.py`.

**Decision D-6L-8a: SDRAM ball maps (`pinmap/bank7_dq.map`, `bank6_addr.map`, `bank6_a1a2.map`; FPGA side + LPF only).**
- Near-pin nets (U10 pins 29–53: DQ8–15, UDQM, CKE, A4–A9, A11, A12) moved onto ball columns 1–2. Far-pin nets (DQ0–7, LDQM, WE, CAS, RAS, CS, BA0/1, A0–A3, A10) moved onto column 3 and M4/T2. Within each group the balls are ordered so the group leaves the array in U10 pin order: planar on each layer, no crossings.
- `bank6_a1a2.map` swaps A1 / A2 (R3 / T3) so the far-group exit order matches the pins.
- All moves stay in bank 6 or 7 at LVCMOS33. The SDRAM side is unchanged (pcb/CLAUDE.md: address/command pins never swap). CLK / CLK_FB / CLK_FPGA balls are untouched.

**Decision D-6L-8b: U10 stays where it is (orientation study, `u10/cross.py`; you approved).**
- Airwire crossings, as placed: 59 on one layer, 16 with a 2-layer split; best case 1 and 0.
- Every rotation, and bottom-side mounting, scores worse: 74 to 659 crossings on one layer, up to 376 with a 2-layer split. Mirroring to the bottom also breaks the top-only assembly rule and lengthens CLK by 11 mm.
- Moving U10 3 mm closer saves 3 mm per line but leaves no room for the L1 lanes.

**Decision D-6L-8c: the bus drawn as fixed lanes, not searched (`sdram_escape6.py` + `lanesolve.py`).**
- **Why:** the greedy router takes the shortest path for each line and seals off the next. On L3 it finished 2 of 20 far lines in one trial.
- **How:** each line has a fixed station plan: its y at the field edge, at x ≈ 23.4, at the supply-via column of U10's near pins (x 19.55), and at its pin. Between stations, `lanesolve.py` places 45° jogs, scanning west for the first spot that clears everything already drawn under the board's DRC rules (0.1 in the field, 0.2 outside, 0.3 to clocks). In each group the outermost line is placed first. Result: 223 segments, DRC 0, deterministic.
- **Layers:**
  - L3 (over L2): far group, DQ13, A4, CKE. The far group passes under the near pins and comes up 1.2 mm east of each far pad.
  - L1 (over L2): the 13 near lines as nested L's.
  - L6 (over L5): DQ15 / DQ14 only (below).
- CAS uses the spare lane: it reaches its pin row (y 30.9) only west of the SDRAM_CLK via under the body.

**Decision D-6L-8d: DQ15 / DQ14 on L6, with GND return vias.**
- **Why:** the camera's vias at y 22.0–22.7 (CAM_PWDN_F, R64's +3V3) and C116's GND via sit in the band where the top three L3 lines would have to run. Pushing them down cascades about 13 lines into an x 1.5 mm window that can't hold them. L6 is empty there.
- **Return vias** (pcb/CLAUDE.md 6-layer rule: within ~1 mm): GND (22.25, 19.7) between the two U10-end vias, 0.8 mm from each; GND 0.45 / 0.2 at (32.8, 22.0) by the margin vias, 0.72 / 0.8 mm.
- R64's +3V3 via moved 0.69 mm north, to (25.04, 22.0), out of DQ13's L3 lane.
- **Alternative:** move R64, its vias and CAM_PWDN_F's via and T (camera re-route).
- **Cost:** 2 extra vias per line, and the two lines change reference plane L2 → L5 (bridged by the return vias).

**Decision D-6L-8e: SDRAM_CLK re-routed, R51 / R56 0.2 mm north.**
- **Route:** R51 → via (28.1, 29.6) → L6 → via (18.75, 30.9) under U10's body → 1.55 mm L1 stub → pin 38.
- **GND return vias:** (28.95, 29.55), 0.85 mm from the first via; (17.75, 30.9), 1.0 mm from the second.
- **Via position:** a via in the near-side supply-via column (x 19.55) would cost two L3 lanes (a clock needs 0.3 mm spacing), so CKE takes that slot. The clock via sits 1.2 mm further in, on pin 38's own row.
- **R51 / R56 moved north:** below R51 the 7 lower near-group lanes need 2.8 mm between the clock pads (0.3 mm spacing) and U6's pad tops; there was 2.6 mm. CLK_FB / CLK_FPGA keep their in-field ends and take the 0.2 mm as a 0.1 mm slant inside the field.
- **Cost:** the clock changes plane twice (L2 → L5 → L2, with return vias). The old route did too, with four vias.
- The old route's GND via (23.506, 31.111) is deleted: it stood in the bus.

**Decision D-6L-8f: length tuning on the short lines, not a CLK meander (deviation from the instruction "meander SDRAM_CLK").**
- **Why:** with the lanes drawn, CLK came out at 24.3 mm, already near the middle of the 12.9–32.1 mm spread. A CLK meander would have pushed the short near lines further out of the window.
- **Instead:**
  - DQ12 gets two 0.7 mm bumps in the empty field margin (+2.8 mm).
  - DQ10 gets one 0.8 mm bump in the space DQ11 leaves (+1.6 mm).
  - CLK's under-body stub was shortened by 0.8 mm (via at 18.75 instead of 18.6 / 31.45).
- **Cost:** bump gaps are 0.2 mm (DQ12, inside the field) and 0.2 mm (DQ10). Self-coupling there makes the bumps electrically slightly shorter than their copper length (a few ps), well inside the margin.

**Decision D-6L-8g: part moves into the space the bus leaves (`sdram_prep6.py`).**
- **U6:** 1.5 mm east, so A5 (the lowest near line) passes between its pads 8 and 7 at 0.21 mm clearance. U6's own +3V3 / IO3 vias go at y ≈ 36.2 in the rest stage.
- **C115 / C116 / C40:** re-placed at their U10 supply pins with their own vias (`supply_vias.py`).
- **U10's near-side supply vias:** moved from x 21.95 to 19.55, under the body, out of the L1 lanes.
- **TP5:** stays at (23.75, 20.35). The GND return via fits at (22.25, 19.7) instead.
- **R55 (UDQM pull-up):** in the L1 pocket between DQ8 and UDQM east of the near pins. Its +3V3 via sits at y 28.5, the one L3 slot between the LDQM and WE lanes (exactly 0.6 mm each side).
- **R53 (CKE pull-up):** south of U10. A 9 mm DC stub on L6 runs from CKE's through via under the body. **Cost:** ~60 ps of stub on a line that changes only at power-up or self-refresh; no return via, since a pull-up stub carries no fast edge.
- **C72 (100 nF) / C81 (22 µF), bank-6/7 VCCIO:** south of U10, about 15 mm from the field, the nearest free top-side spot (the corridor is the bus now). **Cost:** the current reaches the balls through the 0.1 mm L4 / L5 plane pair, whose spreading inductance over that distance is well under 0.1 nH, small next to the caps' own via pairs. The other bank-6/7 decaps (C80 …) are unchanged.
- **TP17 (SDRAM_CLK probe):** a bare pad on the bottom, on the L6 clock run under U10's body. No stub, ~0.3 pF. Probing is from the bottom. It is a pad, not a part, so the top-only assembly rule (R29) still holds.

**Exception E-6L-3: one 0.6 mm via slot at exactly the clearance limit** (R55's +3V3 via between two L3 lanes, 0.200 mm copper gap each side). DRC passes; no margin for a later nudge.

#### 6-layer routing, rest stage part a (2026-12-23): ⏳ time-boxed, partial
**Result:** 19 of about 80 rest-stage nets are routed and committed:
- the 11 local nets that touch no BGA ball (LED0–3_A, LED_PWR, LED_DONE_A / K, EE_DO, FB_1V1 / 2V5 / 3V3);
- Pmod A, 8 of 8, on L3.

Gates: DRC 0 errors, schematic parity 0, via-in-pad 0/0/0, ERC the 2 old warnings. 100 unconnected (was 126). The same 10 Power / Clock opens as after the SDRAM stage, all at U6 / CCLK / the five parked CFG and flash pull-ups. Reproduce: `scripts/stage_rest6a.sh <pvenv> ecp5-cam.kicad_pcb`, then `gen_lpf.py`.

**Decision D-6L-9a: east balls permuted into connector order (`pinmap/bank2_pmod.map`, `bank3_link.map`; FPGA side + LPF only).**
- On L3, each line meets its THT connector from the west. Top to bottom at each connector the order is pin 7 (above pin 1), 1, 8 (through the 1–2 gap), 2, 9, 3, 10, 4. Each gap between 2.54 mm pads holds one 0.2 mm track.
- The balls are re-ordered so the field exits come out in that order, with the LINK lines after them in R80…R85 order.
- **Bank 2:** Pmod A plus Pmod B 4 / 7 / 8 / 10 stay on the same 12 balls in the new order.
- **Bank 3:** Pmod B 1 / 2 / 9 / 3 move to K12 / K13 / L12 / L13; LINK moves to L14 … N16. FIFO balls are untouched.
- All are LVCMOS33 GPIO in their own bank. `gen_lpf.py` diff: 22 LOCATE lines.

**Decision D-6L-9b: east layer change on field vias in the ball-free strip, not at the field edge (route_stage6.py `ESTRIP` / `NOVIA`).**
- A house via just outside the edge needs 0.8 mm per line, so 22 lines would need 18 mm of edge for a 9 mm bus. In the 4 mm strip east of ball column 16, staggered 0.45 / 0.2 vias (the BGA_FIELD rule) fit, and the lines leave the field on L3 at 0.4 mm pitch.
- The strip vias stay off the +1V1 L4 arm that runs from the field to C58 (y 27.6–30.4). The first trial cut it, and +1V1 at C58 / C53 went open.
- Pmod A on L3 references L2 all the way, with no plane change and no return vias.

**Blocker B-REST-1 (recorded per the 2-hour time-box): Pmod B, LINK, the north group and the south config group don't close with the greedy router.**
- **Pmod B:** every one of 8 orders and cost variants stops at 5 of 8. Each line routes alone, so this is ordering, not geometry. At J5, the bank-3 lines (1, 2, 9, 3) leave the field below the bank-2 lines (7, 8, 10, 4) but have to interleave with them at the pins. That needs one group on each layer at the connector, or a planned lane drawing.
- **LINK:** 6–7 of 12 (including the `_C` links). The lines detour around the R80–R85 column and wall each other off.
- **North (LED0–3, BTN_USER, FTDI UART):** 2 of 9, with 27–44 mm detours (not kept).
- **South (CFG_0/1/2, CCLK, INITN, DONE, PROGRAMN, FLASH_*, JTAG_*, TCK_*, EE_CLK / CS / DATA, PG_3V3, FT_PWRSAV_N):** the config fan-out ends at y 39.2, right against U7's top pins and the FIFO bus. The greedy trial closed 2 of 12. U6's flash nets and the five parked pull-ups (R21, R23, R25, R29, R32) belong to this group.
- **Proposed next step** (same method that closed the SDRAM): draw Pmod B / LINK as fixed lanes with `lanesolve.py`, Pmod B's bank-3 half on L1 at J5. Then plan the south group's channels between U7's pins and the FIFO bus by hand before any routing.

#### 6-layer routing, rest stage part b, south step 1 (2026-12-23): flash U6, CCLK, flash / CCLK pull-ups ✅
Order per your instruction: south first (the board can't boot without the flash). Step 1 = U6 + CCLK + their pull-ups; step 2 = CFG / INITN / DONE / PROGRAMN; step 3 = JTAG; step 4 = EEPROM and the FTDI housekeeping nets.

**Result:** FLASH_CLK, FLASH_CS_N, FLASH_IO0–3, CCLK, U6's +3V3 / GND, and pull-ups R25 / R29 / R30 / R31 / R32 / R28 are all connected. Gates: DRC 0 errors, schematic parity 0, via-in-pad 0/0/0. 82 unconnected (was 100). **No Clock open is left.** The two remaining Power opens are the parked R21 / R23 (step 2). Reproduce: `<pvenv> scripts/south_flash6.py ecp5-cam.kicad_pcb ecp5-cam.kicad_pcb` on the part-a board.

**Decision D-6L-10a: fixed lanes (`scripts/south_flash6.py` + `lanesolve.py`), not the greedy router.**
- The greedy trial closed 3 of 9 nets, and FLASH_IO1 took a 26 mm detour round the south.
- **Ball side.** The dog-bone sites are forced: the +2V5A feed on L6 at x 38.1 rules out every site on x 38.4. With the sites fixed, the lines leave south on L3 in the order CCLK, IO3, IO1, IO0, IO2, CS, which is also the order they peel off west. Nothing crosses.
- **Field corner, three L3 bands between the cap via rows.**
  - upper: FLASH_CLK, which starts at R26, west of the corridor;
  - middle: IO3 / IO1 / IO0 at 0.4 mm pitch, so they leave the field at the 0.2 / 0.2 house rule without re-spacing;
  - lower, outside the field: IO2 / CS.
- **U6 side.** Each lane runs straight to its own via inside U6's body outline, then a short L1 stub goes to its pin. A lane passes only the vias of lanes that end further east, at ≥ 0.6 mm (0.7 mm next to the clock). Lanes are parallel, so any order works.
- **Layer changes are L1 ↔ L3 only** on the signal paths. Both layers reference L2, so no return via is needed. This also clears the "CCLK return via missing" item from the clock list: CCLK no longer touches L6.
- **CCLK crosses the x 37.6 via column on L3 at y 30.8** and comes down at x 36.8. Under the corridor, L6 holds the +2V5A feed and the pads of C148 (DNP bottom decap), so no via fits there.

**Decision D-6L-10b: R26 (CCLK 33 Ω) moved to the driver.**
- It sat at (30.24, 42.45), about 11 mm from ball N9; the FLASH_CLK side ran back up to U6.6. It now sits at (36.7, 36.6), 5 mm of track from the ball.
- *Why:* a source termination only damps the reflection if it is in series right at the driver (CLAUDE.md, "Series termination").
- *Limit:* U5's courtyard reaches y 36.05 (the 14 mm package overhangs the ball array), so no part sits closer.

**Decision D-6L-10c: pull-up placement.**

| Part | Where | How it connects | Alternatives tried |
|---|---|---|---|
| R25 (CCLK 1k) | (39.25, 37.1), vertical | 2 mm L1 run east from R26.1 | Beside R26 (pads hit the courtyard or C60's via); east slot (CCLK could not reach it) |
| R29 (IO0 10k) | (40.3, 37.1), vertical | IO0 comes down from ball T8 on L1 (x 39.6) | Under T8 (inside U5's courtyard) |
| R32 (IO3 10k) | (36.3, 37.8) | L1 over its own L3 lane, one tap via | — |
| R30 / R31 (IO1 / IO2 10k) | Swapped places west of U6 | Short L6 stubs from the U6 vias, IO1 north and IO2 south of CS's via | Unswapped, the two stubs cross |
| R28 (CS 4.7k) | Unchanged | Straight L1 from pin 1 | — |

R25 / R29 share one +3V3 via at (38.95, 39.0); R32 shares the existing (37.6, 37.6). These are 0.3 mm L1 stubs in the field, like every decap there.

**Exception E-6L-4: the R30 / R31 L6 stubs have no GND via within 1 mm at the U6 end** (the nearest are 1.4 / 2.0 mm).
- The rule exists for a signal's return current. These stubs only carry a 10 kΩ pull-up's ≤ 0.33 mA plus their own charging current; the IO1 / IO2 signal path stays L3 → L1.
- *Cost:* a stub of ~6 mm on L6, < 40 ps, at a quad-SPI data line (≤ 50 MHz here). Negligible.

**Decision D-6L-10d: C60's GND link replaced.**
- C60 (+2V5A decap) reached GND through a 4 mm, 0.15 mm L1 trace to (37.6, 34.4). That trace walled off the corridor.
- It now has its own GND via next to its pad at (38.45, 37.6).
- *Why it is better anyway:* the decap's current loop is the cap → via → plane path, and a 4 mm trace adds ~4 nH to it.

**Also:**
- U6 pin 8 (+3V3) and pin 4 (GND) each get a via at the pin (0.5 mm stubs, Power class).
- An orphan GND via at (26.6, 40.3) was deleted (it sat in IO2's L6 path).
- The stray 4-layer FLASH_CS_N route, which ran north into the SDRAM band, is gone.

**Reserved for step 2:**
- the L1 spot right below ball T9 (40.0–40.4, 34.2–34.9), INITN's only exit (both its dog-bone sites hold PROGRAMN / CFG_2); IO0's L1 run passes it at 0.125 mm;
- the JTAG L1 lines at x 41.2–42.0.

#### South step 2a (2026-12-23): configuration straps CFG_0 / CFG_1 / CFG_2 ✅
**Result:** all three straps are connected to their resistors (CFG[2:0] = 010 → SPI master), and R21 is placed (it was parked off-board). Gates: DRC 0 errors, parity 0, via-in-pad 0/0/0. 78 unconnected (was 82). The only Power open left is the parked R23 (INITN, next step). Reproduce: `<pvenv> scripts/south_cfg6.py ecp5-cam.kicad_pcb ecp5-cam.kicad_pcb` on the step-1 board. New shared helper: `scripts/lanekit.py` (lane / via / stub drawing with clearance, hole and L4-trunk checks; nothing is written for an item that fails).

**Decision D-6L-11a: straps leave on L3 lanes, cross to L6 in the field corner, and surface at the resistors.**
- *Why not the router:* it closed 1 of 3. From balls N10 / P10 / R10, L1 is full of the FIFO fan-out, and L6 is fenced by the FIFO D4–D7 / FT_TCK_OFF columns at x 42.4–44.0. That leaves only L3 east. The router may place field vias only on ball dog-bone sites, so it never surfaces again before the field edge.
- **L3:** the lanes leave in ball order (CFG_0 y 32.4, CFG_1 33.2, CFG_2 34.0). Each one turns down east of the lane below it, so none crosses.
- **Field-corner vias** sit in the only L1-free pocket south of the FIFO L1 lines: (46.6, 33.7), (47.25, 34.3), (47.75, 35.75).
- **L6 corridors** run between the C62 / C53 via pairs:
  - CFG_2 north (y 33.1), passing between FB1's +2V5 via and C64's GND via;
  - CFG_0 south (y 36.55);
  - CFG_1 straight down, west of CFG_0's via.
- The old L6 fan-outs of CFG_0 / CFG_2 ran south to y 39.15 and ended nowhere. They are removed, which frees L6 columns x 40.8 and 42.0 for step 2b / 3.

**Decision D-6L-11b: resistor positions.** There is almost no free top-side room east of the field, and the +2V5 L4 trunk must not get a via hole:
- *First trial:* vias at R21 / R22 sat in the trunk's 1.4 mm diagonal neck, and gates showed +2V5 split in two (now caught by `lanekit.py`: no foreign via within 0.3 mm of the trunk outline).
- *Second trial:* a cluster at x 53.4 that left no L6 corridor for the JTAG lines to R40–R42 / R99 (step 3).

| Part | Where | How it connects | Why there |
|---|---|---|---|
| R22 (CFG_2, 1k ↓) | Same place, turned 180° | Strap via on the spot of its old GND via (56.64, 34.01); GND pad to C64's GND via | The only via spot near it that is clear of the trunk |
| R20 (CFG_0, 1k ↓) | (53.35, 36.4), vertical, beside C64 | GND pad shares C64's GND pad; strap via (54.1, 37.85) | Was at (52.52, 27.34), north of the band the Pmod B / LINK lines need |
| R21 (CFG_1, 10k ↑) | Field-corner pocket (48.1, 38.3) | +3V3 from C62's +3V3 via | Was parked |

All three are DC straps: position has no electrical cost. Each strap and supply stub is ≤ 1.3 mm.

**Exception E-6L-5: the strap L3 → L6 vias have no GND via within 1 mm** (two of them are 1.0–1.3 mm from the C62 / C53 GND vias).
- The rule exists to give a signal's return current a path between L2 and L5. A strap carries a static level, read once at configuration, so there is no return current.
- *Cost:* none.

**Notes:**
- **R4x area (step 3):** the JTAG ends of R40–R42 / R99 (x 55.76) are boxed in by the +3V3 L1 line from C100, and by the +3V3 / GND / +5V vias at x 56–57.3. There is no via spot within 0.8 mm of those pads. Step 3 will rework that corner before routing JTAG east.
- **L3 FIFO_D1 (x 51.8, y 32.4–39.1)** walls L3 off eastward south of y 32.4. Moving that run to L6 (west of FIFO_D3's L6 via) would open L3 as a highway east for JTAG. To be checked in step 3.

#### South step 2b (2026-12-23): INITN → R23 ✅
- **What:** INITN runs straight from ball T9 to R23 (4.7k pull-up) on L1, with no via. T9 is in the last ball row, so its dog-bone corner (40.8, 34.4) is already outside the array. From there the line runs south at x 40.8, between R25 / R29 (west, 0.13 mm in the field) and JTAG_TCK's L1 line (x 41.2).
- **R23:** was parked off-board; now at (39.3, 40.0). Its +3V3 pad shares the R25 / R29 +3V3 via. Script: `scripts/south_initn6.py`.
- **Gates:** DRC 0 errors, parity 0, via-in-pad 0/0/0. 76 unconnected, **no Power / Clock / USB open left on the board.**
- **Still open:** INITN → TP8 (north-east probe), joined with the north group.

**Blocker B-SOUTH-1 (time-box, 2026-12-23): the rest of the south group is not routed.** Steps 1 and 2a/2b took the group's two hours.

Open nets (Default class, slow):
- DONE and PROGRAMN (to R24 / TP9 / Q1 and R10 / SW1 / TP7 in the north-east; PROGRAMN also to U2 / U3 PG);
- JTAG_TCK / TDI / TDO / TMS, TCK_GATE_IN, TCK_OE_N;
- EE_CLK / CS / DATA, FT_PWRSAV_N, FT_RESET_N, FT_REF, PG_3V3.

What was found:
1. **Router and Freerouting.**
   - The greedy router fails on the nets outside the field too ("no path" from U7's 0.5 mm pins and from U2 / U3's PG pins): it never finds a pin exit. Only FT_PWRSAV_N closed, via a 59 mm detour, which wasn't kept.
   - Freerouting on these 8 nets ran out of Java heap after 5.5 min. It sees 3655 "violations" from the BGA-field rule it doesn't know, the same failure as the 4-layer attempt.
   - These nets need fixed lanes too: a via at each pin (dog-bone outside the QFP), then L6, which is nearly empty under and around U7.
2. **JTAG east.** TDI / TMS / TDO must also reach the JTAG ends of R41 / R42 / R99 at x 55.76.
   - That corner is boxed in: C100's +3V3 L1 line, plus +3V3 / GND / +5V vias at x 56–57.3. There is no via spot within 0.8 mm of those pads.
   - L3 is walled off eastward south of y 32.4 by the FIFO_D1 run at x 51.8.
   - Plan: move that FIFO_D1 run to L6 (it fits west of FIFO_D3's L6 via), which opens L3 as an east highway. Then rework the R4x corner (turn or shift the four resistors, or move C100's +3V3 line) before drawing JTAG.
3. **DONE / PROGRAMN / INITN to the north-east.** L6 is almost empty from x 59 to 72 between y 5 and 34, so the long run north is easy. Getting there from the balls is the hard part:
   - same east crossing as JTAG (L3 highway, then L6 north of R4x);
   - DONE's and PROGRAMN's old L6 fan-outs run *south* to y 39.15. DONE's is useless; PROGRAMN's serves only its U2 / U3 branch.

#### Decision D-6L-12a (2026-12-23, your choice, option 2): Pmod B shrinks to a 4-pin TRIG/GPIO port ✅
- **What:** J5 keeps only its bank-2 half, Pmod pins 7, 8, 10 and 4 (balls H15, J15, J16, K16). The bank-3 half (pins 1, 2, 3, 9; balls K12, K13, L13, L12) is freed.
  - Schematic: those labels became no-connect flags on U5 and J5.
  - LPF: 8 lines gone.
  - Board: the 8 pads carry their schematic `unconnected-…` nets.
- **Gates:** ERC is the 2 old warnings; DRC 0 errors, parity 0; unconnected 76 → 72.
- **Roles** (net names stay `PMODB_n`, so no LPF or board rename churn; the roles are on silk and in a schematic note):

| J5 pin | Ball | Role | Why this pin |
|---|---|---|---|
| 10 | J16, **PCLKT2_1** (true side) | **TRIG in** | Only one of the four is a dedicated clock input. A trigger edge then has a short, characterised path into the global clock network or a capture register, so its latency is the same in every place-and-route. That matters for a measurement pin. It also sits beside GND (pin 11) for the probe ground |
| 4 | K16 | **LED out** | Next to GND (pin 5) and +3V3 (pin 6) on the same row, so an LED + resistor plug-in needs no long wire |
| 7, 8 | H15, J15 | **MRK0, MRK1** (scope markers) | Two adjacent pins: one 2-channel probe clip, ground on pin 11 |

- **Alternatives:**
  1. Drop Pmod B entirely: loses the thesis measurement pins.
  2. Re-pin it north on bank 1: the LED / FTDI corridor is already the most crowded.
  3. Keep the bank-3 half instead: it leaves the field *below* the bank-2 half and has to cross it at J5, which was the original 5-of-8 problem.
- **Cost:**
  - J5 is no longer a full Pmod host. A standard 8-signal Pmod module won't work on it; a 1×6 Pmod in the bottom row (pins 7–12) gets only 3 of its 4 signals.
  - Pin 1's PCLKT ball is free but unused (balls K13 / L13 are GR_PCLK3_0/1, now spare).
- **Gain:** 4 fewer lines through the east corner, which leaves the exits for LINK. The 4 kept lines only need the bank-2 exit band next to Pmod A.
- **Silk** (`scripts/j5_silk.py`, top side, 1.0 mm text per the house rule, 0.8 mm character width so two pins fit per row):
  - "TRIG/GPIO" runs vertically beside J5's pins 1–3, the only free silk next to the socket.
  - The pin legend "10:TRIG 4:LED / 7:MRK0 8:MRK1 / 1-3,9: n.c." sits in the strip between J4's and J5's housings.
  - J4's reference moved from that strip to above J4's housing, so the strip reads as J5's.
  - DRC: no new silk warnings (378 baseline).

#### LINK group (2026-12-23): connector side ✅, FPGA side ⏳ blocker B-LINK-1 (time-box)
- **Routed:** the six `LINK_*_C` links R80–R85 → J6, each a short L1 run (2–6 mm) on the connector side of its 100 Ω resistor.
  - Gates: DRC 0, parity 0, viapad 0. 66 unconnected, all Default class.
  - Reproduce: `STRIP=0 WIN=3 route_stage6.py … rest LINK_SCK_C,…,LINK_RX_C`.
- **Open:** LINK_SCK / MOSI / MISO / CS_N / TX / RX from the field to R80–R85, and J5's four lines (PMODB_7 / 8 / 10 / 4).

**Why it doesn't close.** LINK's balls (rows L–N) sit north of the FIFO D0–D3 exits; R80–R85 sit south-east. So **every LINK line has to cross the FIFO bus**. On L3 that's free under the L1 FIFO lines, except for three things:
- FIFO_D1's own L3 run (x 51.8, y 32.4 → 39.1);
- D2's L3 jog to R99 (y 40.8);
- the via column at x 54.0.

Capacity out of the field's east corner, from `cut.py` scans and per-via checks:

| Way out | Lanes | Limit |
|---|---|---|
| L3, band north of D1's via (y 29.3–31.7 at x 51.8) | 6–7 | Pmod A's L3 above, D1's via below |
| L6, past the +2V5A via (54.2, 31.5) | 2 | +2V5A L6 trunk and the +2V5 via (54.3, 33.2) |
| L3, south through the field's east strip, then under U7 | 3–4 | U7's decap vias (column at x ≈ 50, y 44.7–47.7) and the (49.95, 40.95) / (47.75, 43.575) pair |
| L1 | ~1 | FIFO_D0 at y 31.75 and the FB1 / C61 decap parts east of the field |
| **Needed** | **10** | LINK 6 + J5 4 |

**Tried (greedy router, scratch copies only):**
- LINK alone: 3/6. Inside-first: 5/6.
- J5 alone: 2/4. Inside-first: 4/4, but with layer hops and PMODB_7 taking LINK's south channel.
- Both groups: 0/4 after LINK.
- Split (TX / RX forced south, the rest east): 4/6.

The split result shows the topology works: TX / RX go south under U7 and between J1's legs, while CS / MISO go east and then down between the via clusters east of D1's wall. Greedy then walls in SCK / MOSI at their balls.

**FIFO_D1 rework, considered and dropped.** Keep D1 on L1 between D2 and D0 and drop it to L3 only near U7. The via has nowhere to go:
- the L4 +2V5 trunk runs right under that channel (x 51.6–53.4, y 34.6–41.3), and vias are banned there (D-6L-6a);
- the only legal spot, south of the trunk, adds a new L1 → L6 change on a 60 MHz FIFO line with no GND via within 1 mm.

**Plan for the next session (fixed lanes, `lanekit.py`):**
1. **TX, RX:** L3 south through the strip (x 48.9–50.4, between the decap via pairs), out of the field at x 47.7–49.7, SE under U7 between (49.95, 40.95) and (47.75, 43.575), between J1's west and east legs (y 54.5–56), then vias at (63.5, 54.4 / 55.3) to R84 / R85.
2. **SCK, MOSI, MISO, CS_N:** L3 band at y 29.3–31.7, then south at x 52.2–53.6 (east of D1's wall), east between the x 54 vias at (y 33.8 / 34.2, 35.5–36.3, 38.5–39.3), then down the open L3 field at x 57.5–64 to vias west of R80–R83.
3. **J5:**
   - PMODB_7 / 8 on the two remaining band lanes to J5 pins 7 and 8;
   - PMODB_10 / 4 on L6 (bench signals; CLAUDE.md prefers L6 for those) past the +2V5A via at y 32.2 / 32.6, with L1 → L6 vias placed within 1 mm of H16's GND via (46.8, 27.6) or a new GND via.

#### Decision D-6L-13 (2026-12-23, your direction "be creative instead of cutting"): charlieplexed status LEDs, button on a shared line
**Problem:** LED0–3 + BTN_USER needed 5 lines from balls A9–B11 to the north-east corner (R86–R90, SW2). The way out past the clock lane (CLK_25M at y 16.4–17.0, E-CLK-2) holds 2–3 lanes:
- the L3 band under the fingers (y 20.9) then north-east between the camera SIOC / SIOD diagonals;
- L1 east through the field between rows B/C and D/E, L6 north at x 48.5, then L3 north-east.

Greedy, 10 orders × 2 cost sets: 2/5 every time.

**Change (schematic + LPF + board), 3 FPGA lines instead of 5:**
| FPGA line (ball) | Series R | Node | LEDs on the node |
|---|---|---|---|
| LED0 (A10) | R86 220R | LED0_A | D7 anode, D8 cathode |
| LED1 (B10) | R87 220R | LED1_A | D8 anode, D7 cathode, D10 anode, D9 cathode |
| BTN_USER (A9) | R88 220R | LED2_A | D9 anode, D10 cathode |

| To light | Drive high | Drive low | Tri-state |
|---|---|---|---|
| D7 | LED0 | LED1 | BTN_USER |
| D8 | LED1 | LED0 | BTN_USER |
| D9 | BTN_USER | LED1 | LED0 |
| D10 | LED1 | BTN_USER | LED0 |

- **Button:** +3V3 → SW2 → BTN_SW → R89 (1k) → BTN_USER; R90 (10k) pulls BTN_USER down. To read it, the FPGA tri-states all three lines for one scan slot and samples BTN_USER: pressed 3.0 V (10k / 11k of 3.3 V), released 0 V. With every line floating, the LED network has no path to a rail, so it doesn't load the divider.
- **Why 220R:** each lit LED now has two resistors in series (one per line), 440 Ω. A red LED (Vf ≈ 1.8 V) gets (3.3 − 1.8) / 440 ≈ 3.4 mA, at 1/4 duty when all four are scanned. That's about the brightness of the old 1k at 1.5 mA DC, and well under the ball's DRIVE=8. JLC basic part C25091.
- **Why R89 stays 1k:** if the button is pressed while the FPGA drives BTN_USER low (lighting D10), R89 limits the short to 3.3 mA.
- **Cost:**
  1. Firmware must scan the LEDs (a small state machine) instead of writing 4 pins. The button is read only in its slot, 1 of 5 at ~1 kHz, which is far faster than a press bounces.
  2. Ghosting: a pressed button lifts BTN_USER to ≈ 3 V during LED slots that leave it tri-stated, so D9 can glow faintly (≈ 1 mA through R89 + R88) while LED1 is driven low. Fix in firmware by driving BTN_USER low in those slots.
  3. Balls A11 / B11 are freed (no-connect in the schematic, removed from the LPF).
- **Alternatives:**
  - re-pin to other bank-1 balls (A11–A12, B11–B12, C9–C13, D9–D13, E9–E13): every one is either blocked or detours > 70 mm through the south of the field, the LINK / J5 area;
  - move R86–R90 / SW2: the bottleneck is the corridor, not the target;
  - 2 lines only (D7 / D8 + no button): loses the button the bench tests need.
- **Board** (`scripts/north_led6.py`):
  - D8 and D10 are turned 180° so each node is one straight L1 line (LED0_A and LED2_A along the anode row, LED1_A along the cathode row);
  - the four LED cathode GND vias and stubs are gone;
  - R90 moves from (52.0, 5.5) next to R89 (70.6, 4.04), so BTN_USER's local pads are one cluster;
  - two GND vias are added at the L6 hops (54.6, 10.6) / (56.7, 10.8);
  - `gen_lpf.py`: btn_user gets DRIVE=8 (it now drives LEDs too).

#### North group (2026-12-23): BTN_USER, LED1, BTN_SW ✅; LED0 ⏳ blocker B-NORTH-1 (time-box)
- **Routed** (route_stage6.py, order BTN_SW, BTN_USER, LED1, costs L1 3 / L3 1 / L6 2, via 0.3):
  - BTN_USER: 45 mm, L1 finger → L3 band y 20.9 → L3 north-east → R88 / R89 / R90;
  - LED1: 40 mm, L1 east in the field → L6 x 48.5 → L3 north-east → R87;
  - BTN_SW: 20 mm, L3, R89 → SW2.
- So D9, D10 and the button work.
- **LED0 is open.** Greedy, then re-pin to all 12 free bank-1 balls with the south field held: 0/1 each time. The corridor's 2 lanes are taken.
- **Cost:** until LED0 is routed, D7 / D8 can't light.
- **Options for the next pass:**
  - **(a)** move the D7 / D8 pair, R86 and a second LED1 resistor to the top side just north of the field (x 42–47, y 14–16, if a spot clears the 0R row). LED0 and LED1 then reach it on L1 without crossing the corridor. Cost: one 0402 and two LEDs away from the others;
  - **(b)** if FTDI channel B turns out unusable and the UART is removed, the A13–B14 fingers free the A/B row gap. Re-test LED0 on L1 east along y 22.4.

#### Decision D-6L-14 (2026-12-23, your decision): FTDI UART removed; commands in-band over the FIFO ✅
- **Why:** FTDI AN_130 says that in 245 synchronous FIFO mode, channel B is not available. The FT2232H note in the schematic (s4.4 notes) already said "sync FIFO needs BOTH channels". So the UART on BDBUS0–3 could never run while the camera streams.
- **Removed:**
  - nets FTDI_TXD / RXD / RTS_N / CTS_N;
  - test points TP18 / TP19;
  - the LPF entries `ftdi_*`;
  - the A13–B14 fan-out fingers (`scripts/uart_remove6.py`).
- **Pins left no-connect** in the schematic: U7 pins 38–41 (BDBUS0–3), like the rest of channel B, and FPGA balls A13 / A14 / B13 / B14.
- **Cost:**
  - No separate debug console. Commands and status share the FIFO link (the host software multiplexes them with the video stream).
  - Bring-up before the FIFO gateware works uses JTAG (channel A MPSSE) and the LEDs.
- **Gain:**
  - −2 test points, −4 FPGA balls;
  - the 25 mm run south to U7's west pins is gone, so no cap moves under U7;
  - the A/B row gap that the fingers occupied gave LED0 its lane (below).
- **JTAG is unaffected** (checked on the netlist): TCK / TDI / TDO / TMS come from channel A (U7 pins 16–19) through R40 / R41 / R99 / R42. TCK is gated by U13, whose enable comes from the FPGA (FT_TCK_OFF) or JP1.

#### North group, LED0 (2026-12-23): ✅ B-NORTH-1 closed
- **Route** (route_stage6.py, 44 mm; every cost setting finds the same corridor):
  1. L1 from A10 diagonally to a via at (44.75, 18.35), where the FTDI fingers were;
  2. L6 south-east to the field's east edge;
  3. under the L6 power loop at y 25.8–27.0;
  4. north up x 59.7 to a via at (59.7, 6.4), then L1 into R86.
- **Return vias** (pcb/CLAUDE.md 6-layer rule; `north_led6.py --gnd0`):
  - GND (43.7, 18.05), 1.09 mm from the L1→L6 via. The nearer spots would merge with C59.2's pad, leaving no mask dam;
  - GND (58.75, 6.45), 0.95 mm from the L6→L1 via.
- **Cost:** LED0 holds the L6 band at y 25.8–27.0 between x 50.5 and 59 and the L6 column x 59.7 (y 6.4–24). J5's PMODB_10 / 4 plan on L6 has to pass south of y 27.3.
- **North group complete:** all four LEDs and the button.

#### LINK group, FPGA side (2026-12-23): 5/6 ✅; LINK_CS_N ⏳ blocker B-LINK-2 (time-box)
Reproduce: `bash scripts/link6.sh <pvenv python> ecp5-cam.kicad_pcb` (steps in `scripts/link6.py`).

| Line | Route | Length |
|---|---|---|
| LINK_TX | L1 out of M16 → via at the field edge (50.6, 31.35) → L3 down the field's east strip (x 50.6) → under U7's east pins → between J1's shell legs (y 55.35) → via (63.5, 55.35) → R84 | 39 mm |
| LINK_RX | Fixed lane on TX's inside: field via (48.0, 31.4) → L3 x 50.2 → x 48.9, west of U7's decap via column → diagonal → between the legs at y 55.95 → down x 64.3 → via → R85 | ≈ 45 mm |
| LINK_SCK / MOSI / MISO | L1 east out of the corner (y 30.35 / 29.9 / 29.55) → vias at the field edge → L3 diagonally north of FIFO_D1's via, over its wall → south-east through the via field → vias by R80 / R81 / R82 | 32 / 33 / 44 mm |

- **Every LINK layer change is L1 ↔ L3,** so the return current stays on L2 and no GND via is needed.
- **Pmod A rework (`link6.py pmoda`).** PMODA_10 and PMODA_4 used to drop to vias at (48.55, 30.4) / (50.2, 30.4) and climb back north on L3, crossing the band LINK needs. Their vias now sit at (46.6, 28.4) / (48.6, 28.8), and their L3 runs go straight east (same as before from x 50.6 / 51.75). Each is 3–4 mm shorter.
- **The 4 SPI lines can't all fit.** The free L3 band east of the field corner opened by the Pmod A rework and the via fence at y ≈ 45 hold 3 lanes beside TX / RX.
  - Search: all 24 orders × 3 settings, plus CS re-pinned to each of the 8 free bank-3 balls (L15, P15, P14, N13, L13, K13, L12, K12): best 3/4 every time.

**Blocker B-LINK-2: LINK_CS_N (ball M15 → R83).** Two paths were found, and neither is kept yet:
- **(a) L6.**
  - Route: M15 → field via (45.5, 31.1), with GND via (44.8, 31.2) 0.71 mm away → L6 between TX's via and FIFO_D1's via → east at y 32.4 → down x 58.8 → through the via fence → via (64.4, 54.55) → R83.
  - DRC 0 in a trial, **but the lane cuts the L6 VBUS_F pour.** The short VBUS_F stub (57.28, 48.57) → (60.0, 47.0) ends up on an island cut off from F1's vias. That would neck a power path.
  - Fix: tie that stub to the rest of VBUS_F another way (it's a 2 mm stub to the VBUS_F via (57.28, 48.57)) and re-test.
- **(b) L3, tried and failed.** I moved MISO's end to a via at (64.35, 51.65) beside R82, which frees R83's west side. CS still can't follow MOSI through the fence gap on L3: below y 46, the vias CC1 (60.5, 47.45) and GND (61.15, 47.75) leave room for one lane only, and MOSI takes it. The greedy router also fails: 0/1 with three settings.
- **So (a) is the way.** ~~The stub it cuts only feeds U9's VBUS_F pin (the USBLC6's supply-sense pin, microamps).~~ **Corrected by you:** USBLC6 pin 5 is the **VBUS clamp rail** of the TVS array. During an ESD strike it carries the clamp current, amps for nanoseconds, so its link to VBUS_F is a power path: short, ≥ 0.5 mm, direct.

**J5 TRIG/GPIO (PMODB_7 / 8 / 10 / 4)** shares this corner and is not routed. With LINK in place, its way out is north of LINK's L1 band: balls H15 / J15 / J16 / K16, under Pmod A's L3. LED0's L6 run at y 25.8–27.0 and x 59.7 bounds it from the north-east.

#### South group, part 1 (2026-12-23): config + FTDI control 7/8 ✅; JTAG / EEPROM CS / FT_REF / PG_3V3 open (B-SOUTH-1)
Reproduce: `bash scripts/south_rest6.sh <pvenv python> ecp5-cam.kicad_pcb`, run after `link6.sh`.

- **U7 dog-bones** (`south_u7pins6.py`). U7 is an LQFP-64 at 0.5 mm pitch. A via doesn't fit between two of its pins, and the router can't leave pins 59/61/62/63/14 without one.
  - U7 has no exposed pad, so the bottom-row pins (FT_PWRSAV_N, EE_DATA, EE_CLK, EE_CS) dog-bone **inward**, under the package, to 0.45 / 0.2 vias (allowed in the FT_DECAP area). They are staggered so every stub keeps 0.2 mm from its neighbours' vias.
  - Pin 14 (FT_RESET_N) goes outward. Its only reachable via spot is (52.45, 44.3).
  - To clear that stub, **C96's +1V8_FT drop via moves from (52.85, 44.95) to (53.05, 45.0)**. It is the same 0.6 / 0.3 via, with the same 0.4 mm L1 and L6 tracks and a 0.1 mm shorter feed, so the rail is not necked.
- **Routed:** PROGRAMN, INITN, DONE, EE_DATA, FT_RESET_N, EE_CLK, JTAG_TDO.
  - That's 7 of the 8 that each close alone. The order is the best of 18 tried (6 hand-picked + 12 random). Typical result 5–6/8; one order 7/8.
  - FT_PWRSAV_N is partly routed (1 of 4 pads open).
- **GND return vias** (`gndret6.py`, 14 new). Every via of these nets that changes between L1/L3 and L6 gets a GND via within 1.2 mm.
  - Spots are kept 0.5 mm from the board edge and ≥ 0.1 mm (mask dam) from every pad. Without the dam, solder wicks into the via, so the script checks for it.
- **Exception: 5 layer changes without a GND via within ~1 mm.**
  - The vias: DONE (33.4, 38.6) 2.24 mm; FT_RESET_N (61.9, 38.0) 1.90 mm; PROGRAMN (40.0, 33.6) 1.83 mm, (60.45, 17.45) 1.64 mm, (24.05, 47.6) 1.38 mm. No free spot exists closer.
  - **Cost: negligible.** These are static or one-shot lines. DONE and INITN are open-drain with pull-ups, PROGRAMN is a button, and FT_RESET_N is held by R44, so their edges are slow (pull-up RC, tens of ns or more). A 2 mm return detour on an edge that slow adds no measurable ringing or radiation.
  - The rule exists for the fast buses (FIFO, SDRAM, clocks), and those all meet it.
- **Gates:** DRC 0 errors, parity 0, viapad 0 / 0 / 0, 27 unconnected (all Default).

**Still open (B-SOUTH-1):**

| Net | Status |
|---|---|
| JTAG_TCK, JTAG_TDI, JTAG_TMS | 4 / 3 / 3 items |
| TCK_GATE_IN | 2 items |
| TCK_OE_N | 3 items |
| EE_CS | 2 items |
| FT_REF | 1 item |
| FT_PWRSAV_N | 1 item |
| PG_3V3 | 3 items |

- **JTAG:** the J2 / U13 / R33–R36 side routes partly, but the run east to R41 / R42 / R40 (x 55.8) is walled off by FIFO_D1–D3 and LINK.
- **EE_CS:** after EE_DATA / EE_CLK, no lane remains west to U8.
- **FT_REF:** R43 sits at (58.7, 36.8), east of the LINK / FIFO band.
- **PG_3V3:** the PSU corner; U1 / U2 / U3 are packed.
- **JTAG cluster (local links round J2 / U13 / R33–R36 / R91–R93):** routed where they close, plus 2 GND return vias. Gates: DRC 0, parity 0, viapad 0 / 0 / 0, **23 unconnected**.
- **Eastward JTAG runs (TDI, TMS, TCK_GATE_IN → R41 / R42 / R40): time-box reached.** All 6 orders and cost settings tried fail, including with L6 preferred.
  - On L3, LINK TX / RX (x 48.9–50.6) cut the way north–south.
  - On L1, the FIFO drops from the field to U7's top pins (x 42.5–50) do.
  - L6 between them holds JTAG_TDO's lane and +1V8_FT's feed.
- **Next lever:** fixed lanes (as for SDRAM) for the JTAG trio on L6 under U7, from R40–R42 / R99 to J2. Alternatively, move R40–R42 / R99 west of U7, which is a placement change.

#### B-LINK-2 closed, U9 clamp link, R43 (2026-12-24, your approval of the three changes)
Reproduce: `bash scripts/final6a.sh <pvenv python> ecp5-cam.kicad_pcb`, after `south_rest6.sh`.

- **U9 pin 5 (VBUS clamp) → VBUS_F** (`vbus_clamp6.py`).
  - **Not on L1, as you asked, because it can't be done there:** the USB pair wraps round pin 5 on L1. D+ leaves pin 6 and turns down x 59.75; D− leaves pin 4 and turns down x 59.25. Breaking the pair to let VBUS through is worse than one via.
  - **What was built:**
    - L1 0.5 mm from pin 5's centre line to the 0.45 / 0.2 via under U9's body (0.5 mm L1 length);
    - **L6 0.5 mm**, 6.6 mm long, straight to F1 pad 2's via (62.5, 45.0), which is the connector side of the fuse output. It replaces the old 0.25 mm stub that ended at the pour's edge.
    - The diagonal keeps 0.7 mm from CC1's via and 0.83 mm from the +3V3 via.
  - **Cost / limit:** the ESD current passes one 0.2 mm-drill via. A 0.6 / 0.3 via doesn't fit between U9's pins (0.96 mm gap). For an 8 kV contact discharge (≈ 30 A for a few ns), a 0.2 mm barrel is fine thermally. Its ≈ 0.5 nH adds ≈ 15 V of overshoot at a 1 ns edge, part of the USBLC6's datasheet clamp budget in any layout with a via.
- **LINK_CS_N routed** (`cs_escape6.py` + router), **137 mm. Exception E-6L-6.**
  - PROGRAMN's L6 run along y 30.8 had taken the old escape spot. The only legal via round ball M15 is now (45.6, 31.2), the ball-square centre.
  - From there, the only route the router finds goes L3 north-west through the field, then L6 round the north and east edges to R83.
  - **Cost:**
    - ≈ 0.9 ns of delay, ≈ 0.7 ns more than SCK. SPI CS setup / hold are tens of ns, so there's no timing effect.
    - CS changes state once per transaction, so its edge count and radiated energy are tiny.
    - It runs over solid L5 GND the whole way, ≥ 3 mm from the edge. There are GND return vias at both L3/L1 ↔ L6 changes.
  - **Alternative if you'd rather not have it:** give up LINK CS on the FPGA (3-wire SPI with CS from the other board), or a bank-3 re-pin after the Pmod B half is fully dropped.
- **R43 (FT2232H REF, 12k 1 %) next to U7 pin 6, on the bottom side** (`r43_6.py`).
  - There's no top-side room beside pin 6: the USB pair is north, OSC / +3V3_PHY south. The board is already assembled on both sides (C140–C148), so the bottom costs nothing extra.
  - Path: pin 6 → 1.7 mm inward L1 stub → via (49.5, 49.1) → R43 under U7's corner → its own GND via (47.05, 49.1) beside pad 2, the short GND return.
  - The +1V8_FT L6 feed now ends 0.4 mm earlier, still inside its pour.
- **R40 / R41 / R42 / R99 to U7's west side: tried, not done.**
  - There is room for 3 0402s west of U7: the pocket between the field corner, J2 and U13. The west strip itself is held by C98–C106, which stay at the supply pins as you asked.
  - All 6 assignments of R40–R42 to those spots route **0 of 8** nets: the pocket is boxed in by the field corner, J2 and U13, so no track gets out.
  - **Correction to the reason for the move:** U7's FTDI JTAG driver pins are 16–19, at U7's **north-east** corner, where the resistors already sit (4–5 mm away). Moving them west would have put them at the *far* end of the FTDI line.
  - With these edge rates every JTAG line is electrically short (< t_r / 6 ≈ 50 mm), so placement along the line hardly matters. It doesn't argue for the west side either.
  - So R40–R42 / R99 stay where they are. The blocker is still the JTAG-side crossing (below).
- **Gates:** DRC 0 errors, parity 0, viapad 0 / 0 / 0, **21 unconnected** (all Default).
- **PG_3V3 (U1 PG → R5, U2 EN, U3 EN): 2 of 3 links** (`pg6.py` + router).
  - U2's EN pin is boxed on L1: SW pad east, FB divider north. It leaves **inward under the SOT-563 body** (no centre pad) to a 0.6 / 0.3 via just south of the package.
  - **Cost:** the EN track passes 0.27 mm from the SW pin. EN is a high-impedance node (100k pull-up), but the coupling is tens of fF against a few pF to GND, so a SW edge couples ≈ 20 mV, far below EN's ≈ 1 V threshold.
  - **Exception (same class as the south part 1 list):** PG_3V3's L1 → L6 via by U1 (9.95, 45.35) has no GND via spot within 2.38 mm. PG changes state once at power-up.
- **Gates:** DRC 0, parity 0, viapad 0 / 0 / 0, **19 unconnected** (all Default).

**Still open after this run (19 items), each needing a decision:**

| Item | Blocker | Proposal |
|---|---|---|
| PG_3V3 → U3 EN | U3's EN and PG / PROGRAMN pins share the one escape, the gap under the package. PROGRAMN uses it. East: SW_2V5 (L1) and the +2V5 trunk (L6). North: the FB divider R8 / R9 | Move R8 / R9 (and DNP C10) ≈ 0.6 mm north / west. That frees a via spot above U3 for PROGRAMN, and EN takes the gap. FB node grows ≈ 0.6 mm, negligible |
| JTAG_TCK / TDI / TMS, TCK_GATE_IN, TCK_OE_N (east legs to R40–R42 and cluster leftovers) | Every layer at the crossing is walled (LINK TX / RX on L3, FIFO drops on L1, TDO + the +1V8_FT / +5V pours on L6). The west move doesn't work (above) | Re-run the TX / RX L3 lanes one lane further west under U7 to open an L3 gap at x ≈ 50 for 3 lanes. That changes committed LINK routing, so ask first |
| EE_CS → R47, FT_PWRSAV_N → R50 | Their U7 dog-bone vias are enclosed by L3 lines under U7, and by the +1V8_FT pour on L6 | Let them cross the +1V8_FT pour. Tried: EE_CS U7 → U8 closes, but the pour feeding U7 pin 64 is then necked to ≈ 0.6 mm. Not kept: needs your OK, or a second +1V8_FT via at pin 64 first |
| J5 TRIG/GPIO (PMODB_7 / 8 / 10 / 4) | H15 has no legal escape via. J15 / J16 / K16 have escape vias, but they are enclosed on L3 / L6 (Pmod A L3 runs, LINK band) | Within-bank re-pin (bank 2, LVCMOS33, allowed by the rules) to balls on the field edge with an open escape. Needs a ball search like the CS one |

#### Four approved changes and the last routing pass (2026-12-24): 19 → 15 unconnected

Approved: (1) shift LINK TX / RX one lane west under U7 for a JTAG gap; (2) move R8 / R9 ≈ 0.6 mm, FB node short and away from SW; (3) a second +1V8_FT via at U7 pin 64, then let EE_CS and FT_PWRSAV_N cross the pour; (4) re-pin J5 TRIG/GPIO to free bank-2 edge balls. Script chain: `scripts/final6b.sh` (after `final6a.sh`).

- **(2) U3 feedback divider turned round, PG_3V3 closed** (`u3fb6.py`, b592543).
  - R8 (15k) turned so its FB pad faces U3; R9 (4.7k) beside it at (22.3, 43.94), clear of L2's courtyard; DNP C10 next to R8. One row per node: FB at y ≈ 44.5, the +2V5 sense row at y 43.6.
  - **FB node: was ≈ 6 mm with two vias and an L3 detour, now ≈ 2.5 mm of L1, no vias,** on the far side of U3 from its SW pin and the inductor's SW pad. The sense line taps the inductor's output pad (quiet DC) at 0.25 mm: it carries µA.
  - That frees (24.05, 45.35) for PROGRAMN's via; EN leaves inward under the package like U2's, then L3 at y 47.15 to U2's PG via. PROGRAMN's L6 link to U2 is redrawn round the new via. GND return via added (22.65, 45.35).
  - R28's +3V3 via (22.02, 43.14) was where R9's GND pad now sits: R28 ties on L1 to R31.1 next door, which has its own +3V3 via (both are pull-ups). Alternative rejected: a new via between R28 and R31 leaves < 0.1 mm mask web.
- **(3) FT_PWRSAV_N closed by moving R50, not by crossing the pour** (`pwrsav6.py`).
  - R50 (10k, PWRSAV# divider to GND) sat 11 mm west of R49, on the south edge, which is a wall on every layer (JP1's PTH pads, the y 59 GND stitching row, VBUS_F / +5V pours on L6, TMS / TDO lanes). No 0402 spot exists beside R49.
  - The divider node is static DC and the FT2232H input draws no current, so the pull-down works from any point of the net. R50 now sits on the net's east branch at (59.3, 35.4), beside its via (60.45, 36.0); its GND pad ties on L1 to the GND pad / via pair at (59.7–60.4, 36.81).
  - **Cost:** R50 is no longer beside R49 on the board, which a reviewer would expect of a divider. To be noted in the silk pass / schematic note.
- **(3) EE_CS out of U7 through a 1.1 mm notch, not a cut** (`ee_cs6.py` + router, `r47_6.py`).
  - The router's earlier crossing cut the +1V8_FT pour diagonally from pin 63's inward via to the pour's west edge. The south half (VREGOUT pin 49, VCORE pin 64) then reached the north half (pins 12 / 37) through a ≈ 0.6 mm neck.
  - Now EE_CS stays on L1 across U7's empty interior (no exposed pad; L1 references L2 GND), west along y 50.0, to a 0.45 / 0.2 via at (42.0, 50.0) just inside the pour's west edge. On L6 it leaves west at once: a 1.1 mm notch ending at the edge. Every VCORE / VREGOUT via keeps its full connection.
  - **The second +1V8_FT via at pin 64 was therefore not added:** the pour round pin 64's via is no longer touched, so it would add a hole and nothing else. Your condition (no necked feed) is met without it.
  - From (40.5, 50.0) the router continues on L6 / L3 to U8 (31 mm); GND return vias at both layer changes.
  - **R47 (EECS 10k pull-up) moved to U8,** across its pins 5 (CS) and 6 (VCC), which are neighbours: two L1 drops < 1 mm. Like R50 it sat on the south-edge wall; a pull-up only sets the DC level, so it works anywhere on the net, and at the EEPROM is the natural place. Its old +3V3 stub and via are removed; one GND stitching via at (17.29, 53.65) gave way (the GND via 0.7 mm away remains).
- **Gates:** DRC 0 errors, parity 0, viapad 0 / 0 / 0, **15 unconnected** (all Default class). Commits b592543, d26e53f, 33be161.

**(1) JTAG east: not done, and the TX / RX shift was not made, because it cannot help** (time-boxed; this group was also worked in earlier sessions).
- The JTAG lines run from the west (balls at x 41–42, J2 / U13 at x 33–37) to R40–R42 at x 55.76, east of U7's north-east corner. LINK TX / RX run north → south-east between the two (L3, x 48.9–50.85). So the JTAG lines must cross TX / RX by a layer change *wherever* TX / RX run: moving them one lane west moves the wall, it doesn't open it.
- The analysis behind the old proposal was wrong in two places:
  - "No via spot within 0.8 mm of the R4x pads" is out of date: each JTAG pad now has a house via spot straight east at x 56.46 with a 0.1 mm mask web.
  - The real walls are on **L6**, in the one band where the lines can pass under TX / RX (north of the +1V8_FT pour, y 39.5–44): **JTAG_TDO's own east leg** (L6 y 42.3) and **FT_RESET_N's L6 diagonal** (53.6, 44.2) → (59.75, 38.0), which fences the R4x vias off from the band.
- Tried (scratch only): vias at the R4x pads + TDO's east leg lifted, then the router in two orders: TDO re-routes (16 mm), TDI / TMS / TCK_GATE_IN still 0. The router can't fit four lines plus FIFO_D1 / D3's L6 jogs in that band by itself.
- The west cluster leftovers (TCK R33 / ball link, TDI J2 ↔ R35, TMS L3 piece, TCK_GATE_IN U13 ↔ R91, TCK_OE_N ×2): router 0 / 5 even at zero margin. They need a cluster-level fixed-lane redesign round J2 / U13 / R91–R93 / JP1.
- **Why it matters:** JTAG is how the flash gets its first bitstream. Without it the board can't be brought up (unless the flash is pre-programmed).
- **Proposal:** fixed lanes (lanekit) for the four east lines TDO / TDI / TMS / TCK_GATE_IN together: L1 stubs to vias at x 56.46 → L3 west inside the R4x pocket → via → L6 band under TX / RX at 0.4 mm pitch → via → L3 under U7's west half. FT_RESET_N's L6 diagonal is redrawn round the pocket's south end (it's a slow reset line). Then the west cluster as fixed lanes.

**(4) J5 TRIG/GPIO: not done** (time-boxed).
- Routed 14 of the 20 free bank-2 balls (B15, B16, C14, D14, E14, E16, F14, G13, G14, H13, H14, J14, K14, K15) plus J15, each re-pinned in a scratch copy and routed alone: **none reaches J5 directly.** The flood map puts the other six (F12, F13, G12, H12, J12, J13, deeper in the field) in the same sealed pocket.
- A flood fill of the router's free-space map shows the bank-2 pocket (field east strip, x 44–55, y 15–32) sealed from J5 on all three layers: Pmod A's L3 runs to J4 (PMODA_4 / 3 / 9 / 10), LINK MOSI / MISO (L3), and DONE / INITN / PROGRAMN / +2V5A (L6) heading north-east. Lifting PMODA_4 completely (including its fan-out) is not enough.
- A route exists only the long way: one line closed at **107 mm**, west across the field, up L6 at x 33, along the north edge on L3, and down the east side. Not kept: it crosses the camera area and the field twice.
- One trap worth recording: a flood that "ignores" a net also deletes that net's pads, so it can show false openings next to them (it did, twice: J4 pin 4 and R99's TDO pad). Lift copper for real before trusting a flood.
- **Options:**
  - (a) accept the north-around route for the 4 lines (≈ 100–110 mm each, slow bench signals; exception like E-6L-6);
  - (b) rip and redraw the lower Pmod A lanes and the DONE / INITN / PROGRAMN L6 runs to leave a 4-lane corridor south-east (large rework of committed copper);
  - (c) move the TRIG/GPIO header (or 4 test pads + GND) to a spot the bank-2 pocket can reach on L1 / L3 (east of the field, ≈ x 52–58, y 15–28). ⏳ Room not yet checked: that area is dense. This is a placement change: J5 becomes a 6-pin header or pads there.

**Still open after this run (15 items, all Default class):** JTAG east 3 + the JTAG cluster leftovers 8 (11 items), J5 4.


#### Pre-export review, your decisions of 2026-12-24 (JTAG, J5, +2V5A, TP, silk)
- **JTAG (time-boxed, board unchanged; `scripts/jtag6.py` committed, not applied).**
  - TCK / TDI / TMS finger ends sit in a closed cell south of the field: FLASH (L3) and PROGRAMN / DONE (L6) west, FIFO fingers (L1 / L6) east, FIFO_CLK wrapping under them to R94 (L1), and to the south TDO's own L3 loop plus INITN's L3 leg to TP8.
  - With TDO's loop and INITN's TP8 leg lifted, `jtag6.py` drops the three fingers to staggered field vias and runs a 4-lane L3 bundle (TCK, TDI, TMS, TDO) through the only gap under U7's top pin row (between its GND 45.25 and +3V3 47.75 vias) into U7's interior. U7 has no exposed pad, so that copper is free. DRC 0 in scratch; TDO ball <-> J2 joins.
  - Still blocked: TDI to J2.4 (the left-side +3V3 decap via column at x 36.4 leaves 0.59 mm, a 0.2 mm lane needs 0.60); J2's pin order (3 TCK, 4 TDI, 5 TDO, 6 TMS) crosses the bundle; JP1 is sealed on all layers (VBUS_F 0.8 mm L1 loop, EE_CLK / EE_DATA on L3, +5V pour on L6); the east half (R40-R42 / R99) is walled by the FIFO_D1-D3 jog vias at x 54.
  - The router failed every west-cluster net even alone (including TCK_OE_N), so these need fixed lanes plus the decisions listed in STATUS.md.
- **J5 (exception E-6L-7).** (c) has no room: no clear 15 x 16 mm courtyard anywhere. (a): TRIG (PMODB_10) routed, 112.4 mm (L6 57.7, L3 51.8, L1 2.9), 14 vias, all with GND return vias except two (no spot; a bench trigger, slow edges). It runs over solid L2 / L5 GND, >= 7.4 mm from the edge, no clock within 1 mm on another layer. On the same layer it passes CCLK at 0.4-0.8 mm for ~5 mm: CCLK only toggles while the FPGA loads its bitstream, before TRIG can be driven. PMODB_4 / 7 / 8: no route at any length.
- **+2V5A.** Every segment outside BGA_FIELD is now >= 0.3 mm (`v25a_widen6.py`; segments crossing the edge are split there). Inside the field 0.10 mm is forced by the 0.8 mm pitch, and both balls (G11, L7) are ~8 mm inside, so a top cap can't get closer. A bottom cap at each ball via doesn't fit between the 0.8 mm via grid without via-in-pad (free on 6 layers, filled; not used without your OK).
- **TP21 on +2V5:** bottom side, on U3's L6 +2V5 trunk, so no via. Top spots near U3 were >= 3 mm from any +2V5 copper through a packed corner. TP4 (on +2V5A) is renamed TP_2V5A.
- **Silk (`silk6.py`):** refs placed on their ink outline, key parts first (connectors, ICs, TPs, LEDs, jumpers; search up to 6 mm), passives up to 3 mm, else hidden. Exception (rule 3): 93 passive refs hidden: the 0402 fields round U5 / U7 / U10 leave no 1.0 mm text spot. JLC places from the CPL file, and the refs stay on F.Fab for an assembly drawing. Fiducial refs hidden (no silk near fiducials). Board name / rev / date on bottom silk: no top strip is clear.


#### Round-3 decisions applied (2026-12-24)
- **TP8 dropped** (INITN probe at R23 pad 2). Its 40 mm leg closed the JTAG finger cell.
- **JTAG ball <-> J2** routed (`jtag6.py`): 4-lane L3 bundle through U7's interior; J2 keeps the standard pinout (3 TCK, 4 TDI, 5 TDO, 6 TMS) so it matches the cable. TMS crosses under TDO on L6 (via 34.0, 50.85; return GND via 34.58, 50.05 is 0.99 mm away).
- **JP1 -> 3-pad SMD solder jumper, bottom, normally CLOSED** (`jp1_smd6.py`): Bridged12 footprint, symbol mirrored so pin 1 = +3V3. Default bridge 1-2 ties TCK_OE_N high = TCK gate closed. Why closed and not the old AUTO: the FTDI side isn't routed, so U13's input (TCK_GATE_IN) floats, and an open gate would put that noise on TCK. Cost: the FPGA's `ft_tck_off` drives into +3V3 through R92 470R (<= 7 mA) when it drives low; the gateware should leave it high or tri-state. Top spot was impossible (middle pad trapped in VBUS_F's 0.8 mm L1 loop); bottom at JP1's old spot cut the +5V L6 pour's only W-E strip, so it sits beside R93. Excluded from the BOM (no part).
- **R92 rotated 180 deg** to join TCK_OE_N to R93.1 on L1 (`west6.py`).
- **J5 4 / 7 / 8 NC** (`j5nc6.py`): schematic no-connects, LPF ports dropped (pmodb[4/7/8]; K16 / J15 are PCLK-capable balls, now free), legend `10: TRIG`, `1-9: NC`.
- **FTDI side (USB JTAG): time-boxed, not routed; J2-only.** LINK TX/RX run continuous on L3 at x 48.9 / 49.3 east of the JTAG lanes; L1 there is U7's pin row and the BGA fingers; L6 offers one 0.2 mm-margin path that then meets U7's right pin row; the x 54 FIFO via column passes one L3 lane. Unblocking means moving LINK TX/RX off L3 under U7 (committed LINK routing).
- **R33 (TCK pull-down): blocked.** Bottom spot beside J2.2 exists, but FIFO_WR_N's L6 run (y 45.6) separates it from J2.3. Options: move that FIFO_WR_N L6 segment, or a top-side pull-down near U13.4. Until then TCK floats with no cable when JP1 is closed: add the pull-down before first use, or keep a cable on J2.
- **R35 (TDI pull-up), R91 (0R DNP bypass): unrouted.** The ECP5's internal 75k pull-up holds TDI; R91 is DNP. Proposal: drop both from the schematic.
- **+2V5A bottom caps: not added** (see STATUS): pads leave 0.035-0.065 mm for the only in-field link between the two balls; G11's spot overlaps C144.
- **Dangling copper removed** (`stubs6.py`).

#### Rev A release (2026-12-24, tag `rev-A`)
- **Bottom silk name block** is your text: "ECP5 Readout Lab / rev A · 2026-12 / F. E. Gjøsteen · UiO" (`namesilk6.py`). Exception to pcb/CLAUDE.md, which asks for `balance-bot` on silk: the board is labelled as a standalone lab board. Cost: nothing electrical; the board's link to this repo is only through this README and the git tag.
- **Assembly:** both sides (R33, R43 on the bottom; R43 can't move to the top: nearest spot 5.9 mm from U7 pin 6); JLC fits J2-J6 through-hole.
- **Fab files:** `scripts/fab_export6.sh` → `fab/ecp5-cam_revA/`; settings and checklists in its `ORDER_NOTES.md`. Not ordered.
- **Pre-order review (2026-12-24):** SCCB balls open-drain in the LPF; J3 orientation silk ("CAM" arrow, 3V3 / PWDN end labels); ERC stubs removed; ft_clk-through-PLL note in STATUS.md. The EEPROM circuit already matched FTDI's reference (R46 is the DO pull-up). Tag `rev-A` moved to this commit.
