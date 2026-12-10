-- Bounded menu-only inputs for a fresh USA ROM boot, Mario GP / 50cc / Mario.
-- All choices were observed on the live default menu. Never writes game RAM.
if MKSC_menu then MKSC_menu.stop() end
local menu = {ticks=0, callbacks={}, stopped=false}
MKSC_menu = menu
function menu.stop()
    menu.stopped=true
    for _,id in ipairs(menu.callbacks) do callbacks:remove(id) end
    menu.callbacks={}
end
local sequence={8,1,1,1,64,32,1,1,1,1}
local output=@OUTPUT@
menu.callbacks[1]=callbacks:add('frame',function()
    local course=emu:read8(0x03003621)
    local lap=emu:read8(0x03003C5F)
    local scene=emu:read32(0x03002E20)
    if course==4 and lap>=127 and lap<=130 and scene==0x0805167D then
        console:log('Peach menu completed; all subsequent input belongs to v8.')
        menu.stop()
        return
    end
    menu.ticks=menu.ticks+1
    local elapsed=menu.ticks-360
    if elapsed>=0 and elapsed%240==0 then
        local index=elapsed/240+1
        local mask=sequence[index]
        if not mask then menu.stop(); console:log('Menu inputs complete; waiting for the race.'); return end
        emu:screenshot(output..string.format('/menu_before_%02d.png',index))
        MKSC_reader.stepKeys=mask
        MKSC_reader.stepFramesRemaining=12
        MKSC_reader.releaseStepKeys=false
        console:log('Menu pulse '..index..' mask='..mask)
    end
end)
