# PCB design guide (pcb/)

This folder holds the KiCad projects for balance-bot. Follow this guide for every board, and use it to teach. The user is learning PCB design, so the job is to help them understand the board as well as to finish it.

## Teaching rules (mandatory)

1. **Explain the WHY behind every design choice.** Whenever you pick a trace width, place a part, add a via, choose a footprint or change a rule, give the physical or manufacturing reason in one or two sentences. Say "the 100 nF cap sits within 2 mm of VDD because the inductance of a longer trace would starve the pin during fast switching edges," not just "placed decoupling cap."
2. **Quiz one decision per board.** Once per board, at the end of the pre-export review, ask the user one question about a real decision on *that* board, e.g. "Why is the motor driver's GND pad connected solidly instead of with thermal reliefs?" Then:
   - wait for their answer before you export,
   - tell them what was right, fill in what was missing, and keep it short,
   - log it in `pcb/QUIZ_LOG.md` (date, board, question, a one-line summary of their answer, the key point).
   Pick a decision they haven't been quizzed on yet (check the log), and favour ones with a trade-off over pure rule lookups.
3. If the user asks for something that breaks this guide, do it only after explaining what it costs, and record the exception in the board's notes.
4. If a rule here is wrong for a particular case, say so and explain why. Don't follow it blindly, and don't skip it quietly either.

## JLCPCB 2-layer capabilities

Standard 2-layer FR-4, 1.6 mm thick, 1 oz (35 µm) copper, HASL or ENIG. **Verified against jlcpcb.com/capabilities/pcb-capabilities on 2026-12-05.** Check it again before the first export of each board, because the limits change.

| Feature                          | JLC minimum (2-layer, 1 oz) | **House rule (use this)** | Why the margin |
|----------------------------------|-----------------------------|---------------------------|----------------|
| Trace width                      | 0.10 mm (4 mil), ±20% tolerance | **0.2 mm** signal     | Better yield, survives rework, lower resistance; ±20% etch tolerance hurts thin traces most |
| Trace-to-trace / copper spacing  | 0.10 mm (4 mil)             | **0.2 mm**                | Etch tolerance, and fewer solder bridges when hand soldering |
| Via drill / pad diameter         | 0.15 / 0.25 mm; pad ≥ drill + 0.1 (0.15 preferred) | **0.3 / 0.6 mm** | Drills of 0.1–0.15 mm cost extra at any pad size, and 0.2–0.25 mm drills cost extra with pads under 0.45 mm. 0.3/0.6 is standard price with plenty of margin |
| PTH pad annular ring             | 0.18 mm absolute, 0.25 mm recommended | **≥ 0.25 mm**   | Drill wander can break out a thin ring, so the joint loses its copper barrel connection |
| PTH drill range                  | 0.15–6.3 mm (larger is routed) | Component lead + 0.2–0.3 mm | Leads need room for solder to wick |
| NPTH drill                       | 0.5 mm min; NPTH pad ring ≥ 0.45 mm | —                 | |
| Hole-to-hole (edge to edge)      | 0.2 mm via-to-via, 0.45 mm pad-to-pad | **≥ 0.5 mm**    | Drill bit breakage and webbing that cracks between holes |
| Copper to board edge             | 0.2 mm routed, 0.4 mm V-cut | **0.5 mm**                | Routing/V-cut can expose copper and short it to the chassis |
| Silkscreen line width            | 0.15 mm                     | **0.15–0.2 mm**           | Thinner lines break up or vanish |
| Silkscreen text height           | 1.0 mm (40 mil), width:height 1:6 | **≥ 1.0 mm** (1.2 preferred), ratio ≥ 1:6 | Readable after printing, without a magnifier |
| Silkscreen to pad clearance      | 0.15 mm                     | **0.15 mm**               | JLC clips silk that lands on pads, which can delete labels |
| Solder mask bridge               | 0.10 mm (green/red/yellow/blue/purple), 0.13 mm (black/white) | Keep pad gaps ≥ the bridge for your mask colour | If pads are closer than this, JLC removes the mask dam between them and solder can bridge |
| Solder mask expansion            | 1:1 (opening = pad size)    | **0 mm** expansion        | JLC's LDI imaging is aligned well enough that openings match pads; extra expansion only shrinks the dams |

