# ecp5-cam rev A: JLCPCB order settings (not ordered)

Generated 2026-12-24 by `scripts/fab_export6.sh` (tag rev-A). Bottom silk: "ECP5 Readout Lab / rev A · 2026-12 / F. E. Gjøsteen · UiO". Gates at export: DRC 0 errors, schematic parity 0, 0 unconnected, ERC 2 (known, cosmetic), no via-in-pad.

## PCB
- Layers: **6**, stackup **JLC06161H-3313E** (1.6 mm; L3 references L2 GND). Inner layer files in order: L2 `.g1` GND, L3 `.g2` signal, L4 `.g3` power, L5 `.g4` GND.
- Size 80 x 60 mm, FR-4, outer 1 oz / inner 0.5 oz, **ENIG** (BGA 0.8 mm pitch).
- Impedance control: yes (+-10 %), USB D+/D- 90 ohm differential on L1 (see requirements.md).
- Min track 0.10 mm (BGA field only), min via 0.2 / 0.45 mm (BGA field), else 0.3 / 0.6 mm.
- Via-in-pad: none. Vias tented (default).
- Re-check JLC's capabilities page and the 3313E stackup in the quote tool before ordering.

## PCBA
- Upload: `ecp5-cam_revA_BOM_JLC.csv` (61 lines) and `ecp5-cam_revA_CPL_JLC.csv` (197 placements).
- **Assembly side: BOTH.** Bottom carries R33 (TCK 4.7k pull-down) and R43 (FT2232H REF 12k). Tried moving both to the top (2026-12-24): R43's nearest clear top spot is 5.9 mm from U7 pin 6 (bottom spot: 2.4 mm, own GND via); an analog bias reference stays short, so R43 stays on the bottom, and two-sided assembly is needed anyway. R33 would fit on top but gains nothing then, so it stays where it is routed.
- **Through-hole assembly: YES, JLC fits J2-J6** (J2 JTAG 1x6 pin header PZ254V-11-06P, J3 camera 2x9 right-angle socket PM254-2-09-W, J4 / J5 Pmod 2x6 right-angle sockets PM254-2-06-W, J6 robot link 2x5 pin header PZ254V-12-10P). Select "through-hole parts" in the PCBA options so they are not skipped.
- DNP (not in BOM/CPL): C140-C148 (optional under-BGA caps), test points, fiducials, mounting holes. JP1 is a solder jumper (no part): bridged 1-2 by its copper trace = TCK gate closed.
- Parts: 34 Basic, 8 Preferred (no fee), 19 unique Extended (setup fee each). Snapshot 2026-12-05: every line >= 2x the need for 5 boards; **U5 ECP5 (C1521614) had 153: confirm live.**

### Rotation checklist (JLC placement preview; KiCad CPL rotation in brackets)
JLC's library origins differ from KiCad's for some packages, so compare each body to the silkscreen and pad pattern in the preview, and correct the rotation there if it's off:
- [ ] U5 LFE5U-25F caBGA-256 (0): ball A1 at the silk dot / chamfer, top-left.
- [ ] U7 FT2232HL LQFP-64 (180): pin-1 dot at the silk marker.
- [ ] U10 W9825G6KH TSOP-II-54 (0): pin-1 notch / dot at the silk marker.
- [ ] SOT parts: U1 / U2 / U3 SOT-563 (0), U4 SOT-23 (0), Q1 SOT-23 (0), U8 / U9 SOT-23-6 (90 / 0), U11 SOT-353 (90), U12 SOT-363 (90), U13 SOT-23-5 (90). SOT-23-5/6 and SC-70 are the usual 180 deg offenders.
- [ ] J1 USB-C HRO TYPE-C-31-M-12 (0): shell legs in the slots, opening facing the board edge.
- [ ] Also: U6 SOIC-8 (90), X1 oscillator (0), Y1 crystal (90).

### Pin-1 / polarity marks to verify in the preview
- [ ] U5 A1, U7 pin 1, U10 pin 1, U6 pin 1, U1-U4, U8, U9, U11-U13 pin 1 (dot on the part matches the silk dot).
- [ ] X1 pin 1 (oscillator: pin 1 = enable; wrong way round = no clock).
- [ ] LEDs D4, D5, D7-D10 and TVS D3 / D6, diodes D1 / D2: cathode bar on the silk cathode side.
- [ ] Connectors: J2 / J4 / J5 square pin 1 matches the silk mark; J3 / J6 key or pin 1 orientation.
