import sys, pcbnew
pcb=sys.argv[1]; b=pcbnew.LoadBoard(pcb)
mm=pcbnew.FromMM; OX,OY,W,H=100,100,64,44
for z in [z for z in b.Zones() if not z.GetIsRuleArea()]: b.Delete(z)
gnd=b.FindNet('GND')
for layer,prio in ((pcbnew.B_Cu,0),(pcbnew.F_Cu,1)):
    z=pcbnew.ZONE(b)
    z.SetLayer(layer); z.SetNet(gnd); z.SetAssignedPriority(prio)
    ol=z.Outline(); ol.NewOutline()
    for x,y in ((0,0),(W,0),(W,H),(0,H)):
        ol.Append(mm(OX+x),mm(OY+y))
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)
filler=pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())
pcbnew.SaveBoard(pcb,b); print('zones', len(list(b.Zones())))
