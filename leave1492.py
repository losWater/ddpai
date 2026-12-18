from results import *
from validate import read
def trial(key):
 root=HERE/'checks/1492'
 d=root/('leave'+str(key));d.mkdir(exist_ok=True)
 with open(d/'input.csv','w') as f:
    for row in csv.reader(open(root/'record/actions.csv')):
        t,x,y,a,b=map(int,row)
        if (t==2271 and key&1) or (2376<=t<=2384 and key&2):
            assert a==2
            a=1
        print(t,x,y,a,b,sep=',',file=f)
 with open(d/'run.log','w') as log:
    sp.run(cmd(0)+['-input_directory',str(d),'-record','stage1.inp'],cwd=d,env=dict(os.environ,SINGLE='1',HORIZON=str(B),SOURCE=str(HERE),PLAY=str(d/'input.csv')),stdout=log,stderr=sp.STDOUT,check=True,timeout=180)
 ev=laser(d/'contact1.csv')
 deaths=[int(r['frame']) for r in csv.DictReader(open(d/'events.csv')) if r['kind']=='07' and r['object']=='813f5c' and 2365<int(r['frame'])<2591]
 rows=read(d/'trace.csv');assert rows[-1]['frame']==B
 result=dict(key=key,kill=deaths,score=rows[-1]['score'],pos=[[r['frame'],r['x64']/64,r['y64']/64] for r in rows if r['frame'] in [2376,2385,2465,2514,2530]],**ev)
 (d/'result.json').write_text(json.dumps(result))
 print(key,deaths,ev['rings'],result['pos'][-1],result['score'],flush=True)
if __name__=='__main__':
 while not (HERE/'checks/1492/verified.json').exists():time.sleep(5)
 with ThreadPoolExecutor(2) as pool:list(pool.map(trial,[1,2,3]))
