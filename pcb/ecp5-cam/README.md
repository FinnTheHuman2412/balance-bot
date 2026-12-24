# ECP5 Readout Lab: ecp5-cam rev A

An 80 × 60 mm, 6-layer FPGA board for balance-bot's camera. A Lattice ECP5 reads an OV7670 camera into SDRAM and streams frames to a PC over USB 2.0. It talks to the robot over a link header.

![ecp5-cam rev A, top (KiCad 3D render)](docs/ecp5-cam_revA_top.jpg)

<details><summary>Bottom side</summary>

![ecp5-cam rev A, bottom (KiCad 3D render)](docs/ecp5-cam_revA_bottom.jpg)

</details>

## Block diagram

```mermaid
flowchart LR
    USB["USB-C J1<br/>5 V + USB 2.0"] --> ESD["USBLC6 U9<br/>ESD"] --> FT["FT2232H U7<br/>sync FIFO<br/>(EEPROM U8)"]
    USB --> PWR["Bucks U1/U2/U3<br/>3V3 · 1V1 · 2V5<br/>LDO U4 2V8 (camera)"]
    FT <-->|"FIFO D0-7 + ctl<br/>60 MHz CLKOUT"| FPGA["ECP5 LFE5U-25F U5<br/>caBGA-256"]
    CAM["OV7670 module J3<br/>D0-7 · PCLK · SCCB"] -->|"8-bit parallel"| FPGA
    FPGA -->|"XCLK"| CAM
    FPGA <-->|"16-bit SDR"| SDRAM["W9825G6KH U10<br/>32 MB SDRAM"]
    FLASH["W25Q128 U6<br/>bitstream"] --> FPGA
    OSC["25 MHz X1"] --> FPGA
    JTAG["JTAG J2<br/>(external cable)"] --> FPGA
    FPGA <--> PMODA["Pmod A J4"]
    FPGA --> TRIG["J5 TRIG/GPIO<br/>(pin 10 only)"]
    FPGA <--> LINK["Robot link J6"]
    FPGA --> UI["LEDs · buttons"]
```

The FPGA pin map is `ecp5-cam.lpf`, generated from the schematic by `scripts/gen_lpf.py`.

## Board facts

- **Stackup:** 6 layers, JLC06161H-3313E. L1 signal / L2 GND / L3 signal / L4 power / L5 GND / L6 signal; every signal layer sits 0.1 mm from a GND plane.
- **Finish:** ENIG (the BGA has a 0.8 mm pitch). USB D+/D− are 90 Ω differential on L1 (impedance-controlled order).
- **Design record:** every decision, with the alternatives considered and the exceptions and their costs, is in `requirements.md`. The current state and the open items are in `STATUS.md`.
- **Scripts:** each layout pass is a script in `scripts/`, so the copper can be regenerated and reviewed; `scripts/fab_export6.sh` rebuilds the fab files.

## How to order (JLCPCB)

All files are in `fab/ecp5-cam_revA/`. `ORDER_NOTES.md` there has the full settings and checklists.

1. **PCB:** upload `ecp5-cam_revA_gerbers.zip`. Choose 6 layers, stackup **JLC06161H-3313E**, 1.6 mm, ENIG and impedance control. Check every layer in JLC's Gerber viewer.
2. **Assembly:** upload `ecp5-cam_revA_BOM_JLC.csv` and `ecp5-cam_revA_CPL_JLC.csv`. Choose assembly on **both sides**: the bottom carries only R33 and R43. Include **through-hole parts**: JLC fits J2–J6.
3. **Placement preview:** go through the rotation and pin-1 checklists in `ORDER_NOTES.md` (U5, U7, U10, the SOT parts, J1, LEDs and diodes, connectors).
4. **Stock:** recheck live stock, especially U5 (LFE5U-25F, C1521614). There are 19 Extended parts, each with JLC's setup fee.

## Known limitations (rev A)

- **JTAG through J2 only.** USB JTAG through the FT2232H's channel A isn't routed. On this layout the LINK lanes under U7 wall off the path. You need an external JTAG cable on J2 (pin order: 1 3V3, 2 GND, 3 TCK, 4 TDI, 5 TDO, 6 TMS).
  - The TCK gate U13 is held closed by JP1's default copper bridge (pins 1–2). Leave it closed in rev A.
  - R33 pulls TCK low when no cable is connected.
  - USB JTAG is a rev B item; `STATUS.md` says how to restore it.
- **J5 is TRIG only.** Only pin 10 (TRIG) is connected, through a long recorded-exception route. Pins 1–9 are NC (silk "1-9: NC"): the other Pmod B lines had no route at any length.
- **Two-sided assembly** for two 0402 resistors on the bottom. R43 is the FT2232H's analog REF bias and has to stay close to U7 pin 6.
- **+2V5A at the BGA:** the in-field feed to balls G11 and L7 is 0.1 mm wide. Its decoupling (C59/C60) sits on the top side, about 8 mm away, because bottom caps don't fit.
- **No 3D model** in KiCad's library for X1, SW1/SW2 and J1, so they're missing from the renders above.
