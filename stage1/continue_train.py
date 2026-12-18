"""Timed, asynchronous evolutionary policy search. Fitness = score, no proxy bonuses."""
from engine import *
from queue import Queue, Empty
mailbox=Queue()
import json,random,sys,math,datetime as dt
from copy import deepcopy
from collections import Counter

seconds=float(sys.argv[1]); count=int(sys.argv[2]); out=Path(sys.argv[3]).resolve()
out.mkdir(exist_ok=False,parents=True)
rng=random.Random(20261213)
R=rng.random; I=rng.randint; C=rng.choice
def gene(p):
    # Every controllable frame is reachable. Bias the proposal distribution
    # toward combat, without using any intermediate game state in fitness.
    t=I(1443,11850) if R()<.31 else I(1480,7620)
    z=R()
    w=C([10,16,24,35,48,65,90,125,175,240,360,500,750])
    if z<.41:
        f=C([1,1,1,1,0,2])
        if f==2:w=I(4,70)
        return [[t,t+w,0,f,0,0]]
    if z<.66:
        return [[t,t+w,1,I(20,205),I(175,425),C([0,0,1,1,-38,40])]]
    if z<.76:
        return [[t,t+I(1,30),3,I(-1,1),I(-1,1),0]]
    if z<.86:return [[t,t+I(2,9),2,1,0,0]]
    a=I(1443,7700); b=I(a,9900)
    g=[[a,11000,1,C([106,112,122,94]),C([355,310,335]),1]]
    if R()<.83:g.append([b,11950,4,1,0,0])
    return g
def mutate(p):
    q=deepcopy(p)
    for _ in range(C([1,1,1,1,1,2,2,3,4])):
        z=R()
        if q and z<.14:q.pop(rng.randrange(len(q)))
        elif q and z<.38:
            a=C(q);shift=C([1,3,7,15,28,60,120,240])*C([-1,1])
            if R()<.5:
                a[0]=max(1443,min(a[1]-1,a[0]+shift))
            else:a[1]=max(a[0]+1,min(14500,a[1]+shift))
            if a[2]==1 and R()<.6:a[3]=I(25,200);a[4]=I(145,415)
        else:q+=gene(p)
    return q[-75:]
starttime=time.monotonic();epoch=time.time()
def elapsed():return time.monotonic()-starttime
def save(name,val):
    path=out/name
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(val,ensure_ascii=False,indent=2))
    tmp.replace(path)
def message(*args): print(round(elapsed(),2),*args,flush=True)
def status(done=False):
    save('status.json',dict(start=epoch,deadline=epoch+seconds,seconds=elapsed(),done=done,
        attempts=num,completed=completed,results=dict(stats),best=best,best_clear=clear,frames=frames))
log=(out/'trials.jsonl').open('w',buffering=1)
init=[seed,seed+[[2400,2450,0,1,0,0]],seed+[[1443,11600,4,1,0,0],[2700,11600,1,106,355,1]],
      seed+[[2750,3270,0,1,0,0]],seed+[[1443,11300,4,1,0,0],[4800,8500,1,106,355,1],[2800,3070,0,1,0,0]],
      seed+[[2700,10200,1,106,355,1],[3500,10200,4,1,0,0],[2700,6500,0,1,0,0]],
      seed+[[4000,4006,2,1,0,0]],seed+[[3830,5790,0,1,0,0]],[]]
num=completed=frames=0;best=clear=None;stats=Counter(); parents=[];seen=set();procs={}
# Warm-start a new, independently timed search from an archived population.
if len(sys.argv)>4:
    old=Path(sys.argv[4]).resolve()
    prev=json.loads((old/'status.json').read_text())
    assert prev['done']
    num=prev['attempts']
    rng.seed(2026121300+num)
    archive={}
    with (old/'trials.jsonl').open() as logs:
        for line in logs:
            rec=json.loads(line)
            seen.add(str(rec['genes']))
            archive.setdefault(rec['score'],rec)
    parents=sorted(archive.values(),key=lambda x:-x['score'])[:24]
    assert parents[0]['score']==prev['best']['score']
    save('warm_start.json',dict(source=old.name,offset=num,parents=parents))
    init=[]
    message('warm start',num,parents[0]['id'],parents[0]['score'])
