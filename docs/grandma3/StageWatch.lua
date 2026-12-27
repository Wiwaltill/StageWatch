-- Optional one-hour heartbeat for a dedicated OSC OUT entry. Start once manually.
local output = 1

local function label(handle)
    if not handle then return "" end
    -- Never pass quotes, separators or executable input through Cmd.
    return tostring(handle.name or ""):gsub("[^a-zA-Z0-9 ._%-]", "_"):sub(1, 60)
end

local function export()
    local seq = SelectedSequence()
    local cue = seq and GetCurrentCue() or nil
    local payload = label(seq) .. "|" .. label(cue)
    Cmd('SendOSC ' .. output .. ' "/stagewatch/ma3,s,' .. payload .. '"')
end

return function()
    Timer(function() pcall(export) end, 1, 3600)
end
