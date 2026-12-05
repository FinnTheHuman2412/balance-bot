import sys, pcbnew
pcb, ses, out = sys.argv[1], sys.argv[2], sys.argv[3]
b=pcbnew.LoadBoard(pcb)
for t in list(b.GetTracks()):
    if not t.IsLocked(): b.Delete(t)
print('import', pcbnew.ImportSpecctraSES(b, ses))
L={}; bot={}
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA': L['via']=L.get('via',0)+1; continue
    k=b.GetLayerName(t.GetLayer()); L[k]=L.get(k,0)+pcbnew.ToMM(t.GetLength())
    if t.GetLayer()==pcbnew.B_Cu: bot[t.GetNetname()]=bot.get(t.GetNetname(),0)+pcbnew.ToMM(t.GetLength())
print({k:round(v,1) for k,v in L.items()})
print('bottom by net', {k:round(v,1) for k,v in sorted(bot.items(), key=lambda x:-x[1])})
print('locked', sum(1 for t in b.GetTracks() if t.IsLocked()))
pcbnew.SaveBoard(out, b)
