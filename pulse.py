from results import *
from validate import read
from detect import laser
from pathlib import Path
def trial(ticks):
 root=HERE/'checks/5397'
 d=root/('pulse'+''.join(map(str,ticks)));d.mkdir(exist_ok=True)
 with open(d/'input.csv','w') as f:
    for row in csv.reader(open(root/'record/actions.csv')):
        t,x,y,a,b=map(int,row)
        if t in (2519,2520):a=2 if t in ticks else 1
        print(t,x,y,a,b,sep=',',file=f)
 s=(HERE/'engine.lua').read_text().replace('local n=0',"local monitor=dofile(os.getenv('SOURCE')..'/monitor.lua')\nlocal n=0").replace('  n=n+1','  n=n+1;monitor.tick(n)').replace('kc.close();','kc.close();monitor.close();')
 (d/'observe_pulse.lua').write_text(s)
 with open(d/'run.log','w') as log:
    sp.run(cmd(0,str(d/'observe_pulse.lua'))+['-input_directory',str(d),'-record','stage1.inp'],cwd=d,env=dict(os.environ,SINGLE='1',HORIZON=str(B),SOURCE=str(HERE),PLAY=str(d/'input.csv')),stdout=log,stderr=sp.STDOUT,check=True,timeout=180)
 ev=laser(d/'contact1.csv');state=read(d/'bounds.csv')
 no=[r['frame'] for r in state if 2519<=r['frame']<=2545 and r['flags']<32768]
 deaths=[int(r['frame']) for r in csv.DictReader(open(d/'events.csv')) if r['kind']=='05' and r['object']=='813b9c' and 2500<int(r['frame'])<2591]
 rows=read(d/'trace.csv');assert rows[-1]['frame']==B
 res=dict(off=list(ticks),ringOff=no,kill=deaths,score=rows[-1]['score'],**ev)
 (d/'result.json').write_text(json.dumps(res))
 print(ticks,deaths,ev['rings'],no[:1],no[-1:],res['score'],flush=True)
if __name__=='__main__':
 with ThreadPoolExecutor(2) as pool:list(pool.map(trial,[(),(2519,),(2520,),(2519,2520)]))
