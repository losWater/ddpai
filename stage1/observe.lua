-- Single-credit stage 1 test. Read-only memory observations, inputs through P1 ports.
assert(emu.romname()=="ddpdojblk")
local cpu=manager.machine.devices[':maincpu']
local sp=cpu.spaces['program']
local function u(a) return sp:read_u16(a) end
local n=0
local m=manager.machine
local out=assert(io.open("trace.csv","w"))
local first=1443
local arrived
out:write("frame,stage,score,lives,bombs,stock,active,used,continue,bomb_flag,phase,transition,p1,x64,y64,hit,queued,charge\n")
local function decimal(a)
 return assert(tonumber(string.format("%x",a)))
end
local function run()
 n=n+1
 if n<first then return end
 local dx,dy=0,0
 local score=decimal(sp:read_u32(0x81b440))*10+u(0x81b44c)*1000000000
 local stage=u(0x813092)
 local lives=u(0x8130be)
 out:write(table.concat({n,stage,score,lives,sp:read_u8(0x81040a),u(0x81b65c),
  u(0x81b63e),u(0x81b654),u(0x81b49a),u(0x811f72),u(0x8130f8),u(0x8130d2),
  u(0x8103e6),u(0x8103ea),448*64-u(0x8103e8),decimal(u(0x81b5da)),
  decimal(sp:read_u32(0x81b4c0))*10,u(0x81b64a)},",").."\n")
 if stage==1 and not arrived then arrived=n end
 if arrived and n>=arrived+120 then m:exit() end
end
hook=emu.add_machine_frame_notifier(run)
stop=emu.add_machine_stop_notifier(function() out:close() end)
