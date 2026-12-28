SUMMARY = "The keyboard on the screen, as Qt's input method, with a key for Nina's hearing"
HOMEPAGE = "https://github.com/ivx-dev/OpenVirtualKeyboard"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://LICENSE;md5=7e58cfb865d7f73f2c888b3f4d91591f"

SRC_URI = "git://github.com/ivx-dev/OpenVirtualKeyboard.git;protocol=https;branch=main \
           file://keyboard.conf"
SRCREV = "f362012c31420f8c7991f803a16cc2ca7d95770b"
PV = "0.1+git"

inherit qt6-cmake ivx-rising

DEPENDS = "qtbase qtdeclarative qtdeclarative-native"

# The System UI takes it where the image has this package; without it nothing asks for a keyboard.
do_install:append() {
    install -D -m 0644 ${UNPACKDIR}/keyboard.conf ${D}${systemd_system_unitdir}/ivx-system-ui.service.d/keyboard.conf
}

FILES:${PN} += "${QT6_INSTALL_PLUGINSDIR}/platforminputcontexts ${systemd_system_unitdir}/ivx-system-ui.service.d"
