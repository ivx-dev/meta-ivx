# Internet radio needs mpd's HTTP input, which is libcurl. AGL removes curl from
# DEPENDS (to drop WebDAV), and libcurl was found only because Mesa's elfutils
# happens to bring it into the sysroot. AGL's DEPENDS:remove would also take out
# a curl added here, so the sysroot is given it by task dependency, and the
# option is "enabled": without curl the build fails instead of losing HTTP.
do_prepare_recipe_sysroot[depends] += "curl:do_populate_sysroot"
# What DEPENDS would also bring: the package data that names libcurl's package. Without it
# mpd's packaging fails whenever it runs before curl's.
do_package[depends] += "curl:do_packagedata"
EXTRA_OEMESON += "-Dcurl=enabled"
# mpd's MP3 decoder is chosen by content type too, not only by the ending ".mp3":
# a radio station's address has none.
FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI += "file://0001-mpg123-declare-audio-mpeg.patch"
# A server that says "Accept-Ranges: none" (Radio France) was taken for one that can seek, and did not play.
SRC_URI += "file://0002-input-curl-Accept-Ranges-none-is-not-seekable.patch"
# The platform's table of system parts: a plugin that names mpd fits this device.
SRC_URI += "file://ivx-service.yaml"
do_install:append() {
    install -Dm0644 ${UNPACKDIR}/ivx-service.yaml ${D}${sysconfdir}/ivx/services.d/mpd.yaml
    # One mpd, the system's. mpd's own units for a person's session came enabled too: at each start of the car and
    # each login a second one tried port 6600 and failed.
    rm -r ${D}${systemd_user_unitdir}
}
FILES:${PN} += "${sysconfdir}/ivx/services.d/mpd.yaml"
# AGL puts mpd's user into the group pipewire, which pipewire's package makes. Taken from the shared state into an empty
# tree nothing had made it: "useradd: group pipewire does not exist", and the build ended with 1. The same words as
# pipewire's own recipe; whoever comes second finds it there.
GROUPADD_PARAM:${PN} = "--system pipewire"
