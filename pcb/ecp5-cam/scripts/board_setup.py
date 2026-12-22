#!/usr/bin/env python3
"""6-layer setup for ecp5-cam.kicad_pcb (requirements.md §7, 6-layer decision 2026-12-22): copper count, layer
names/types, the JLC06161H-3313E stackup with ENIG, and the one-time 4 -> 6 layer migration. Idempotent.
Run with the system python (pcbnew).

Usage: /usr/bin/python3 scripts/board_setup.py ecp5-cam.kicad_pcb

Layer roles (pcb/CLAUDE.md, "JLCPCB 6-layer"):
  L1 F.Cu   signal + GND pour      ref L2 (0.0994 mm 3313 prepreg)
  L2 In1    GND plane              (no traces)
  L3 In2    signal                 ref L2 (0.1 mm core); L4 is 1.12 mm away
  L4 In3    power planes           (+3V3 with +1V1 / +2V5 / +1V8_FT islands; no thin traces)
  L5 In4    GND plane              (no traces); 0.1 mm core to L4 = tight power/GND pair
  L6 B.Cu   signal + GND pour      ref L5 (0.0994 mm 3313 prepreg)
Stackup from jlcpcb.com/impedance (JLC06161H-3313E), total 1.6504 mm as JLC quotes it (2026-12-22): the L3-L4
dielectric is 7628 0.2104 + core 0.7 (no copper) + 7628 0.2104 = 1.1208 mm, written as one dielectric with sub-layers.

Migration from the 4-layer board (safe to re-run):
  - plane zones on In2 (+3V3 / +1V1, the old L3.PWR) move to In3 (L4.PWR) and are renamed L4_*;
  - a GND plane on In4 (L5_GND) is cloned from the In1 GND plane (same outline and fill settings);
  - copper rule areas that covered all four old copper layers (BGA_FIELD, CLK_LANE, ...) get all six, so the
    .kicad_dru field / lane rules also apply on L3 / L5.
Through vias span all layers already, so every power via reaches its plane on L4 and every GND via reaches L5.
"""
import re
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
b.SetCopperLayerCount(6)
ls = b.GetEnabledLayers()
for L in (pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu):
    ls.AddLayer(L)
b.SetEnabledLayers(ls)
NAMES = {pcbnew.In1_Cu: ('L2.GND', pcbnew.LT_POWER), pcbnew.In2_Cu: ('L3.SIG', pcbnew.LT_SIGNAL),
         pcbnew.In3_Cu: ('L4.PWR', pcbnew.LT_POWER), pcbnew.In4_Cu: ('L5.GND', pcbnew.LT_POWER)}
for L, (n, t) in NAMES.items():
    b.SetLayerName(L, n)
    b.SetLayerType(L, t)

OLD4 = {pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu}
gnd_l2 = None
for z in list(b.Zones()):
    if z.GetIsRuleArea():
        cu = {L for L in z.GetLayerSet().Seq() if pcbnew.IsCopperLayer(L)}
        if cu == OLD4:
            nl = z.GetLayerSet()
            nl.AddLayer(pcbnew.In3_Cu); nl.AddLayer(pcbnew.In4_Cu)
            z.SetLayerSet(nl)
            print('rule area -> all copper:', z.GetZoneName())
        continue
    if z.GetLayer() == pcbnew.In2_Cu:                       # old L3.PWR plane -> L4.PWR
        z.SetLayer(pcbnew.In3_Cu)
        z.SetZoneName(z.GetZoneName().replace('L3_', 'L4_'))
        print('plane In2 -> In3:', z.GetNetname(), z.GetZoneName())
    elif z.GetLayer() == pcbnew.B_Cu and z.GetZoneName().startswith('L4_'):   # B.Cu is L6 now
        z.SetZoneName('L6_' + z.GetZoneName()[3:])
        print('B.Cu pour renamed:', z.GetZoneName())
    elif z.GetLayer() == pcbnew.In1_Cu and z.GetNetname() == 'GND':
        gnd_l2 = z
has_l5 = any((not z.GetIsRuleArea()) and z.GetLayer() == pcbnew.In4_Cu and z.GetNetname() == 'GND' for z in b.Zones())
if gnd_l2 is not None and not has_l5:
    z = pcbnew.ZONE(b)
    z.SetLayer(pcbnew.In4_Cu); z.SetNetCode(gnd_l2.GetNetCode()); z.SetZoneName('L5_GND')
    z.SetAssignedPriority(gnd_l2.GetAssignedPriority())
    z.SetMinThickness(gnd_l2.GetMinThickness()); z.SetLocalClearance(0)
    z.SetIslandRemovalMode(gnd_l2.GetIslandRemovalMode())
    z.SetPadConnection(gnd_l2.GetPadConnection())
    z.SetThermalReliefGap(gnd_l2.GetThermalReliefGap()); z.SetThermalReliefSpokeWidth(gnd_l2.GetThermalReliefSpokeWidth())
    z.Outline().Append(gnd_l2.Outline())
    b.Add(z)
    print('added L5_GND plane (clone of', gnd_l2.GetZoneName() + ')')
for t in b.GetTracks():                                      # nothing but vias may sit on the inner layers yet
    if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() in NAMES:
        print('WARNING: track on inner layer', b.GetLayerName(t.GetLayer()), t.GetNetname())
b.Save(path)

STACKUP = '''(stackup
			(layer "F.SilkS" (type "Top Silk Screen"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01) (epsilon_r 3.8))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1) (loss_tangent 0.02))
			(layer "In1.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 2" (type "core") (thickness 0.1) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
			(layer "In2.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02)
				addsublayer (thickness 0.7) (material "FR4 core, no copper") (epsilon_r 4.6) (loss_tangent 0.02)
				addsublayer (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))
			(layer "In3.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 4" (type "core") (thickness 0.1) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
			(layer "In4.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 5" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01) (epsilon_r 3.8))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen"))
			(copper_finish "ENIG")
			(dielectric_constraints no)
		)'''


def span(s, i):
    """index just past the s-expression that opens at s[i] == '('"""
    d = 0
    for k in range(i, len(s)):
        d += {'(': 1, ')': -1}.get(s[k], 0)
        if d == 0:
            return k + 1
    raise ValueError('unbalanced')


s = open(path).read()
i = s.find('(stackup')
if i >= 0:
    s = s[:i] + STACKUP + s[span(s, i):]
else:
    s = re.sub(r'\(setup\n\t\t', '(setup\n\t\t' + STACKUP + '\n\t\t', s, count=1)
assert s.count('(stackup') == 1
open(path, 'w').write(s)
b = pcbnew.LoadBoard(path)
b.GetDesignSettings().SetBoardThickness(pcbnew.FromMM(1.6504))   # JLC's stated finished thickness for 3313E
b.Save(path)
b = pcbnew.LoadBoard(path)
print('copper layers', b.GetCopperLayerCount(), [b.GetLayerName(L) for L in NAMES],
      'thickness', pcbnew.ToMM(b.GetDesignSettings().GetBoardThickness()), 'mm', 'footprints', len(list(b.GetFootprints())))
