from assess import *
def lineage(rs):
 byid={r['id']:r for r in rs}
 for r in rs:
    s=r
    while s.get('parent') in byid:s=byid[s['parent']]
    r['root']=s.get('parent') or s['id']
def safeRank(r):return (r['value'],r['score'],-r['id'])
def high(rs):return max(rs,key=safeRank)
def summary(rs):
 lineage(rs)
 print(stats(rs))
 print('time brackets')
 for a in range(0,500,100):
    rows=[r for r in rs if a<r['iteration']<=a+100]
    if rows:print(a+1,stats(rows))
 safes=[r for r in rs if r['safe']]
 roots=collections.defaultdict(list)
 for r in safes:roots[r['root']].append(r)
 print('safe branches',len(roots))
 for k,z in sorted(roots.items(),key=lambda x:-high(x[1])['value'])[:6]:
    r=high(z);print(k,len(z),r['id'],r['score'],r['kills'],r['hit'],r['streak'],r['ringOnly'],r['parent'])
 print('top',[(i,high([r for r in rs if r['worker']==i])['id']) for i in range(6)])
if __name__=='__main__':summary(load())
