SUMMARY = "The IVX weather: process, view and Nina's part"
DESCRIPTION = "The forecast of the car's area from MET Norway, a plugin in a repository of its own. It is built with what all plugins \
share of ivx-hmi, at the commit of the image's System UI."
HOMEPAGE = "https://github.com/ivx-dev/ivx-plugin-weather"
# nlohmann/json (MIT) is in the program.
PR = "r1"
LICENSE = "Apache-2.0 & MIT"
LIC_FILES_CHKSUM = "file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"

SRC_URI = "git://github.com/ivx-dev/ivx-plugin-weather.git;protocol=https;branch=main;name=own;destsuffix=own \
           git://github.com/ivx-dev/ivx-hmi.git;protocol=https;branch=main;name=hmi;destsuffix=hmi"
SRCREV_own ?= "11036870441386ada1653d08655eb1a65cc9c0e5"
# ivx's build-image puts its lock's commit in place of this one: what the plugin shares is then the System UI's own.
SRCREV_hmi ?= "30d36a153a1d03fb1c6d3da981844fdb5d69e11f"
SRCREV_FORMAT = "own_hmi"
# Its packages have the version of its plugin.yaml, and both commits in the release (ivx-plugin-interface.bbclass).
PV = "0.1+git"
S = "${UNPACKDIR}/own"

inherit qt6-cmake pkgconfig python3native ivx-plugin
DEPENDS = "qtbase qtbase-native qtdeclarative qtdeclarative-native theia-node artheia-native nanopb-generator-native protobuf-native nanopb-runtime \
           curl nlohmann-json"
# Whom MET Norway can reach about a car's questions: a public page, never a person's address. Without it the weather asks nobody, and
# CMake only warns: so the build stops.
IVX_WEATHER_CONTACT ??= "https://github.com/ivx-dev/ivx-plugin-weather"
EXTRA_OECMAKE += "-DIVX_HMI=${UNPACKDIR}/hmi -DIVX_WEATHER_CONTACT=${IVX_WEATHER_CONTACT}"
do_install[postfuncs] += "ivx_weather_contact"
ivx_weather_contact() {
    grep -q '"IVX_WEATHER_CONTACT": "https://' ${D}${nonarch_libdir}/theia/tree.d/ivx-weather.json || bbfatal "the weather has no contact: it would ask nobody"
}

PACKAGES = "${PN}-dbg ${PN}"
FILES:${PN} = "${datadir}/ivx/plugins/weather ${libexecdir}/ivx/weather ${nonarch_libdir}/tmpfiles.d/ivx-plugin-weather.conf \
               ${nonarch_libdir}/theia/tree.d/ivx-weather.json"
RDEPENDS:${PN} = "ivx-system-ui ca-certificates"
# The view is in the plugin's folder, not below libdir (ivx-hmi ivi-core/README.md).
INSANE_SKIP:${PN} += "libdir"
INSANE_SKIP:${PN}-dbg += "libdir"
DEBUG_PREFIX_MAP:append = " -ffile-prefix-map=${UNPACKDIR}/hmi=${TARGET_DBGSRC_DIR}/hmi"
