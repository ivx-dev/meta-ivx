# A saved Wi-Fi that refused once is tried again by itself: connman 2.0 leaves it until somebody connects it by hand.
FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI += "file://0001-service-retry-failed-wifi.patch"
PR = "r1"
