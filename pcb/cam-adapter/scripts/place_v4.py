#!/usr/bin/python3
"""cam-adapter rev A.2 (was rev A.1: placement, design rules and hand-routed clocks.
Board-relative mm, origin O = (100, 100), y down.  Fixes vs rev A:
  - Pmod mirror fix: Pmod pin 1 = header pad 11 (upper row, LEFT end, per Pmod spec Fig. 2)
  - JC remap: XCLK JC1 / PCLK JC7 share the left column; control group lands in J3 order (planar)
  - U3 (XCLK buffer) moved below J3, CAM_XCLK enters J3 pin 8 between the pin rows
  - JB-JC spacing PLACEHOLDER = 22.86 mm (0.9", Pmod spec side-by-side pitch) - VERIFY
"""
import sys, pcbnew

PCB = sys.argv[1]
b = pcbnew.LoadBoard(PCB)
OX, OY = 100.0, 100.0
W, H = 64.0, 44.0
mm = pcbnew.FromMM
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
FPS = {f.GetReference(): f for f in b.GetFootprints()}

# ---------- design rules: JLCPCB house rules from pcb/CLAUDE.md ----------
ds = b.GetDesignSettings()
ds.m_TrackMinWidth = mm(0.2); ds.m_MinClearance = mm(0.2)
ds.m_ViasMinSize = mm(0.6); ds.m_MinThroughDrill = mm(0.3)
ds.m_ViasMinAnnularWidth = mm(0.15); ds.m_CopperEdgeClearance = mm(0.5)
ds.m_HoleToHoleMin = mm(0.5); ds.m_SilkClearance = mm(0.15)
ds.m_TentViasFront = True; ds.m_TentViasBack = True    # tented vias: no solder wicking, silk not clipped
ns = ds.m_NetSettings
dflt = ns.GetDefaultNetclass()
dflt.SetClearance(mm(0.2)); dflt.SetTrackWidth(mm(0.2)); dflt.SetViaDiameter(mm(0.6)); dflt.SetViaDrill(mm(0.3))
pwr = pcbnew.NETCLASS("Power"); pwr.SetClearance(mm(0.2)); pwr.SetTrackWidth(mm(0.4)); pwr.SetViaDiameter(mm(0.6)); pwr.SetViaDrill(mm(0.3))
ns.SetNetclass("Power", pwr)
clk = pcbnew.NETCLASS("Clock"); clk.SetClearance(mm(0.2)); clk.SetTrackWidth(mm(0.2)); clk.SetViaDiameter(mm(0.6)); clk.SetViaDrill(mm(0.3))
ns.SetNetclass("Clock", clk)
for n in ("+3V3_IN", "+3V3", "+2V8", "GND"): ns.SetNetclassPatternAssignment(n, "Power")
for n in ("P_XCLK", "XCLK_BUF", "CAM_XCLK", "CAM_PCLK", "P_PCLK"): ns.SetNetclassPatternAssignment(n, "Clock")

# ---------- outline ----------
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcbnew.Edge_Cuts: b.Delete(d)
pts = [(0, 0), (W, 0), (W, H), (0, H)]
for i in range(4):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*pts[i])); s.SetEnd(P(*pts[(i + 1) % 4]))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); b.Add(s)

place = {
    # connectors: custom footprint, pad n = Pmod pin n, origin = pin 6 (VCC) at the RIGHT end of the upper row
    "J1": (30.49, 37.42, -90), "J2": (53.35, 37.42, -90),     # PLACEHOLDER spacing 22.86 mm
    "J3": (43.43, 12.00, -90),
    # PCLK: R12 at the module pin, then a straight run down x=35.81 into JC7 - no jogs, nothing crosses under it
    "R12": (35.81, 14.75, -90), "TP6": (35.81, 29.00, 0), "TP4": (32.60, 29.00, 0),
    # XCLK: JC4 -> up x=54 -> along y=5 over J3 -> U3 (above J3) -> R11 -> J3 pin 8 from above
    "U3": (38.30, 5.00, 180), "R11": (35.30, 4.35, 180), "C10": (37.52, 7.00, 180), "R10": (41.00, 3.90, 90),
    "TP5": (54.00, 22.00, 0), "TP3": (55.80, 20.00, 0),
    # data placeholders in bit order D0..D7, then sync placeholders on the control fan
    "R40": (22.90, 16.80, -90), "R41": (24.17, 16.80, -90), "R42": (25.44, 16.80, -90), "R43": (26.71, 16.80, -90),
    "R44": (27.98, 16.80, -90), "R45": (29.25, 16.80, -90), "R46": (30.52, 16.80, -90), "R47": (31.79, 16.80, -90),
    "R49": (38.35, 16.80, -90), "R48": (39.62, 16.80, -90), "TP9": (38.60, 23.00, 0),
    # SCCB pull-ups + test points between the fan and the +3V3 spine, module 3V3 decoupling
    "R20": (45.60, 17.00, 180), "TP7": (45.60, 19.40, 0), "TP8": (45.60, 22.20, 0), "R21": (45.60, 25.80, 180),
    "C4": (45.00, 15.00, 180),
    # power: J1-side input caps, ferrite fed up the free J2 gap at x=47, LDO in the power corridor (x 47..53)
    "C1": (29.50, 30.60, 90), "C2": (31.50, 31.80, 90),
    "FB1": (47.00, 33.60, 90), "C3": (50.30, 30.60, 90),
    "U1": (49.60, 24.00, 90), "C5": (49.60, 20.90, 90), "C6": (51.50, 27.00, -90),
    "TP1": (49.60, 16.40, 0), "TP2": (49.60, 13.00, 0),
    "R1": (50.60, 9.00, 90), "D1": (48.60, 9.00, 0),
    # RESET#/PWDN buffer right of XCLK; its inputs arrive on the bottom layer through the J2 pin field
    "U2": (58.70, 28.50, 0), "C20": (61.80, 28.50, -90),
    "R31": (55.80, 27.40, 0), "R30": (55.80, 29.60, 0),
    # mechanical
    "H1": (4.00, 4.00, 0), "H2": (60.00, 4.00, 0),
    "FID1": (3.00, 30.00, 0), "FID2": (61.00, 36.00, 0), "FID3": (15.00, 3.00, 0),
}
for ref, (x, y, r) in place.items():
    f = FPS[ref]; f.SetOrientationDegrees(r); f.SetPosition(P(x, y))
