# cam-adapter rev A: layout review (2026-12-05)

**Status: routed, DRC clean, NOT ready to order.** Three items have to be verified on real hardware first (§1). The rest are design weak spots to fix or consciously accept (§3).

| View | File |
|---|---|
| 3D, perspective | ![](3d_iso.png) |
| Top copper | ![](top_copper.png) |
| Bottom copper (GND plane) | ![](bottom_copper.png) |
| Placement before routing | ![](placement_before_routing.png) |
| 3D top / bottom | `3d_top.png`, `3d_bottom.png` |
| Vector layer plots | `top.svg`, `bottom.svg`, `silk.svg` |

## Numbers

| Check | Result |
|---|---|
| ERC | 0 errors, 0 warnings |
| DRC (JLC house rules) | 0 errors, 0 unconnected, schematic parity OK. 2 warnings: J1/J2 "differs from library" (off-board header silk moved to Dwgs.User, intentional) |
| Board | 64 × 44 mm, 2 layers, 48 parts |
| XCLK | FPGA→U3 48.1 mm, U3→R11 1.4 mm, R11→J3 7.2 mm (incl. TP5 stub). Top only, 0 vias |
| PCLK | J3→R12 2.3 mm, R12→JC7 47.0 mm. Top only, 0 vias |
| Data bus D0–D7 | 28.6–34.6 mm → **skew 6.0 mm ✅** (target ±10 mm) |
| HREF / VSYNC | 37.4 / **48.8 mm → VSYNC is 20 mm over the shortest data line ❌** (see W6) |
| Bottom-layer tracks | 72.5 mm across 10 nets, 24 signal vias. Plane = one piece, 2435 mm² (86 % of the board), plus two 2.8 mm² slivers between J1 pins |
| GND stitching | 98 GND vias: 4 mm grid + guard rows along both clocks |
| Decoupling (cap→pin) | C10→U3 1.2 mm ✅, C20→U2 1.4 mm ✅, **C5/C6→U1 3.5 mm ❌** (rule ≤ 2 mm), C4→J3.1 2.8 mm |

## 1. Verify before ordering (could make the board useless)

1. **Where are JB and JC on the Basys 3?** I placed them side by side, 30.0 mm apart. I could not verify the Basys 3 layout (Digilent blocks automated access). If JB and JC sit on *different edges* of the board, a rigid adapter is impossible. Then the choices are the cable fallback, or JA (data) + JB (control/PCLK on JB2/JB9/JB10, which are clock-capable).
2. **Pmod row and pin-1 orientation.** The schematic assumes the KiCad header's odd pads = Pmod row 1 (pins 1–6), on the row *farther* from the board edge, with pin 1 at the right-hand end. If that's mirrored, 3.3 V lands on a data pin. Check against the Pmod spec and do a dry fit.
3. **The 200 Ω Pmod series resistors (unverified either way).** The design works with or without them:
   - RESET# held low during config: 3.3 V × 2.2 k / (2.2 k + 10 k + 0.2 k) ≈ 0.59 V < 0.8 V ✅. Driven high: 3.3 × 2.2 / 2.4 ≈ 3.0 V > 2.0 V ✅.
   - PWDN driven low against the 10 k pull-up: 2.8 V × 0.2 / 10.2 ≈ 0.06 V ✅.
   - SCCB low level: 1.1 mA × 200 Ω ≈ 0.22 V extra, well under the sensor's 0.84 V V_IL ✅.
   - XCLK / PCLK / data: 200 Ω × ~10 pF ≈ 2 ns of extra edge time, against a 41.7 ns period. Harmless, and the Schmitt-trigger input of U3 cleans up XCLK.
   - **Confirmed from the netlist:** RESET# (J3.17) and PWDN (J3.18) are driven only by U2 powered from +2V8. The only 3.3 V nets touching J3 are pin 1 (module supply, intended, because the module has its own regulators) and SIOC/SIOD, which are pulled to 2V8 and must never be driven '1' by the HDL.

## 2. What is good

