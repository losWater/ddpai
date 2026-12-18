local function measure()
local cpu=manager.machine.devices[':maincpu']
local sp=cpu.spaces.program
local st=cpu.state
local n=0
local function u(a) return sp:read_u16(a) end
local function l(a) return sp:read_u32(a) end
local function sy(a) return 448*64-((u(a)+32768)%65536-32768) end
local function sx(a) return (u(a)+32768)%65536-32768 end
local function dump(out,...)
 out:write(table.concat({...},','),'\n')
end
local wr=io.open('contact.csv','w')
local fr=io.open('bounds.csv','w')
local obj=io.open('target.csv','w')
local ar=0x811892;local self=0x8103e6
wr:write('frame,pc,slot,flags,ex,ey,up,down,right,left,hp,data,px,py,rx,ry,ru,rd,rr,rl,hyper,chain,timer,auraPower,beamPower,d0,d1,d2,d3\n')
fr:write('frame,player,px,py,flags,rx,ry,up,down,right,left,power,beam,hyper,hit,chain,timer\n')
obj:write('frame,kind,owner,slot,part,flags,ex,ey,up,down,right,left,hp,px,py,hit,chain,timer\n')
local function contact(a,d,m)
 if n<1443 then return end
 local pc=st.PC.value
 local t=a-(a-0x81459c)%32
 if a==0x81b5de then
   if pc~=0x2868fa and pc~=0x2868ee and pc~=0x286934 then return end
   t=st.A6.value
 elseif (a-0x81459c)%32==0 then
   if pc<0x2452f0 or pc>0x245600 then return end
 elseif (a-0x81459c)%32==24 then
   if pc~=0x245306 and pc~=0x2454f4 and pc~=0x2455fe then return end
 else return end
 dump(wr,n+1,string.format('%x',pc),string.format('%x',t),u(t),sx(t+4),sy(t+2),u(t+16),u(t+18),u(t+20),u(t+22),u(t+24),d,sx(self+4),sy(self+2),sx(ar+4),sy(ar+2),u(ar+16),u(ar+18),u(ar+20),u(ar+22),u(0x81b63e),u(0x81b5c0),u(0x81b5de),u(ar+24),u(0x811ef2+14),st.D0.value&65535,st.D1.value&65535,st.D2.value&65535,st.D3.value&65535)
end
local t1=sp:install_write_tap(0x81459c,0x815e9b,'contact',contact)
local t2=sp:install_write_tap(0x81b5de,0x81b5df,'ticks',contact)
local function tick(f)
 n=f
 if f<1443 then return end
 dump(fr,f,u(self),sx(self+4),sy(self+2),u(ar),sx(ar+4),sy(ar+2),u(ar+16),u(ar+18),u(ar+20),u(ar+22),u(ar+24),u(0x811ef2),u(0x81b63e),string.format('%x',u(0x81b5da)),u(0x81b5c0),u(0x81b5de))
 for o=0x81332c,0x81454b,80 do
  if u(o)~=0 and (u(o+12)==0x8000 or u(o+12)==0x8801 or u(o+12)==0xd81 or u(o+12)==0x8901) then
   local p=l(o+6)
   if p>=0x81459c and p<0x815e9c then
    for i=0,math.min(15,u(o+4)) do
     local t=p+32*i
     if u(t)>=32768 then
      dump(obj,f,string.format('%x',u(o+12)),string.format('%x',o),string.format('%x',t),i,u(t),sx(t+4),sy(t+2),u(t+16),u(t+18),u(t+20),u(t+22),u(t+24),sx(self+4),sy(self+2),string.format('%x',u(0x81b5da)),u(0x81b5c0),u(0x81b5de))
     end
    end
   end
  end
 end
end
return {tick=tick,h1=t1,h2=t2,close=function() wr:close();fr:close();obj:close() end}
end
return measure()
