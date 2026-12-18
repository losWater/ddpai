-- Single-credit stage 1 test. Read-only memory observations, inputs through P1 ports.
assert(emu.romname()=="ddpdojblk")
local cpu=manager.machine.devices[':maincpu']
local sp=cpu.spaces['program']
local function u(a) return sp:read_u16(a) end
local n=0
local kc=dofile(os.getenv('SOURCE')..'/tap.lua')(cpu,sp,function() return n end,os.getenv("SINGLE"))
local m=manager.machine
local joy=m.ioport.ports[':P1P2'].fields
local coin=m.ioport.ports[':Service'].fields["Coin 1"]
local scr=m.screens[':screen']
local function press(f,on) f:set_value(on and 1 or 0) end
local function at(x) return n>=x and n<x+6 end
local lastX,lastY=0,0
local function decide(tx,ty,avoid,laser)
 local p=u(0x8103e6)
 local x,y=u(0x8103ea)/64,448-u(0x8103e8)/64

 -- Stay on one side of an approaching item. Bullet risk still has priority.
 if avoid~=0 then
  for a=0x816e7a,0x816ffa-1,64 do
   if u(a)&0x803f==0x800c then
    local ix,iy=u(a+4)/64,448-u(a+2)/64
    if avoid==1 and iy>100 and iy<438 then
     tx=ix;ty=math.max(142,iy); break
    elseif avoid~=1 and iy>235 and iy<450 and math.abs(ix-tx)<58 then
     tx=math.max(32,math.min(192,ix+avoid))
    end
   end
  end
 end
 local dx,dy=0,0
 if p&0x8000~=0 then
  local threats={}
  if p&0x4000==0 then
   local data=sp:read_range(0x817f8c,0x81b40b,8)
   for off=1,#data,64 do
    local flags,v,bx=string.unpack('>I2i2i2',data,off)
    if flags&0x8000~=0 then
     local ax,ay=bx/64-x,448-v/64-y
     if ax*ax+ay*ay<15625 then
      local dv,du=string.unpack('>i2i2',data,off+30)
      threats[#threats+1]={ax,ay,du/64,-dv/64}
     end
    end
   end
  end
  local speed=laser and 2.35 or 3.84
  local high=-1e12
  for a=-1,1 do for b=-1,1 do
    local k=(a*b==0) and speed or speed*.707
    local vx,vy=a*k,b*k
    local sx,sy=x+lastX,y+lastY
    local ex,ey=sx+vx*4,sy+vy*4
    local cost=math.abs(ex-tx)+math.abs(ey-ty)*1.1
    if ex<20 or ex>204 or ey>423 then cost=cost+120 end
    for _,t in ipairs(threats) do
      local rx,ry=t[1]-lastX+t[3],t[2]-lastY+t[4]
      local qx,qy=t[3]-vx,t[4]-vy
      local dt=math.min(9,math.max(1,-(rx*qx+ry*qy)/(qx*qx+qy*qy+0.0001)))
      local dist=(rx+dt*qx)^2+(ry+dt*qy)^2
      cost=cost+(dist<100 and 12000 or 8500)/(dist+2)/(1+0.35*dt)
    end
    if -cost>high then high=-cost dx,dy=a,b end
  end end
  local v=speed*(dx*dy==0 and 1 or .707)
  lastX,lastY=dx*v,dy*v
 else lastX,lastY=0,0 end
 return dx,dy
end

local root=assert(os.getenv("SOURCE"))
local seed=assert(io.open(root.."/route.csv","r"))
local original={}
for z in seed:lines() do
 local t,x,y=z:match("^(%d+),([%-0-9]+),([%-0-9]+)")
 original[tonumber(t)]={tonumber(x),tonumber(y)}
end
seed:close()
local function bcd(a) return assert(tonumber(string.format("%x",a))) end
local function score() return bcd(sp:read_u32(0x81b440))*10+u(0x81b44c)*1000000000 end
local function act(x,y,fire,b)
 press(joy["P1 Left"],x==-1)
 press(joy["P1 Right"],x==1)
 press(joy["P1 Up"],y==-1)
 press(joy["P1 Down"],y==1)
 press(joy["P1 Button 1"],fire==1)
 press(joy["P1 Button 3"],fire==0)
 press(joy["P1 Button 2"],b==1)
end
local single=os.getenv("SINGLE")
local playback=os.getenv("PLAY")
local input=playback and assert(io.open(playback,"r"))
local moves=single and assert(io.open("actions.csv","w"))
local trace=single and assert(io.open("trace.csv","w"))
if trace then trace:write("frame,stage,score,lives,bombs,stock,active,used,continue,bomb_flag,phase,transition,p1,x64,y64,hit,queued,charge,dx,dy,fire,button2,kills,chain,cap,bees,timer\n") end
local job,patches,peak,nb,nh,ns,nd,prevb,prevh,prevl,prior,chainlast
local saved,restore,pending,arrived,rootframe={},nil,nil,nil,1443
local positions={}
positions[2230]=true
for _,f in ipairs({2410,2580,2740,2880,3000,3120,3240,3330,3380}) do positions[f]=true end
-- Before input for f: include every policy with any effect on frames before f.
local function key(f)
 local t={tostring(f)}
 for _,g in ipairs(patches) do
   if g[1]<f then t[#t+1]=g[1]..','..math.min(f,g[2])..','..table.concat(g,',',3) end
 end
 return table.concat(t,';')
end
local function copy(t) return {table.unpack(t)} end
local function readall(file)
 local h=assert(io.open(file,'r'));local v=h:read('a');h:close();return v
end
local serial=0
local function trim()
 local count,old,drop=0,math.huge,nil
 for k,obj in pairs(saved) do
   count=count+1
   if obj.n~=2230 and obj.used<old then old=obj.used;drop=k end
 end
 if count>40 then saved[drop]=nil end
end
local function readjob(line)
 local id,common,parameters=line:match("^(%d+) (%d+) (.*)$")
 assert(id,"bad task")
 job=tonumber(id)
 patches={}
 for token in parameters:gmatch("[^;]+") do
  local a={}
  for v in token:gmatch("[%-0-9]+") do a[#a+1]=tonumber(v) end
  assert(#a==6 or ((#a==21 or #a==22 or #a==25) and a[3]==7),token)
  patches[#patches+1]=a
 end
 return tonumber(common)
end
-- Learned policy. The blind and masked variants have zero gain on the gauge.
-- These equations only decide B when Hyper stock is available.

local function vote(bias,timeWeight,gaugeWeight,age)
 local raw=gaugeWeight==0 and 0 or u(0x81b5c0)
 return bias + timeWeight*age + gaugeWeight*raw >= 0
end
local stocked,epoch,ordinal,beeStart,firstB,lastB,beeFrame,beeCount=0,0,0,0,0,0,0,0
local features=dofile(root..'/features.lua')(sp)
local cut=tonumber(os.getenv('HORIZON') or '24000')
local allow_release=not os.getenv('NO_RELEASE')
local function choose()
 local release=false
 local fire,tx,ty,seek,b,mode=0,106,355,-38,0,n<2700 and 0 or 1
 local held=u(0x81b65c)
 if held>0 and stocked==0 then epoch=n;ordinal=ordinal+1 end
 stocked=held
 local bee=nil
 for a=0x817dc6,0x817f7d,44 do
  if (u(a)&0x807f)==0x8004 then bee=a; break end
 end
 if bee and beeStart==0 then beeStart=n elseif not bee then beeStart=0 end
 for _,g in ipairs(patches) do
  if n>=g[1] and n<g[2] then
   if g[3]==0 then fire=g[4]
   elseif g[3]==1 then mode=1;tx=g[4];ty=g[5];seek=g[6]
   elseif g[3]==2 then
    if held==0 then b=1 end
   elseif g[3]==3 then mode=2;tx=g[4];ty=g[5]
   elseif g[3]==5 then
    if held>0 and u(0x81b63e)==0 then
     local age=n-epoch
     if vote(g[4],g[5],g[6],age) then b=1 end

    end
   elseif g[3]==8 and allow_release then
    if g[4]+g[5]*(u(0x81b5de)-15)+g[6]*(u(0x81b5c0)-30)>0 then release=true end
   elseif g[3]==7 then
    mode=1;seek=0;tx,ty,fire=features.apply(n,g,fire)
   elseif g[3]==6 and bee then
    local age=n-beeStart
    local bx=(u(bee+4)+32768)%65536-32768
    local by=(u(bee+2)+32768)%65536-32768
    bx=bx/64; by=448-by/64
    if age>=g[4] and age<g[5] then
     mode=1;seek=0;tx=math.max(14,math.min(210,bx+g[6]));ty=math.min(415,math.max(94,by))
    elseif g[6]~=0 and age<g[4] and math.abs(bx-tx)<60 then
     mode=1;seek=0;tx=math.max(14,math.min(210,bx+(g[6]>0 and 66 or -66)))
    end
   end
  end
 end
 if release then fire=2 end
 local x,y
 if mode==1 then x,y=decide(tx,ty,seek,fire==1)
 else
  if mode==0 then x,y=table.unpack(original[n]) else x,y=tx,ty end
  local v=3.84*(x*y==0 and 1 or .707)
  lastX,lastY=x*v,y*v
 end
 return x,y,fire,b
end
local function send(...)
 io.stdout:write("RES ",table.concat({...}," "),"\n")
 io.stdout:flush()
end
local audit=dofile(root..'/cacheaudit.lua')(cpu,sp,function() return n end)
local pos={}
local fact=nil
local track=not single and assert(io.open('paths.csv','a'))
local function emit(status)
 audit.close(job)
 fact:close();fact=nil
 for i=#pos+1,594 do pos[i]=-1 end
 track:write(job,',',table.concat(pos,','),'\n');track:flush()

 send(job,status,n,score(),peak,u(0x8130be),sp:read_u8(0x81040a),u(0x81b65c),u(0x81b64a),nb,nh,ns,nd,rootframe,kc.value(),firstB,lastB,beeFrame,beeCount,pos[149],pos[150],pos[297],pos[298],pos[445],pos[446],pos[593],pos[594])
end
local function tick()
 if pending=="prime" then
  pending="load";emu.pause();return
 elseif pending=="load" then
  assert(m.paused and m:buffer_load(restore.buf))
  n=restore.n;kc.reset(restore.kills)
  stocked,epoch,ordinal,beeStart,firstB,lastB,beeFrame,beeCount=table.unpack(restore.policy)
  lastX,lastY,peak,nb,nh,ns,nd,prevb,prevh,prevl,prior,chainlast=table.unpack(restore.info)
  if n>2230 then
   pos=copy(restore.pos)
   fact=assert(io.open('detail'..job..'.csv','w'))
   fact:write(restore.details)
   audit.resume(job,restore.events)
  end
  restore=nil;pending=nil;emu.unpause()
 elseif pending=="save" then
  assert(m.paused)
  serial=serial+1
  local k=key(n)
  saved[k]={used=serial,policy={stocked,epoch,ordinal,beeStart,firstB,lastB,beeFrame,beeCount},kills=kc.value(),buf=m:buffer_save(),n=n,info={lastX,lastY,peak,nb,nh,ns,nd,prevb,prevh,prevl,prior,chainlast}}
  if n>2230 then
   fact:flush();audit.flush()
   saved[k].pos=copy(pos)
   saved[k].details=readall('detail'..job..'.csv')
   saved[k].events=readall('contact'..job..'.csv')
  end
  trim()
  pending=nil;emu.unpause()
 else
  n=n+1
  if n<1443 then
   press(joy["P1 Down"],at(240))
   press(joy["P1 Left"],at(1020))
   press(joy["P1 Button 1"],at(275) or (n>=1000 and n<1250 and n%24<6))
   press(coin,at(700) or at(900))
   press(joy["1 Player Start"],at(950) or at(1100))
   press(joy["P1 Button 3"],n>1250)
   press(joy["P1 Button 2"],false)
   return
  end
  if n==1443 then
   assert(sp:read_u8(0x81040a)==1 and u(0x8130be)==2)
   peak,nb,nh,ns,nd,prevb,prevh,prevl,prior,chainlast=0,0,0,0,0,1,0,2,{0,0,0,0},0
   if not input then
    local line=io.stdin:read("l")
    if not line then m:exit();return end
    readjob(line)
   end
  end
  if not single and positions[n] then pending="save";emu.pause();return end
 end
 if n>=2230 and n<=3414 then
  audit.tick(job or 1)
  if n==2230 then
   if not single then assert(score()==380890 and kc.value()==52 and u(0x8103e8)==28672-23534) end
   pos={}
   if not single then
     fact=assert(io.open('detail'..job..'.csv','w'))
     fact:write('frame,score,kills,lives,bombs,active,x64,y64,hit,chain,bees,timer,fireprev,dxprev,dyprev\n')
   end
  end
  if fact then
   fact:write(table.concat({n,score(),kc.value(),u(0x8130be),sp:read_u8(0x81040a),u(0x81b63e),u(0x8103ea),28672-u(0x8103e8),bcd(u(0x81b5da)),u(0x81b5c0),u(0x817f80),u(0x81b5de),prior[3],prior[1],prior[2]},','),'\n')
  end
  if (n-2230)%4==0 then
   pos[#pos+1]=u(0x8103ea)
   pos[#pos+1]=28672-u(0x8103e8)
  end
 end
 local lives,bombs,stock,hyp=u(0x8130be),sp:read_u8(0x81040a),u(0x81b65c),u(0x81b63e)
 if hyp==1 and prevh==0 then nh=nh+1;lastB=n;if firstB==0 then firstB=n end end
 if u(0x817f80)>0 and u(0x817f80)>beeCount then beeCount=u(0x817f80);beeFrame=n end
 if bombs<prevb and u(0x8103e6)~=0 then nb=nb+1 end
 if lives<prevl or lives==65535 and prevl~=65535 then nd=nd+1 end
 if stock>chainlast then ns=ns+stock-chainlast end
 chainlast=stock
 prevl,prevh,prevb=lives,hyp,bombs
 peak=math.max(peak,bcd(u(0x81b5da)))
 local stage=u(0x813092)
 local status=stage==1 and 1 or (lives==65535 and 2 or (n>=cut and 3 or 0))
 if not single and status~=0 then
  emit(status)
  local line=io.stdin:read("l")
  if not line or line=="q" then m:exit();return end
  readjob(line)
  for f,_ in pairs(positions) do
   if not restore or f>restore.n then
     local match=saved[key(f)]
     if match then restore=match end
   end
  end
  serial=serial+1;restore.used=serial
  rootframe=restore.n
  pending="prime"
  act(table.unpack(restore.info[11]))
  return
 end
 local dx,dy,fire,b
 if input then
  local z=assert(input:read("l"))
  local k,x,y,a,v=z:match("^(%d+),([%-0-9]+),([%-0-9]+),(%d),(%d)$")
  assert(tonumber(k)==n)
  dx,dy,fire,b=tonumber(x),tonumber(y),tonumber(a),tonumber(v)
 else dx,dy,fire,b=choose() end
 act(dx,dy,fire,b)
 prior={dx,dy,fire,b}
 if single then
  moves:write(table.concat({n,dx,dy,fire,b},",").."\n")
  trace:write(table.concat({n,stage,score(),lives,bombs,stock,hyp,u(0x81b654),u(0x81b49a),u(0x811f72),u(0x8130f8),u(0x8130d2),u(0x8103e6),u(0x8103ea),448*64-u(0x8103e8),bcd(u(0x81b5da)),bcd(sp:read_u32(0x81b4c0))*10,u(0x81b64a),dx,dy,fire,b,kc.value(),u(0x81b5c0),u(0x81b5b2),u(0x817f80),u(0x81b5de)},",").."\n")
  if status==1 and not arrived then arrived=n end
  if (arrived and n>=arrived+120) or status>1 then m:exit() end
 end
end
local failed=false
hook=emu.add_machine_frame_notifier(function()
 if failed then return end
 local ok,err=pcall(tick)
 if not ok then failed=true;io.stderr:write("DOJ ERROR ",tostring(err),"\n");m:exit() end
end)
stop=emu.add_machine_stop_notifier(function() audit.close(job or 1);kc.close();features.close();
 if moves then moves:close();trace:close() end
 if input then input:close() end
end)
