"""Independent searches on identical starts. Selection uses only the final game score.
Each lineage retains its own score-ranked archive."""
from engine import *
import json,random,sys
from queue import Empty
from concurrent.futures import ThreadPoolExecutor
A,B=2230,3414
basegenes=json.loads((HERE/'train.json').read_text())['213']+[[4900,24000,5,1,0,0]]
def value(r):return r['score']
def order(r):return value(r)
def fresh(q):
 rr=q.randint
 a=rr(A,B-24);b=min(B,a+rr(25,400))
 if q.random()<.28:a=rr(A,A+130);b=rr(a+80,B)
 return [a,b,7,rr(0,224),rr(0,448),rr(0,2),1,*[rr(-10,10) for _ in range(5)],rr(-120,120),rr(-120,120),rr(0,1),rr(-750,750),*[rr(-10,10) for _ in range(9)]]
def mutate(src,q):
 p=[g[:] for g in src]
 h=fresh(q)
 if not p or (len(p)<7 and q.random()<.34):return p+[h]
 g=q.choice(p)
 for j in q.sample([0,1,3,4,5,*range(7,25)],q.randint(1,6)):
    if j in (5,14) or q.random()<.22:g[j]=h[j]
    else:g[j]+=q.choice([-1,1])*q.randint(1,([74,74,0,46,88,1,0,5,5,5,5,5,50,50,1,300,5,5,5,5,5,5,5,5,5][j]))
 g[0]=min(B-12,max(A,g[0]));g[1]=min(B,max(g[0]+12,g[1]))
 g[3]=min(224,max(0,g[3]));g[4]=min(448,max(0,g[4]))
 return p
class Agent:
 def __init__(self,d):
    self.p=launch(d)
    self.log=d/"mame.log"
    self.inbox=collect(self.p)
 def play(self,i,edits):
    p=self.p
    p.stdin.write(config(i,basegenes+edits,basegenes))
    deadline=time.monotonic()+120
    while True:
        try: _,line=self.inbox.get(timeout=max(0,deadline-time.monotonic()))
        except Empty: raise TimeoutError(f"MAME timeout, job {i}. See {self.log}") from None
        if not line: raise RuntimeError(f"MAME exited, job {i}. See {self.log}")
        if line.startswith(b'RES '):break
    r=dict(zip(columns,map(int,line.split()[1:])))
    assert r['id']==i and len(r)==len(columns) and ((r['frame']==B and r['status']==3) or (r['status']==2 and r['frame']<=B))
    return dict(r,edits=edits,value=value(r))
 def stop(self):
    if self.p.poll() is None:
        try:self.p.stdin.write(b'q\n');self.p.wait(5)
        except (OSError, sp.TimeoutExpired):self.p.kill();self.p.wait()
    self.p.stdin.close()
seeds=json.loads((HERE/'seeds.json').read_text())
def move_child(src,q):
 p=src['edits']
 if len(p)>1 and q.random()<.10:
    i=q.randrange(len(p));return [g[:] for k,g in enumerate(p) if k!=i]
 if q.random()<.08:
    g=[v[:] for v in p];g[q.randrange(len(g))]=fresh(q);return g
 return mutate(p,q)
def new_release(q):
 start=q.randrange(A,B)
 length=round(2**q.uniform(0,7))
 a,b,c=1,0,0
 if q.random()<.5:
    a,b,c=q.randint(-120,120),q.randint(-10,10),q.randint(-5,5)
 return [start,min(start+length,B),8,a,b,c]
def child(src,q):
 # Use the same motion and fire policy as before, plus optional release windows.
 old=src['edits']
 m=[g[:] for g in old if g[2]!=8]
 off=[g[:] for g in old if g[2]==8]
 if q.random()<.36:
    if not off or (len(off)<5 and q.random()<.42):off.append(new_release(q))
    elif q.random()<.12:off.pop(q.randrange(len(off)))
    else:
        g=q.choice(off)
        if q.random()<.16:g[:]=new_release(q)
        else:
            delta=q.randint(-35,35)
            if q.random()<.65:g[0]+=delta
            if q.random()<.5:g[1]+=delta
            else:g[1]+=q.randint(-25,25)
            g[0]=min(B-1,max(A,g[0]));g[1]=min(B,max(g[0]+1,g[1]))
            if q.random()<.35:
                i=q.randrange(3,6);v=[35,5,3][i-3];g[i]+=q.randint(-v,v)
 else:m=move_child(dict(edits=m),q)
 return m+sorted(off)
def train(pair):
 root,worker,count=pair
 folder=root/str(worker);folder.mkdir(parents=True,exist_ok=True)
 seed=seeds[worker]
 branch='ring' if worker%2 else 'normal'
 q=random.Random(190551+worker//2)
 agent=Agent(folder);started=time.monotonic()
 inc=dict(id=-seed['id'],edits=[g+[0,0,0] for g in seed['edits']],score=seed['score'],value=seed['score'])
 pool={inc['score']:inc};seen={str(inc['edits'])}
 path=folder/'scores.jsonl'
 try:
  with path.open('a',buffering=1) as log:
   old=[json.loads(l) for l in path.read_text().splitlines()]
   for i in range(count):
    while True:
        top=sorted(pool.values(),key=order,reverse=True)
        src=inc if q.random()<.08 else top[int(q.random()**2.8*min(len(top),18))]
        edits=child(src,q)
        token=str(edits)
        if token not in seen:seen.add(token);break
    if i<len(old):
        r=old[i];assert r['edits']==edits and r['parent']==src['id']
    else:
        r=agent.play(worker*1000+i+1,edits)
        r.update(worker=worker,branch=branch,seed=seed['id'],parent=src['id'],iteration=i+1)
        log.write(json.dumps(r,separators=(',',':'))+'\n')
    pool[r['score']]=r
    if (i+1)%50==0 or i==0:
        t=max(pool.values(),key=order)
        print(worker,i+1,round(time.monotonic()-started,1),t['id'],t['score'],r['cache'],flush=True)
 finally:agent.stop()
def search(root, count, workers=6):
 if not (1<=count<=1000 and 1<=workers<=6):
    raise ValueError("Specify 1..1000 trials per pool and 1..6 simultaneous workers")
 root=Path(root).resolve()
 marker=root/'done'
 marker.unlink(missing_ok=True)
 os.environ['HORIZON']=str(B)
 starttime=time.monotonic()
 with ThreadPoolExecutor(workers) as pool:
    list(pool.map(train,[(root,i,count) for i in range(6)]))
 marker.write_text(str(time.monotonic()-starttime))

if __name__=='__main__':
 assert "FIXED_OBS" not in os.environ and "NO_RELEASE" not in os.environ
 search(sys.argv[1],int(sys.argv[2]))
