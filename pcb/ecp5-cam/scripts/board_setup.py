#!/usr/bin/env python3
"""4-layer setup for ecp5-cam.kicad_pcb (requirements.md §7): copper count, inner-layer names/types,
and the JLC04161H-7628 stackup with ENIG. Idempotent. Run with the system python (pcbnew).

Usage: /usr/bin/python3 scripts/board_setup.py ecp5-cam.kicad_pcb
Stackup thicknesses ⏳ to confirm on the JLC order page before relying on impedance numbers.
"""
import re
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
b.SetCopperLayerCount(4)
ls = b.GetEnabledLayers()
for L in (pcbnew.In1_Cu, pcbnew.In2_Cu):
    ls.AddLayer(L)
b.SetEnabledLayers(ls)
b.SetLayerName(pcbnew.In1_Cu, 'L2.GND')
b.SetLayerName(pcbnew.In2_Cu, 'L3.PWR')
b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
b.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
b.Save(path)

STACKUP = '''(stackup
			(layer "F.SilkS" (type "Top Silk Screen"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))
			(layer "In1.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
			(layer "In2.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen"))
			(copper_finish "ENIG")
			(dielectric_constraints no)
		)
		'''
s = open(path).read()
if '(stackup' not in s:
    s = re.sub(r'\(setup\n\t\t', '(setup\n\t\t' + STACKUP, s, count=1)
    assert '(stackup' in s
    open(path, 'w').write(s)
b = pcbnew.LoadBoard(path)
print('copper layers', b.GetCopperLayerCount(), b.GetLayerName(pcbnew.In1_Cu), b.GetLayerName(pcbnew.In2_Cu),
      'footprints', len(list(b.GetFootprints())))
