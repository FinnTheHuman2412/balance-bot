# One-off repair used in Block 2 (2026-12-06): MCP batch_add_and_connect ignored unit=2 for U5.
# Deletes the mis-placed stubs, converts the duplicate U5 instance to unit 2 and wires its pins
# from the ECP5 pinout. Kept as the template for placing U5 units 3-8 in later blocks.
# Usage: fix_u5_unit2.py <fpga_cfg.kicad_sch> <ecp5u25.csv> scripts/gen_ecp5_symbol.py
import re,sys,uuid,importlib.util
sch,csvp,gen=sys.argv[1:4]
spec=importlib.util.spec_from_file_location('gen',gen); g=importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
pins=g.load(csvp)
s=open(sys.argv[1]).read()
def topblocks(s):
    out=[]
    for m in re.finditer(r'\n\t\((\w+)',s):
        k=m.start()+1;d=0
        for j in range(k,len(s)):
            if s[j]=='(':d+=1
            elif s[j]==')':
                d-=1
                if d==0:break
        out.append((m.group(1),k,j+1))
    return out
dele=[]
for t,a,b in topblocks(s):
    txt=s[a:b]
    xy=[tuple(map(float,p)) for p in re.findall(r'\((?:xy|at) ([-\d.]+) ([-\d.]+)',txt)]
    if t=='wire' and any((49<x<60.5 or 104.5<x<111) and 100<y<160 for x,y in xy): dele.append((a,b))
    if t=='global_label' and xy and (abs(xy[0][0]-49.53)<.05 or abs(xy[0][0]-110.49)<.05) and 100<xy[0][1]<160: dele.append((a,b))
    if t=='no_connect' and abs(xy[0][0]-105.41)<.05: dele.append((a,b))
print('deleting',len(dele))
for a,b in sorted(dele,reverse=True):
    ls=s.rfind('\n',0,a); s=s[:ls]+s[b:]
# convert duplicate instance to unit 2
m=[x for x in re.finditer(r'\n\t\(symbol\n\t\t\(lib_id "ecp5-cam:LFE5U',s)][1]
k=m.start()+1;d=0
for j in range(k,len(s)):
    if s[j]=='(':d+=1
    elif s[j]==')':
        d-=1
        if d==0:break
blk=s[k:j+1]
X0,Y0=map(float,re.search(r'\(at ([\d.]+) ([\d.]+) 0\)',blk).groups())
assert abs(X0-330.2)<.01
blk=blk.replace('(unit 1)','(unit 2)')
# rebuild pin list with unit-2 balls
import collections
by=collections.defaultdict(list)
for p in pins: by[p['func']].append(p['ball'])
ded=['PROGRAMN','INITN','DONE','CCLK','CFG_0','CFG_1','CFG_2','TCK','TMS','TDI','TDO']
left=[(f,by[f][0]) for f in ded]
io=[p for p in pins if re.match(r'P[LRTB]\d',p['func'])]
b8=sorted([p for p in io if p['bank']=='8'],key=lambda p:p['func'])
right=[(p['func'],p['ball']) for p in b8]
pinlines=''.join(f'\t\t(pin "{b}"\n\t\t\t(uuid "{uuid.uuid4()}")\n\t\t)\n' for _,b in left+right)
blk=re.sub(r'(\t\t\(pin "[A-Z0-9]+"\n\t\t\t\(uuid "[^"]+"\)\n\t\t\)\n)+',pinlines,blk,count=1)
s=s[:k]+blk+s[j+1:]
n=max(len(left),len(right)); top=round(((n+1)*2.54/2)/2.54)*2.54
nets={'R9':'PROGRAMN','T9':'INITN','P9':'DONE','N9':'CCLK','N10':'CFG_0','P10':'CFG_1','R10':'CFG_2','T10':'JTAG_TCK','T11':'JTAG_TMS','R11':'JTAG_TDI','M10':'JTAG_TDO','T8':'FLASH_IO0','T7':'FLASH_IO1','M7':'FLASH_IO2','N7':'FLASH_IO3','N8':'FLASH_CS_N'}
add=''
def r2(v): return round(v,2)
for side,lst in (('L',left),('R',right)):
    for i,(f,b) in enumerate(lst):
        y=r2(Y0-(top-2.54*(i+1)))
        px=r2(X0-25.4) if side=='L' else r2(X0+25.4)
        if b in nets:
            ex=r2(px-5.08) if side=='L' else r2(px+5.08)
            ang,just=(180,'\n\t\t\t(justify right)') if side=='L' else (0,'\n\t\t\t(justify left)')
            add+=f'\t(wire\n\t\t(pts\n\t\t\t(xy {px} {y}) (xy {ex} {y})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
            add+=f'\t(global_label "{nets[b]}"\n\t\t(shape bidirectional)\n\t\t(at {ex} {y} {ang})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t){just}\n\t\t)\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
        else:
            add+=f'\t(no_connect\n\t\t(at {px} {y})\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n'
k=s.rfind('\t(sheet_instances')
if k<0: k=s.rstrip().rfind(')')
s=s[:k]+add+s[k:]
open(sys.argv[1],'w').write(s); print('unit 2 wired:',sum(1 for _,b in left+right if b in nets),'nets,',sum(1 for _,b in left+right if b not in nets),'NC')