Put the house rules into the board with `set_design_rules` (KiCad MCP) or Board Setup → Design Rules, so DRC enforces them. Use net classes: `Default` (0.2 mm), `Power` (sized from the table below), `Motor` (pour or ≥ 2 mm).

## JLCPCB 4-layer capabilities (BGA boards)

Use this section instead of the 2-layer table for any 4-layer board. Everything not listed here (silkscreen, mask, edge clearance, hole-to-hole, annular ring on component pads) follows the 2-layer table. **Verified against jlcpcb.com/capabilities/pcb-capabilities and the JLC BGA design guideline (updated 2026-09-09) on 2026-12-06.** Check again before the first export.

| Feature | JLC minimum (multilayer, 1 oz outer) | **House rule** | Why |
|---|---|---|---|
| Trace / space, general | 0.09 / 0.09 mm (3.5 mil) | **0.2 / 0.2 mm** | Same margin argument as 2-layer. Fine lines are only used where there's no alternative |
| Trace / space, **inside a BGA field only** | 0.09 mm; "3 mil acceptable in BGA fan-outs" | **0.10 / 0.10 mm**, only in a rule area drawn round the BGA | Between two balls at 0.8 mm pitch there's only 0.40 mm of gap. One 0.10 mm trace with 0.15 mm on each side fits, which is the reason to go below 0.2 mm, and only there |
| Via, general | 0.15 drill / 0.25 pad; 0.2 drill preferred | **0.3 / 0.6 mm** | Standard price, robust |
| Via, BGA fan-out | as above | **0.2 / 0.45 mm** | Fits the centre of four 0.8 mm-pitch balls with 0.14 mm copper clearance to 0.40 mm pads. 0.45 mm keeps a 0.2 mm drill at standard price (see the 2-layer via row) |
| BGA pad | ≥ 0.25 mm (0.20–0.25 needs ENIG). BGA pad to trace ≥ 0.10 (0.09 min) | Footprint per the package drawing (≈ 0.40 mm NSMD at 0.8 mm pitch) | The package drawing sets the pad, not the fab. The fab only sets the floor |
| Via-in-pad (resin filled, capped) | Offered, 0.15–0.55 mm vias. Free only on 6–20 layers | **Not used.** Choose BGA pitches that fan out with dog-bones (≥ 0.8 mm) | An open via in a BGA pad wicks solder away from the ball and leaves a void or open joint. Filled via-in-pad fixes that, but costs extra on 4-layer |
| Surface finish | HASL or ENIG | **ENIG** on any board with a BGA or a ≤ 0.5 mm pitch part | HASL pads are domed and uneven. A BGA needs every pad coplanar or some balls won't wet |
| Controlled impedance | 4+ layers, ±10 % | Not required yet. Declare it only for USB HS / SERDES / DDR | Edges on this project's buses are slow enough that length and return path matter more than Z0 |

**Stackup:** L1 signal (+ GND pour), **L2 solid GND**, L3 power planes (split by rail), L4 signal (+ GND pour). Always use JLC's standard stackup (⏳ read its exact prepreg/core thicknesses from the order page before computing any impedance).
*Why:* every L1 signal then has an unbroken return plane one thin prepreg away. That's the main reason to pay for 4 layers. L3 is split between rails, so **don't route fast L4 signals across an L3 split**. The return current of an L4 signal flows in L3, and a split is a gap in that return path.

**The 2-layer rule "bottom layer = solid GND" becomes "L2 = solid GND".** No traces on L2, ever. L4 may carry routing, but on a 4-layer board each signal's reference is the plane next to it, so keep fast nets (clocks, SDRAM, USB) on L1 over L2.

**SDRAM pin swaps (FPGA ↔ SDR/DDR memory):**
- **SDRAM-side address/command pins never swap.** A0–A12, BA, RAS/CAS/WE, CS, CKE, DQM and CLK stay on their own SDRAM pins.
  *Why:* the memory decodes those bits itself. The mode-register write puts burst length and CAS latency on specific address pins, and the bank and row decoders use the address bits by position, so a swapped address/command line silently breaks the memory.
