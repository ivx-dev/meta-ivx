SUMMARY = "The person's Google account: process and view"
DESCRIPTION = "The person's Google account in the car, for the calendar and the tasks: a plugin in a repository of its own. It is built with \
what all plugins share of ivx-hmi, at the commit of the image's System UI. The sign-in is the person's; no client and no key is in it."
HOMEPAGE = "https://github.com/ivx-dev/ivx-plugin-google"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"

SRC_URI = "git://github.com/ivx-dev/ivx-plugin-google.git;protocol=https;branch=main;name=own;destsuffix=own \
           git://github.com/ivx-dev/ivx-hmi.git;protocol=https;branch=main;name=hmi;destsuffix=hmi"
SRCREV_own ?= "c0bef2b9c1a6cda091b29d9db7df7cb9fdefd8a0"
# ivx's build-image puts its lock's commit in place of this one: what the plugin shares is then the System UI's own.
SRCREV_hmi ?= "c172ddadc9bce9b0892aa38761861f523e1c438f"
SRCREV_FORMAT = "own_hmi"
# Its packages have the version of its plugin.yaml, and both commits in the release (ivx-plugin-interface.bbclass).
PV = "0.1+git"
S = "${UNPACKDIR}/own"

inherit qt6-cmake pkgconfig systemd python3native ivx-plugin
DEPENDS = "qtbase qtbase-native qtdeclarative qtdeclarative-native theia-node artheia-native nanopb-generator-native protobuf-native nanopb-runtime \
           curl nlohmann-json"
EXTRA_OECMAKE += "-DIVX_HMI=${UNPACKDIR}/hmi"

PACKAGES = "${PN}-dbg ${PN} ivx-google-system"
# Its process is a user of its own (DynamicUser), to whom systemd gives the sign-in's two files out of Nina's folder: so from a unit and
# not from Theia's supervisor. It does not ask for nina-car-core, which would tie it to one build of her core.
FILES:${PN} = "${datadir}/ivx/plugins/google ${libexecdir}/ivx/google"
RDEPENDS:${PN} = "ivx-system-ui ca-certificates ivx-google-system"
# The view is in the plugin's folder, not below libdir (ivx-hmi ivi-core/README.md).
INSANE_SKIP:${PN} += "libdir"
INSANE_SKIP:${PN}-dbg += "libdir"
# Its units are a package beside it: the marketplace updates the plugin alone, and a package from there brings no unit. Only a bundle has this one.
SUMMARY:ivx-google-system = "What starts the Google plugin, and gives it the sign-in"
FILES:ivx-google-system = "${systemd_system_unitdir}/ivx-google.service ${systemd_system_unitdir}/ivx-google.path \
                           ${systemd_system_unitdir}/ivx-google-again@.service ${systemd_system_unitdir}/ivx-google.service.d"
SYSTEMD_PACKAGES = "ivx-google-system"
SYSTEMD_SERVICE:ivx-google-system = "ivx-google.service ivx-google.path"
DEBUG_PREFIX_MAP:append = " -ffile-prefix-map=${UNPACKDIR}/hmi=${TARGET_DBGSRC_DIR}/hmi"
