SUMMARY = "textX, the parser Artheia's models are read with"
DESCRIPTION = "On the build machine only: no image has Python."
HOMEPAGE = "https://github.com/textX/textX"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://LICENSE.txt;md5=531211e43ab23fd12e848a5d15166768"

PYPI_PACKAGE = "textx"
SRC_URI[sha256sum] = "a7b15a4698b503edde631d5227c0d0f6024898a86a7924b5fc741973305f9286"

inherit pypi python_flit_core native

DEPENDS += "python3-arpeggio-native"
