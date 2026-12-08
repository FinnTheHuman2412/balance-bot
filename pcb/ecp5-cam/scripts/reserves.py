"""Signal reserves that the power stage (pdn*.py) must leave free. Imported by pdn.py / pdn2.py / pdn3.py / pdn4.py.

Added 2026-12-08 (clock stage review, approved): two places where locked power copper had made signals unroutable.

CLK_LANE   L1 (and no vias), y 16.36-17.00 from x 39.6 to 54.0, plus the riser from ball C8's finger end.
           The 25 MHz master clock CLK_25M runs from R37 (at the oscillator, east) to ball C8 (top row, west). The
           strip between the camera 0R row (pads end at y 16.34) and the BGA's finger ends (y 17.85) was closed in
           three places by power: C59 vs R60 (0.55 mm), the +2V5A drop vs R61 (0.23 mm), the +1V1 via vs R74
           (0.57 mm); a 0.2 mm track at 0.2 mm clearance needs 0.6. 0.64 mm lane: C59 moves 0.1 mm south (pdn.py),
           R61 0.4 mm north (lanes.py), and the power vias land outside the lane by themselves.
           Why L1: the master clock should see the unbroken L2 GND directly below it the whole way (pcb/CLAUDE.md
           routing step 2); the alternative was a 35 mm detour past the camera header's pins.
ESC_BAND   L4 and L1 (and no vias), x 39.0-45.0, y 38.6-44.0, under the BGA's bottom edge.
           The fan-out brought 11 signals (DONE, PROGRAMN, CCLK, CFG_0..2, JTAG_TDO, FIFO_OE_N / TXE_N / RD_N / SIWU)
           out of the field on L4 fingers at 0.4 mm pitch, ending at y 39.2. The +2V5 trunk ran across their ends,
           and 0.4 mm-pitch ends have no room for vias, so none of them could be routed. Kept free of power, the fingers
           can carry on south past the FIFO strip (L1, y 39.8-41.25) and spread out to drop through staggered vias.
           Ends at y 41.5, the tips of U7's top pins: four of these nets (FIFO_SIWU / RD_N / TXE_N / OE_N) end on
           those pins, the strip is where they cross from L4 to L1 (place.py: the FIFO strip carries U7's top-edge
           lines straight up to the bank-3 balls), and U7.20 / U7.31 keep their inward vias under the package.
TOP_DROP   rule area (exception E-CLK-2): between the lane and the field top. The two decoupling drops there (C59 +2V5A,
           C56.1 +1V1) get the BGA-field 0.45 / 0.2 via: 0.85 mm between the lane and the finger ends fits a 0.45 via
           with 0.2 clearance, not a 0.6 one.
"""

CLK_LANE = [(39.6, 16.36, 54.0, 17.0),     # the lane: 0.2 track + 0.2 clearance each side (+0.04 slack)
            (39.7, 16.36, 40.3, 17.9)]     # riser: ball C8's finger end (40.0, 17.85) north into the lane
ESC_BAND = [(39.0, 38.6, 45.0, 41.5)]   # to U7's top pin tips (y 41.55)
TOP_DROP = (39.0, 17.0, 47.0, 18.4)


def add_rule_area(b, name, bx):
    """(Re)create a named all-layer rule area that only labels a region for the .kicad_dru (it forbids nothing)."""
    import pcbnew
    from rast import OX, OY, mm
    for z in list(b.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName() == name:
            b.Delete(z)
    z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName(name)
    z.SetLayerSet(pcbnew.LSET.AllCuMask())
    z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowTracks(False)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    o = z.Outline(); o.NewOutline()
    x0, y0, x1, y1 = bx
    for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(mm(OX + x), mm(OY + y))
    b.Add(z)


CLR = 0.2   # Power-class clearance; route.py / Raster keep exactly this from any occupied cell


def mark(R, layers_boxes, value=-1):
    """Mark free raster cells of each (layer, box) as reserved (occ = value) so route.py / via searches avoid them.
    Each box is the full envelope the signal needs (copper + its clearance). The power router already keeps CLR from
    occupied cells, so only the core (box shrunk by CLR) is marked; marking the whole box would add a second CLR."""
    from rast import G
    for L, (x0, y0, x1, y1) in layers_boxes:
        x0, y0, x1, y1 = x0 + CLR, y0 + CLR, x1 - CLR, y1 - CLR
        sl = (slice(int(y0 / G), int(y1 / G) + 1), slice(int(x0 / G), int(x1 / G) + 1))
        sub = R.occ[L][sl]
        sub[sub == 0] = value


def power_reserve(R):
    """Everything the power stage must not use: the lane on L1, the band on both layers. Vias need room on both
    layers (route.py), so a box reserved on one layer already keeps power vias out of it."""
    from rast import L1, L4
    mark(R, [(L1, bx) for bx in CLK_LANE] + [(L, bx) for bx in ESC_BAND for L in (L1, L4)])
