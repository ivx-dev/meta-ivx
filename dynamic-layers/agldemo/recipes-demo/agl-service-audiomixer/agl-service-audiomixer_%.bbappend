# The master volume and mute belong to the IVX Audio Manager (IVX-AUD §19.5):
# AGL's mixer service stays installed (the demo images depend on it) but is not
# started, so there is one writer.
SYSTEMD_AUTO_ENABLE:${PN} = "disable"