missing = [r for r in FPS if r not in place]
assert not missing, missing

def pad(ref, num):
    p = [q for q in FPS[ref].Pads() if q.GetNumber() == str(num)][0].GetPosition()
    return (round(pcbnew.ToMM(p.x) - OX, 3), round(pcbnew.ToMM(p.y) - OY, 3))
def track(netname, pts, w=0.2, layer=pcbnew.F_Cu):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(x1, y1)); t.SetEnd(P(x2, y2))
        t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(b.FindNet(netname)); t.SetLocked(True); b.Add(t)
def btrack(netname, pts, w=0.4): track(netname, pts, w, pcbnew.B_Cu)
def via(netname, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
    v.SetNet(b.FindNet(netname)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLocked(True); b.Add(v)
for t in list(b.GetTracks()): b.Delete(t)

# ---------- step 2: clocks (top only, locked) ----------
XV = 54.0                                   # XCLK vertical: 2.5 mm right of the +2V8 trunk (x=51.5) -> stitched GND strip between
xin = pad("U3", 2)                          # U3 input, right side
track("P_XCLK", [pad("J2", 4), (pad("J2", 4)[0], 36.3), (XV, 36.3 - (XV - pad("J2", 4)[0])), (XV, xin[1]), xin])
track("P_XCLK", [(pad("R10", 1)[0], xin[1]), pad("R10", 1)])              # R10 pull-down tap
track("XCLK_BUF", [pad("U3", 4), pad("R11", 1)])                           # U3 out -> R11 (driver side)
r11b = pad("R11", 2)
track("CAM_XCLK", [r11b, (r11b[0], 6.8), (pad("J3", 8)[0], 7.8), pad("J3", 8)])
track("CAM_PCLK", [pad("J3", 7), pad("R12", 1)])
track("P_PCLK", [pad("R12", 2), (pad("R12", 2)[0], pad("J2", 7)[1]), pad("J2", 7)])

# ---------- step 1: power (0.4 mm, locked) ----------
PW = 0.4
# +3V3_IN: both Pmod VCC pairs (pins 6/12), tie under the headers, branch up the free J2 gap x=47 to FB1, J1-side caps
for J in ("J1", "J2"): track("+3V3_IN", [pad(J, 6), pad(J, 12)], PW)
track("+3V3_IN", [pad("J1", 12), (pad("J1", 12)[0], 43.0), (pad("J2", 12)[0], 43.0), pad("J2", 12)], PW)
track("+3V3_IN", [(47.0, 43.0), pad("FB1", 1)], PW)
track("+3V3_IN", [pad("J1", 6), (pad("J1", 6)[0], 33.2)], PW)
track("+3V3_IN", [(pad("C1", 1)[0], 33.2), (pad("C2", 1)[0], 33.2)], PW)
track("+3V3_IN", [(pad("C1", 1)[0], 33.2), pad("C1", 1)], PW); track("+3V3_IN", [(pad("C2", 1)[0], 33.2), pad("C2", 1)], PW)
# +3V3: FB1 -> C3; spine x=47 up to y=13.6 -> J3 pin 1 from below; taps U1 VIN (+C5), C4, TP1
f2 = pad("FB1", 2)
track("+3V3", [f2, (f2[0], pad("C3", 1)[1]), pad("C3", 1)], PW)
track("+3V3", [f2, (47.0, 13.6), (pad("J3", 1)[0], 13.6), pad("J3", 1)], PW)
track("+3V3", [(47.0, pad("U1", 3)[1]), pad("U1", 3)], PW); track("+3V3", [pad("C5", 1), pad("U1", 3)], PW)
track("+3V3", [(47.0, pad("C4", 1)[1]), pad("C4", 1)], PW); track("+3V3", [(47.0, pad("TP1", 1)[1]), pad("TP1", 1)], PW)
# +2V8: U1 VOUT -> C6 -> trunk x=51.5 up the power corridor -> y=7.0 under the XCLK run -> C10 -> U3 VCC
vo = pad("U1", 2); c6 = pad("C6", 1); TX = 51.5
track("+2V8", [vo, (TX, c6[1] + 0.0), c6], PW) if False else track("+2V8", [vo, c6], PW)
track("+2V8", [c6, (TX, 7.0), (pad("C10", 1)[0], 7.0), pad("C10", 1)], PW)
track("+2V8", [pad("C10", 1), pad("U3", 5)], PW)
track("+2V8", [pad("R1", 1), (TX, pad("R1", 1)[1])], PW)
track("+2V8", [pad("TP2", 1), (TX, pad("TP2", 1)[1])], PW)
#   R20/R21 pull-ups: hops under the +3V3 spine (power under power)
r20 = pad("R20", 1); via("+2V8", r20[0], 17.75); track("+2V8", [r20, (r20[0], 17.75)], PW)
btrack("+2V8", [(r20[0], 17.75), (48.4, 17.75)]); via("+2V8", 48.4, 17.75); track("+2V8", [(48.4, 17.75), (TX, 17.75)], PW)
BY = 27.4
r21 = pad("R21", 1); via("+2V8", r21[0], BY); track("+2V8", [r21, (r21[0], BY)], PW)
btrack("+2V8", [(r21[0], BY), (48.4, BY)]); via("+2V8", 48.4, BY); track("+2V8", [(48.4, BY), (vo[0], BY), vo], PW)
#   U2 island (U2 VCC sits between its outputs, R31, C20): one hop under the FPGA-side XCLK (U3 re-squares it)
UY = 28.5; ux = pad("U2", 5)
track("+2V8", [(vo[0], BY), (vo[0], UY)], PW); via("+2V8", vo[0], UY)
btrack("+2V8", [(vo[0], UY), (ux[0] + 1.06, UY)]); via("+2V8", ux[0] + 1.06, UY)
track("+2V8", [ux, (ux[0] + 1.06, UY), pad("C20", 1)], PW)
r31 = pad("R31", 1); via("+2V8", r31[0], UY); track("+2V8", [(r31[0], UY), r31], PW)
# U2 GND pin is boxed in by its two inputs: tie it to R30's GND pad (which gets a via)
u2g = pad("U2", 2); track("GND", [u2g, (u2g[0] - 0.7, u2g[1]), pad("R30", 2)], 0.25)

# GND: a via beside every SMD GND pad (short 0.4 mm stub), pours do the rest
import math
SMD_GND = [("C1", 2), ("C2", 2), ("C3", 2), ("C4", 2), ("C5", 2), ("C6", 2), ("C10", 2), ("C20", 2),
           ("U1", 1), ("U2", 2), ("U3", 3), ("R10", 2), ("R30", 2), ("D1", 1)]
def copper_clear(x, y, r):
    p = P(x, y)
    for f in FPS.values():
        for q in f.Pads():
            if q.GetNetname() == "GND": continue
            bb = q.GetBoundingBox(); bb.Inflate(mm(r))
            if bb.Contains(p): return False
    for t in b.GetTracks():
        if t.GetNetname() == "GND": continue
        if t.GetClass() == "PCB_VIA":
            if (t.GetPosition() - p).EuclideanNorm() < mm(r + 0.3): return False
        else:
            d = pcbnew.SEG(t.GetStart(), t.GetEnd()).Distance(p)
            if d < mm(r) + t.GetWidth() / 2: return False
    return x > 1.0 and x < W - 1.0 and y > 1.0 and y < H - 1.0
gnd_vias = []
for ref, n in SMD_GND:
    px, py = pad(ref, n)
    cx, cy = pcbnew.ToMM(FPS[ref].GetPosition().x) - OX, pcbnew.ToMM(FPS[ref].GetPosition().y) - OY
    a0 = math.atan2(py - cy, px - cx) if (px, py) != (cx, cy) else 0.0
    done = False
    for dist in (0.9, 1.1, 1.3):
        for k in range(16):
            a = a0 + (k // 2 + 1) * (1 if k % 2 else -1) * math.pi / 8 if k else a0
            vx, vy = px + dist * math.cos(a), py + dist * math.sin(a)
            if copper_clear(vx, vy, 0.55) and all(math.hypot(vx - gx, vy - gy) > 1.0 for gx, gy in gnd_vias):
                via("GND", vx, vy); track("GND", [(px, py), (vx, vy)], PW); gnd_vias.append((vx, vy)); done = True; break
        if done: break
    print("GND via", ref, n, "ok" if done else "NO ROOM")

pcbnew.SaveBoard(PCB, b)
print("placed", len(place), "footprints; board", W, "x", H, "mm")
