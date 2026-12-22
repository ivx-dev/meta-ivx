SUMMARY = "IVX Audio Manager's WirePlumber configuration"
DESCRIPTION = "AGL's role loopbacks mix instead of ducking or corking, and new \
playback streams start muted: the IVX Audio Manager (in the System UI) owns \
playback focus and the master volume (IVX-AUD)."
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

SRC_URI = "file://60-ivx-aud.conf \
           file://mute-new-streams.lua"
S = "${UNPACKDIR}"

inherit allarch

do_configure[noexec] = "1"
do_compile[noexec] = "1"

do_install() {
    install -D -m 0644 ${UNPACKDIR}/60-ivx-aud.conf ${D}${sysconfdir}/wireplumber/wireplumber.conf.d/60-ivx-aud.conf
    install -D -m 0644 ${UNPACKDIR}/mute-new-streams.lua ${D}${datadir}/wireplumber/scripts/ivx/mute-new-streams.lua
}

FILES:${PN} = "${sysconfdir}/wireplumber ${datadir}/wireplumber"
CONFFILES:${PN} = "${sysconfdir}/wireplumber/wireplumber.conf.d/60-ivx-aud.conf"
RDEPENDS:${PN} = "wireplumber wireplumber-policy-config-agl"
