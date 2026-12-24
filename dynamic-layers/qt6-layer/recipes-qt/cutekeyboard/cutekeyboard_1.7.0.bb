SUMMARY = "An on-screen keyboard as a Qt input method"
DESCRIPTION = "Taken, not written, and in place of Qt's own keyboard, which is GPL-3.0 or commercial. A program has it with QT_IM_MODULE=cutekeyboard and an InputPanel in its window."
HOMEPAGE = "https://github.com/amarula/cutekeyboard"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://LICENSE;md5=2f6f4d4f7d76b223f08e17122d04010f"

SRC_URI = "git://github.com/amarula/cutekeyboard.git;protocol=https;branch=main"
# 1.7.0 and three of its mends after it.
SRCREV = "ac20f4bf15ac4fdd4a5c883fa5707ca91c27f4b9"

inherit qt6-cmake
DEPENDS = "qtbase qtdeclarative qtdeclarative-native"

FILES:${PN} += "${libdir}/plugins ${libdir}/qml"
