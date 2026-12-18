-- P1, Black Label VERSION B, stage 1. One HP-depleting event per identified enemy.
local terminal={
 [0x2681d6]=0x10,[0x26884c]=0x11,[0x269d1c]=0x05,[0x26a314]=0x07,
 [0x26a616]=0x08,[0x26a892]=0x09,[0x26ad5a]=0x0b,[0x26b7f8]=0x0d,
 [0x273dba]=0x80,[0x274af8]=0x82,[0x275afa]=0x85,[0x27628a]=0x88,[0x2774a4]=0x89
}
return function(cpu,sp,frame,log)
 local st=cpu.state
 local function l(a) return sp:read_u32(a) end
 local function u(a) return sp:read_u16(a) end
 local out=log and assert(io.open('events.csv','w'))
 local count=0
 if out then out:write('frame,kind,object,slot,pc,hp,x64,y64\n') end
 local life=log and assert(io.open('life.csv','w'))
 local alive=sp:install_write_tap(0x81332c,0x81454b,'spawn',function(a,d,mask)
  if not life or frame()<1400 or (a-0x81332c)%80~=0 then return end
  life:write(string.format('%d,%x,%x,%x,%x,%x,%x,%x,%x,%x,%x,%x\n',frame()+1,st.PC.value,a,d,mask,st.D0.value&255,st.D1.value&255,u(a+12),l(a+76),l(a+6),u(a+4),u(a)))
 end)
 local tap=sp:install_write_tap(0x81b5aa,0x81b5ad,'kills',function(a,d,mask)
  if a~=0x81b5ac or frame()<1443 or st.A0.value~=0x81b4c4 then return end
  local s=st.SP.value
  local k=l(s)
  if (k~=0x286332 and k~=0x2863fc) or l(s+4)~=0x286180 or u(0x813092)~=0 then return end
  local p,o,pc=st.A6.value,st.A5.value,l(s+8)
  if life then life:write(string.format("%d,0,%x,%x,%x,%x,%x\n",frame()+1,o,pc,p,u(p+24),u(o+12))) end
  local cls=terminal[pc]
  if not cls or l(s+12)~=0x26353a or u(p+24)<32768 then return end
  local t=u(o+12)>>8
  if t~=cls and not (cls==7 and t==0x27) then return end
  count=count+1
  if out then out:write(string.format('%d,%02x,%x,%x,%x,%d,%d,%d\n',frame()+1,t,o,p,pc,u(p+24)-65536,((u(p+4)+32768)%65536-32768),28672-((u(p+2)+32768)%65536-32768))) end
 end)
 return {begin=function(j)
    life=assert(io.open('life'..j..'.csv','w'))
    out=assert(io.open('events'..j..'.csv','w'))
    out:write('frame,kind,object,slot,pc,hp,x64,y64\n')
 end,finish=function() life:close();life=nil;out:close();out=nil end,alive=alive,tap=tap,value=function()return count end,reset=function(c) count=c end,close=function()if out then out:close();life:close() end end}
end
