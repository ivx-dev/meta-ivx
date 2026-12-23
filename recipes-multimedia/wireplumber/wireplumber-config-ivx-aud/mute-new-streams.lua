-- IVX Audio Manager (AUD): a playback stream is muted the moment it appears.
-- AUD unmutes it when it holds focus and what it ducks or pauses is confirmed
-- (IVX-AUD §8). An application that starts playing before asking is not heard
-- over the source it would have ducked.
--
-- AGL's own role loopbacks (their playback side is a stream too) are left alone.
--
-- The stream is then marked: metadata "ivx-aud", key "muted", value the node's
-- object.serial. ivx-audiod waits for the mark before it writes to a stream, so its
-- writes come after this one and are never undone by it (ivx-hmi audio/PipeWire.h).
-- The mute itself cannot be that sign: an application may start its stream muted.
-- The subject is the node's id, because PipeWire passes a property on only to a
-- client that may see its subject. Ids are used again, so the value is the serial.

Script.async_activation = true

marks = ImplMetadata ("ivx-aud")
marks:activate (Features.ALL, function (_, e)
  if e then
    Script:finish_activation_with_error (
        "failed to activate the ivx-aud metadata: " .. tostring (e))
  else
    Script:finish_activation ()
  end
end)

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
    -- After the mute, on the same connection: whoever reads the mark writes later.
    marks:set (node ["bound-id"], "muted", "Spa:String", tostring (props ["object.serial"]))
  end
}:register ()
