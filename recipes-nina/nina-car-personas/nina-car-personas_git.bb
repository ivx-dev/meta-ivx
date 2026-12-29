SUMMARY = "Who else can speak in the car besides Nina: every persona, with face, character, temperament and wake word"
DESCRIPTION = "The folder personas/ of nina-plugins as it is, one package for all of them. nina-car-core reads it (-personas), \
her wake words' models too, and shows each one's credit in her panel."
HOMEPAGE = "https://github.com/nina-ai-dev/nina-plugins"
# The repository's own is Apache-2.0. The pictures: Solenne's are CC0; the others' have the terms of slopcore.fun, which names no licence.
# CC-BY-NC-SA-4.0 is for wake/*.onnx: they were trained with openWakeWord's own feature files, as nina.onnx was (nina-wake). openWakeWord gives
# its models under it for data with unknown or restrictive terms. Whether it binds a model trained on them is said nowhere: the strict reading.
LICENSE = "Apache-2.0 & CC0-1.0 & slopcore-terms & CC-BY-NC-SA-4.0"
NO_GENERIC_LICENSE[slopcore-terms] = "slopcore-terms.txt"
LIC_FILES_CHKSUM = "file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57 \
                    file://slopcore-terms.txt;md5=c8522efe1226a357d61a02d3ee7b4366"

# The commit is in one place with her others: nina-car is tested with it.
require recipes-nina/nina-car-rules/nina-car-rules-pins.inc
SRC_URI = "git://github.com/nina-ai-dev/nina-plugins.git;protocol=https;branch=main \
           file://slopcore-terms.txt;subdir=${@os.path.basename(d.getVar('S'))}"
SRCREV = "${NINA_PLUGINS}"
PV = "0.1+git"

inherit allarch ivx-rising
do_configure[noexec] = "1"
do_compile[noexec] = "1"

do_install() {
    install -d ${D}${datadir}/nina/personas
    tar -C ${S}/personas -cf - . | tar -C ${D}${datadir}/nina/personas --no-same-owner --no-same-permissions -xf -
    # Read by the user nina, written by nobody.
    chmod -R u=rwX,go=rX ${D}${datadir}/nina/personas
    [ -n "$(find ${D}${datadir}/nina/personas -mindepth 2 -maxdepth 2 -name persona.yaml)" ] || bbfatal "no persona in nina-plugins ${SRCREV}"
}
FILES:${PN} = "${datadir}/nina/personas"
