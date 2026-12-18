from results import *
from duel import duels
from validate import read
import shutil

def picks(rs):
 out=choices(rs)
 ix={r['id']:r for r in rs}
 g=[v for v in duels() if v['id'] in ix and ix[v['id']]['frame']==B and ix[v['id']]['lives']>=1 and any(p['through'] for p in v['pairs'])]
 if g:
    top=high([ix[v['id']] for v in g])
    out.setdefault(top['id'],[]).append('小敌机延后击破且期间蹭环')
    rich=max(g,key=lambda v:(max(len(p['through']) for p in v['pairs']),ix[v['id']]['score']))
    out.setdefault(rich['id'],[]).append('延后期间接触最多')
 return out

def buttons(d,r):
 raw=read(d/'native/buttons.csv');ctrl=read(d/'record/trace.csv')
 checked=off=0
 for a,v in zip(raw[1:],ctrl):
    if A<=v['frame']<B:
        assert a['frame']==v['frame']+1
        assert (a['A'],a['C'])==(v['fire']==1,v['fire']==0)
        off+=not (a['A'] or a['C']);checked+=1
 assert checked==B-A and off==r['offCount']

def trial(r,mode):
 j=r['id'];d=HERE/'checks'/str(j)
 dest=d/mode;dest.mkdir(exist_ok=True)
 file=dest/'result.json'
 if file.exists():return
 env=dict(os.environ,SINGLE='1',SOURCE=str(HERE),HORIZON=str(B))
 args=cmd(0)+['-input_directory',str(dest),'-record','stage1.inp']
 inp=config(1,basegenes+r['edits'])
 moves=read(d/'record/trace.csv')
 if mode=='filled':
    fb={int(k):int(v) for k,v in csv.reader(open(d/'record/fallback.csv'))}
    path=dest/'input.csv'
    assert len(fb)==r['offCount']
    with path.open('w') as f:
        for a in moves:
            n=a['frame'];fire=fb.get(n,a['fire']);assert fire in (0,1)
            print(n,a['dx'],a['dy'],fire,a['button2'],sep=',',file=f)
    env['PLAY']=str(path);inp=None
 else:env['NO_RELEASE']='1'
 with open(dest/'run.log','w') as log:
    sp.run(args,env=env,cwd=dest,input=inp,stdout=log,stderr=sp.STDOUT,check=True,timeout=180)
 frames=read(dest/'trace.csv')
 assert frames[-1]['frame']==B or frames[-1]['lives']==65535
 assert frames[:r['off'][0][0]-1443]==moves[:r['off'][0][0]-1443]
 for a,b in zip(moves,frames):
    assert b['fire']!=2
    if mode=='filled':
        assert all(a[k]==b[k] for k in ('dx','dy','button2'))
        if a['fire']!=2:assert a['fire']==b['fire']
 last=frames[-1];z=laser(dest/'contact1.csv')
 res=dict(id=j,mode=mode,score=last['score'],end=last['frame'],lives=last['lives'],hit=max(a['hit'] for a in frames),firstBee=next((a['frame'] for a in frames if a['bees']),0),breakAt=next((b['frame'] for a,b in zip(frames,frames[1:]) if A<b['frame'] and (a['hit']>b['hit'] or a['chain'] and not b['chain'])),0),**z)
 if mode=='filled' and r['before'] and Path(f'duel/{j}.json').exists():
    v=json.load(open(f'duel/{j}.json'))['fill']
    assert v['sequence']==list(map(list,z['sequence']))
 file.write_text(json.dumps(res))
 print(j,mode,r['score'],res['score'],r['rings'],res['rings'],flush=True)

def ensure(rs,ids):
 index={r['id']:r for r in rs}
 todo=[j for j in ids if not Path(f'checks/{j}/verified.json').exists() or not Path(f'checks/{j}/record/fallback.csv').exists()]
 if todo:
    print('verify',todo,flush=True)
    for j in todo:
        p=Path(f'checks/{j}/verified.json')
        if p.exists():p.rename(p.with_suffix('.previous'))
    sp.run([sys.executable,'verify.py',*map(str,todo)],check=True)
 jobs=[]
 with ThreadPoolExecutor(3) as pool:
    for j in ids:
        r=index[j];d=Path(f'checks/{j}')
        buttons(d,r)
        if r['off']:
            for key in ('filled','adapt'):
                jobs.append(pool.submit(trial,r,key))
    for p in jobs:p.result()
if __name__=='__main__':
 if sys.argv[1:]==['watch']:
    for n in [4600,5700,6000]:
        while True:
            rs=get()
            if len(rs)>=n and (n!=6000 or len(duels())==sum(r['before'] for r in rs)):break
            time.sleep(12 if n==6000 else 90)
        ids=picks(rs)
        print(n,ids,flush=True);ensure(rs,ids)
 else:ensure(get(),list(map(int,sys.argv[1:])))
 print('done',flush=True)
