SUMMARY = "The IVX System UI and audio service"
DESCRIPTION = "ivx-hmi through its CMake entry point, with the image's own compiler, Qt, PipeWire \
and libyaml. Its Bazel build is the host build: that output is linked against an Ubuntu sysroot, \
for x86-64 only."
HOMEPAGE = "https://github.com/ivx-dev/ivx-hmi"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"

SRC_URI = "git://github.com/ivx-dev/ivx-hmi.git;protocol=https;branch=main \
           file://ivx-system-ui.service file://system-ui.env file://ivx-audiod.service"
SRCREV = "3e0b765b5ea294a89ec112d895d12998b2cbd84f"
PV = "0.1+git"

IVX_DISPLAY_SLICE ??= ""

inherit qt6-cmake pkgconfig systemd

# agl-compositor: its protocol files. Without them the System UI is built as an ordinary
# window, so the configure step below refuses that.
DEPENDS = "qtbase qtbase-native qtdeclarative qtdeclarative-native qtshadertools-native \
           wayland wayland-native agl-compositor pipewire libyaml"

do_configure:append() {
    grep -q 'IVX_AGL_PROTOCOLS_FOUND:INTERNAL=1' ${B}/CMakeCache.txt || \
        bbfatal "agl-compositor's protocols were not found: the System UI would have no agl_shell client"
}

do_install:append() {
    install -d ${D}${systemd_system_unitdir} ${D}${sysconfdir}/ivx
    install -m0644 ${UNPACKDIR}/ivx-system-ui.service ${UNPACKDIR}/ivx-audiod.service ${D}${systemd_system_unitdir}/
    install -m0644 ${UNPACKDIR}/system-ui.env ${D}${sysconfdir}/ivx/system-ui.env
    # On a larger display (the bench monitor) the scene is drawn in this part of it.
    if [ -n "${IVX_DISPLAY_SLICE}" ]; then
        echo "IVX_HOME_GEOMETRY=${IVX_DISPLAY_SLICE}" >> ${D}${sysconfdir}/ivx/system-ui.env
    fi
}

# ivx-persona is the tests' window host, in no image.
PACKAGES = "${PN}-dbg ivx-system-ui ivx-audiod ivx-persona"
SYSTEMD_PACKAGES = "ivx-system-ui ivx-audiod"

FILES:ivx-system-ui = "${bindir}/ivx-system-ui ${sysconfdir}/ivx/system-ui.env ${systemd_system_unitdir}/ivx-system-ui.service"
CONFFILES:ivx-system-ui = "${sysconfdir}/ivx/system-ui.env"
RDEPENDS:ivx-system-ui = "agl-compositor ivx-audiod qtwayland qtdeclarative-qmlplugins"
SYSTEMD_SERVICE:ivx-system-ui = "ivx-system-ui.service"

FILES:ivx-audiod = "${bindir}/ivx-audiod ${systemd_system_unitdir}/ivx-audiod.service"
RDEPENDS:ivx-audiod = "pipewire wireplumber-config-ivx-aud"
SYSTEMD_SERVICE:ivx-audiod = "ivx-audiod.service"

FILES:ivx-persona = "${bindir}/ivx-persona"
