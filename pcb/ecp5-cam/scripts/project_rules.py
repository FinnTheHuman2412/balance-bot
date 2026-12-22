#!/usr/bin/env python3
"""Net classes, net-class patterns and board minimums for ecp5-cam (requirements.md §7).
Re-run after anything that rewrites ecp5-cam.kicad_pro (e.g. MCP create_board_from_schematic), which
resets these settings silently. The custom rules live in ecp5-cam.kicad_dru.

Usage: python3 scripts/project_rules.py ecp5-cam.kicad_pro
"""
import copy
import json
import sys

p = sys.argv[1]
d = json.load(open(p))
ns = d['net_settings']
base = [c for c in ns['classes'] if c['name'] == 'Default'][0]
base.update(track_width=0.2, clearance=0.2, via_diameter=0.6, via_drill=0.3)


def cls(name, tw, cl, prio, **kw):
    c = copy.deepcopy(base)
    c.update(name=name, track_width=tw, clearance=cl, via_diameter=0.6, via_drill=0.3, priority=prio)
    c.update(kw)
    return c


ns['classes'] = [base,
                 cls('Power', 0.5, 0.2, 0),            # 5 V path fused at 1.1 A: >= 0.4 mm at 1 A (house table)
                 cls('Clock', 0.2, 0.3, 1),            # 3x-width spacing / GND guard
                 # 90 ohm diff on L1 over L2, JLC06161H-3313E (scripts/zsolve.py, scripts/usb6.py): the pair's 0.50 mm
                 # pitch is fixed by J1 / U7, so coupled 0.18 mm / 0.32 gap (89.9 ohm); uncoupled 0.20 mm (45 ohm each).
                 # E-6L-1: 0.18 is under the 0.2 house width only for impedance (.kicad_dru "USB pair width").
                 cls('USB', 0.2, 0.2, 2, diff_pair_width=0.18, diff_pair_gap=0.32)]
POWER = ['VBUS', 'VBUS_F', '+5V', '+5V_EXT', '+3V3', '+1V1', '+2V5', '+2V5A', '+2V8', '+3V3_CAM', '+3V3_OSC',
         '+3V3_PHY', '+3V3_PLL', '+1V8_FT', 'GND', 'USB_SHIELD', 'SW_3V3', 'SW_1V1', 'SW_2V5']
CLOCK = ['CLK_25M', 'OSC_OUT', 'SDRAM_CLK', 'SDRAM_CLK_FPGA', 'SDRAM_CLK_FB', 'CAM_XCLK', 'CAM_XCLK_F', 'CAM_XCLK_IN',
         'CAM_XCLK_BUF', 'CAM_PCLK', 'CAM_PCLK_F', 'FT_OSCI', 'FT_OSCO', 'CCLK', 'FLASH_CLK',
         'FIFO_CLKOUT', 'FIFO_CLK']                       # FT2232H sync-FIFO 60 MHz clock (Block 3 rev B)
ns['netclass_patterns'] = ([{'netclass': 'Power', 'pattern': n} for n in POWER] +
                           [{'netclass': 'Clock', 'pattern': n} for n in CLOCK] +
                           [{'netclass': 'USB', 'pattern': n} for n in ('USB_DP', 'USB_DN')])
ds = d['board']['design_settings']
ds['rules'].update(min_track_width=0.1, min_clearance=0.1, min_via_diameter=0.45, min_through_hole_diameter=0.2,
                   min_via_annular_width=0.1, min_copper_edge_clearance=0.5, min_hole_clearance=0.2,
                   min_hole_to_hole=0.25, min_text_height=1.0)
ds['track_widths'] = [0.0, 0.1, 0.2, 0.25, 0.4, 0.5, 1.0]
ds['via_dimensions'] = [{'diameter': 0.0, 'drill': 0.0}, {'diameter': 0.45, 'drill': 0.2},
                        {'diameter': 0.6, 'drill': 0.3}]
json.dump(d, open(p, 'w'), indent=2)
print('classes', [c['name'] for c in ns['classes']], 'patterns', len(ns['netclass_patterns']))
