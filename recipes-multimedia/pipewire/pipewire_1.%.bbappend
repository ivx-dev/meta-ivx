# pw-record and pw-play: Nina hears and speaks through them. AGL builds them only with agl-devel.
PACKAGECONFIG:append:class-target = " sndfile pw-cat"
# The canceller that really cancels (WebRTC's): AGL's list leaves it out, and the echo-cancel module then has only one that does nothing.
PACKAGECONFIG:append:class-target = " webrtc-echo-cancelling"
