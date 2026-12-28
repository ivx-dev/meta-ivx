# What differs from one kind of board to another, as data: the package ivx-config-TARGET, one per kind (never per unit), the same bytes for
# every processor. The recipe says IVX_CONFIG_DEVICE, Mender's device type, and may bring the sound's file. No program, no script,
# nothing of one unit: the installer and the ground station refuse such a package.
# PV is a number by hand. It goes up with every change of what is in the package, also with another zone; it does not say the zone.
inherit allarch
LICENSE ?= "Apache-2.0"
LIC_FILES_CHKSUM ?= "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"
# The package's name says the processor and the board, ivx-config-aarch64-pi4; so the target is aarch64-pi4-IVX. What holds a car to it is the device type:
# the installer compares target.json's with the car's own before it lays anything (ivx-update-modules, config_fits).
IVX_CONFIG_TARGET = "${@d.getVar('BPN').replace('ivx-config-', '', 1)}-IVX"
IVX_CONFIG_DEVICE ?= ""
# The building machine's own zone, so that no layer names one; "" leaves the clock to the image.
IVX_CONFIG_ZONE ?= "${@os.path.realpath('/etc/localtime').partition('/zoneinfo/')[2]}"
# A file for WirePlumber, in UNPACKDIR; "" for the sound as it is everywhere.
IVX_CONFIG_AUDIO ?= ""
# What Android Auto's picture asks of the board (IVX_AA_DECODER, IVX_AA_CONVERT, IVX_AA_VIDEO, IVX_AA_MARGINS), a file in UNPACKDIR; "" for the image's own.
IVX_CONFIG_ANDROID_AUTO ?= ""
# Nina's microphone, where the board has one of its own for her: NINA_MIC_ARGS=-audio and the name of her part for it. A file in UNPACKDIR; "" for the default one.
IVX_CONFIG_NINA ?= ""
# What the board's firmware is to do, by name and never as its file's own words (HEADPHONE_SOCKET=on), a file in UNPACKDIR; "" leaves it alone. It holds from
# the next start of the board on. Needs an ivx-audiod of 28 December 2026 or later: an earlier one says that it knows no setting `board`.
IVX_CONFIG_BOARD ?= ""
RPROVIDES:${PN} += "ivx-config"
RCONFLICTS:${PN} += "ivx-config"
RDEPENDS:${PN} += "ivx-config-schema (= 1)"
do_configure[noexec] = "1"
do_compile[noexec] = "1"
FILES:${PN} = "${sysconfdir}/ivx/target.d ${sysconfdir}/wireplumber/wireplumber.conf.d/70-ivx-target-audio.conf"
do_install() {
    [ -n "${IVX_CONFIG_DEVICE}" ] || bbfatal "IVX_CONFIG_DEVICE is not said"
    install -d ${D}${sysconfdir}/ivx/target.d
    set=
    if [ -n "${IVX_CONFIG_ZONE}" ]; then
        echo "${IVX_CONFIG_ZONE}" > ${D}${sysconfdir}/ivx/target.d/zone
        set='"zone"'
    fi
    if [ -n "${IVX_CONFIG_AUDIO}" ]; then
        install -D -m 0644 ${UNPACKDIR}/${IVX_CONFIG_AUDIO} ${D}${sysconfdir}/wireplumber/wireplumber.conf.d/70-ivx-target-audio.conf
        set="${set:+$set, }\"audio\""
    fi
    if [ -n "${IVX_CONFIG_ANDROID_AUTO}" ]; then
        install -m 0644 ${UNPACKDIR}/${IVX_CONFIG_ANDROID_AUTO} ${D}${sysconfdir}/ivx/target.d/android-auto.env
        set="${set:+$set, }\"android-auto\""
    fi
    if [ -n "${IVX_CONFIG_NINA}" ]; then
        install -m 0644 ${UNPACKDIR}/${IVX_CONFIG_NINA} ${D}${sysconfdir}/ivx/target.d/nina.env
        set="${set:+$set, }\"nina\""
    fi
    if [ -n "${IVX_CONFIG_BOARD}" ]; then
        install -m 0644 ${UNPACKDIR}/${IVX_CONFIG_BOARD} ${D}${sysconfdir}/ivx/target.d/${IVX_CONFIG_TARGET}.conf
        set="${set:+$set, }\"board\""
    fi
    [ -n "$set" ] || bbfatal "it sets nothing"
    printf '{\n  "schema": 1,\n  "target": "%s",\n  "device_type": "%s",\n  "settings": [%s]\n}\n' "${IVX_CONFIG_TARGET}" "${IVX_CONFIG_DEVICE}" "$set" > ${D}${sysconfdir}/ivx/target.d/target.json
    chmod 0644 ${D}${sysconfdir}/ivx/target.d/*
}
