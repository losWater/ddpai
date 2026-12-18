-- Isolated replay instrumentation. Only writes diagnostic files.
return function(cpu,sp,now)
 local st=cpu.state
 local function u(a) return sp:read_u16(a) end
 local function sy(a) return ((28672-u(a)+32768)%65536-32768)/64 end
 local function sx(a) return ((u(a)+32768)%65536-32768)/64 end
 local out,count,low,top,valid=nil,0,999,0,0
 local function contact(a,d,m)
  if not out or now()<2449 or now()>2590 then return end
  local pc=st.PC.value
  local t=a-(a-0x81459c)%32
  if a==0x81b5de or a==0x81b5da then
   if pc~=0x2868fa and pc~=0x286934 and pc~=0x286304 and pc~=0x286990 and pc~=0x2863b6 then return end
   t=st.A6.value
  elseif (a-0x81459c)%32==0 then
   if pc~=0x2452fa and pc~=0x2454e8 then return end
  elseif (a-0x81459c)%32==24 then
   if pc~=0x245306 and pc~=0x2454f4 and pc~=0x2455fe then return end
  else return end
  out:write(table.concat({now()+1,string.format('%x',pc),string.format('%x',t),sx(t+4),sy(t+2),u(t+16)/64,u(t+18)/64,u(t+20)/64,u(t+22)/64,u(t+24),d,sx(0x8103ea),sy(0x8103e8),u(0x81b5de),string.format('%x',u(0x81b5da)),u(0x81b5c0),st.D1.value&255,string.format('%x',st.A5.value)},','),'\n')
 end
 local t1=sp:install_write_tap(0x81459c,0x815e9b,'contact',contact)
 local t2=sp:install_write_tap(0x81b5da,0x81b5df,'ticks',contact)
 local function tick(id)
  if now()<1870 then return end
  if not out then
   out=assert(io.open('contact'..id..'.csv','w'))
   out:write('frame,pc,slot,ex,ey,up,down,right,left,hp,data,px,py,timer,hit,chain,d1,object\n')
   count,low,top,valid=0,999,0,0
  end
  local y=sy(0x8103e8)
  if u(0x8103e6)>=32768 and y>=0 and y<=448 then
   low=math.min(y,low);valid=valid+1
   if y<85 then top=top+1 end
  end
 end
 local function close(id)
  if out then
   out:close();out=nil
   local f=assert(io.open('loc'..id..'.csv','w'));f:write(low,',',top,',',valid,'\n');f:close()
  end
 end
 local function resume(id,text)
  assert(not out)
  out=assert(io.open('contact'..id..'.csv','w'));out:write(text)
  count,low,top,valid=0,999,0,0
 end
 return {resume=resume,flush=function() out:flush() end,t1=t1,t2=t2,tick=tick,close=close}
end
