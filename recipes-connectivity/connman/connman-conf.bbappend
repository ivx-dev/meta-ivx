# The ways out of a car that has more than one.
# AlwaysConnectedTechnologies: both are connected. Without it connman tries no other as soon as one is connected: a cable that was ready first, even one
# without a gateway, kept the Wi-Fi from ever being tried, and the car was offline until its next start (the Pi, 31 December 2026).
# PreferredTechnologies: Wi-Fi has the default route. connman checks whether a way reaches the internet only for the one that has it, so a cable without a
# gateway would keep it. The ground station is in the cable's own subnet or in the VPN: its way does not hang on the default route.
# A modem (cellular, an LTE stick) comes last, and only when neither of the two is connected: it costs money. That a cable without a gateway counts as
# connected holds here too. Not abroad: a service that roams is not connected by itself (connman's own default, said here so that it stays).
# NetworkInterfaceBlacklist, tailscale: when connman starts it sets every card that has an IPv4 address to "down", to begin with a clean one. The VPN's card
# lost its address and its routes that way, and tailscaled wrote into a dead card until its own next start (the Pi, 1 January 2027, as connman was exchanged).
PR = "r3"
# After do_install as a whole: AGL's own append lays the file, and it comes after ours.
do_install[postfuncs] += "ivx_ways_out"
ivx_ways_out() {
    conf=${D}${sysconfdir}/connman/main.conf
    [ "$(grep -c '^\[General\]$' $conf)" = 1 ] && ! grep -qE '^(PreferredTechnologies|AlwaysConnectedTechnologies|AutoConnectRoamingServices)' $conf || bbfatal "connman's main.conf is not as expected"
    sed -i '/^\[General\]$/a PreferredTechnologies=wifi,ethernet,cellular\nAlwaysConnectedTechnologies=ethernet,wifi\nAutoConnectRoamingServices=false' $conf
    [ "$(grep -c '^NetworkInterfaceBlacklist=.' $conf)" = 1 ] && ! grep -q '^NetworkInterfaceBlacklist=.*tailscale' $conf || bbfatal "connman's list of cards that are not its own is not as expected"
    sed -i 's/^NetworkInterfaceBlacklist=.*/&,tailscale/' $conf
    [ "$(grep -cxE 'PreferredTechnologies=wifi,ethernet,cellular|AlwaysConnectedTechnologies=ethernet,wifi|AutoConnectRoamingServices=false' $conf)" = 3 ] || bbfatal "the ways out are not in connman's main.conf"
}
