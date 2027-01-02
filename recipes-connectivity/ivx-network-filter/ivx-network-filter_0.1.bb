SUMMARY = "Who may speak to this unit over a network: one nftables table, loaded before the network is up"
DESCRIPTION = "By the VPN the ground station, by cable and Wi-Fi ssh, and nothing else. If it cannot be loaded, its unit has failed and is seen so."
# NOT for an emulator's guest: its ground station comes by the cable's card (eth0) and not by the VPN, and the filter would shut it out.
# If the rules cannot be loaded the unit stands open, and its failed unit says so. That is right for a lab unit; for a car that drives it is not decided.
PR = "r1"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"
SRC_URI = "file://ivx-network-filter.nft file://ivx-network-filter.service file://ivx-databroker-own-unit.conf"
S = "${UNPACKDIR}"
inherit allarch systemd ivx-notices
SYSTEMD_SERVICE:${PN} = "ivx-network-filter.service"
do_configure[noexec] = "1"
do_compile[noexec] = "1"
do_install() {
    install -D -m 0644 ${S}/ivx-network-filter.nft ${D}${datadir}/ivx/ivx-network-filter.nft
    install -D -m 0644 ${S}/ivx-network-filter.service ${D}${systemd_system_unitdir}/ivx-network-filter.service
    install -D -m 0644 ${S}/ivx-databroker-own-unit.conf ${D}${systemd_system_unitdir}/kuksa-databroker.service.d/ivx-own-unit.conf
}
FILES:${PN} = "${datadir}/ivx/ivx-network-filter.nft ${systemd_system_unitdir}"
# The kernel's parts come with each machine's image: nf_tables with inet, conntrack, and nft_ct.
RDEPENDS:${PN} = "nftables"
# Taken out of a unit, its table goes too; what was there before is there again.
pkg_postrm:${PN}() {
    if [ -z "$D" ] && [ "$1" = 0 ]; then nft delete table inet ivx_network_filter 2>/dev/null || true; fi
}
