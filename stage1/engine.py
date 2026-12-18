import subprocess as sp,os,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
import sys
sys.path.append(str(HERE.parent))
from transport import locate, collect
exe,rom=locate()
start=1443
seed=[[2100,2150,0,1,0,0],[2500,2650,0,1,0,0]]
columns='id status frame score hit lives bombs stock charge bomb_est activations pickups misses cache'.split()
def config(idx,p,q=None):
    common=1443
    if q is not None:
        from itertools import zip_longest
        common=min([12000]+[v[0] for a,b in zip_longest(p,q) if a!=b for v in (a,b) if v is not None])
    return ('%d %d '%(idx,common)+';'.join(','.join(map(str,g)) for g in p)+'\n').encode()
def cmd(skip=10,script='engine.lua'):
    return [exe,'ddpdojblk','-rompath',rom,'-noreadconfig','-skip_gameinfo','-nonvram_save','-noautoframeskip','-frameskip',str(skip),'-video','none','-sound','none','-nothrottle','-autoboot_script',str(HERE/script)]
def launch(folder):
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'mame.log').open('ab') as log:
        return sp.Popen(cmd(),cwd=folder,env=dict(os.environ,SOURCE=str(HERE)),stdin=sp.PIPE,stdout=sp.PIPE,stderr=log,bufsize=0)
if __name__=='__main__':
    p=launch(Path('testing')); prev=None
    for n,g in enumerate([seed,seed+[[4600,5000,0,1,0,0],[6100,6104,2,0,0,0]],seed,[[1443,11000,0,1,0,0]]]):
        p.stdin.write(config(n,g,prev));prev=g
        print(p.stdout.readline(),flush=True)
    p.stdin.close();p.wait(5)