def propose():
    if init: return 0,init.pop(0)
    if len(sys.argv)>4 and num==prev['attempts']:
        return parents[0]['id'],deepcopy(parents[0]['genes'])
    for _ in range(500):
        if not parents or R()<.06:
            p=C([seed,[]]);pid=0
        else:
            z=R()
            parent=parents[0] if z<.49 else C(parents[:6] if z<.82 else parents)
            p=parent['genes'];pid=parent['id']
            if R()<.12 and len(parents)>2:
                mid=I(1600,9600)
                p=[a for a in p if a[0]<mid]+[a for a in C(parents)['genes'] if a[0]>=mid]
        g=mutate(p)
        if str(g) not in seen:return pid,g
    return 0,gene([])
def send(i):
    global num
    v=procs[i]
    pid,g=propose()
    num+=1
    seen.add(str(g))
    try:
        v['p'].stdin.write(config(num,g,v.get('g')))
    except BrokenPipeError:
        message('replace broken worker',i)
        stop(v['p'])
        v['p']=launch(out/('worker%d'%i))
        collect(v['p'],mailbox)
        v['p'].stdin.write(config(num,g))
    v.update(g=g,t=elapsed(),idx=num,parent=pid)
def create(i):
    p=launch(out/('worker%d'%i))
    collect(p,mailbox)
    procs[i]=dict(p=p)
    send(i)
def progress(v,i,fields):
    global best,clear,completed,frames,parents
    r=dict(zip(columns,map(int,fields)))
    if len(r)!=len(columns) or r['id']!=v['idx']:raise RuntimeError(str(fields))
    r.update(worker=i,elapsed=round(elapsed(),5),runtime=round(elapsed()-v['t'],5),parent=v['parent'],genes=v['g'])
    completed+=1
    stats[r['status']]+=1
    frames+=r['frame']-r['cache']
    log.write(json.dumps(r,separators=(',',':'))+'\n')
    if best is None or r['score']>best['score']:
        best=r; save('best.json',r)
        message('HIGH',r['id'],r['score'],r['hit'],r['status'],r['misses'],r['activations'])
    if r['status']==1 and (not clear or r['score']>clear['score']):
        clear=r; save('best_clear.json',r)
    if not any(x['score']==r['score'] for x in parents):
        parents=sorted(parents+[r],key=lambda a:-a['score'])[:24]
    if completed%25==0:message('count',completed,stats,frames)
    status()
def stop(p):
    if p.poll() is None:
        p.terminate()
        try:p.wait(3)
        except sp.TimeoutExpired:p.kill();p.wait()
try:
    status()
    for i in range(count):create(i)
    while elapsed()<seconds:
        try:
            proc,line=mailbox.get(timeout=max(0,min(2,seconds-elapsed())))
        except Empty:
            proc=None
        if proc is not None:
            i=next((k for k,v in procs.items() if v['p'] is proc),None)
            if i is None:continue  # A stale result from a worker we replaced.
            v=procs[i]
            if line.startswith(b'RES '):
                if elapsed()>seconds:break
                progress(v,i,line.split()[1:])
                if elapsed()<seconds:send(i)
            elif not line:
                raise RuntimeError(f"MAME worker {i} exited. Check {out}/worker{i}/mame.log")
        for i,v in list(procs.items()):
            if elapsed()-v['t']>140:
                raise TimeoutError(f"No result from worker {i}. Check {out}/worker{i}/mame.log")
    status(True);message('done',completed,stats)
finally:
    for v in procs.values():stop(v['p'])
    for v in procs.values():
        try:v['p'].wait(3)
        except sp.TimeoutExpired:v['p'].kill();v['p'].wait()
    log.close()
