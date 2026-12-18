-- Single-credit stage 1 test. Read-only memory observations, inputs through P1 ports.
assert(emu.romname()=="ddpdojblk")
local cpu=manager.machine.devices[':maincpu']
local sp=cpu.spaces['program']
local function u(a) return sp:read_u16(a) end
local n=0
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
    if ex<20 or ex>204 or ey>423 or ey<85 then cost=cost+120 end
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
local seed=assert(io.open(root.."/../route.csv","r"))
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
if trace then trace:write("frame,stage,score,lives,bombs,stock,active,used,continue,bomb_flag,phase,transition,p1,x64,y64,hit,queued,charge,dx,dy,fire,button2\n") end
local job,patches,peak,nb,nh,ns,nd,prevb,prevh,prevl,prior,chainlast
local saved,restore,pending,arrived,rootframe={},nil,nil,nil,1443
local positions={}
for k=1443,13000,1150 do positions[k]=true end
local function readjob(line)
 local id,common,parameters=line:match("^(%d+) (%d+) (.*)$")
 assert(id,"bad task")
 job=tonumber(id)
 patches={}
 for token in parameters:gmatch("[^;]+") do
  local a={}
  for v in token:gmatch("[%-0-9]+") do a[#a+1]=tonumber(v) end
  assert(#a==6,token)
  patches[#patches+1]=a
 end
 return tonumber(common)
end
local function choose()
 local fire,tx,ty,seek,b,mode=0,106,355,-38,0,n<2700 and 0 or 1
 for _,g in ipairs(patches) do
  if n>=g[1] and n<g[2] then
   if g[3]==0 then fire=g[4]
   elseif g[3]==1 then mode=1;tx=g[4];ty=g[5];seek=g[6]
   elseif g[3]==2 then b=1
   elseif g[3]==3 then mode=2;tx=g[4];ty=g[5]
   elseif g[3]==4 then
    if u(0x81b65c)>=g[4] and u(0x81b63e)==0 then b=1 end
   end
  end
 end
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
local function emit(status)
 send(job,status,n,score(),peak,u(0x8130be),sp:read_u8(0x81040a),u(0x81b65c),u(0x81b64a),nb,nh,ns,nd,rootframe)
end
local function tick()
 if pending=="prime" then
  pending="load";emu.pause();return
 elseif pending=="load" then
  assert(m.paused and m:buffer_load(restore.buf))
  n=restore.n
  lastX,lastY,peak,nb,nh,ns,nd,prevb,prevh,prevl,prior,chainlast=table.unpack(restore.info)
  restore=nil;pending=nil;emu.unpause()
 elseif pending=="save" then
  assert(m.paused)
  saved[n]={buf=m:buffer_save(),n=n,info={lastX,lastY,peak,nb,nh,ns,nd,prevb,prevh,prevl,prior,chainlast}}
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
 local lives,bombs,stock,hyp=u(0x8130be),sp:read_u8(0x81040a),u(0x81b65c),u(0x81b63e)
 if hyp==1 and prevh==0 then nh=nh+1 end
 if bombs<prevb and u(0x8103e6)~=0 then nb=nb+1 end
 if lives<prevl or lives==65535 and prevl~=65535 then nd=nd+1 end
 if stock>chainlast then ns=ns+stock-chainlast end
 chainlast=stock
 prevl,prevh,prevb=lives,hyp,bombs
 peak=math.max(peak,bcd(u(0x81b5da)))
 local stage=u(0x813092)
 local status=stage==1 and 1 or (lives==65535 and 2 or (n>=24000 and 3 or 0))
 if not single and status~=0 then
  emit(status)
  local line=io.stdin:read("l")
  if not line or line=="q" then m:exit();return end
  local common=readjob(line)
  for key,obj in pairs(saved) do
   if key>common then saved[key]=nil
   elseif not restore or restore.n<key then restore=obj end
  end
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
  trace:write(table.concat({n,stage,score(),lives,bombs,stock,hyp,u(0x81b654),u(0x81b49a),u(0x811f72),u(0x8130f8),u(0x8130d2),u(0x8103e6),u(0x8103ea),448*64-u(0x8103e8),bcd(u(0x81b5da)),bcd(sp:read_u32(0x81b4c0))*10,u(0x81b64a),dx,dy,fire,b},",").."\n")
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
stop=emu.add_machine_stop_notifier(function()
 if moves then moves:close();trace:close() end
 if input then input:close() end
end)
