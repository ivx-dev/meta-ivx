SUMMARY = "The metis runtime (libmetis_rt): what Nina's rules run on"
HOMEPAGE = "https://github.com/metis-lang-dev/metis-lang"
PR = "r1"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"

# nina-car's PIN_METIS_LANG (.github/workflows/ci.yml).
SRC_URI = "git://github.com/metis-lang-dev/metis-lang.git;protocol=https;branch=master"
SRCREV = "42865afb075bf9dd043899c82e3f6df812c30583"
PV = "0.1.0+git"

inherit cmake ivx-rising ivx-notices
OECMAKE_SOURCEPATH = "${S}/runtime"
# The library alone: the tools and tests beside it are the runtime's own.
OECMAKE_TARGET_COMPILE = "metis_rt"

do_install() {
    install -d ${D}${libdir} ${D}${includedir}
    cp -P ${B}/libmetis_rt.so* ${D}${libdir}/
    install -m 0644 ${S}/runtime/c/metis_rt.h ${D}${includedir}/
}
