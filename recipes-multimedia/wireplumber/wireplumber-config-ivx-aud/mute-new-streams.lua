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

-- A call's microphone, the car's end of it, is born muted the same way: the echo canceller's source, a phone's stream, a program's
-- recording stream of the role Call. AUD unmutes it when the call has its turn and the driver did not mute it. While AUD is away, or this
-- process or PipeWire starts anew, nothing goes to the phone: a driver who believes they are muted is not heard.
-- So this one takes the streams too that were there before this process. A playback stream that was is left as AUD has it: AUD does
-- not write again for a second mark, and what plays would stay silent.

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

function mute (node, why)
  Log.info (node, "ivx: " .. why .. ": " .. tostring (node.properties ["node.name"]))
  node:set_param ("Props", Pod.Object {
    "Spa:Pod:Object:Param:Props", "Props",
    mute = true,
  })
  -- After the mute, on the same connection: whoever reads the mark writes later.
  marks:set (node ["bound-id"], "muted", "Spa:String", tostring (node.properties ["object.serial"]))
end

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
    if tonumber (props ["object.serial"]) < tonumber (marks ["global-properties"] ["object.serial"]) then
      return    -- there before this process
    end
    if props ["node.link-group"] ~= nil or props ["media.role"] == "Loopback" then
      return
    end
    mute (node, "new stream muted until AUD grants focus")
  end
}:register ()

SimpleEventHook {
  name = "ivx/mute-new-call-microphones",
  before = "node/create-item",    -- so before anything is linked to it
  interests = {
    EventInterest {
      Constraint { "event.type", "=", "node-added" },
      Constraint { "node.name", "=", "ivx.call.source" },
    },
    EventInterest {
      Constraint { "event.type", "=", "node-added" },
      Constraint { "media.class", "=", "Stream/Input/Audio" },
      Constraint { "node.name", "#", "bluez_output.*" },
    },
    EventInterest {
      Constraint { "event.type", "=", "node-added" },
      Constraint { "media.class", "=", "Stream/Input/Audio" },
      Constraint { "media.role", "=", "Call" },
    },
  },
  execute = function (event)
    mute (event:get_subject (), "a call's microphone muted until AUD says")
  end
}:register ()
