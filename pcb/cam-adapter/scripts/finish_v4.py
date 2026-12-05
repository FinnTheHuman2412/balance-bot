#!/usr/bin/python3
"""Post-route clean-up: neck widths, thermal, silkscreen labels, GND stitching, refill."""
import sys, math, pcbnew
pcb = sys.argv[1]; b = pcbnew.LoadBoard(pcb)
mm = pcbnew.FromMM; OX, OY, W, H = 100.0, 100.0, 64.0, 44.0
FPS = {f.GetReference(): f for f in b.GetFootprints()}   # keep proxies alive (SWIG ownership)
def fp(ref):
    return FPS[ref]
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))

# 1) widen every track below 0.2 mm (Freerouting necks down at small pads)
n = 0
for t in b.GetTracks():
    if t.GetClass() != "PCB_VIA" and t.GetWidth() < mm(0.2):
        t.SetWidth(mm(0.2)); n += 1
print("widened", n); N_THIN = n

# 2) J2 GND pin 10: only one top-side spoke fits -> solid connection (both layers)
for ref in ("J2",):
    for p in fp(ref).Pads():
        if p.GetNumber() in ("5", "11"):
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

def hide_ref(f):
    f.Reference().SetVisible(False)

for p in fp("U2").Pads():
    if p.GetNumber() == "2":
        p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)   # GND pin boxed in by the two inputs: solid instead of 1 spoke
# 3) silkscreen: footprint refs hidden (connector silk now comes from the Pmod footprint itself)
for r, f in FPS.items():
    if r.rstrip("0123456789") in ("R", "C", "FB", "D", "U") or r.startswith(("H", "FID", "TP", "J")):
        hide_ref(f)

def text(s, x, y, h=1.0, angle=0, layer=pcbnew.F_SilkS, bold=False):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h))); t.SetTextThickness(mm(0.15))
    t.SetTextAngleDegrees(angle); t.SetBold(bold)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    b.Add(t)

for d in list(b.GetDrawings()):
    if isinstance(d, pcbnew.PCB_TEXT): b.Delete(d)

# every Pmod pin labelled "upper/lower" (upper = Pmod 1-6 row, farther from the edge); the footprint's triangle marks pin 1
J1 = {17.79: "D1/D0", 20.33: "D3/D2", 22.87: "D5/D4", 25.41: "D7/D6", 27.95: "GND", 30.49: "3V3"}
J2 = {40.65: "VSYN/PCLK", 43.19: "HREF/RST#", 45.73: "SIOD/SIOC", 48.27: "XCLK/PWDN", 50.81: "GND", 53.35: "3V3"}
for cols in (J1, J2):
    for x, lab in cols.items():
        text(lab, x + (0.3 if lab.startswith("XCLK") else 0), 34.0 if len(lab) == 3 else 34.9 - 0.5 * len(lab), h=1.0, angle=90)
text("JB", 14.6, 38.6, bold=True); text("JC", 38.0, 41.8, bold=True)
text("JB-JC 22.86mm? VERIFY", 10.0, 23.0)
text("balance-bot", 10.0, 19.5); text("cam-adapter A.2 2026-12", 10.5, 21.0)
text("OV7670  P1=3V3>", 22.8, 6.3)
text("D0-D7 0R", 27.3, 19.3)
text("R20/R21: DNP", 57.9, 11.0); text("if module has", 57.9, 12.4); text("SCCB pull-ups", 57.9, 13.8)
for lab, (x, y) in {"3V3": (49.6, 18.3), "2V8": (49.6, 10.95), "SIOC": (42.0, 19.4), "SIOD": (42.0, 22.2),
                    "VSYN": (38.6, 25.2), "XCLK": (54.0, 24.3), "PCLK": (35.81, 31.3), "GND": (32.6, 26.8),
                    "GND ": (55.8, 18.2), "PWR": (52.9, 9.0)}.items():
    text(lab.strip(), x, y)

# 4) GND stitching vias on a 4 mm grid where a via fits inside BOTH filled pours
for z in b.Zones():
    if not z.GetIsRuleArea(): z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
