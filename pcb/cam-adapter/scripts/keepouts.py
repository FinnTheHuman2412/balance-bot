import sys, pcbnew
pcb=sys.argv[1]; b=pcbnew.LoadBoard(pcb)
mm=pcbnew.FromMM; OX,OY,W,H=100,100,64,44
E=0.7  # edge band (0.5 rule + margin)
rects=[(0,0,W,E),(0,H-E,W,H),(0,0,E,H),(W-E,0,W,H)]
for ref in ('FID1','FID2','FID3'):
    p=b.FindFootprintByReference(ref).GetPosition()
    x,y=pcbnew.ToMM(p.x)-OX, pcbnew.ToMM(p.y)-OY
    rects.append((x-1.8,y-1.8,x+1.8,y+1.8))
for x1,y1,x2,y2 in rects:
    z=pcbnew.ZONE(b); z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetDoNotAllowCopperPour(False)
    ls=pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    ol=z.Outline(); ol.NewOutline()
    for x,y in ((x1,y1),(x2,y1),(x2,y2),(x1,y2)): ol.Append(mm(OX+x),mm(OY+y))
    b.Add(z)
pcbnew.SaveBoard(pcb,b); print('keepouts',len(rects))
