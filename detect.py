"""Read-only evaluation. The training process never imports this file."""
import csv
from collections import defaultdict

def laser(file):
 events=[v for v in csv.DictReader(open(file)) if 2450<=int(v['frame'])<=2590]
 pcs=defaultdict(set);ticks={};hits=defaultdict(list);kills=[]
 for v in events:
    k=int(v['frame']),v['slot']
    pcs[k].add(v['pc'])
    if v['pc']=='2868fa':ticks[k]=v
    if v['pc']=='286990':hits[k].append(v)
    if v['pc']=='286304' and int(v['hp'])>=32768 and float(v['left'])+float(v['right'])<80 and float(v['up'])+float(v['down'])<80:
        kills.append(k[0])
 records=[]
 for v in events:
    if v['pc']!='2452fa' or v['hp']!='3584' or not all(float(v[x])==40 for x in ['left','right','down','up']) or not -40<=float(v['ey'])<=4:continue
    t=int(v['frame']);s=v['slot'];k=t+1,s
    if k not in ticks or pcs[t,s]&{'245306','2454f4','2455fe'}:continue
    w=ticks[k];a,b=int(w['timer']),int(w['data'])
    if w['hp']!='3584' or (a-b)%65536!=1:continue
    if 'd1' in w:
        assert int(w['d1'])&64 and int(w['d1'])&4
        assert (len(hits[k])==2 and '286934' in pcs[k]) if a==0 else not hits[k],(file,k)
    records.append((t,a,b))
 span=[t for t in kills if records and records[0][0]<t<=records[-1][0]+1]
 return dict(rings=len(records),minT=min((r[1] for r in records),default=None),win=[t+1 for t,a,b in records if a==0],small=span,allSmall=kills,sequence=records)

def gains(edits):
 return any(any(g[22:]) for g in edits)
