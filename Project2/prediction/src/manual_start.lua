-- Save neutral pre-start states. Only the menu helper injects keys.
local output=@OUTPUT@
local offsets=@OFFSETS@
emu:reset()
local init
init=callbacks:add('frame',function()
    callbacks:remove(init)
    local input={stepFramesRemaining=0}
    MKSC_reader=input
    function input.stop()
        if input.id then callbacks:remove(input.id) end
        input.id=nil
        emu:setKeys(0)
    end
    input.id=callbacks:add('keysRead',function()
        if input.releaseStepKeys then emu:setKeys(0); input.releaseStepKeys=false end
        if input.stepKeys and input.stepFramesRemaining>0 then
            emu:setKeys(input.stepKeys)
            input.stepFramesRemaining=input.stepFramesRemaining-1
            if input.stepFramesRemaining==0 then input.stepKeys=nil;input.releaseStepKeys=true end
        end
    end)
    dofile(output..'/menu.lua')
    local first, index, capture=nil,1,nil
    capture=callbacks:add('frame',function()
        local ok,err=pcall(function()
            if not first then
                if not MKSC_menu.stopped then return end
                assert(emu:read8(0x03003621)==4 and emu:read32(0x03002E20)==0x0805167D,'menu_failed')
                input.stop(); first=emu:currentFrame()
            end
            if emu:currentFrame()-first~=offsets[index] then return end
            local frame=emu:currentFrame()
            assert(emu:read8(0x03003C5F)==127,'countdown_already_ended')
            assert(emu:read16(0x03003C56)==0 and emu:getKeys()==0,'checkpoint_must_be_stationary_and_neutral')
            local name='countdown_'..offsets[index]
            assert(emu:saveStateFile(output..'/'..name..'.state',31),'save_failed')
            emu:screenshot(output..'/'..name..'.png')
            local f=assert(io.open(output..'/'..name..'.json','w'))
            f:write(string.format('{"frame":%d,"offset":%d,"lap_counter":127,"course_id":4,"speed":0,"keys":0,"menu_only":true}',frame,offsets[index]));f:close()
            index=index+1
            if index>#offsets then
                callbacks:remove(capture)
                local done=assert(io.open(output..'/done.json','w'));done:write('{"complete":true}');done:close()
            end
        end)
        if not ok then
            input.stop();callbacks:remove(capture)
            local f=assert(io.open(output..'/error.txt','w'));f:write(tostring(err));f:close()
        end
    end)
end)
