"""No training imports this module. Read finished rollouts and record diagnostic outcomes."""
from status import *
from detect import laser,gains
MID=2822
def review(r,d):
 j=r['id']
 c=contacts(d/f'contact{j}.csv')
 trace=(d/f'detail{j}.csv').read_text().splitlines()[1:]
 rows=[tuple(map(int,l.split(','))) for l in trace]
 assert rows[0][:3]==(A,380890,52) and rows[-1][0]==r['frame'] and rows[-1][1]==r['score']==r['value'] and rows[-1][2]==r['kills']
 assert r['frame']==B or (r['status']==2 and r['frame']<B)
 assert len(rows)==r['frame']-A+1
 extra=laser(d/f'contact{j}.csv')
 assert extra['rings']==c['edge']
 f,g=c['first'],c['last']
 falls=[b[0] for a,b in zip(rows,rows[1:]) if b[8]<a[8] or b[9]==0<a[9]]
 breaks=falls[0] if falls else 0
 # Find the first interval in the lower half lasting 30 frames after the streak.
 ret=0;ticks=0
 if g:
    for a in rows[g-A+1:]:
        ticks=ticks+1 if a[7]>=224*64 else 0
        if ticks==30:ret=a[0]-29;break
 clean=all(a[3]==2 and a[4]==1 and not a[5] for a in rows)
 clean10=all(a[3]==2 and a[4]==1 and not a[5] for a in rows[:MID-A+1])
 repeat=c['streak']>=3
 safe=repeat and clean and ret>0
 safe10=repeat and clean10 and min(a[7] for a in rows[MID-A-31:MID-A+1])>=224*64
 safe20=safe and min(a[7] for a in rows[-32:])>=224*64
 held=bool(safe and (not breaks or breaks>ret+29))
 active=bool(ret and all(any(a<=i<b for a,b,*_ in r['edits']) for i in range(g,ret+1)))
 halfway=rows[min(len(rows)-1,MID-A)];span=rows[:MID-A+1]
 def digest(items):return hashlib.sha256(str(items).encode()).hexdigest()[:20]
 firstBee=next((a[0] for a in rows if a[10]),0)
 # The line tagged f+1 contains the command applied at f.
 stop=[]
 for a in rows[1:]:
    assert a[-3] in (0,1,2)
    if a[-3]!=2:continue
    n=a[0]-1
    if stop and n==stop[-1][1]+1:stop[-1][1]=n
    else:stop.append([n,n])
 lastRing=max((v[0] for v in extra['sequence']),default=0)
 return dict(r,**c,**extra,off=stop,offCount=sum(y-x+1 for x,y in stop),early=bool(stop and stop[0][0]<2544),before=bool(stop and stop[0][0]<lastRing),timerWeights=gains(r['edits']),repeat=repeat,clean=clean,clean10=clean10,ret=ret,active=active,
    safe=safe,held=held,safe10=safe10,safe20=safe20,held10=bool(safe10 and (not breaks or breaks>MID)),held20=bool(safe and not breaks),
    breakAt=breaks,score10=halfway[1],kills10=halfway[2],hit10=halfway[8],endhit=rows[-1][8],
    firstBee=firstBee,beeHit=rows[firstBee-A][8] if firstBee else 0,
    yMin=min(a[7] for a in rows)/64,
    prefix=digest([a[-3:] for a in rows[1:2591-A]]),route=digest([a[-3:] for a in rows[1:]]),
    firstX=rows[f-A][6]/64 if f else None,firstY=rows[f-A][7]/64 if f else None)
def scan():
 path=HERE/'metrics.jsonl'
 path.touch()
 seen={r['id'] for r in map(json.loads,path.open())}
 with path.open('a',buffering=1) as log:
    for d in sorted(Path('run').glob('[0-5]')):
        for l in (d/'scores.jsonl').read_text().splitlines():
            if not l.endswith('}'):continue
            r=json.loads(l)
            if r['id'] in seen:continue
            v=review(r,d)
            log.write(json.dumps(v,separators=(',',':'))+'\n')
            seen.add(r['id'])
 return len(seen)
def get():
 rs=[json.loads(l) for l in open('metrics.jsonl') if l.strip().endswith('}')]
 rs.sort(key=lambda r:r['id'])
 for r in rs:r['root']=r['seed']
 return rs
def totals(rs):
 if not rs:return {}
 b=high(rs)
 return dict(n=len(rs),any=sum(bool(r['edge']) for r in rs),repeat=sum(r['repeat'] for r in rs),safe=sum(r['safe'] for r in rs),held=sum(r['held'] for r in rs),safe10=sum(r['safe10'] for r in rs),held10=sum(r['held10'] for r in rs),held20=sum(r['held20'] for r in rs),best=[b['id'],b['score'],b['streak']])
def show(rs):
 print(totals(rs))
 for key in ['repeat','safe','held','held10','held20']:
    g=[r for r in rs if r[key]]
    if g:
        v=high(g);print(key,len(g),len({r['prefix'] for r in g}),[v[k] for k in 'id score streak hit10 endhit breakAt ret active root'.split()])
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='watch':
    while True:
        done=Path('run/done').exists()
        n=scan()
        print(n,flush=True)
        if done:assert n==6000;break
        time.sleep(20)
 else:
    rs=get()
    for branch in ('normal','ring'):
        rows=[r for r in rs if r['branch']==branch]
        if rows:print(branch,totals(rows))
