SUMMARY = "What Nina hears her name with, in the car itself"
DESCRIPTION = "The ONNX runtime and sherpa-onnx, as its release for Go carries them, and in nina-wake-models the three models of her \
wake word and the one of her second listener (kws: her name in a sentence). Without the runtime or the three Nina has no microphone and says so \
(nina-car core/carcore/wake.go)."
HOMEPAGE = "https://github.com/ivx-dev/nina-car"
# sherpa-onnx's library, as released, has espeak-ng (GPL-3.0-or-later) linked in for its speech synthesis, which Nina does
# not use; also OpenFst and the Kaldi parts (Apache-2.0), Eigen (MPL-2.0), fastcluster (BSD-2-Clause): files/NOTICE.sherpa-onnx.
LICENSE = "MIT & Apache-2.0 & BSD-2-Clause & MPL-2.0 & GPL-3.0-or-later & CC-BY-NC-SA-4.0"
PR = "r3"
LICENSE:${PN} = "MIT & Apache-2.0 & BSD-2-Clause & MPL-2.0 & GPL-3.0-or-later"
LICENSE:${PN}-models = "CC-BY-NC-SA-4.0 & Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302 file://LICENSE;md5=3b83ef96387f14655fc854ddc3c6bd57"
SRC_URI = "https://proxy.golang.org/github.com/k2-fsa/sherpa-onnx-go-linux/@v/v${PV}.zip;downloadfilename=sherpa-onnx-go-linux-${PV}.zip"
SRC_URI += "file://NOTICE.sherpa-onnx"
IVX_NOTICE_FILES = "${UNPACKDIR}/NOTICE.sherpa-onnx ${COMMON_LICENSE_DIR}/GPL-3.0-or-later ${COMMON_LICENSE_DIR}/MPL-2.0"
inherit ivx-notices
SRC_URI[sha256sum] = "a497ec1dd312ed7696775c2fe5c86e3d2e987d3b83f24cb954fcc9f37d680f50"
S = "${UNPACKDIR}/github.com/k2-fsa/sherpa-onnx-go-linux@v${PV}"

# The models are in no repository: openWakeWord gives its own for uses that are not commercial. IVX_NINA_WAKE is a folder of the
# building machine that has them; empty: the image has none.
IVX_NINA_WAKE ??= ""
# kws: sherpa-onnx-kws-zipformer-gigaspeech-3.3M-2024-01-01, of its author's github.com/pkufool/keyword-spotting-models (v0.1). Its files are
# Apache-2.0; the terms of the data that it was trained on (GigaSpeech) are not read in full: to be cleared, like openWakeWord's models, before a car is sold.
# nina-keywords.txt and stop-keywords.txt are ours: her name, and the words that stop her while she speaks, in the model's tokens.
KWS = "epoch-12-avg-2-chunk-16-left-64.int8.onnx"
NINA_WAKE_MODELS = "melspectrogram.onnx embedding_model.onnx nina.onnx \
                    kws/encoder-${KWS} kws/decoder-${KWS} kws/joiner-${KWS} kws/tokens.txt kws/nina-keywords.txt kws/stop-keywords.txt"
do_install[file-checksums] += "${@' '.join(d.getVar('IVX_NINA_WAKE') + '/' + m + ':True' for m in d.getVar('NINA_WAKE_MODELS').split()) if d.getVar('IVX_NINA_WAKE') else ''}"

COMPATIBLE_HOST = "(x86_64|aarch64).*-linux"
do_configure[noexec] = "1"
do_compile[noexec] = "1"
do_install() {
    for l in libonnxruntime libsherpa-onnx-c-api; do install -D -m 0755 ${S}/lib/${TARGET_ARCH}-unknown-linux-gnu/$l.so ${D}${libdir}/$l.so; done
    if [ -n "${IVX_NINA_WAKE}" ]; then
        for m in ${NINA_WAKE_MODELS}; do install -D -m 0644 "${IVX_NINA_WAKE}/$m" ${D}${datadir}/nina/wake/$m; done
    fi
}

# Libraries without a version: the runtime is opened by its name too.
PACKAGES = "${PN}-dbg ${PN}-models ${PN}"
FILES:${PN} = "${libdir}/libonnxruntime.so ${libdir}/libsherpa-onnx-c-api.so"
FILES:${PN}-models = "${datadir}/nina/wake"
# Its makers gave the runtime another name after it was linked: it says its version under the old one (libonnxruntime.so.1.27.1), and sherpa-onnx, like the
# loader, asks for it under the new. rpm hears both; without that it refuses this package.
python package_do_filedeps:append() {
    key = "FILERPROVIDES:%s/libonnxruntime.so:%s" % (d.getVar("libdir"), d.getVar("PN"))
    import re
    has = d.getVar(key) or ""
    version = re.search(r"libonnxruntime[.]so[.0-9]+([(]VERS_[0-9.]+[)]\S*)", has)
    if not version:
        bb.fatal("the runtime says no version of itself: %s" % has)
    d.appendVar(key, " libonnxruntime.so" + version[1])
}
INSANE_SKIP:${PN} += "ldflags"