filler = pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())
gz = {z.GetLayer(): z for z in b.Zones() if not z.GetIsRuleArea()}
for t in list(b.GetTracks()):
    if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND" and not t.IsLocked() and t.GetWidth(pcbnew.F_Cu) == mm(0.6) and getattr(t, "_stitch", False):
        b.Delete(t)
def clear_of_others(x, y):
    p = P(x, y)
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA" and (t.GetPosition() - p).EuclideanNorm() < mm(1.2):
            return False
    for f in b.GetFootprints():
        for pad in f.Pads():
            bb = pad.GetBoundingBox(); bb.Inflate(mm(0.6))
            if bb.Contains(p): return False
    return True
KEEP = [z for z in b.Zones() if z.GetIsRuleArea()]
def in_keepout(x, y, r=0.45):
    pts = [(x, y)] + [(x + r * math.cos(k * math.pi / 4), y + r * math.sin(k * math.pi / 4)) for k in range(8)]
    return any(z.Outline().Contains(P(px, py)) for z in KEEP for px, py in pts)
def fits(x, y, r=0.75):
    if in_keepout(x, y) or not clear_of_others(x, y): return False
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        polys = gz[layer].GetFilledPolysList(layer)
        for k in range(12):
            a = 2 * math.pi * k / 12
            if not polys.Contains(P(x + r * math.cos(a), y + r * math.sin(a))): return False
        if not polys.Contains(P(x, y)): return False
    return True
gnd = b.FindNet("GND"); added = 0
y = 2.0
while y < H - 1.5:
    x = 2.0
    while x < W - 1.5:
        if fits(x, y):
            v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
            v.SetNet(gnd); v.SetViaType(pcbnew.VIATYPE_THROUGH); b.Add(v); added += 1
        x += 4.0
    y += 4.0
# extra guard stitching along both clocks (every ~3 mm, 1.2 mm either side where it fits)
clock_paths = [((35.81, 16.0), (35.81, 39.5)), ((36.3, 39.96), (40.0, 39.96)), ((54.0, 6.0), (54.0, 30.0)), ((40.0, 5.0), (53.5, 5.0)), ((48.6, 36.0), (53.8, 30.8))]
for (x1, y1), (x2, y2) in clock_paths:
    L = math.hypot(x2 - x1, y2 - y1); nx, ny = -(y2 - y1) / L, (x2 - x1) / L
    s = 1.5
    while s < L:
        for side in (1, -1):
            px = x1 + (x2 - x1) * s / L + side * 1.2 * nx
            py = y1 + (y2 - y1) * s / L + side * 1.2 * ny
            if fits(px, py, 0.7):
                v = pcbnew.PCB_VIA(b); v.SetPosition(P(px, py)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
                v.SetNet(gnd); v.SetViaType(pcbnew.VIATYPE_THROUGH); b.Add(v); added += 1
                filler.Fill(b.Zones())
        s += 3.0
for z in b.Zones():
    if not z.GetIsRuleArea(): z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
filler.Fill(b.Zones())
print("stitching vias", added)
# 5) routing-procedure step 4: no power/clock track narrower than its class
CLS = {"+3V3_IN": 0.4, "+3V3": 0.4, "+2V8": 0.4, "P_XCLK": 0.2, "XCLK_BUF": 0.2, "CAM_XCLK": 0.2, "CAM_PCLK": 0.2, "P_PCLK": 0.2}
bad = [(t.GetNetname(), round(pcbnew.ToMM(t.GetWidth()), 3)) for t in b.GetTracks()
       if t.GetClass() != "PCB_VIA" and t.GetNetname() in CLS and pcbnew.ToMM(t.GetWidth()) < CLS[t.GetNetname()] - 1e-6]
print("CLASS-WIDTH CHECK:", "PASS" if not bad else "FAIL %s" % bad)
thin = [(t.GetNetname(), round(pcbnew.ToMM(t.GetWidth()), 3)) for t in b.GetTracks() if t.GetClass() != "PCB_VIA" and pcbnew.ToMM(t.GetWidth()) < 0.2 - 1e-6]
print("tracks < 0.2 mm before widening step:", N_THIN)
pcbnew.SaveBoard(pcb, b)
