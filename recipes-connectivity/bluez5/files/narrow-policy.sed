# BlueZ's own D-Bus policies let every user of the car speak to it. Here nobody may by default: who may is named by user, root in the same
# file, `pipewire` in WirePlumber's, the phone's plugin in its own. A rule for a user counts more than the default, in whatever file it is.
/<policy context="default">/,/<\/policy>/ s/<allow send_destination=/<deny send_destination=/
