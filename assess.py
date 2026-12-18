"""Only applied to completed simulations. Never imported by train.py."""
from train import *
import csv,collections,hashlib
def paths(d):
 ans={}
 for file in (d/'paths.previous.csv',d/'paths.csv'):
    if not file.exists():continue
    with file.open() as stream:
        for row in csv.reader(stream):
            if len(row)==595:ans[int(row[0])]=list(map(int,row[1:]))
 return ans
def contacts(f):
 rows=[a for a in csv.DictReader(open(f)) if 2450<=int(a['frame'])<=2590]
 events=collections.defaultdict(set)
 ticks={}
 for a in rows:
    k=int(a['frame']),a['slot']
    events[k].add(a['pc'])
    if a['pc']=='2868fa':ticks[k]=a
 streaks={};found=[];raw=0
 for a in rows:
    t,s=int(a['frame']),a['slot']
    if a['pc']!='2452fa' or int(a['hp'])!=3584 or any(float(a[k])!=40 for k in ['left','right','down','up']) or not -40<=float(a['ey'])<=4:continue
    raw+=1
    b=ticks.get((t+1,s))
    if not b or b['hp']!='3584' or (int(b['timer'])-int(b['data']))%65536!=1 or events[t,s].intersection(['245306','2454f4','2455fe']):continue
    streaks[t,s]=streaks.get((t-2,s),0)+1
    found.append(a)
 key=max(streaks,key=streaks.get) if streaks else (0,'')
 k=streaks.get(key,0)
 return dict(raw=raw,edge=len(found),streak=k,slot=key[1],first=key[0]-2*k+2 if k else 0,last=key[0],ringOnly=sum('2454e8' not in events[int(a['frame']),a['slot']] for a in found))
def measure(d,r,xy):
 j=r['id'];p=xy[j];ys=p[1::2]
 out=dict(r,**contacts(d/f'contact{j}.csv'),minY=min(ys)/64,finalY=ys[-1]/64,tailY=min(ys[-9:])/64,route=hashlib.sha256(str(p).encode()).hexdigest()[:16])
 out['chainTest']=out['streak']>=3
 out['clean']=r['misses']==0 and r['lives']==2 and r['bomb_est']==0
 out['back']=out['tailY']>=224 and out['clean']
 out['safe']=out['chainTest'] and out['back']
 return out
def load(root='run'):
 rs=[]
 for d in sorted(Path(root).glob('[0-5]')):
    rows=[json.loads(x) for x in open(d/'scores.jsonl') if x.strip().endswith('}')]
    xy=paths(d)
    for r in rows:rs.append(measure(d,r,xy))
 return rs
def stats(rs):
 if not rs:return {}
 b=max(rs,key=order)
 return dict(n=len(rs),any=sum(bool(r['edge']) for r in rs),repeat=sum(r['chainTest'] for r in rs),alive=sum(r['chainTest'] and r['clean'] for r in rs),safe=sum(r['safe'] for r in rs),distinct=len({r['route'] for r in rs if r['safe']}),best=[b['id'],b['score'],b['kills'],b['hit'],b['streak']])
if __name__=='__main__':
 rs=load()
 print(stats(rs))
 for r in sorted([r for r in rs if r['chainTest']],key=lambda v:(v['safe'],v['clean'],v['value']),reverse=True)[:8]:
    print(*[r[k] for k in ['id','score','kills','hit','misses','streak','first','last','tailY','safe']])
