SUMMARY = "Roboto Flex, the typeface of the car's screen"
DESCRIPTION = "One file with all weights (IVX-HMI 8.1). ivx-system-ui asks for it, and no image does: so it comes and goes with the \
shell, in its bundle. Without it the shell takes the font that the system has."
HOMEPAGE = "https://github.com/googlefonts/roboto-flex"
LICENSE = "OFL-1.1"
LIC_FILES_CHKSUM = "file://OFL.txt;md5=6e1cd7edbe987e276142937e38395911"

# The commit and the sums are those of ivx-hmi's MODULE.bazel (roboto_flex): what its tests draw is what the car draws.
COMMIT = "ea38d571f5afd617cab890d5e86377c75ced3e99"
FROM = "https://raw.githubusercontent.com/google/fonts/${COMMIT}/ofl/robotoflex"
SRC_URI = "${FROM}/RobotoFlex%5BGRAD%2Copsz%2Cslnt%2Cwdth%2Cwght%5D.ttf;name=font;downloadfilename=RobotoFlex-${COMMIT}.ttf \
           ${FROM}/OFL.txt;name=licence;downloadfilename=RobotoFlex-OFL-${COMMIT}.txt"
SRC_URI[font.sha256sum] = "9b523f7d82593df0107173849ebb8c817471a1df4b4fb2c3cbf40cfd810c8281"
SRC_URI[licence.sha256sum] = "9cbaed04b20c853f99840efe5dc96956f6f6120ed83a0ade35f9281a2b63e5d0"

S = "${UNPACKDIR}"
inherit allarch fontcache

do_unpack[postfuncs] += "named"
named() {
    mv ${UNPACKDIR}/RobotoFlex-${COMMIT}.ttf ${UNPACKDIR}/RobotoFlex.ttf
    mv ${UNPACKDIR}/RobotoFlex-OFL-${COMMIT}.txt ${UNPACKDIR}/OFL.txt
}
do_configure[noexec] = "1"
do_compile[noexec] = "1"
do_install() {
    install -D -m 0644 ${UNPACKDIR}/RobotoFlex.ttf ${D}${datadir}/fonts/truetype/RobotoFlex.ttf
    install -D -m 0644 ${UNPACKDIR}/OFL.txt ${D}${datadir}/licenses/${PN}/OFL.txt
}
FILES:${PN} = "${datadir}/fonts/truetype ${datadir}/licenses/${PN}"
