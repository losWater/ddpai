from duel import *
def match(v):
 j=v['id']
 def mapped(d):
    out={}
    for k,t in kills(HERE/'duel'/d,j).items():
        # An enemy can draw a different collision box index in the second run.
        assert k[:-1] not in out
        out[k[:-1]]=(t,k[-1])
    return out
 a=mapped('real');b=mapped('filled')
 out=[]
 for k in sorted(a.keys()&b.keys()):
    t,slot=a[k];u,slot2=b[k]
    if max(t,u)<=v['off'][0][0] or min(t,u)>2545:continue
    h=[f for f,_,_ in v['sequence'] if u<f<t]
    cf=[f for f,_,_ in v['fill']['sequence'] if u<f<t]
    out.append(dict(id=j,born=k[0],obj=k[4],kind=k[5],slot=slot,slot2=slot2,real=t,filled=u,delay=t-u,during=h,other=cf,diff=len(h)-len(cf)))
 return out
def dataset():
 z=duels()
 for v in z:
    v['revised']=match(v)
 return z
def counts(z):
 return [len(z),sum(bool(v['revised']) for v in z),sum(any(p['delay']>0 for p in v['revised']) for v in z),sum(any(p['during'] for p in v['revised']) for v in z),sum(any(p['diff']>0 for p in v['revised']) for v in z),sum(len(v['sequence'])>v['fill']['rings'] for v in z)]
def dedup(z):
 ix={}
 for v in z:ix.setdefault(v['prefix'],v)
 return list(ix.values())
if __name__=='__main__':
 z=dataset();print('cases, paired, later, during, net during, more total',counts(z),counts(dedup(z)))
 print([(p['id'],p['obj'],p['delay'],p['during'],p['other']) for v in z for p in v['revised'] if p['during']][:8])
