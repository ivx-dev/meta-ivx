SUMMARY = "IVX Audio Manager's WirePlumber configuration"
DESCRIPTION = "AGL's role loopbacks mix instead of ducking or corking, and new \
playback streams start muted: the IVX Audio Manager (ivx-audiod) owns \
playback focus and the master volume (IVX-AUD). Applications get a restricted \
PipeWire socket: they play, and may not change another one's stream or the sink. \
A call goes through PipeWire's echo canceller."
PR = "r2"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

SRC_URI = "file://60-ivx-aud.conf \
           file://60-ivx-access.conf \
           file://60-ivx-clock.conf \
           file://61-ivx-access.conf \
           file://62-ivx-call.conf \
           file://call-source.lua \
           file://mute-new-streams.lua"
S = "${UNPACKDIR}"

inherit allarch ivx-notices

do_configure[noexec] = "1"
do_compile[noexec] = "1"

do_install() {
    install -D -m 0644 ${UNPACKDIR}/60-ivx-aud.conf ${D}${sysconfdir}/wireplumber/wireplumber.conf.d/60-ivx-aud.conf
    # These two and PIPEWIRE_REMOTE in ivx-audiod.service go together: ivx-audiod's writes are refused on the ordinary socket.
    install -D -m 0644 ${UNPACKDIR}/60-ivx-access.conf ${D}${sysconfdir}/pipewire/pipewire.conf.d/60-ivx-access.conf
    install -D -m 0644 ${UNPACKDIR}/60-ivx-clock.conf ${D}${sysconfdir}/pipewire/pipewire.conf.d/60-ivx-clock.conf
    install -D -m 0644 ${UNPACKDIR}/61-ivx-access.conf ${D}${sysconfdir}/wireplumber/wireplumber.conf.d/61-ivx-access.conf
    install -D -m 0644 ${UNPACKDIR}/mute-new-streams.lua ${D}${datadir}/wireplumber/scripts/ivx/mute-new-streams.lua
    install -D -m 0644 ${UNPACKDIR}/62-ivx-call.conf ${D}${sysconfdir}/wireplumber/wireplumber.conf.d/62-ivx-call.conf
    install -D -m 0644 ${UNPACKDIR}/call-source.lua ${D}${datadir}/wireplumber/scripts/ivx/call-source.lua
}

FILES:${PN} = "${sysconfdir}/pipewire ${sysconfdir}/wireplumber ${datadir}/wireplumber"
CONFFILES:${PN} = "${sysconfdir}/wireplumber/wireplumber.conf.d/60-ivx-aud.conf \
    ${sysconfdir}/wireplumber/wireplumber.conf.d/61-ivx-access.conf \
    ${sysconfdir}/wireplumber/wireplumber.conf.d/62-ivx-call.conf \
    ${sysconfdir}/pipewire/pipewire.conf.d/60-ivx-access.conf \
    ${sysconfdir}/pipewire/pipewire.conf.d/60-ivx-clock.conf"
RDEPENDS:${PN} = "wireplumber wireplumber-policy-config-agl"

# In a car that is updated: the graph is built again with these settings, or without them.
pkg_postinst:${PN}() {
    [ -n "$D" ] || systemctl try-restart pipewire.service || true
}
pkg_postrm:${PN}() {
    [ -n "$D" ] || systemctl try-restart pipewire.service || true
}
