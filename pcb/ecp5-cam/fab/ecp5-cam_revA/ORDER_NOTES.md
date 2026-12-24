# ecp5-cam rev A: JLCPCB order settings (not ordered)

Generated 2026-12-24 from commit after 570f315. Gates at export: DRC 0 errors, schematic parity 0, 0 unconnected, ERC 2 (known, cosmetic), no via-in-pad.

## PCB
- Layers: **6**, stackup **JLC06161H-3313E** (1.6 mm; L3 references L2 GND). Inner layer files in order: L2 `.g1` GND, L3 `.g2` signal, L4 `.g3` power, L5 `.g4` GND.
- Size 80 x 60 mm, FR-4, outer 1 oz / inner 0.5 oz, **ENIG** (BGA 0.8 mm pitch).
- Impedance control: yes (+-10 %), USB D+/D- 90 ohm differential on L1 (see requirements.md).
- Min track 0.10 mm (BGA field only), min via 0.2 / 0.45 mm (BGA field), else 0.3 / 0.6 mm.
- Via-in-pad: none. Vias tented (default).
- Re-check JLC's capabilities page and the 3313E stackup in the quote tool before ordering.

## PCBA
- Files: `ecp5-cam_revA_BOM_JLC.csv`, `ecp5-cam_revA_CPL_JLC.csv` (197 placements, 61 BOM lines).
- **Two-sided assembly:** bottom carries only R33 (TCK pull-down) and R43 (FT2232H REF 12k). Alternative: hand-solder those two 0402s and order top-side only.
- DNP (not in BOM/CPL): C140-C148 (optional under-BGA caps), test points, fiducials, holes. JP1 is a solder jumper (no part; bridged 1-2 by default = TCK gate closed).
- Extended parts (setup fee each): 19 unique; Preferred (no fee): 8 lines; Basic: 34 lines. Stock from the 2026-12-05 snapshot was >= 2x the need for 5 boards for every line; U5 (LFE5U-25F, C1521614) had 153: confirm live.
- Check every part's rotation in JLC's placement preview (BGA U5, QFP U7, TSOP U10, SOT parts, USB-C J1, connectors J2-J6).
- J2-J6 are through-hole: decide THT assembly or hand-solder.
