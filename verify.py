from assess import *
from validate import run,read
import shutil
def prepare():
 s=(HERE/'engine.lua').read_text().replace('local n=0',"local monitor=dofile(os.getenv('SOURCE')..'/monitor.lua')\nlocal n=0").replace('  n=n+1','  n=n+1;monitor.tick(n)').replace('kc.close();','kc.close();monitor.close();')
 s=s.replace("local allow_release=", "local fallback=assert(io.open('fallback.csv','w'))\nlocal allow_release=").replace("if release then fire=2 end","if release then fallback:write(n,',',fire,'\\n');fire=2 end").replace("monitor.close();","monitor.close();fallback:close();")
 (HERE/'detailed.lua').write_text(s)
def verify(r):
 j=r['id'];d=HERE/'checks'/str(j)
 if (d/'verified.json').exists():return json.load(open(d/'verified.json'))
 z=dict(r,genes=basegenes+r['edits'])
 f=d/'record';f.mkdir(parents=True,exist_ok=True)
 args=cmd(0,'detailed.lua')+['-input_directory',str(f),'-record','stage1.inp']
 with open(f/'run.log','w') as out:
    sp.run(args,env=dict(os.environ,SINGLE='1',SOURCE=str(HERE)),cwd=f,input=config(1,z['genes']),stdout=out,stderr=sp.STDOUT,check=True,timeout=150)
 trace=read(f/'trace.csv')
 assert trace[-1]['frame']==3534 and trace[0]['frame']==1443
 rows={a['frame']:a for a in trace};end=rows[B]
 if j>0:
    raw=read(HERE/'run'/str(r['worker'])/f'detail{j}.csv')
    assert len(raw)==B-A+1
    for v in raw:
        t=v['frame']
        assert all(v[k]==rows[t][k] for k in ('score','kills','lives','bombs','active','x64','y64','hit','chain','bees','timer')), (j,t)
        assert [v[k+'prev'] for k in ['fire','dx','dy']]==[rows[t-1][k] for k in ['fire','dx','dy']],(j,t)
    for k in ['score','lives','charge','bombs','kills']:assert end[k]==r[k],(j,k,end[k],r[k])
    assert r['hit']==max(a['hit'] for a in trace if a['frame']<=B)
    assert (f/'contact1.csv').read_bytes()==(HERE/'run'/str(r['worker'])/f'contact{j}.csv').read_bytes()
    assert paths(HERE/'run'/str(r['worker']))[j]==[rows[i][k] for i in range(A,B+1,4) for k in ['x64','y64']]
 for mode in ['actions','native']:
    run(d,z,mode)
    alt=read(d/mode/'trace.csv')
    if mode=='native':alt=[a for a in alt if a['frame']<=3534]
    assert len(alt)==len(trace),(mode,len(alt),len(trace))
    for a,b in zip(trace,alt):
        assert all(a[k]==b[k] for k in b),(j,mode,a,b)
    if mode=='actions':
        for name in ['events.csv','actions.csv','life.csv','contact1.csv']:
            assert (d/mode/name).read_bytes()==(f/name).read_bytes(),(j,name)
 s=contacts(f/'contact1.csv')
 first,last=s['first'],s['last']
 ret=next((i for i in range(last+1,B-29) if min(rows[u]['y64'] for u in range(i,i+30))>=224*64),None) if last else None
 sample=range(A,B+1)
 meta=dict(id=j,checked=len(trace),end=end,extra=rows[3534],minlives=min(rows[i]['lives'] for i in sample),minTail=min(rows[i]['y64'] for i in range(B-31,B+1))/64,
    broke=[t for t in range(A+1,3535) if (rows[t]['hit']<rows[t-1]['hit'] or (rows[t]['chain']==0 and rows[t-1]['chain']>0))],
    retreat=ret,activeRetreat=bool(ret and all(any(a<=t<b for a,b,*_ in r['edits']) for t in range(last,ret+1))),
    extraSafe=all(rows[t]['lives']==2 for t in range(A,3535)),**s)
 if last:
    ts=[x for x in csv.DictReader(open(f/'target.csv')) if x['slot']==s['slot'] and first<=int(x['frame'])<=last]
    assert len(ts)==last-first+1 and len({a['owner'] for a in ts})==1 and all(a['hp']=='3584' for a in ts)
    owner=ts[0]['owner']
    slots=set(x['slot'] for x in csv.DictReader(open(f/'target.csv')) if x['owner']==owner and first<=int(x['frame'])<=last)
    beam={int(x['frame']) for x in csv.DictReader(open(f/'contact1.csv')) if x['slot'] in slots and x['pc']=='2454e8' and first<=int(x['frame'])<=last}
    meta.update(beamFrames=sorted(beam),owner=owner,slots=sorted(slots),fromHit=rows[first]['hit'],toHit=rows[last+1]['hit'],fromGauge=rows[first]['chain'],toGauge=rows[last+1]['chain'])
 (d/'verified.json').write_text(json.dumps(meta,indent=1))
 print(j,s,ret,meta['broke'],meta['extraSafe'],flush=True)
 return meta
if __name__=='__main__':
 prepare();os.environ['HORIZON']='3534'
 from evaluate import get;choices={r['id']:r for r in get()};choices.update({int(j):dict(id=int(j),edits=g) for j,g in json.load(open('controls.json')).items()})
 with ThreadPoolExecutor(2) as pool:list(pool.map(verify,[choices[int(k)] for k in sys.argv[1:]]))
