SUMMARY = "The vehicle Databroker's keys are each unit's own, made at its first start"
DESCRIPTION = "At its first start a unit makes a key pair that signs the tokens of the vehicle's Databroker, and a CA with the server's certificate. \
The tokens that it has are signed anew. With the package gone, all is as it was."
PR = "r1"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"
SRC_URI = "file://vehicle-key file://ivx-vehicle-key.service file://ivx-vehicle-key.conf file://ivx-vehicle-client.conf file://ivx-vehicle-tree.conf"
S = "${UNPACKDIR}"
inherit allarch systemd ivx-notices
SYSTEMD_SERVICE:${PN} = "ivx-vehicle-key.service"
do_configure[noexec] = "1"
do_compile[noexec] = "1"
do_install() {
    install -D -m 0755 ${S}/vehicle-key ${D}${libexecdir}/ivx/vehicle-key
    install -D -m 0644 ${S}/ivx-vehicle-key.service ${D}${systemd_system_unitdir}/ivx-vehicle-key.service
    install -D -m 0644 ${S}/ivx-vehicle-key.conf ${D}${systemd_system_unitdir}/kuksa-databroker.service.d/ivx-vehicle-key.conf
    install -D -m 0644 ${S}/ivx-vehicle-tree.conf ${D}${systemd_system_unitdir}/theia-supervisor.service.d/ivx-vehicle-key.conf
    install -D -m 0644 ${S}/ivx-vehicle-client.conf ${D}${systemd_system_unitdir}/ivx-flexgw-sim.service.d/ivx-vehicle-key.conf
}
FILES:${PN} = "${libexecdir}/ivx/vehicle-key ${systemd_system_unitdir}"
RDEPENDS:${PN} = "openssl-bin jq coreutils diffutils util-linux-flock util-linux-mount util-linux-umount"
# While its script is still there: the tokens and the CA's file as they were. Then the Databroker as it was.
pkg_prerm:${PN}() {
    if [ -z "$D" ] && [ "$1" = 0 ]; then ${libexecdir}/ivx/vehicle-key --remove; fi
}
pkg_postrm:${PN}() {
    if [ -z "$D" ] && [ "$1" = 0 ]; then systemctl daemon-reload; systemctl try-restart kuksa-databroker.service || true; fi
}
