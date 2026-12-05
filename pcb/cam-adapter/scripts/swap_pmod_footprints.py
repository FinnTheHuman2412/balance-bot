#!/usr/bin/python3
"""Reload J1/J2 from cam-adapter.pretty (keeps position, symbol link and pad nets). Usage: swap_pmod_footprints.py board.kicad_pcb"""
import sys, pcbnew
B = sys.argv[1]; b = pcbnew.LoadBoard(B)
FPS = {f.GetReference(): f for f in b.GetFootprints()}
keep = []
for ref in ("J1", "J2"):
    old = FPS[ref]
    pos, rot, path, val = old.GetPosition(), old.GetOrientationDegrees(), old.GetPath(), old.GetValue()
    nets = {p.GetNumber(): p.GetNetname() for p in old.Pads()}
    b.Delete(old)
    new = pcbnew.FootprintLoad("cam-adapter.pretty", "Pmod_2x06_P2.54mm_Horizontal_Peripheral")
    new.SetReference(ref); new.SetValue(val); new.SetPath(path)
    new.SetFPID(pcbnew.LIB_ID("cam-adapter", "Pmod_2x06_P2.54mm_Horizontal_Peripheral"))
    new.SetPosition(pos); new.SetOrientationDegrees(rot); b.Add(new); keep.append(new)
    for p in new.Pads(): p.SetNet(b.FindNet(nets[p.GetNumber()]))
pcbnew.SaveBoard(B, b); print("reloaded J1/J2")
