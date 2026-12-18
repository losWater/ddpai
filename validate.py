"""Cold-launch an evolved policy, record it and verify independent playback."""
from engine import *
from concurrent.futures import ThreadPoolExecutor
import sys,csv,json,shutil,hashlib

def read(path):
    with path.open() as f:
        return [{k:int(v) for k,v in r.items()} for r in csv.DictReader(f)]

def run(d,r,mode):
    area=d/mode
    area.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,SOURCE=str(HERE),SINGLE='1')
    env.pop('PLAY',None)
    inp=None
    args=cmd(0)
    if mode=='record':
        inp=config(1,r['genes'])
        args+=['-input_directory',str(area),'-record','stage1.inp']
    elif mode=='actions':
        env['PLAY']=str(d/'record/actions.csv')
    elif mode=='native':
        args=cmd(0,'observe.lua')+['-input_directory',str(d/'record'),'-playback','stage1.inp','-exit_after_playback']
    with (area/'run.log').open('wb') as output:
        sp.run(args,cwd=area,env=env,input=inp,stdout=output,stderr=sp.STDOUT,check=True,timeout=125)
    if 'DOJ ERROR' in (area/'run.log').read_text(encoding='utf-8', errors='replace'):
        raise RuntimeError((area/'run.log').read_text(encoding='utf-8', errors='replace')[-250:])

def inspect(d,r):
    trace=read(d/'record/trace.csv')
    end=next(i for i,x in enumerate(trace) if x['stage']==1)
    rows=trace[:end+1]
    f=rows[-1]
    assert len(trace)==end+121 and all(x['frame']==i+1443 and x['continue']==0 for i,x in enumerate(trace))
    assert rows[0]['lives']==2 and rows[0]['bombs']==1 and rows[0]['score']==0
    assert f['score']==r['score'] and f['frame']==r['frame'], (r['id'],f,r['score'],r['frame'])
    assert f['kills']==r['kills'],(f['kills'],r['kills'])
    assert f['stock']==r['stock'] and f['bombs']==r['bombs'] and f['lives']==r['lives'] and f['charge']==r['charge']
    assert max(x['hit'] for x in rows)==r['hit']
    assert any(x['phase']==0xcf1f and x['transition']==1 for x in rows)
    assert trace[-1]['stage']==1 and not trace[-1]['transition']
    outs={k:[] for k in ['pickup','hyper','miss','bomb_drop','B_press','break']}
    for a,b in zip(rows,rows[1:]):
        n=b['frame']
        if a['stock']<b['stock']:outs['pickup'].append([n,b['stock']-a['stock']])
        if a['active']==0 and b['active']==1:outs['hyper'].append([n,b['used']])
        if a['lives']>b['lives']:outs['miss'].append(n)
        if a['bombs']>b['bombs']:outs['bomb_drop'].append([n,a['bombs'],b['bombs'],b['p1']])
        if a['button2']==0 and b['button2']:outs['B_press'].append(n)
        if a['hit']>b['hit'] and a['hit']>=40:outs['break'].append([n,a['hit']])
    firstpeak=next(x['frame'] for x in rows if x['hit']==r['hit'])
    summary=dict(id=r['id'],entry=f,highest_hit=r['hit'],hit_frame=firstpeak,events=outs,checks=len(trace),
        firing=[sum(x['fire']==k for x in rows) for k in (0,1,2)])
    return trace,summary

def compare(d,trace,summary):
    for mode in ('native','actions'):
        other=read(d/mode/'trace.csv')
        assert len(other)==len(trace),(mode,len(other),len(trace))
        for a,b in zip(trace,other):
            if any(a[k]!=b[k] for k in b):raise ValueError((mode,a,b))
        for name in ['events.csv','life.csv']:
            assert (d/'record'/name).read_bytes()==(d/mode/name).read_bytes(),(mode,name)
        summary[mode+'_matched_rows']=len(other)
    assert (d/'record/actions.csv').read_bytes()==(d/'actions/actions.csv').read_bytes()
    summary['inp_sha256']=hashlib.sha256((d/'record/stage1.inp').read_bytes()).hexdigest()
    (d/'verified.json').write_text(json.dumps(summary,indent=2))
    return summary

def verify(r,base):
    d=base.resolve()/str(r['id'])
    if (d/'verified.json').exists():return json.loads((d/'verified.json').read_text())
    run(d,r,'record')
    trace,summary=inspect(d,r)
    with ThreadPoolExecutor(2) as pool:list(pool.map(lambda mode:run(d,r,mode),['native','actions']))
    return compare(d,trace,summary)
if __name__=='__main__':
    r=json.loads(Path(sys.argv[1]).read_text())
    print(verify(r,Path(sys.argv[2])),flush=True)
