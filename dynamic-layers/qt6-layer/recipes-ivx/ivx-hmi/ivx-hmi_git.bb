SUMMARY = "The IVX System UI and audio service"
DESCRIPTION = "ivx-hmi compiled with the image's own compiler, Qt, PipeWire and libyaml. \
ivx-hmi's Bazel build is its host build: its output is linked against an Ubuntu sysroot, for \
x86-64. Here only what that build generates (machine independent C and C++) is taken from it, \
in files/generated; files/export-generated.sh renews it."
HOMEPAGE = "https://github.com/ivx-dev/ivx-hmi"
LICENSE = "Apache-2.0 & Zlib"
LIC_FILES_CHKSUM = "file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57 \
                    file://${UNPACKDIR}/generated/nanopb/LICENSE.txt;md5=9db4b73a55a3994384112efcdb37c01f"

SRC_URI = "git://github.com/ivx-dev/ivx-hmi.git;protocol=https;branch=main \
           file://CMakeLists.txt file://agl-shell.cpp file://generated \
           file://ivx-system-ui.service file://system-ui.env file://ivx-audiod.service \
           file://radio.env"
# files/generated is of the same commit: renew it with this line.
SRCREV = "4d159114906f03c843ec09e9255b56599274e05c"
PV = "0.1+git"

inherit qt6-cmake pkgconfig systemd

DEPENDS = "qtbase qtbase-native qtdeclarative qtdeclarative-native qtshadertools-native \
           wayland wayland-native agl-compositor pipewire libyaml"

# This recipe's own files lie beside the checkout; without this the debug files name the
# build directory. First, so that the more specific mapping of ${S} still counts.
DEBUG_PREFIX_MAP:prepend = "-ffile-prefix-map=${UNPACKDIR}=${TARGET_DBGSRC_DIR} "

OECMAKE_SOURCEPATH = "${UNPACKDIR}"
EXTRA_OECMAKE = "-DHMI=${S} -DXML=${STAGING_DATADIR}/agl-compositor/protocols/agl-shell.xml"

do_install:append() {
    install -d ${D}${systemd_system_unitdir} ${D}${sysconfdir}/ivx
    install -m0644 ${UNPACKDIR}/ivx-system-ui.service ${UNPACKDIR}/ivx-audiod.service ${D}${systemd_system_unitdir}/
    install -m0644 ${UNPACKDIR}/system-ui.env ${D}${sysconfdir}/ivx/system-ui.env
    install -m0644 ${UNPACKDIR}/radio.env ${D}${sysconfdir}/ivx/system-ui-features.env
}

# ivx-feature-radio is the FM fixture: a labelled stand-in, not a radio. An image names
# it itself if it wants it.
PACKAGES = "${PN}-dbg ivx-system-ui ivx-audiod ivx-feature-radio"
SYSTEMD_PACKAGES = "ivx-system-ui ivx-audiod"

FILES:ivx-system-ui = "${bindir}/ivx-system-ui ${sysconfdir}/ivx/system-ui.env ${systemd_system_unitdir}/ivx-system-ui.service"
CONFFILES:ivx-system-ui = "${sysconfdir}/ivx/system-ui.env"
RDEPENDS:ivx-system-ui = "agl-compositor ivx-audiod qtwayland qtdeclarative-qmlplugins"
SYSTEMD_SERVICE:ivx-system-ui = "ivx-system-ui.service"

FILES:ivx-audiod = "${bindir}/ivx-audiod ${systemd_system_unitdir}/ivx-audiod.service"
RDEPENDS:ivx-audiod = "pipewire wireplumber-config-ivx-aud"
SYSTEMD_SERVICE:ivx-audiod = "ivx-audiod.service"

FILES:ivx-feature-radio = "${libdir}/ivx/features/radio ${sysconfdir}/ivx/system-ui-features.env"
RDEPENDS:ivx-feature-radio = "ivx-system-ui"
