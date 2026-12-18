-- Single-credit stage 1 test. Read-only memory observations, inputs through P1 ports.
assert(emu.romname()=="ddpdojblk")
local cpu=manager.machine.devices[':maincpu']
local sp=cpu.spaces['program']
local function u(a) return sp:read_u16(a) end
local n=0
local kc=dofile(os.getenv('SOURCE')..'/tap.lua')(cpu,sp,function() return n end,true)
local m=manager.machine
local out=assert(io.open("trace.csv","w"))
local first=1443
local port=m.ioport.ports[':P1P2']
local a=port.fields['P1 Button 1'].mask
local c=port.fields['P1 Button 3'].mask
local raw=assert(io.open("buttons.csv","w"))
raw:write("frame,A,C,raw\n")
local arrived
out:write("frame,stage,score,lives,bombs,stock,active,used,continue,bomb_flag,phase,transition,p1,x64,y64,hit,queued,charge,kills,chain,cap,bees,timer\n")
local function decimal(a)
 return assert(tonumber(string.format("%x",a)))
end
local function run()
 n=n+1
 if n<first then return end
 local v=port:read()
 raw:write(table.concat({n,(v&a)==0 and 1 or 0,(v&c)==0 and 1 or 0,v},','),'\n')
 local score=decimal(sp:read_u32(0x81b440))*10+u(0x81b44c)*1000000000
 local stage=u(0x813092)
 local lives=u(0x8130be)
 out:write(table.concat({n,stage,score,lives,sp:read_u8(0x81040a),u(0x81b65c),
  u(0x81b63e),u(0x81b654),u(0x81b49a),u(0x811f72),u(0x8130f8),u(0x8130d2),
  u(0x8103e6),u(0x8103ea),448*64-u(0x8103e8),decimal(u(0x81b5da)),
  decimal(sp:read_u32(0x81b4c0))*10,u(0x81b64a),kc.value(),u(0x81b5c0),u(0x81b5b2),u(0x817f80),u(0x81b5de)},",").."\n")
 if stage==1 and not arrived then arrived=n end
 if arrived and n>=arrived+120 then m:exit() end
end
hook=emu.add_machine_frame_notifier(run)
stop=emu.add_machine_stop_notifier(function() kc.close(); raw:close(); out:close() end)
