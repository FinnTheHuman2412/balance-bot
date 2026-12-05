# Board 1: OV7670 → Basys 3 Pmod camera adapter: requirements

Status: **Phase 1 draft**. Decisions marked 🟡 **YOU DECIDE** are open. Schematic work starts once they're settled.

## Purpose

Connect an OV7670 VGA camera to the Basys 3 (XC7A35T-1CPG236C) through its Pmod headers, so that the FPGA can configure the sensor over SCCB and capture frames from its 8-bit parallel bus.

## Source facts

| Fact | Value | Source |
|------|-------|--------|
| AVDD (analog) | 2.45 / 2.75 / 3.0 V (min/typ/max) | OV7670 DS v1.01, Table 3 |
| DVDD (core) | 1.62 / 1.8 / 1.98 V | Table 3 |
| DOVDD (I/O) | 1.7 – 3.0 V | Table 3 |
| Absolute max, any I/O pin | −0.3 V to DOVDD + 0.5 V | Table 2 |
| Active current | ~18 mA (core 10 + analog 8 mA, no I/O load, 24 MHz, 30 fps) | Table 3 |
| Power-down current | 10 µA typ, 20 µA max (PWDN pin) | Table 3 |
| VIH / VIL | 0.7 / 0.3 × DOVDD | Table 3 |
| VOH / VOL | 0.9 / 0.1 × DOVDD | Table 3 |
| XCLK | 10 / 24 / 48 MHz, duty 45–55 % | Table 4 |
| PCLK | ≤ XCLK/2 by default, ≤ XCLK with internal PLL doubler (CLKRC bit 7) | Register CLKRC |
| VGA frame timing | line = 784 tP, frame = 510 lines; YUV/RGB tP = 2 PCLK | Fig. 6 |
| → PCLK at VGA 30 fps, YUV/RGB565 | 784 × 2 × 510 × 30 ≈ **24.0 MHz** | derived |
| Data timing | data changes after PCLK↓ (≤ 5 ns); setup 15 ns, hold 8 ns → sample on PCLK↑ | Table 4 |
| SCCB | ≤ 400 kHz, write 0x42 / read 0x43, I²C-compatible | Table 4, p. 11 |
| Reset settle | 1 ms after reset; 300 ms (10 frames) after register changes | Table 4 |
| RESET pin | **Active-low (RESET#): 0 = reset, 1 = normal**, no internal pull listed. (DS v1.01 from 2005 said active-high; v1.4 from 2006 corrects this, and the later revision wins.) | DS v1.4 pin table |
| PWDN pin | 0 = normal, 1 = power-down (internal pull-down) | Pin table |
| VREF1, VREF2 | 0.1 µF to ground each | Pin table |
| Basys 3 Pmod I/O | LVCMOS33 (3.3 V) | Basys-3-Master.xdc |
| Pmod pinout | pins 1–4 and 7–10 = I/O, 5/11 = GND, 6/12 = 3.3 V | Pmod spec (⚠ Digilent site blocked automated fetch; confirm) |

### Basys 3 Pmod pins and clock capability

Checked against the Digilent master XDC and the Xilinx `xc7a35tcpg236` package file. Only the **P-side of an SRCC/MRCC pair** can drive a global clock buffer directly.

| Pmod pin | JA | JB | JC |
|---|---|---|---|
| 1 | J1 | A14 | K17 (L12N) |
| 2 | L2 | **A16 (L12P MRCC)** | **M18 (L11P SRCC)** |
| 3 | J2 | B15 (L11N) | **N17 (L13P MRCC)** |
| 4 | G2 | B16 (L13N) | **P18 (L14P SRCC)** |
| 7 | H1 | A15 | **L17 (L12P MRCC)** |
| 8 | K2 | A17 (L12N) | M19 (L11N) |
| 9 | H2 | **C15 (L11P SRCC)** | P17 (L13N) |
| 10 | G3 | **C16 (L13P MRCC)** | R18 (L14N) |
| Bank | 35 | 16 | 14 |

**JA has no clock-capable pins, so PCLK must go to JB or JC.** (JXADC is meant for analog and isn't used here.)

## Signal budget

| Signal | Dir (from FPGA) | Notes |
|---|---|---|
| D[7:0] | in | 8 pins |
| PCLK | in | clock-capable pin required |
| HREF, VSYNC | in | |
| XCLK | out | 24 MHz from MMCM |
| SIOC | out (open-drain) | pull-up |
| SIOD | bidir (open-drain) | pull-up |
| RESET, PWDN | out | could be hard-wired instead, which frees 2 pins |

16 signals use exactly two Pmods (16 I/O). Hard-wiring RESET/PWDN brings it to 14 and leaves 2 spare.

## Electrical requirements

- R1: Powered only from the Pmod 3.3 V pins.
- R2: No FPGA pin drives the sensor above DOVDD + 0.5 V, including overshoot.
- R3: AVDD supply is filtered or comes from its own LDO. Ripple target < 10 mV p-p.
- R4: PCLK reaches a clock-capable P pin. XCLK and PCLK each have a series damping resistor at the driver.
- R5: Data bus grouped, with lengths matched within 10 mm.
- R6: SCCB pull-ups to DOVDD (exactly one set on the bus).
- R7: Test points: 3V3, AVDD, DVDD, DOVDD, GND ×2, XCLK, PCLK, SIOC, SIOD, VSYNC.
- R8: Every connector pin labelled on silk. Pmod pin 1 marked, with the orientation shown relative to the Basys 3.
- R9: JLCPCB 2-layer house rules (see `pcb/CLAUDE.md`).

## ✅ Decisions made (2026-12-05)

- D1: **Breakout module** (18-pin, 2×9 header) for rev A. A bare-sensor board comes later.
- D2: **One rigid board** spanning JB + JC is the plan. The cable version is the fallback. ⏳ The JB–JC spacing still has to be measured.
- D3: **JB + JC**. RESET and PWDN are **FPGA-controlled**, so all 16 Pmod I/O are used.

- D4: **Level shifting = option C**. FPGA→camera lines (XCLK, RESET, PWDN) go through 74LVC buffers powered at 2.8 V. Camera→FPGA lines are direct. SCCB pull-ups go to 2.8 V.
- D5: **Ferrite bead kept** on the 3.3 V input. JB and JC 3.3 V pins are **joined** (continuity check pending).
- D6: Module = **standard 18-pin OV7670 breakout**. Assumed: DOVDD = 2.8 V, SIOC/SIOD pull-ups unknown. ⏳ Confirm on the real module.
- ✅ Block 1 (power) approved.
- D7: XCLK and PCLK series resistors **R11/R12 = 68 Ω** (Yageo C137848, Extended), to be tuned after scoping. ✅ Block 2 (clocks) approved.
- D8: **0 Ω placeholders on all 10 data/sync lines** (C17168) as a bench knob against SSN/crosstalk into PCLK. Lengths matched within 10 mm. Pin map: D0–D7 on JB1–4/JB7–10, JC1 RESET#, JC2 HREF, JC3 SIOD, JC4 XCLK, JC7 PCLK, JC8 PWDN, JC9 VSYNC, JC10 SIOC. ✅ Block 3 approved.
- D9: **SCCB pull-ups 2.2 kΩ to 2V8** (C25879). Silk note "DNP if module has pull-ups". ✅ Block 4 approved.

- D10: **Block 5 (option B, decided by you):** camera held off during FPGA configuration. R30 = 2.2 kΩ pull-down on P_RESET_N (worst case 3.3 V × 2.2/12.2 ≈ 0.60 V < 0.8 V), R31 = 10 kΩ pull-up on P_PWDN to 2V8. RESET#/PWDN reach the sensor only through U2 at 2.8 V. ✅
- D11: **JB data bits re-ordered for planar routing** (allowed by D8): JB1 D7, JB2 D5, JB3 D3, JB4 D1, JB7 D6, JB8 D4, JB9 D2, JB10 D0. See `cam-adapter.xdc`.
- D12: **U2 gate swap** (functionally identical): channel A (pins 1→6) = PWDN, channel B (pins 3→4) = RESET#, so the outputs don't cross on the way to J3 pins 17/18.
- D13 (Block 6, my defaults, not yet reviewed by you): test points TP1 3V3, TP2 2V8, TP3/TP4 GND (one next to each clock TP), TP5 XCLK, TP6 PCLK, TP7 SIOC, TP8 SIOD, TP9 VSYNC. Red power LED on 2V8. 3 fiducials, 2 × M3 holes (GND, plated), every connector pin labelled on silk.
- ⏳ JB–JC spacing is a **30.0 mm placeholder** (marked on the silkscreen).

- D14 (rev A.1, **bug fix**): Pmod mirror corrected per Pmod spec Fig. 2. Header pad 11 = Pmod pin 1 (upper row, left end), pad 1 = Pmod 6 (VCC). Rev A had 3.3 V on JB1/JC1.
- D15 (rev A.1, **rejected by you → replaced by D19**): JC remap for crossing-free routing: XCLK JC1, HREF JC2, SIOD JC3, RESET# JC4, PCLK JC7, VSYNC JC8, SIOC JC9, PWDN JC10. Cost: XCLK and PCLK are neighbours in the connector.
- D16: JB–JC spacing placeholder changed to 22.86 mm (Pmod spec 0.9″ side-by-side pitch). ⏳ still to be measured.
- D17: TP5 moved to P_XCLK (FPGA side, inline). The sensor-side XCLK is probed at J3 pin 8.
- D18: routing procedure from pcb/CLAUDE.md applied: power and clocks hand-routed and locked, Freerouting for signals only.

- D19 (rev A.2): XCLK must not neighbour PCLK. **JC map:** VSYNC JC1, HREF JC2, SIOD JC3, **XCLK JC4**, **PCLK JC7** (clock-capable, unchanged), **RESET# JC8** (static, between the clocks), SIOC JC9, PWDN JC10.
- D20 (rev A.2): custom footprint `cam-adapter:Pmod_2x06_P2.54mm_Horizontal_Peripheral`, pad n = Pmod pin n, pin 1 square.
- D21 (rev A.2): no power or signal on the bottom layer under PCLK (met). One +2V8 crossing remains under the FPGA-side XCLK, which U3 re-squares.
- D22: RESET#/PWDN routing OK as is.
- D23: ⏳ shrink to ~48 × 44 mm after the JB–JC spacing is confirmed.
- D24: ⏳ the camera must face away from the Basys 3 and the module must be supported (bracket/standoff). Waiting on the module's pin direction and pin-1 row (review §5).
- D25: XCLK gets a stitched GND guard strip between it and the +2V8 trunk (XCLK x = 54, U2 group moved right). Guard went from 50 % to 75 %.
- D26: R12 at 2.24 mm from its driver is accepted (0.24 mm over target; irrelevant at 24 MHz).
- D27: **rev A.2 frozen** until the JB–JC spacing and the module details are measured. Then do D23/D24 as rev A.3.

## 🟡 Decisions you should make yourself (original list)

1. **Sensor form: breakout module vs bare sensor.**
   - *Module* (the common 18-pin, 2×9 header OV7670 board with its own regulators and lens): simple, cheap, and almost impossible to get wrong. Most of the analog-supply design is already done on the module.
   - *Bare sensor / FPC camera module*: you design the AVDD/DVDD/DOVDD supplies, decoupling and lens mount yourself, so you learn more, and there's more risk. It also needs sourcing outside JLC's catalogue.
2. **Physical fit: one board spanning two Pmods, or two connectors plus a cable/ribbon.** This depends on where JB/JC sit on your Basys 3 and how far apart they are (I couldn't verify this, so please measure). A rigid board spanning both needs ±0.2 mm accuracy.
3. **Which Pmods: JB + JC (default) or JA + one of them.** JA works only for non-clock signals.
4. **I/O voltage strategy (if you go bare sensor, or the module runs DOVDD at 2.8 V):** level-shifter IC vs series resistors vs DOVDD = 3.0 V. Each one trades parts, margin and edge speed differently.
5. **RESET/PWDN: FPGA-controlled or hard-wired** (pull resistors, optionally with a jumper).
6. **Camera orientation:** which way the lens faces relative to the board. Check the mount against `cad/`.
