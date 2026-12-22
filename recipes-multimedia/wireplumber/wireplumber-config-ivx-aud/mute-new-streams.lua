-- IVX Audio Manager (AUD): a playback stream is muted the moment it appears.
-- AUD unmutes it when it holds focus and what it ducks or pauses is confirmed
-- (IVX-AUD §8). An application that starts playing before asking is not heard
-- over the source it would have ducked.
--
-- AGL's own role loopbacks (their playback side is a stream too) are left alone.

SimpleEventHook {
  name = "ivx/mute-new-streams",
  interests = {
    EventInterest {
      Constraint { "event.type", "=", "node-added" },
      Constraint { "media.class", "=", "Stream/Output/Audio" },
    },
  },
  execute = function (event)
    local node = event:get_subject ()
    local props = node.properties
    if props ["node.link-group"] ~= nil or props ["media.role"] == "Loopback" then
      return
    end
    Log.info (node, "ivx: new stream muted until AUD grants focus: " .. tostring (props ["node.name"]))
    node:set_param ("Props", Pod.Object {
      "Spa:Pod:Object:Param:Props", "Props",
      mute = true,
    })
  end
}:register ()
