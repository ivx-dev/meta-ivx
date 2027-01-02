# The offer of the source of GPL, LGPL and MPL components, once on every unit: base-files is in every image.
FILESEXTRAPATHS:prepend := "${THISDIR}/${PN}:"
SRC_URI += "file://SOURCE-OFFER"

do_install:append() {
    install -D -m 0644 ${UNPACKDIR}/SOURCE-OFFER ${D}${datadir}/licenses/SOURCE-OFFER
}
