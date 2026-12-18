"""Rerun early ring cases twice from an identical saved state, only filling released buttons."""
from results import *
from validate import read
from detect import laser
import train,shutil
END=2592
def kills(d,j):
 spawns=collections.defaultdict(list)
 for row in csv.reader(open(d/f'life{j}.csv')):
    if row[1]=='26371e':spawns[row[2]].append((int(row[0]),row[3],row[5],row[6]))
 small=set()
 for v in csv.DictReader(open(d/f'contact{j}.csv')):
    if v['pc']=='286304' and int(v['hp'])>=32768 and float(v['left'])+float(v['right'])<80 and float(v['up'])+float(v['down'])<80:
        small.add((int(v['frame']),v['slot']))
 found={}
 for e in csv.DictReader(open(d/f'events{j}.csv')):
    t=int(e['frame'])
    if (t,e['slot']) not in small:continue
    obj=e['object'];spawn=[s for s in spawns[obj] if s[0]<=t]
    if not spawn:continue
    key=(*spawn[-1],obj,e['kind'],e['pc'],e['slot'])
    assert key not in found
    found[key]=t
 return found
def paired_case(r,live,locked):
 j=r['id'];before=kills(live,j);after=kills(locked,j)
 fires=read(live/f'detail{j}.csv');alt=read(locked/f'detail{j}.csv')
 assert len(fires)==len(alt)==END-A+1
 raw=HERE/'run'/str(r['worker'])
 assert (raw/f'detail{j}.csv').read_bytes().startswith((live/f'detail{j}.csv').read_bytes())
 assert (raw/f'contact{j}.csv').read_bytes()==(live/f'contact{j}.csv').read_bytes()
 for a,b in zip(fires,alt):
    assert (a['dxprev'],a['dyprev'])==(b['dxprev'],b['dyprev']) and b['fireprev']!=2
    if a['fireprev']!=2:assert a['fireprev']==b['fireprev']
 pairs=[]
 first=r['off'][0][0]
 for key in sorted(before.keys() & after.keys()):
    t,u=before[key],after[key]
    if max(t,u)<=first:continue
    if min(t,u)>2545:continue
    through=[f for f,_,_ in r['sequence'] if u<f<t and first<f]
    pairs.append(dict(born=key[0],obj=key[4],slot=key[7],kind=key[5],real=t,filled=u,delay=t-u,through=through))
 z=laser(locked/f'contact{j}.csv')
 return dict(id=j,pairs=pairs,fill=z,off=r['off'],sequence=r['sequence'],prefix=r['prefix'])
def wave(rs):
 root=HERE/'duel'
 root.mkdir(exist_ok=True)
 for d in ('real','filled'):(root/d).mkdir(exist_ok=True)
 todo=[r for r in rs if r['before'] and not (root/f"{r['id']}.json").exists()]
 if not todo:return
 print('rechecking',len(todo),flush=True)
 os.environ.update(HORIZON=str(END),SIM_SCRIPT='duel.lua')
 train.B=END
 real=Agent(root/'real');os.environ['LOCK']='1';lock=Agent(root/'filled');del os.environ['LOCK']
 try:
    for r in todo:
        j=r['id'];real.play(j,r['edits'])
        shutil.copy(root/f'real/fill{j}.csv',root/'filled')
        lock.play(j,r['edits'])
        v=paired_case(r,root/'real',root/'filled')
        (root/f'{j}.json').write_text(json.dumps(v))
 finally:
    real.stop();lock.stop();train.B=B
    del os.environ['SIM_SCRIPT'];del os.environ['HORIZON']
def duels():
 return [json.loads(p.read_text()) for p in sorted(Path('duel').glob('*.json'))]
def summary():
 z=duels()
 print('total',len(z),'unique prefixes',len({v['prefix'] for v in z}),'delayed',sum(any(p['delay']>0 for p in v['pairs']) for v in z),'matched',sum(bool(v['pairs']) for v in z),'during',sum(any(p['through'] for p in v['pairs']) for v in z),'changed ring count',sum(len(v['sequence'])!=v['fill']['rings'] for v in z),flush=True)
if __name__=='__main__':
 if sys.argv[1:]==['watch']:
    for n in [200,1500,3000,4500,5500,6000]:
        while True:
            rs=get()
            if len(rs)>=n:break
            time.sleep(15 if n==6000 else 90)
        wave(rs);summary()
    print('done')
 elif sys.argv[1:]:wave([r for r in get() if str(r['id']) in sys.argv[1:]]);summary()
 else:summary()
