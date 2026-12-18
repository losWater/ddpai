from compare import *
def best6(rs):
 return [high([r for r in rs if r['worker']==w]) for w in range(6)]
def choices(rs):
 out={}
 def add(r,label):out.setdefault(r['id'],[]).append(label)
 for b,name in [('normal','普通组'),('ring','蹭环组')]:
    g=branch(rs,b)
    add(high(g),name+'最高分')
    off=[r for r in g if r['off']]
    if off:add(high(off),name+'停火最高分')
 for attr,label in [('before','停火后碰环最高分'),('win','无敌期双倍 HIT')]:
    g=[r for r in rs if r[attr] and r['frame']==B and r['lives']>=1]
    if g:add(high(g),label)
 g=[r for r in rs if r['before'] and r['frame']==B and r['lives']>=1]
 if g:add(min(g,key=lambda r:(r['minT'],-r['score'],r['id'])),'停火后碰环最低计时')
 return out
def stats(rs):
 z=[r for r in rs if r['rings']]
 return dict(n=len(rs),off=sum(bool(r['off']) for r in rs),early=sum(r['early'] for r in rs),ring=len(z),before=sum(r['before'] for r in z),contacts=sum(r['rings'] for r in z),minT=min((r['minT'] for r in z),default=None),win=sum(len(r['win']) for r in z),best=high(rs)['score'] if rs else 0)
def progress(rs):
 for tag in ('normal','ring'):print(tag,stats(branch(rs,tag)))
 if len({r['worker'] for r in rs})==6:
    print('leaders',[(r['id'],r['score'],r['offCount'],r['rings']) for r in best6(rs)])
    print('cases',choices(rs))
if __name__=='__main__':progress(get())
