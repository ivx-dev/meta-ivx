SUMMARY = "An upright panel (400 x 1280) is turned to 1280 x 400, its touch with it"
DESCRIPTION = "Looked at each time the compositor starts; any other screen stays as it is set."
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"
SRC_URI = "file://ivx-panel-turn file://panel.conf file://50-ivx-panel-turn.conf"
S = "${UNPACKDIR}"
inherit allarch
do_configure[noexec] = "1"
do_compile[noexec] = "1"
do_install() {
    install -D -m 0755 ${S}/ivx-panel-turn ${D}${libexecdir}/ivx/ivx-panel-turn
    install -D -m 0644 ${S}/panel.conf ${D}${sysconfdir}/ivx/panel.conf
    install -D -m 0644 ${S}/50-ivx-panel-turn.conf ${D}${systemd_system_unitdir}/agl-compositor.service.d/50-ivx-panel-turn.conf
}
FILES:${PN} += "${systemd_system_unitdir}/agl-compositor.service.d"
CONFFILES:${PN} = "${sysconfdir}/ivx/panel.conf"
RDEPENDS:${PN} = "agl-compositor"
