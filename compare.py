from evaluate import *
def branch(rs,kind):
 return [r for r in rs if r['branch']==kind]
def paired(rs):
 n=min(sum(r['worker']==w for r in rs) for w in range(6))
 return [r for r in rs if r['iteration']<=n],n
def leaders(rs):
 inc=[max(s['score'] for s in seeds[i::2]) for i in (0,1)]
 y=inc+[inc[1]]
 chron=[tuple(y)]
 rs,n=paired(rs)
 rounds=collections.defaultdict(list)
 for r in rs:rounds[r['iteration']].append(r)
 for i in range(1,n+1):
    for r in rounds[i]:
        k=r['worker']%2
        y[k]=max(y[k],r['score'])
        if k and r['repeat']:y[2]=max(y[2],r['score'])
    chron.append(tuple(y))
 return chron
def selection(rs):
 ordinary=branch(rs,'normal');ring=branch(rs,'ring')
 out={}
 def add(rows,label):
    if rows:
        r=high(rows)
        if r['id'] not in out:out[r['id']]=label
 add(ordinary,'普通组最佳')
 add(ring,'蹭环组最佳')
 add([r for r in ring if r['repeat']],'蹭环组保留动作')
 add([r for r in ring if r['held'] and r['active']],'自主撤回保连')
 add([r for r in ordinary if r['repeat']],'普通组发现蹭环')
 add([r for r in ring if r['held20']],'蹭环组蹭环且全程保连')
 add([r for r in ordinary if r['held20']],'普通组蹭环且全程保连')
 add([r for r in rs if not r['breakAt'] and r['clean']],'全程保连')
 return out
def check(ids):
 todo=[str(j) for j in ids if not Path(f'checks/{j}/verified.json').exists()]
 if todo:
    print('verify',todo,flush=True)
    sp.run([sys.executable,'verify.py',*todo],check=True)
def summary(rs):
 match,n=paired(rs)
 print('rounds',n,'new routes evaluated',len(rs))
 for tag in ['normal','ring']:
    g=branch(rs,tag)
    print(tag,totals(g))
    print('best with ring',[(r['id'],r['score'],r['streak'],r['active'],r['breakAt']) for r in sorted([r for r in g if r['repeat']],key=lambda r:-r['score'])[:2]])
 history=leaders(match)
 print('matched budgets',history[-1], 'led count',sum(y>x for x,y,z in history),sum(z>x for x,y,z in history))
 print(selection(rs))
if __name__=='__main__':
 if len(sys.argv)>1:
    for count in [2000,4500,6000]:
        while True:
            rs=get()
            if len(rs)>=count:break
            time.sleep(6 if count==6000 else 30)
        summary(rs)
        picks=selection(rs)
        if count==6000:check(picks)
        else:check(list(picks)[:3])
    print('done',flush=True)
 else:summary(get())
