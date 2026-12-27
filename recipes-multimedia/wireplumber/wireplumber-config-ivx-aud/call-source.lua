-- The echo canceller's source (62-ivx-call.conf) is for a call alone. Where the car has no other microphone, WirePlumber would give it to
-- whoever records, as the last there is: they would get silence instead of being told that there is none. It is theirs who has the role Call
-- or names it (a phone's own stream).

lutils = require ("linking-utils")

SimpleEventHook {
  name = "ivx/call-source",
  after = { "linking/find-best-target", "linking/find-default-target" },
  before = "linking/prepare-link",
  interests = {
    EventInterest {
      Constraint { "event.type", "=", "select-target" },
    },
  },
  execute = function (event)
    local _, _, si, si_props, _, target = lutils:unwrap_select_target_event (event)
    if target and target.properties ["node.name"] == "ivx.call.source"
        and si_props ["media.role"] ~= "Call" and si_props ["target.object"] ~= "ivx.call.source" then
      Log.info (si, "ivx: no microphone but the call's own: " .. tostring (si_props ["node.name"]) .. " is given none")
      event:set_data ("target", nil)
    end
  end
}:register ()