- Both clocks are hand-routed on top with no vias, and each series resistor sits at its driver (R11 at U3's output, R12 at J3 pin 7).
- The data bus is a tidy parallel group with 6 mm skew and zero vias, thanks to the JB bit re-order (D11).
- Small-chip decoupling is ≤ 1.4 mm. The power entry (FB1, C1, C2) is grouped at JC's 3V3 pins.
- The bottom layer is one continuous plane carrying only 72 mm of short hops (it was 565 mm before the layer-cost tuning).
- Every Pmod pin is labelled on silk. Test points are labelled by function, and the two clock test points each have a GND test point next to them.

## 3. Weak spots, and what a human would do differently

**W1. Slow signals hop under XCLK on the bottom layer (the worst one).** About five bottom-layer hops (SIOC, SIOD, HREF, VSYNC, +2V8) run side by side right of J3 (bottom-copper image, around x 41–52 mm, y 13–18 mm, crossing under XCLK at x = 45.7 mm). Together they act like a slot in the plane right next to XCLK's vertical run, which breaks "never two side by side".
*Root cause:* the JC pin map. XCLK's pin (JC4) sits in the middle of J2, so its trace forms a wall between J3's control pins and their J2 destinations.
*Human fix:* re-plan the JC map for routing order, not just neighbours. Put PCLK on JC4 (P18 is SRCC P-side, still clock-capable) and XCLK on the far-right JC1, routed up the right edge. Then J3 pins 3–8 fan out to J2 in the same order with no crossings. The cost is giving up the "static neighbours around PCLK" rule from Block 3. **That's your call.**

**W2. P_RESET_N and P_PWDN take 86 mm and 69 mm loops around the board perimeter.** U2 sits by J3 pins 17/18 at the far left, while its inputs come from J2 at the far right. The loops chop the top GND pour into 13 pieces and form a large loop area.
*Human fix:* either accept long static lines but hand-route them along *one* edge, or move J3 so pins 17/18 face J2. Better still, with the W1 remap, run them over the top of J3 with nothing to cross.

**W3. No top guard between the two clocks.** The corridor between PCLK (x ≈ 36) and XCLK (x ≈ 46) lost its top pour (it became an island with no via, so it was removed). Each clock has a guard on its outer side only. PCLK's bottom-edge run also sits next to P_RESET_N with no pour between them.
*Human fix:* after W1/W2 there's room for a stitched GND strip between them. At minimum, add 3–4 vias in the corridor so the pour survives.

**W4. LDO decoupling is 3.5 mm from U1**, breaking the ≤ 2 mm rule. The XC6206 is a low-current LDO, so in practice it's fine, but it breaks our own rule. *Fix:* rotate U1 so VIN/VOUT face C5/C6 and butt the caps against the pins.

**W5. TP5 hangs a 4–5 mm stub off CAM_XCLK.** A stub on a clock is a small reflection point. *Fix:* drop TP5 and probe R11's pad, or put the test point on the P_XCLK side before the buffer.

**W6. VSYNC is 20 mm longer than D1/D3/D5/D7**, breaking R5. VSYNC changes about 30 times a second and is sampled with milliseconds of margin, so its length has no timing effect. *Recommendation:* waive it for VSYNC explicitly (R5 applies to D[7:0] + HREF), or fix it automatically with the W1 remap.

**W7. Everything was autorouted except the clocks.** Freerouting meanders: 1.06 m of top copper on a 64 × 44 mm board. A human would hand-route the control group and power too, and the board could probably shrink to about 50 × 35 mm.

**W8. J2 pin 10 (GND) is a solid connection** because only one thermal spoke fit. That makes it harder to hand-solder. *Fix:* nudge the route that blocks the second spoke.

**W9. Mechanical items are not checked against `cad/`.** H1/H2 are placed by eye. The OV7670 module stands vertically in J3 with nothing supporting it. The direction the lens faces (decision 6 in requirements.md) is still open.

## 4. Tooling notes (for the next board)

- KiCad MCP writes schematics in KiCad 10 format, but this machine runs KiCad 9.0.9, so `scripts/to_kicad9.sh` downgrades the file after each MCP edit.
- MCP `autoroute` routed nothing and **wiped the hand-routed clocks**. `scripts/pipeline.sh` drives Freerouting directly, with `cost.rules` (bottom layer cost 25/40) and keepouts for the board edge and fiducials (Freerouting doesn't get KiCad's edge clearance).
- `scripts/pipeline.sh <board>` regenerates placement → routing → pours → labels → stitching → DRC from a freshly synced board.
