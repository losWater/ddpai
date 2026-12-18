-- Raw 1P timer as a linear input. Zero coefficient preserves the earlier behaviour.
return function(sp)
 local function u(a) return sp:read_u16(a) end
 local function signed(v) return ((v+32768)%65536-32768)/64 end
 local out=os.getenv('SINGLE') and not os.getenv('PLAY') and io.open('features.csv','w')
 if out then out:write('frame,slot,x,y,width,height,hp,tx,ty,fire,timer_input,x_gain,y_gain,fire_gain\n') end
 local fixed=tonumber(os.getenv("FIXED_OBS") or "")
 local function apply(n,g,fire)
  local obs=(fixed or u(0x81b5de))-15
  local x,y,tx,ty=u(0x8103ea)/64,signed(28672-u(0x8103e8)),g[4],g[5]
  local best,bx,by,bw,bh,bhp,slot=-math.huge
  if g[7]==1 then
   for o=0x81332c,0x81454b,80 do
    if u(o)~=0 then
     local p=sp:read_u32(o+6)
     if p>=0x81459c and p<0x815e9c and (p-0x81459c)%32==0 then
      for i=0,math.min(15,u(o+4)) do
       local a=p+i*32
       if a<0x815e9c and u(a)>=32768 and u(a+24)<32768 then
        local ex,ey=signed(u(a+4)),signed(28672-u(a+2))
        local l,r,t,b=ex-u(a+22)/64,ex+u(a+20)/64,ey-u(a+16)/64,ey+u(a+18)/64
        if r>=0 and l<=224 and b>=0 and t<=448 and r>l and b>t then
         local cx,cy,w,h,hp=(l+r)/2,(t+b)/2,r-l,b-t,u(a+24)
         local z=g[8]*w+g[9]*h+g[10]*math.sqrt(hp)+g[11]*cy/4+g[12]*math.abs(cx-x)/2
         if z>best then best,bx,by,bw,bh,bhp,slot=z,cx,cy,w,h,hp,a end
        end
       end
      end
     end
    end
   end
  end
  tx=tx+(g[23] or 0)*obs/4
  ty=ty+(g[24] or 0)*obs/4
  if slot then
   tx=tx+(bx-112)*g[13]/100
   ty=ty+(by-224)*g[14]/100
   if g[15]~=0 then
    local s=g[16]+g[17]*bw+g[18]*bh+g[19]*math.sqrt(bhp)+g[20]*math.abs(bx-x)+g[21]*math.abs(by-y)/2+(g[22] or 0)*u(0x81b5c0)+(g[25] or 0)*obs*2
    fire=s>0 and 1 or 0
   end
  end
  if g[6]~=2 and (not slot or g[15]==0) then fire=g[6] end
  tx=math.max(0,math.min(224,tx));ty=math.max(0,math.min(448,ty))
  if out then out:write(table.concat({n,slot or 0,bx or 0,by or 0,bw or 0,bh or 0,bhp or 0,tx,ty,fire,obs+15,g[23] or 0,g[24] or 0,g[25] or 0},','),'\n') end
  return tx,ty,fire
 end
 return {apply=apply,close=function() if out then out:close() end end}
end
