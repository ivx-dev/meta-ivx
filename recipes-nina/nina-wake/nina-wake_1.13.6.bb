SUMMARY = "What Nina hears her name with, in the car itself"
DESCRIPTION = "The ONNX runtime, as the sherpa-onnx release for Go carries it, and in nina-wake-models the three models of her \
wake word and the two of the words that stop her while she speaks (stop, wait). Without either Nina has no microphone and says so (nina-car core/carcore/wake.go)."
HOMEPAGE = "https://github.com/ivx-dev/nina-car"
LICENSE = "MIT & CC-BY-NC-SA-4.0"
PR = "r1"
LICENSE:${PN} = "MIT"
LICENSE:${PN}-models = "CC-BY-NC-SA-4.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302"
SRC_URI = "https://proxy.golang.org/github.com/k2-fsa/sherpa-onnx-go-linux/@v/v${PV}.zip;downloadfilename=sherpa-onnx-go-linux-${PV}.zip"
SRC_URI[sha256sum] = "a497ec1dd312ed7696775c2fe5c86e3d2e987d3b83f24cb954fcc9f37d680f50"
S = "${UNPACKDIR}/github.com/k2-fsa/sherpa-onnx-go-linux@v${PV}"

# The models are in no repository: openWakeWord gives its own for uses that are not commercial. IVX_NINA_WAKE is a folder of the
# building machine that has all of them; empty: the image has none.
IVX_NINA_WAKE ??= ""
NINA_WAKE_MODELS = "melspectrogram.onnx embedding_model.onnx nina.onnx stop.onnx wait.onnx"
do_install[file-checksums] += "${@' '.join(d.getVar('IVX_NINA_WAKE') + '/' + m + ':True' for m in d.getVar('NINA_WAKE_MODELS').split()) if d.getVar('IVX_NINA_WAKE') else ''}"

COMPATIBLE_HOST = "(x86_64|aarch64).*-linux"
do_configure[noexec] = "1"
do_compile[noexec] = "1"
do_install() {
    install -D -m 0755 ${S}/lib/${TARGET_ARCH}-unknown-linux-gnu/libonnxruntime.so ${D}${libdir}/libonnxruntime.so
    if [ -n "${IVX_NINA_WAKE}" ]; then
        for m in ${NINA_WAKE_MODELS}; do install -D -m 0644 "${IVX_NINA_WAKE}/$m" ${D}${datadir}/nina/wake/$m; done
    fi
}

# A library without a version, opened by its name.
PACKAGES = "${PN}-dbg ${PN}-models ${PN}"
FILES:${PN} = "${libdir}/libonnxruntime.so"
FILES:${PN}-models = "${datadir}/nina/wake"
INSANE_SKIP:${PN} += "ldflags"