- **DQ bits may swap within their byte lane only.** *Why:* a data bit is stored and read back on the same pin, so its position doesn't matter. Its byte-lane DQM still has to mask it, which is why a bit can't leave its lane.
- **FPGA-side balls may be reassigned within the same bank and I/O standard.** This is an FPGA-side + LPF change only, and the SDRAM side is unchanged. *Why:* any user I/O in the bank drives the same LVCMOS33 signal. Re-check the bus's length/skew budget against SDRAM_CLK afterwards, and keep clock-capable or dedicated balls (PCLK, DQS, config pins) where they are.

**Net classes on 4-layer boards:** `Default` 0.2 mm, `BGA` 0.10 mm (rule area only), `Power` sized as below. Internal layers carry less current than outer layers for the same width (IPC-2221 internal ≈ 2× the width for the same rise), so power on L3 goes in **planes or pours, never thin traces**.

**Decoupling under a BGA:** caps on the same side as the BGA, at its perimeter, are acceptable only if each cap has its own via pair at its pads straight down to L2/L3, and the board-level loop is checked (see the board's requirements for the numbers). Back-side caps directly under the balls are electrically better, but they make the board double-sided assembly. That's a cost trade, not a rule, so decide it per board.

## JLCPCB 6-layer boards (when 4 layers can't escape the BGA)

Use this section instead of the 4-layer stackup on any 6-layer board. The 4-layer table still applies for trace/space, vias, BGA pads and finish. **JLC06161H-3313E confirmed in JLC's quote tool on 2026-12-22** (ecp5-cam: 6 layers, 80 × 60 mm, 5 pcs, ENIG, ±10 % impedance, $49.10 bare). Check the stackup list and the capabilities page again before each order.

**Stackup: JLC06161H-3313E**
- 1.6 mm nominal; JLC states 1.6504 mm finished.
- Copper: outer 1 oz (0.035 mm), inner 0.5 oz (0.0152 mm).
- Dielectric constants (JLC): 3313 4.1, 7628 4.4, core 4.6, solder mask 3.8.

| Layer | Role | Dielectric below |
|---|---|---|
| L1 F.Cu | signal + GND pour | 3313 prepreg 0.0994 mm |
| L2 In1 | **solid GND, no traces** | core 0.1 mm |
| L3 In2 | signal | 7628 0.2104 + core 0.7 (no copper) + 7628 0.2104 = 1.12 mm |
| L4 In3 | **power planes** (+3V3 with rail islands), no thin traces | core 0.1 mm |
| L5 In4 | **solid GND, no traces** | 3313 prepreg 0.0994 mm |
| L6 B.Cu | signal + GND pour | — |

*Why this one and not JLC's default 6-layer stackups (-3313, -7628):* in those, L3 sits 2–5× closer to L4 than to L2, so an L3 signal returns in the power plane. In 3313E, L3 is 0.1 mm from L2 GND and 1.12 mm from L4, so it references GND. L4/L5 form a 0.1 mm power/GND pair, which gives free plane capacitance under the BGA. Each outer layer has its own GND plane 0.1 mm away.

**Rules:**
- **Every signal layer references a GND plane:** L1 and L3 → L2, L6 → L5. Fast nets (clocks, SDRAM, FIFO, USB) go on L1 or L3; L6 is fine for anything, but prefer it for slow and bench signals.
- **A signal via between L1/L3 and L6 gets a GND via within ~1 mm.** *Why:* the return current has to hop from L2 to L5 where the signal changes layer. A through via that also cuts L4 has no other close path, and without one the return detours, which is the same loop-antenna problem as a split.
- **No traces on L2 or L5, ever. L4 carries planes and islands only** (inner layers carry about half the current of an outer trace of the same width; see "Trace width vs current").
- **Line impedance is lower than on 4 layers.** The dielectric to the reference plane is about 0.1 mm instead of 0.21 mm, so a 0.2 mm L1 track is ≈ 45 Ω, not ≈ 70 Ω. Re-derive every series termination when moving a design from 4 to 6 layers (see below).
- **Via-in-pad** is free on 6+ layers, but stays **not used** without a reason, for the same solder-wicking reason as on 4 layers. Free filling is a fallback, not a default.

**Impedance on JLC06161H-3313E** (2-D field solve, `pcb/ecp5-cam/scripts/zsolve.py`, conformal mask, open boundaries; it matches IndieRF's published JLC-3313 L1 numbers to within 0.6 Ω. Confirm with JLC's own calculator when ordering impedance control):

| | L1 / L6 (microstrip, h 0.0994) | L3 (stripline: 0.1 to L2, 1.12 to L4) |
|---|---|---|
| 50 Ω single-ended | 0.162 mm | 0.117 mm |
| 90 Ω differential, 0.20 gap | 0.162 mm | 0.117 mm |
| 90 Ω differential at a fixed 0.50 mm pitch (USB-C / 0.5 mm QFP pins) | 0.18 mm (0.32 gap) | — |
| 0.20 mm house track | ≈ 45 Ω | ≈ 39 Ω |
| 0.10 mm BGA-field track | ≈ 62 Ω | ≈ 54 Ω |

**Net classes on 6-layer boards:** `Default` 0.2 mm, `BGA` 0.10 mm (rule area only), `Power` (table below, planes on L4), `Clock` 0.2 mm / 0.3 mm spacing, `USB` 0.20 mm single (45 Ω, uncoupled runs) and 0.18 mm / 0.32 mm gap where the pair is coupled at a 0.5 mm pitch (90 Ω differential). The 0.18 mm is under the 0.2 mm house width for impedance only; record it as an exception on the board.

**Series termination (source):**
- Pick the smallest standard value with **R_s ≥ Z0 − R_driver,min**, so the line is never under-damped at the driver's strongest corner. Over-damping only slows the edge, which the clocks here can afford.
- Bound the driver from its datasheet: R_out ≤ ΔV / I at the specified VOL/VOH point (e.g. 0.4 V / 8 mA = 50 Ω max). The strong corner is roughly half that. Use the IBIS model when you need more than a bound.
- A line shorter than about rise time / 6 at ~6 ps/mm is lumped: there, the resistor sets only the edge's RC with the input capacitance, not reflections.

## Trace width vs current

Based on IPC-2221 for **external layers, 1 oz copper, 10 °C rise**. On 4-layer boards, inner layers need about twice this width for the same current (no air cooling), so use planes there (see "JLCPCB 4-layer capabilities").

| Current | Calculated | **Use at least** |
|---------|-----------:|-----------------:|
| ≤ 0.3 A (signals) | < 0.1 mm | 0.2 mm |
| 0.5 A | 0.12 mm | 0.25 mm |
| 1 A   | 0.30 mm | 0.4 mm |
| 2 A   | 0.78 mm | 1.0 mm |
| 3 A   | 1.37 mm | 1.5 mm |
| 5 A   | 2.76 mm | 3.0 mm or a copper pour |
| > 5 A | — | Pour on both layers stitched with vias, or 2 oz copper |

**Why:** a trace is a resistor. I²R heating raises its temperature, and its voltage drop eats into headroom. **Size motor and battery nets for stall current, not running current**, because a stalled or reversing motor draws several times its running current, and a balancing robot reverses constantly. For a non-standard case, use KiCad's PCB Calculator (Track Width tab) and show the user the numbers. A via carries roughly 1 A (0.3 mm drill), so put several in parallel on power nets.

## Grounding and the bottom-layer plane

- **The bottom layer is a solid, unbroken GND plane.** Route signals on top. Only short jumps (a few mm) may cross onto the bottom, and never two side by side, because that makes a slot.
  *Why:* return current flows in the plane directly under its signal trace, the lowest-inductance path. A cut in the plane forces the return current to detour, which makes a loop antenna (EMI) and lets noise couple into neighbouring signals.
- Pour GND on the top layer too, and stitch the two layers with vias about every 5–10 mm and next to every GND pad. *Why:* this gives a low-impedance ground everywhere and keeps the top pour from leaving floating islands that act as antennas.
- Delete pour islands that aren't connected (KiCad: zone setting "remove islands").
- Refill the zones (`refill_zones`) before DRC and before export. A stale fill hides shorts and opens.

## Decoupling and power loops

- **Every IC power pin gets its own 100 nF ceramic (0402/0603, X7R), as close to the pin as physically possible (≤ 2 mm),** with its GND side going straight to a via into the plane.
  *Why:* when an IC switches, it pulls current spikes in nanoseconds. The trace inductance between the cap and the pin (≈ 1 nH/mm) turns those spikes into voltage dips, so the cap only helps if it's close.
- Order: power comes from the source into the cap pad, then to the IC pin. The path shouldn't reach the pin before the cap.
- Add bulk capacitance (10 µF+) per power rail at each regulator and IC cluster. The FPGA and Pi interface follow their datasheet decoupling tables.
- **Keep high-current loops small:** regulator input cap → switch → inductor → output cap → GND back. Motor driver: bulk electrolytic plus a ceramic right at VM/GND pins.
  *Why:* loop area sets radiated EMI and inductive voltage spikes (V = L·di/dt). A buck converter's hot loop is the noisiest structure on the board.

## Keep analog, digital and motor currents apart

The balance bot has three classes of current. Lay out by **zone**, so that each class's return current stays in its own region of one shared plane.

| Zone | Contents | Placement |
|------|----------|-----------|
| Motor / power | Battery input, reverse-polarity protection, fuse, motor drivers, bulk caps, motor connectors | One edge/corner, close to the battery connector |
| Digital | FPGA, regulators for logic, Pi header, debug | Centre |
| Sensitive / analog | IMU, battery-voltage divider/ADC, encoders' inputs | Far from motor zone, away from switching regulators |

- Motor current goes from the battery to the driver to the motor and back. Its path must not run under the IMU or the logic.
  *Why:* motor current is amps of PWM-chopped current. Sharing return copper with the IMU puts that noise straight into the tilt measurement, which is the signal the control loop depends on.
- **Don't split the ground plane into separate islands.** Use placement to separate currents. *Why:* splits break the return paths of every signal that crosses them, which usually causes more trouble than it fixes. A split is a deliberate decision to explain, never a default.
- Keep PWM and motor-phase traces short and away from I²C/SPI lines to the IMU. Cross them at right angles where they have to cross.
- Place the IMU near the robot's axis of rotation and away from vibrating mounts if the mechanics allow. Check against `cad/`.

## Thermal reliefs

- **Use thermal reliefs** (2–4 spokes, spoke width ≥ 0.3 mm) where pads connect to pours, by default.
  *Why:* a solid connection to a large copper area sinks heat, so hand soldering and reflow produce cold joints and tombstoned 0402s.
- **Use solid connections** for exposed thermal pads (motor driver, regulator EP) and for high-current pads where the spokes' combined cross-section would be too small for the current. Put a via array (0.3 mm drill, about 1.0–1.2 mm pitch) in exposed pads, connected to the bottom plane.
  *Why:* there the copper is the heatsink or the current path, and that matters more than soldering ease.
- Check that total spoke width ≥ the trace width the current needs.

## Test points

- Add a test point on **every power rail** (VBAT, 5 V, 3V3, 1V2/FPGA core…), **several GND points** (at least one near each zone), and key signals: IMU I²C/SPI, PWM outputs, encoder inputs, UART to the Pi, FPGA config/JTAG if it isn't on a header.
- 1.0–1.5 mm round SMD pad or a through-hole loop. Put them on the top side, spaced so that probes fit, and label each one on silk (`TP_3V3`, `SCL`…).
  *Why:* bring-up of a balance bot means measuring rails and scoping PWM/I²C while it runs. With no access point you end up probing 0.5 mm pins on a moving robot.

## Fiducials

- If the board is assembled by JLC (PCBA) or has fine-pitch parts: **3 global fiducials** in an asymmetric L near the corners. Each one is a 1 mm copper dot with a 2 mm mask opening and no silk nearby.
  *Why:* the pick-and-place camera uses them to correct board position and rotation. The asymmetry tells it which way round the board is. For a hand-assembled board they're optional, but they cost nothing.

## Mounting holes

- M3 → 3.2 mm hole. Use a plated hole with a 6 mm pad tied to GND (or NPTH if the chassis must stay isolated; decide and record it). Keep copper and parts clear of a 7 mm diameter circle, or larger for the screw head or standoff.
  *Why:* the screw head and washer need flat clearance, and a screw driven into nearby traces will short or crush them.
- **Hole positions must match the chassis in `cad/`.** Put the holes in first, before placing anything else, and lock them.
- Put connectors on board edges, oriented so that cables don't cross the IMU or get caught in the wheels.

## Silkscreen

- **Every connector gets a name and every pin a function label** (`VBAT+`, `GND`, `M1A`, `M1B`, `SDA`, `SCL`…). Mark pin 1 on every IC and connector, and show polarity on diodes, electrolytics, the battery input and LEDs.
  *Why:* you'll wire this at a bench, and later in a hurry. A reversed battery or motor connector can destroy the board, and a label prevents that.
- Put the board name, revision, date and `balance-bot` on silk.
- Keep reference designators readable (≥ 1.0 mm). Silk must not lie on pads or vias.

## Balance-bot specifics to keep in mind

- Battery input: fuse + reverse-polarity protection (P-FET or ideal diode), plus TVS. Motor back-EMF and regenerative braking can pump VBAT above its nominal value, so rate caps and TVS for that.
- Size the motor driver traces for stall current (see table).
- Keep the IMU interface (I²C/SPI) short, with pull-ups near the master, and add series resistors (22–33 Ω) on SPI clock if the run is long.
- Level-shift any signal between 5 V, 3V3 and FPGA I/O banks. Check every bank voltage against the datasheet.

## Camera boards (OV7670 and similar parallel-bus sensors)

**Sensor supplies.** The OV7670 has three rails: AVDD 2.45–3.0 V (analog, the pixel array), DVDD 1.8 V ±10% (core), DOVDD 1.7–3.0 V (I/O).
- Give AVDD its own low-noise LDO, or a ferrite bead + RC filter from a clean rail. Add 0.1 µF + 1 µF at the pin, with its own short return to AGND.
  *Why:* every millivolt of AVDD ripple shows up as image noise or banding. The pixel array is an analog circuit.
- DVDD and DOVDD each get 0.1 µF at the pin. VREF1/VREF2 get 0.1 µF to ground (datasheet requirement).
- One solid ground plane. AGND and DOGND both go straight to it by via, and analog parts are kept on the side of the sensor away from the digital bus. *Why:* see "keep currents apart". Splitting the plane under a camera usually makes noise worse.
- **I/O voltage is the trap.** Absolute max on any OV7670 pin is DOVDD + 0.5 V. With DOVDD = 2.8 V, driving it from 3.3 V LVCMOS leaves zero margin, and any overshoot breaks the limit. Level-shift, run DOVDD at 3.0 V, or add series resistors, and say which you chose and why. Pull SCCB lines up to DOVDD, not 3.3 V.

**Clock routing (XCLK in, PCLK out).**
- XCLK (10–48 MHz, 45–55 % duty) and PCLK (up to ~24 MHz at VGA 30 fps) are the fastest edges on the board. Keep them short and direct on top, over the unbroken plane, with ≥ 3× trace width spacing (or a GND guard) to other signals.
  *Why:* a clock edge couples into neighbours (crosstalk) and radiates. A glitch on PCLK corrupts every byte after it.
- Put a 22–33 Ω series resistor at the **driver** end of each clock (FPGA side for XCLK, sensor side for PCLK). *Why:* it damps ringing from the impedance mismatch, so you get one clean edge instead of a double-clock.
- On the FPGA, PCLK (and any other incoming clock) must land on a **dedicated clock-input pin, on the true/positive side if the pins come in pairs**. The vendor name differs: Xilinx 7-series calls them SRCC/MRCC (P-side), Lattice ECP5 PCLKT (true), and other families have their own names. Check the pinout file for the exact part.
  *Why:* only those pins have a short, characterised path into the global clock network. Any other pin reaches it through general routing, which adds delay and skew that vary with every place-and-route. The tools then either reject the design or meet timing only by luck.

**Parallel bus (D[7:0], HREF, VSYNC).**
- Route the bus as a group with roughly equal lengths (within ~10 mm is plenty at 24 MHz) and no vias where you can avoid them.
  *Why:* the budget is setup 15 ns / hold 8 ns around a ~42 ns PCLK period. Skew eats directly into that margin. At these speeds, length matching is about margin, not impedance control.
- Leave room to add series resistors (0 Ω placeholders) on the data lines if edges ring through the connector.

**SCCB (I²C-like, ≤ 400 kHz).** Write address 0x42 / read 0x43. Use pull-ups (2.2–4.7 kΩ) to DOVDD, on exactly one board in the chain, and note whether the camera module already has them.

## Routing procedure (every board, in this order)

1. **Claude routes power directly.** Use pours where possible, tracks ≥ 0.4 mm, short decoupling loops, and never neck a power track down. Lock the routes.
   *Why:* an autorouter treats power as just another net. It will thin it to squeeze through a gap and take long detours, and every 0.1 mm or extra mm adds resistance and loop inductance exactly where the decoupling has to work.
2. **Claude routes clocks directly.** Shortest path, top layer, GND guard, series resistor at the driver. Lock the routes.
   *Why:* clock quality is set by geometry (stubs, layer changes, crosstalk, broken return paths), and an autorouter optimises for completion, not for any of those.
3. **Freerouting routes the remaining signals only**, using the net-class rules (pass the `.kicad_pro` with `-de board.dsn+board.kicad_pro`, and use `-mt 1`).
   *Why:* slow signals are where an autorouter saves real time without costing signal integrity.
4. **Run DRC, then check that no power or clock track is narrower than its class.** DRC's global minimum (0.2 mm) won't catch a 0.4 mm power net routed at 0.2 mm.

## Pre-export review checklist

Work through every item before exporting Gerbers, and report the result for each to the user. Anything that fails gets fixed or explicitly waived, with the reason.

**Schematic**
- [ ] ERC clean (`run_erc`), or every remaining warning explained
- [ ] Every IC has decoupling caps per pin, plus bulk caps per rail
- [ ] Power-flag/net names consistent, and there are no unintended single-pin nets
- [ ] Every part has a footprint that matches its datasheet package (and an LCSC part number if JLC assembles it)

**Layout and rules**
- [ ] Schematic and board in sync (no unplaced or extra footprints)
- [ ] JLC house rules loaded, net classes set (Default / Power / Motor)
- [ ] Zones refilled, and DRC clean (`run_drc`) with 0 unrouted nets
- [ ] Courtyards don't overlap (`check_courtyard_overlaps`)
- [ ] Board outline is a single closed shape on Edge.Cuts
- [ ] Copper ≥ 0.5 mm from board edge

**Electrical**
- [ ] Bottom GND plane solid, with no traces making slots, and stitching vias placed
- [ ] Decoupling caps ≤ 2 mm from their pins, with a GND via at each cap
- [ ] Power and motor traces sized for stall current, with enough parallel vias
- [ ] No power or clock track narrower than its net class (scripted check, step 4 of the routing procedure)
- [ ] Motor zone separated from IMU/analog, and no motor return under the IMU
- [ ] Hot loops (buck, motor driver) are small
- [ ] Thermal reliefs on general pads, solid connections plus via arrays on thermal pads

**Mechanical and assembly**
- [ ] Mounting holes match `cad/` and have clearance
- [ ] Connectors at edges, with mates and cables clearing wheels, chassis and the IMU
- [ ] Test points on all rails, GND and key signals, labelled
- [ ] Fiducials present (if PCBA or fine pitch)
- [ ] Pin 1 and polarity markings correct on every polarized part
- [ ] 3D view checked (`get_board_2d_view` / 3D export) for collisions

**Silkscreen**
- [ ] Every connector named and every pin labelled
- [ ] Board name, revision and date present
- [ ] No silk on pads, and text ≥ 1.0 mm

**Outputs**
- [ ] Gerbers: F/B.Cu, F/B.Mask, F/B.Silkscreen, F/B.Paste (if PCBA), Edge.Cuts
- [ ] Drill files (Excellon), with PTH and NPTH included
- [ ] BOM + CPL/position file in JLC format (if PCBA)
- [ ] Outputs opened in a Gerber viewer and inspected, layer by layer
- [ ] Outputs zipped into `pcb/<board>/fab/<board>_rev<X>/`

**Teaching**
- [ ] Quiz question asked, the user's answer discussed, and an entry added to `pcb/QUIZ_LOG.md`

## Tooling notes

- KiCad MCP is available (`mcp__kicad__*`). Prefer it for DRC, ERC, rules, zone refill and exports, so that the checklist results are reproducible.
- pcbnew scripting uses the **system python**, not conda. Freerouting needs Java 25 via `JAVA_HOME`.
- Follow the routing procedure above. Explain to the user what the autorouter did and didn't consider.
