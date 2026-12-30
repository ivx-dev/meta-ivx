# What differs from one kind of board to another, as data: the package ivx-config-PROCESSOR-BOARD, one per kind (never per unit), the same bytes for
# every processor. Its files are in the repository ivx, config/platforms/PROCESSOR-BOARD-IVX (see the README there); ivx's build says where that is
# (IVX_PLATFORM_CONFIG). A build without ivx has no such package. platform.json has the device type and the version, which goes up with every change.
# No program, no script, nothing of one unit: the installer and the ground station refuse such a package.
inherit allarch
LICENSE ?= "Apache-2.0"
LIC_FILES_CHKSUM ?= "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"
# The package's name says the processor and the board, ivx-config-aarch64-pi4; so the target is aarch64-pi4-IVX. What holds a car to it is the device type:
# the installer compares target.json's with the car's own before it lays anything (ivx-update-modules, config_fits).
IVX_CONFIG_TARGET = "${@d.getVar('BPN').replace('ivx-config-', '', 1)}-IVX"
IVX_PLATFORM_CONFIG ?= ""
def ivx_platform(d):
    import json
    path = "%s/%s/platform.json" % (d.getVar("IVX_PLATFORM_CONFIG"), d.getVar("IVX_CONFIG_TARGET"))
    return json.load(open(path)) if os.path.exists(path) else {}
PV = "${@ivx_platform(d).get('version', 0)}"
IVX_CONFIG_DEVICE = "${@ivx_platform(d).get('device_type', '')}"
FILESEXTRAPATHS:prepend := "${IVX_PLATFORM_CONFIG}/${IVX_CONFIG_TARGET}:"
S = "${UNPACKDIR}"
# The building machine's own zone, so that no layer names one; "" leaves the clock to the image.
IVX_CONFIG_ZONE ?= "${@os.path.realpath('/etc/localtime').partition('/zoneinfo/')[2]}"
# The files that the folder has. For WirePlumber; what Android Auto's picture asks of the board; Nina's microphone, where the board has one of its own
# for her; what the board's firmware is to do from its next start on, by name and never in its file's own words. The last needs an ivx-audiod of 28 December
# 2026 or later: an earlier one says that it knows no setting `board`.
IVX_CONFIG_AUDIO = "${@ivx_config_file(d, 'audio.conf')}"
IVX_CONFIG_ANDROID_AUTO = "${@ivx_config_file(d, 'android-auto.env')}"
IVX_CONFIG_NINA = "${@ivx_config_file(d, 'nina.env')}"
IVX_CONFIG_BOARD = "${@ivx_config_file(d, d.getVar('IVX_CONFIG_TARGET') + '.conf')}"
# The ReSpeaker array's values, which ivx-audiod sets (an ivx-audiod of 30 December 2026 or later; the rule that gives it the
# array is its own package's). An earlier ivx-target-apply knows no setting `respeaker`: RDEPENDS below.
IVX_CONFIG_RESPEAKER = "${@ivx_config_file(d, 'respeaker.env')}"
def ivx_config_file(d, name):
    return name if os.path.exists("%s/%s/%s" % (d.getVar("IVX_PLATFORM_CONFIG"), d.getVar("IVX_CONFIG_TARGET"), name)) else ""
python () {
    folder = "%s/%s" % (d.getVar("IVX_PLATFORM_CONFIG"), d.getVar("IVX_CONFIG_TARGET"))
    if not d.getVar("IVX_PLATFORM_CONFIG"):
        raise bb.parse.SkipRecipe("the boards' settings are in the repository ivx: IVX_PLATFORM_CONFIG is not said")
    if not ivx_platform(d):
        raise bb.parse.SkipRecipe("no " + folder)
    for name in ["platform.json"] + os.listdir(folder):
        bb.parse.mark_dependency(d, os.path.join(folder, name))
    for one in ("AUDIO", "ANDROID_AUTO", "NINA", "BOARD", "RESPEAKER"):
        name = d.getVar("IVX_CONFIG_" + one)
        if name:
            d.appendVar("SRC_URI", " file://" + name)
}
RPROVIDES:${PN} += "ivx-config"
RCONFLICTS:${PN} += "ivx-config"
# A package with the array's files asks for the software that knows them: an ivx-target-apply that takes `respeaker` (schema 2)
# and a nina-car-core that knows the flags of her levels for it (nina-mic-args); an older one is not laid with it.
RDEPENDS:${PN} += "${@'ivx-config-schema (= 2) nina-mic-args (= 1)' if d.getVar('IVX_CONFIG_RESPEAKER') else 'ivx-config-schema (= 1)'}"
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
    if [ -n "${IVX_CONFIG_RESPEAKER}" ]; then
        install -m 0644 ${UNPACKDIR}/${IVX_CONFIG_RESPEAKER} ${D}${sysconfdir}/ivx/target.d/respeaker.env
        set="${set:+$set, }\"respeaker\""
    fi
    [ -n "$set" ] || bbfatal "it sets nothing"
    printf '{\n  "schema": 1,\n  "target": "%s",\n  "device_type": "%s",\n  "settings": [%s]\n}\n' "${IVX_CONFIG_TARGET}" "${IVX_CONFIG_DEVICE}" "$set" > ${D}${sysconfdir}/ivx/target.d/target.json
    chmod 0644 ${D}${sysconfdir}/ivx/target.d/*
}
