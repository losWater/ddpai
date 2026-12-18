import subprocess as sp,os,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
from transport import locate, collect
exe,rom=locate()
start=1443
seed=[[2100,2150,0,1,0,0],[2500,2650,0,1,0,0]]
columns='id status frame score hit lives bombs stock charge bomb_est activations pickups misses cache kills firstH lastH lastBee beeCount x1 y1 x2 y2 x3 y3 x4 y4'.split()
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
        return sp.Popen(cmd(script=os.environ.get("SIM_SCRIPT","cache.lua")),cwd=folder,env=dict(os.environ,SOURCE=str(HERE)),stdin=sp.PIPE,stdout=sp.PIPE,stderr=log,bufsize=0)
